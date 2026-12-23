#!/usr/bin/env python3
"""Puts a snapshot where the programs that ask a model find it, small enough for each of them, and prints its size and the line that names it.

The line is `[snapshot <sha256>.<kind>]`, and the snapshot stands in the state folder of furb. So a turn stays text, and a text of a stranger can
name nothing but a snapshot that was already seen. Usage: see.py PATH [WIDTHxHEIGHT+RIGHT+DOWN]
"""
import hashlib, os, re, shutil, struct, subprocess, sys, tempfile, time

FOLDER = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'snapshots')
EDGE, KEPT = 1568, 90 * 86400  # what Claude sees with no loss, and the days that a snapshot stays
FRAMES = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}  # the parts of a jpeg that tell its size


def known(data):
  """The kind of a snapshot and its size, or nothing when no model takes that kind."""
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
  """Whether a request can hold many of them: 32 MB is all that Claude takes, and 5 MB of one as base64. A png that is heavier is a photo, so a jpeg shows the same."""
  return len(data) <= (1000000 if known(data)[0] == 'png' else 3500000)


def tools(path, crop, edge, made):
  """The commands that can make a snapshot of a path, each a list of commands that follow each other."""
  wide, high, right, down = crop or (0, 0, 0, 0)
  for name in 'magick', 'convert':
    if shutil.which(name):
      yield [[name, path + '[0]'] + ['-crop', '%dx%d+%d+%d' % (wide, high, right, down), '+repage'] * bool(crop) + ['-resize', '%dx%d>' % (edge, edge), made]]
  if shutil.which('sips'):
    cut = ['-c', str(high), str(wide), '--cropOffset', str(down), str(right)] * bool(crop)
    kind = ['-s', 'format', 'png' if made.endswith('png') else 'jpeg']
    yield [['sips'] + kind + cut + [path, '--out', made]] + [['sips', '-Z', str(edge), made]] * ((crop and max(crop[:2]) or 1 << 30) > edge)


def made(path, crop, data):
  """The snapshot as a model can take it. A png that stays heavy becomes a jpeg."""
  found = known(data)
  if found and not crop and max(found[1:]) <= EDGE and light(data):
    return data
  edge = min(EDGE, max(crop[:2] if crop else found[1:] if found else (EDGE,)))
  with tempfile.TemporaryDirectory() as folder:
    for kind in 'png', 'jpg':
      out = os.path.join(folder, 'made.' + kind)
      for commands in tools(path, crop, edge, out):
        ran = all(subprocess.run(one, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0 for one in commands)
        if ran and os.path.exists(out):
          with open(out, 'rb') as file:
            got = file.read()
          if known(got) and light(got):
            return got
          break
  if not found:
    raise ValueError('it is no snapshot that a program here can open')
  raise ValueError('it is %dx%d and %d bytes, and no program here makes it smaller or takes a part of it: install SnapshotMagick' % (found[1:] + (len(data),)))


def main(path, crop=''):
  if crop and not re.match(r'\d+x\d+\+\d+\+\d+$', crop):
    raise ValueError('crop takes WIDTHxHEIGHT+RIGHT+DOWN, such as 800x600+0+200, and not ' + crop)
  with open(os.path.expanduser(path), 'rb') as file:
    data = file.read()
  snapshot = made(os.path.expanduser(path), tuple(map(int, re.findall(r'\d+', crop))), data)
  (kind, wide, high), whole = known(snapshot), known(data)
  name = '%s.%s' % (hashlib.sha256(snapshot).hexdigest(), kind)
  os.makedirs(FOLDER, exist_ok=True)
  for old in os.listdir(FOLDER):
    if time.time() - os.path.getmtime(os.path.join(FOLDER, old)) > KEPT:
      os.remove(os.path.join(FOLDER, old))
  part = os.path.join(FOLDER, '%s.%d' % (name, os.getpid()))
  with open(part, 'wb') as file:
    file.write(snapshot)
  os.replace(part, os.path.join(FOLDER, name))
  print('%dx%d%s\n[snapshot %s]' % (wide, high, ', from %dx%d' % whole[1:] if whole and whole[1:] != (wide, high) else '', name))


if __name__ == '__main__':
  try:
    main(*[one for one in sys.argv[1:] if one])
  except (OSError, ValueError, TypeError) as no:
    sys.exit('%s: %s' % (sys.argv[1] if sys.argv[1:] else 'see.py', getattr(no, 'strerror', None) or no))
