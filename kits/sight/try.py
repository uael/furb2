#!/usr/bin/env python3
"""try.py: does see.py put an image where a model finds it, small enough, and does one that a person pastes come there too? The images are made here, and each case has a planted fault."""
# /// script
# [tool.furb.sight]
# when = "change"
# reads = ["kits/sight"]
# ///
import base64, hashlib, json, os, re, shutil, struct, subprocess, sys, tempfile, zlib
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = shutil.which('magick') or shutil.which('convert')


def png(wide, high, noise=False):
  """An image whose left half is red and whose right half is blue, or one that no program can make small."""
  row = b'\0' + b'\xff\0\0' * (wide // 2) + b'\0\0\xff' * (wide - wide // 2)
  rows = b''.join(b'\0' + os.urandom(3 * wide) for _ in range(high)) if noise else row * high
  part = lambda name, data: struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))
  return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', wide, high, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(rows)) + part(b'IEND', b'')


GIF = b'GIF89a\x03\0\x02\0\x80\0\0\0\0\0\xff\xff\xff,\0\0\0\0\x03\0\x02\0\0\x02\x02\x84\x7f\0;'
JPEG = b'\xff\xd8\xff\xe0\0\x04ab\xff\xc2\0\x0b\x08\0\x14\0\x1e\x01\x01\x11\0\xff\xd9'
WEBP = b'RIFF\0\0\0\0WEBPVP8X\x0a\0\0\0\0\0\0\0\x0f\0\0\x07\0\0'
# case: the image, the other words, whether ImageMagick and sips are there, what must be printed or told, and the fault to plant
CASES = {
  'small': (png(40, 20), [], True, r'^40x20\n\[image SAME\.png\]\n$', ('return data', "return data + b'x'")),
  'large': (png(3000, 1000), [], True, r'^1568x52[23], from 3000x1000: crop=\S+ shows a part as it is\n\[image \w{64}\.png\]\n$', ('max(found[1:]) <= EDGE', 'True')),
  'large by sips': (png(3000, 1000), [], 'sips', r'^1568x52[23], from 3000x1000: crop=', ("['-Z', str(edge)]", "['-Z', '900']")),
  'large by ImageMagick': (png(3000, 1000), [], 'magick', r'^1568x52[23], from 3000x1000: crop=', ("['-resize'", "['-thumb'")),
  'large and no program': (png(3000, 1000), [], False, r'it is 3000x1000 .* install ImageMagick$', ('found[1:] + (len(data),)', '0, 0, 0')),
  'heavy': (png(700, 500, True), [], True, r'^700x500\n\[image \w{64}\.jpeg\]\n$', ("('jpg', 85, 1), ('jpg', 50, 1), ('jpg', 50, .6)", '')),
  'heavy by sips': (png(700, 500, True), [], 'sips', r'^700x500\n\[image \w{64}\.jpeg\]\n$', ('= 500000', '= 5000000')),
  'too heavy as a jpeg too': (png(1568, 1568, True), [], True, r'^\d+x\d+, from 1568x1568: [^\n]*\n\[image \w{64}\.jpeg\]\n$', ("('jpg', 50, .6)", '')),
  'a heavy jpeg': (JPEG + bytes(600000), [], True, 'no program here makes it smaller', ('= 500000', '= 5000000')),
  'a part by ImageMagick': (png(3000, 1000), ['400x300+1400+0'], 'magick', r'^400x300, from 3000x1000\n', ("['-crop',", "['-chop',")),
  'a part by sips': (png(3000, 1000), ['400x300+1400+0'], 'sips', r'^400x300, from 3000x1000\n', ("['-c',", "['-Z',")),
  'a part from the corner by sips': (png(200, 1000), ['150x100+0+0'], 'sips', r'^150x100, from 200x1000\n', ("(not down) * 0.001", "0")),
  'a wrong part': (png(40, 20), ['half'], True, 'crop takes WIDTHxHEIGHT', ('if crop and not', 'if not crop and not')),
  'gif': (GIF, [], True, r'^3x2\n\[image SAME\.gif\]\n$', ("'<HH', data[6:10]", "'>HH', data[6:10]")),
  'jpeg': (JPEG, [], True, r'^30x20\n\[image SAME\.jpeg\]\n$', ("return 'jpeg', wide, high", "return 'jpeg', high, wide")),
  'webp': (WEBP, [], True, r'^16x8\n\[image SAME\.webp\]\n$', ("'little') + 1 for", "'little') for")),
  'no image': (b'only words', [], True, 'no image that a program here can open', ("if not found:", "if found is False:")),
  'the part of another one is gone': (png(40, 20), [], True, r'^40x20\n', ('contextlib.suppress(FileNotFoundError)', 'contextlib.suppress(ValueError)')),
  'an old image goes': (png(40, 20), [], True, None, ('> KEPT', '> KEPT * 9')),
}


