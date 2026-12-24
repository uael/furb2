#!/usr/bin/env python3
"""Puts an image where the programs that ask a model find it, small enough for each of them, and prints its size and the line that names it.

The line is `[image <sha256>.<kind>]`, and the image stands in the state folder of furb. So a turn stays text, and a text of a stranger can
name nothing but an image that was already seen. Usage: see.py PATH [WIDTHxHEIGHT+RIGHT+DOWN]
"""
import contextlib, hashlib, os, re, shutil, struct, subprocess, sys, tempfile, time

FOLDER = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'images')
EDGE, KEPT = 1568, 90 * 86400  # what Claude sees with no loss, and the days that an image stays
HEAVY = 500000  # from 512 KB on Claude Code sends a jpeg of its own the first time and the file itself in each later request, so the cache ends there
WAYS = ('png', 100, 1), ('jpg', 85, 1), ('jpg', 50, 1), ('jpg', 50, .6)  # the kind, its quality and its part of the edge, until one is light
FRAMES = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}  # the parts of a jpeg that tell its size


def known(data):
  """The kind of an image and its size, or nothing when no model takes that kind."""
  if data[:8] == b'\x89PNG\r\n\x1a\n':
    return ('png',) + struct.unpack('>II', data[16:24])
  if data[:4] == b'GIF8':
    return ('gif',) + struct.unpack('<HH', data[6:10])
  if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
    if data[12:16] == b'VP8X':
      return ('webp',) + tuple(int.from_bytes(data[at:at + 3], 'little') + 1 for at in (24, 27))
    if data[12:16] == b'VP8L':
      bits = int.from_bytes(data[21:25], 'little')
      return 'webp', (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    return ('webp',) + tuple(one & 0x3FFF for one in struct.unpack('<HH', data[26:30]))
  at = 2
  while data[:2] == b'\xff\xd8' and at + 9 < len(data):
    if data[at + 1] in FRAMES:
      high, wide = struct.unpack('>HH', data[at + 5:at + 9])
      return 'jpeg', wide, high
    at += 2 + struct.unpack('>H', data[at + 2:at + 4])[0]
  return None


def light(data):
  """Whether a request can hold many of them, and each program sends it as it is."""
  return len(data) <= HEAVY


def tools(path, crop, edge, quality, made):
  """The commands that can make an image of a path, each a list of commands that follow each other."""
  wide, high, right, down = crop or (0, 0, 0, 0)
  if shutil.which('sips'):  # first, since a person waits for it: it takes a third of the time of ImageMagick
    # An offset of 0 0 cuts the middle: sips takes both at 0 for none given. One row to the right stands for it, since a part of a pixel is rounded away.
    cut = ['-c', str(high), str(wide), '--cropOffset', str(down), str(right or (not down) * 0.001)] if crop else ['-Z', str(edge)]
    kind = ['-s', 'format', 'png'] if made.endswith('png') else ['-s', 'format', 'jpeg', '-s', 'formatOptions', str(quality)]
    yield [['sips'] + kind + cut + [path, '--out', made]] + [['sips', '-Z', str(edge), made]] * (bool(crop) and max(crop[:2]) > edge)
  for name in 'magick', 'convert':
    if shutil.which(name):
      yield [[name, path + '[0]'] + ['-crop', '%dx%d+%d+%d' % (wide, high, right, down), '+repage'] * bool(crop) + ['-resize', '%dx%d>' % (edge, edge), '-quality', str(quality), made]]


def made(path, crop, data):
  """The image as a model can take it. One that stays heavy becomes a jpeg, since it is a photo."""
  found = known(data)
  if found and not crop and max(found[1:]) <= EDGE and light(data):
    return data
  edge = min(EDGE, max(crop[:2] if crop else found[1:] if found else (EDGE,)))
  with tempfile.TemporaryDirectory() as folder:
    for kind, quality, part in WAYS[bool(found) and found[0] == 'jpeg':]:  # a photo is never light as a png
      out = os.path.join(folder, 'made.' + kind)
      for commands in tools(path, crop, int(edge * part), quality, out):
        ran = all(subprocess.run(one, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0 for one in commands)
        if ran and os.path.exists(out):
          with open(out, 'rb') as file:
            got = file.read()
          if known(got) and light(got):
            return got
          break
  if not found:
    raise ValueError('it is no image that a program here can open')
  raise ValueError('it is %dx%d and %d bytes, and no program here makes it smaller or takes a part of it: install ImageMagick' % (found[1:] + (len(data),)))


def keep(name, image):
  """Put an image where the programs that ask a model look, and let go of those that nobody asked for in a long time."""
  os.makedirs(FOLDER, exist_ok=True)
  for old in os.listdir(FOLDER):
    with contextlib.suppress(FileNotFoundError):  # another one at the same time gave its part the last name, or let go of this one
      if time.time() - os.path.getmtime(os.path.join(FOLDER, old)) > KEPT:
        os.remove(os.path.join(FOLDER, old))
  part = os.path.join(FOLDER, '%s.%d' % (name, os.getpid()))
  with open(part, 'wb') as file:
    file.write(image)
  os.replace(part, os.path.join(FOLDER, name))
  return os.path.join(FOLDER, name)


def main(path, crop=''):
  if crop and not re.match(r'\d+x\d+\+\d+\+\d+$', crop):
    raise ValueError('crop takes WIDTHxHEIGHT+RIGHT+DOWN, such as 800x600+0+200, and not ' + crop)
  with open(os.path.expanduser(path), 'rb') as file:
    data = file.read()
  image = made(os.path.expanduser(path), tuple(map(int, re.findall(r'\d+', crop))), data)
  (kind, wide, high), whole = known(image), known(data)
  name = '%s.%s' % (hashlib.sha256(image).hexdigest(), kind)
  keep(name, image)
  print('%dx%d%s\n[image %s]' % (wide, high, ', from %dx%d' % whole[1:] + ': crop="800x600+0+200" shows a part as it is' * (not crop) if whole and whole[1:] != (wide, high) else '', name))


if __name__ == '__main__':
  try:
    main(*[one for one in sys.argv[1:] if one])
  except (OSError, ValueError, TypeError) as no:
    sys.exit('%s: %s' % (getattr(no, 'filename', None) or (sys.argv[1] if sys.argv[1:] else 'see.py'), getattr(no, 'strerror', None) or no))
