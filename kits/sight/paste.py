#!/usr/bin/env python3
"""Gives the window an image of this person: the file that he dropped, or with no path what stands on the clipboard, as one line of JSON.

It is light enough for each model, as see.py makes it. The session can run on another machine, so the bytes go through the window, and look.py
keeps them there. A clipboard that holds words alone gives those words. Usage: paste.py [PATH]
"""
import base64, hashlib, json, os, shutil, subprocess, sys, tempfile
from urllib.parse import unquote, urlparse
import see

SHOWN = (800, 560, 400, 280)  # the edges to try for the PNG that a terminal draws in the place of a jpeg


def run(*words):
  """What a command wrote, or nothing when it is not there or fails."""
  if not shutil.which(words[0]):
    return b''
  got = subprocess.run(words, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20)
  return got.stdout if got.returncode == 0 else b''


def mac(folder):
  """The clipboard of macOS. A copied file goes before its image, which is only the icon."""
  held = run('osascript', '-e', 'clipboard info')
  if b'furl' in held:
    return run('osascript', '-e', 'POSIX path of (the clipboard as «class furl»)').decode().rstrip('\n'), b''
  out = os.path.join(folder, 'clip.png')
  if b'PNGf' in held or b'TIFF' in held:
    run('osascript', '-e', 'on run argv', '-e', 'set f to open for access POSIX file (item 1 of argv) with write permission', '-e', 'write (the clipboard as «class PNGf») to f',
      '-e', 'close access f', '-e', 'end run', out)
  return (out if os.path.exists(out) else ''), run('pbpaste')


def linux(folder):
  """The clipboard of Wayland or of X11."""
  wayland = bool(os.environ.get('WAYLAND_DISPLAY') and shutil.which('wl-paste'))
  take = lambda kind: run('wl-paste', '-n', '-t', kind) if wayland else run('xclip', '-selection', 'clipboard', '-o', '-t', kind)
  held = (run('wl-paste', '-l') if wayland else take('TARGETS')).decode().split()
  if 'text/uri-list' in held:
    first = take('text/uri-list').decode().split('\n')[0].strip()
    if first.startswith('file:'):
      return unquote(urlparse(first).path), b''
  kind = next((one for one in ('image/png', 'image/jpeg', 'image/webp', 'image/gif', 'image/bmp', 'image/tiff') if one in held), '')
  out = os.path.join(folder, 'clip')
  if kind:
    with open(out, 'wb') as file:
      file.write(take(kind))
  return (out if kind else ''), b'' if kind else take('UTF8_STRING' if 'UTF8_STRING' in held else 'text/plain')


def shown(path, image):
  """A PNG of the image, which is all that a terminal draws, or nothing when no program here makes one."""
  with tempfile.TemporaryDirectory() as folder:
    out = os.path.join(folder, 'shown.png')
    for edge in SHOWN:
      for commands in see.tools(path, None, edge, 100, out):
        if all(subprocess.run(one, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0 for one in commands) and os.path.exists(out):
          with open(out, 'rb') as file:
            got = file.read()
          if see.light(got):
            return got
          break
  return b''


def main(path=''):
  with tempfile.TemporaryDirectory() as folder:
    given = bool(path)
    if not given:
      path, words = (mac if sys.platform == 'darwin' else linux)(folder)
      if not path:
        if not words:
          raise ValueError('the clipboard of this machine holds no image')
        return {'text': words.decode(errors='replace')}
    path = os.path.expanduser(path)
    with open(path, 'rb') as file:
      data = file.read()
    image = see.made(path, None, data)
    kind, wide, high = see.known(image)
    small = b'' if kind == 'png' else shown(path, image)
    return {'name': '%s.%s' % (hashlib.sha256(image).hexdigest(), kind), 'size': [wide, high], 'data': base64.b64encode(image).decode(), 'shown': base64.b64encode(small).decode(),
      'from': '' if path.startswith(folder) else path, 'whole': hashlib.sha256(data).hexdigest()}


if __name__ == '__main__':
  try:
    print(json.dumps(main(*sys.argv[1:])))
  except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as no:
    print(json.dumps({'why': str(getattr(no, 'strerror', None) or no), 'missing': isinstance(no, FileNotFoundError)}))