def wrong(folder, program, case):
  data, words, have, want, _ = CASES[case]
  os.makedirs(os.path.join(folder, 'state', 'furb', 'images'))
  image, old = os.path.join(folder, "an image's.x"), os.path.join(folder, 'state', 'furb', 'images', 'old.png')
  for path, text in (image, data), (old, b''):
    with open(path, 'wb') as file:
      file.write(text)
  if case.startswith('the part'):
    os.symlink(os.path.join(folder, 'nowhere'), old + '.99')  # it is listed, and gone when it is asked for its time
  os.utime(old, (1, os.path.getmtime(old) - 100 * 86400))
  paths = {True: os.environ['PATH'], 'sips': '/usr/bin', 'magick': os.path.dirname(TOOL or ''), False: folder}
  got = subprocess.run([sys.executable, '-B', program, image] + words, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60,
    env=dict(os.environ, XDG_STATE_HOME=os.path.join(folder, 'state'), PATH=paths[have]))
  said, why = got.stdout.decode(), got.stderr.decode()
  if want is None:
    return os.path.exists(old) and 'the old image stays'
  if not re.search(want.replace('SAME', hashlib.sha256(data).hexdigest()), said or why) or 'Traceback' in why or bool(said) == bool(got.returncode):
    return 'exit %s, %r, %r' % (got.returncode, said, why[-300:])
  name = re.search(r'\[image (.*)\]', said)
  if not name:
    return None
  with open(os.path.join(folder, 'state', 'furb', 'images', name.group(1)), 'rb') as file:
    kept = file.read()
  if len(kept) > 500000:
    return 'it has %d bytes, and Claude Code changes one so heavy' % len(kept)
  if case.startswith('a part'):  # the edge between red and blue stands 100 from its left
    return edge(kept, folder) not in range(98, 103) and 'it is another part, with its edge at %s' % edge(kept, folder)
  return hashlib.sha256(kept).hexdigest() != name.group(1).split('.')[0] and 'the name is not that of the image'


def edge(data, folder):
  """Where the first row of an image turns from red to blue. A bmp has its rows as they are, from the last."""
  one, two = os.path.join(folder, 'e.png'), os.path.join(folder, 'e.bmp')
  with open(one, 'wb') as file:
    file.write(data)
  tool = ['magick', one, '-type', 'TrueColor', 'BMP3:' + two] if subprocess.run(['which', 'magick'], stdout=subprocess.DEVNULL).returncode == 0 else ['sips', '-s', 'format', 'bmp', one, '--out', two]
  subprocess.run(tool, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  with open(two, 'rb') as file:
    bmp = file.read()
  start, size = struct.unpack('<I', bmp[10:14])[0], struct.unpack('<H', bmp[28:30])[0] // 8
  return next((n for n in range(400) if bmp[start + n * size] > bmp[start + n * size + 2]), None)


# What the window does with an image of a person: paste.py takes it where he sits, and look.py keeps it where the session runs.
CLIP = {'darwin': ('osascript', 'for last; do :; done; cp "$CLIP" "$last"; echo "file $last"'), 'linux': ('wl-paste', """case "$*" in -l) echo image/png;; *) cat "$CLIP";; esac""")}
NAME = 'ab' * 32  # the window gives it before it has the image
# case: the image, whether it stands on the clipboard, what is changed on the way, what look.py or paste.py must say, and the fault to plant in one of them
SENT = {
  'a file': (png(40, 20), False, {}, ('path', r'/furb/images/NAME\.jpeg\.png$'), ('look.py', "see.keep(name + '.jpeg.png', small if small and see.known(small) else image)", 'pass')),
  'drawn at once': (png(3000, 1000), False, {}, ('first', r'^iVBOR'), ('paste.py', "yield {'first': coded(first)}", 'pass')),
  'its own path': (png(40, 20), False, {}, ('from', r"/an image's\.x$"), ('look.py', '== whole', '!= whole')),
  'a file that is not on the machine of the session': (png(40, 20), False, {'from': '/nowhere/shot.png'}, ('from', r'^shot\.png$'), ('look.py', 'else os.path.basename(path)', 'else path')),
  'a path of the machine of the session': (png(40, 20), False, {'data': '', 'given': 'IMAGE'}, ('from', r"/an image's\.x$"), ('look.py', 'image = see.made(os.path.expanduser(given), None, whole)', "image = b''")),
  'a jpeg has a png beside it': (png(700, 500, True), False, {}, ('path', r'\.jpeg\.png$'), ('paste.py', "if see.light(first) else shown(path, found)", "if see.light(first) else b''")),
  'the clipboard': (png(40, 20), True, {}, ('path', r'NAME\.jpeg\.png$'), ('paste.py', "given = bool(path)", 'given = True')),
  'the clipboard changed since the paste': (png(40, 20), True, {'anew': 'words'}, ('path', r'NAME\.jpeg\.png$'), ('paste.py', "see.keep(name + '.raw', data)", 'pass')),
  'another image at a name that stands': (png(40, 20), False, {'again': base64.b64encode(png(41, 20)).decode()}, ('path', r'NAME\.jpeg\.png$'), ('look.py', 'not lost and os.path.exists(kept)', 'False')),
  'none came': (png(40, 20), False, {'lost': 'his clipboard held words'}, ('why', '^his clipboard held words$'), ('look.py', "see.keep(said['name'] + '.why', why.encode())", 'pass')),
  'a name that is no digest': (png(40, 20), False, {'name': '../x'}, ('why', 'no name of an image'), ('look.py', "not re.match(r'[0-9a-f]{64}$', str(said.get('name')))", 'False')),
  'what no model takes': (png(40, 20), False, {'data': base64.b64encode(b'words').decode()}, ('why', 'no image that a model takes'), ('look.py', 'not see.known(image) or', '')),
  'only words': (b'only words', False, {}, ('why', 'no image that a program here can open'), ('see.py', 'if not found:', 'if found is False:')),
}


def sent(folder, case, fault=()):
  """What is wrong with the way of an image from the person to the session, with a fault in one program or none."""
  data, clip, changed, (key, want), _ = SENT[case]
  for name in 'see.py', 'paste.py', 'film.py', 'look.py':
    with open(os.path.join(HERE, name), encoding='utf-8') as file:
      text = file.read()
    if fault and fault[0] == name:
      if text.count(fault[1]) != 1:
        return None  # a planted fault that finds no place is told as not seen
      text = text.replace(*fault[1:])
    with open(os.path.join(folder, name), 'w', encoding='utf-8') as file:
      file.write(text)
  image, tool = os.path.join(folder, "an image's.x"), CLIP.get(sys.platform, CLIP['linux'])
  with open(image, 'wb') as file:
    file.write(data)
  os.mkdir(os.path.join(folder, 'bin'))
  with open(os.path.join(folder, 'bin', tool[0]), 'w', encoding='utf-8') as file:
    file.write('#!/bin/sh\n' + tool[1] + '\n')
  os.chmod(os.path.join(folder, 'bin', tool[0]), 0o755)
  env = dict(os.environ, XDG_STATE_HOME=os.path.join(folder, 'state'), PATH=os.path.join(folder, 'bin') + ':' + os.environ['PATH'], CLIP=image, WAYLAND_DISPLAY='x')
  run = lambda program, *words, said='': subprocess.run([sys.executable, '-B', os.path.join(folder, program)] + list(words), input=said.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, env=env)
  got = run('paste.py', *[image] * (not clip) + ['', NAME] * ('anew' in changed))
  if 'anew' in changed:  # his window ended before the image was sent, and he copied something else since
    with open(image, 'wb') as file:
      file.write(changed['anew'].encode())
    got = run('paste.py', '', NAME)
  try:
    lines = [json.loads(one) for one in got.stdout.decode().splitlines()]
    line, first = lines[-1], lines[0].get('first', '')
    if 'data' in line:
      changed = {key_: image if value == 'IMAGE' else value for key_, value in changed.items()}
      got = run('look.py', said=json.dumps(dict(line, **dict({'name': NAME}, **changed))))
      if 'again' in changed:
        got = run('look.py', said=json.dumps(dict(line, name=NAME, data=changed['again'])))
      line = dict(json.loads(got.stdout.decode()), first=first)
  except ValueError:
    return 'it prints %r, %r' % (got.stdout[-200:], got.stderr[-300:])
  if not re.search(want.replace('NAME', NAME), line.get(key, '')):
    return 'it says %s' % json.dumps(line)[:300]
  if 'lost' in changed and not os.path.isfile(os.path.join(folder, 'state/furb/images', NAME + '.why')):
    return 'who waits for the image never hears that none comes'
  if key == 'path':
    kept = []
    for path in line['path'], line['path'][:-4]:  # what a terminal draws, and what a model gets
      if not os.path.isfile(path):
        return 'nothing stands at %s' % path
      with open(path, 'rb') as file:
        kept.append(file.read())
    if kept[0][:4] != b'\x89PNG':
      return 'a terminal cannot draw it'
    if len(data) < 500000 and kept[1] != data:
      return 'it is another image'
  return None


def waited(folder, plant=('', '')):
  """What is wrong with the wait of an agent for four images: one stands, of one somebody said why it does not come, and two never come, on a machine where each `sleep` takes long."""
  with open(os.path.join(HERE, 'agent.py'), encoding='utf-8') as file:
    space: dict = {'on': lambda *_: lambda f: f, 'settings': {'folder': HERE}, 'bash': lambda command, timeout: (command, timeout)}
    exec(compile('from __future__ import annotations\n' + file.read().replace(plant[0], plant[1]), 'agent.py', 'exec'), space)
  names, at = [sign * 64 for sign in 'abcd'], os.path.join(folder, 'furb/images')
  command, timeout = space['_waits'](names, 2, 0.05)
  for one in at, os.path.join(folder, 'bin'):
    os.makedirs(one)
  for name, said in (names[0] + '.jpeg', 'x'), (names[1] + '.why', 'his window closed'), ('../../bin/sleep', '#!/bin/sh\nexec /bin/sleep 1\n'):
    with open(os.path.join(at, name), 'w', encoding='utf-8') as file:
      file.write(said)
  os.chmod(os.path.join(folder, 'bin/sleep'), 0o755)
  try:
    got = subprocess.run(['bash', '-c', command], stdout=subprocess.PIPE, env=dict(os.environ, XDG_STATE_HOME=folder, PATH=os.path.join(folder, 'bin') + ':' + os.environ['PATH']), timeout=20)
  except subprocess.TimeoutExpired:
    return 'it waits longer than its time'
  want = 'no his window closed\nlate %s\nlate %s\n' % tuple(names[2:])
  return got.stdout.decode() != want and 'it says %r' % got.stdout.decode()


def main():
  with open(os.path.join(HERE, 'see.py')) as file:
    source, failed = file.read(), []
  tools = {name: subprocess.run(['which', name], stdout=subprocess.DEVNULL).returncode == 0 for name in ('magick', 'convert', 'sips')}
  runs = [name for name, one in CASES.items() if one[2] is not True and (one[2] is False or tools['sips'] and one[2] == 'sips' or TOOL and one[2] == 'magick') or one[2] is True and (any(tools.values()) or name in ('small', 'gif', 'jpeg', 'webp'))]

  def both(case):
    old, new = CASES[case][4]
    with tempfile.TemporaryDirectory() as folder:
      fault = os.path.join(folder, 'see.py')
      with open(fault, 'w') as file:
        file.write(source.replace(old, new))
      return case, wrong(os.path.join(folder, 'right'), os.path.join(HERE, 'see.py'), case), old in source and wrong(os.path.join(folder, 'fault'), fault, case)

  with ThreadPoolExecutor(6) as pool:
    for case, bad, seen in pool.map(both, runs):
      bad and failed.append('%s: %s' % (case, bad))
      seen or failed.append('%s: the planted fault was not seen' % case)
  def way(case):
    with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
      return case, sent(one, case), sent(two, case, SENT[case][4])

  sends = [case for case in SENT if any(tools.values()) or 'jpeg' not in case and case != 'drawn at once']
  with ThreadPoolExecutor(6) as pool:
    for case, bad, seen in pool.map(way, sends):
      bad and failed.append('%s: %s' % (case, bad))
      seen or failed.append('%s: the planted fault was not seen' % case)
  runs += sends
  for plant in ('', ''), ('$now -lt $end', '1 = 1'):
    with tempfile.TemporaryDirectory() as folder:
      if bool(bad := waited(folder, plant)) != bool(plant[0]):
        failed.append('the wait for an image: %s' % (bad or 'the planted fault was not seen'))
  left = [name for name in {**CASES, **SENT} if name not in runs]
  print('%d cases, each with a planted fault, %d wrong%s' % (len(runs), len(failed), '. Not run, since no program here changes images: ' + ', '.join(left) if left else ''), *failed, sep='\n')
  sys.exit(bool(failed))


if __name__ == '__main__':
  main()
