#!/usr/bin/env python3
"""Gives the window an image of this person: the file that he dropped, or with no path what stands on the clipboard, as lines of JSON.

The first line holds what a terminal can draw at once, so nobody waits to see it. The last one holds the image light enough for each model, as see.py
makes it. The session can run on another machine, so the bytes go through the window, and look.py keeps them there. A clipboard that holds words
alone gives those words. Usage: paste.py [PATH] [NAME], where NAME is the one that the window gave the image
"""
import base64, hashlib, json, os, shutil, subprocess, sys, tempfile
from urllib.parse import unquote, urlparse
import see

SHOWN = (800, 560, 400, 280)  # the edges to try for the PNG that a terminal draws in the place of a jpeg
RAW = 3 << 20  # a PNG up to this size is drawn as it is
# One program for all that the clipboard of macOS can hold, since each start of osascript takes 0.1 to 0.6 s. A copied file goes before its image, which is only the icon.
MAC = """ObjC.import('AppKit')
function run(words) {
  const board = words[1] ? $.NSPasteboard.pasteboardWithName(words[1]) : $.NSPasteboard.generalPasteboard
  const file = board.stringForType('public.file-url')
  if (!file.isNil()) return 'file ' + $.NSURL.URLWithString(file).filePathURL.path.js
  let image = board.dataForType('public.png')
  const tiff = board.dataForType('public.tiff')
  if (image.isNil() && !tiff.isNil()) image = $.NSBitmapImageRep.imageRepWithData(tiff).representationUsingTypeProperties(4, $())
  if (!image.isNil()) return image.writeToFileAtomically(words[0], true) ? 'file ' + words[0] : ''
  const said = board.stringForType('public.utf8-plain-text')
  return said.isNil() ? '' : 'text ' + said.js
}"""


def run(*words):
  """What a command wrote, or nothing when it is not there or fails."""
  if not shutil.which(words[0]):
    return b''
  got = subprocess.run(words, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20)
  return got.stdout if got.returncode == 0 else b''


def mac(folder, *board):
  """The clipboard of macOS, or the one of that name."""
  kind, _, held = run('osascript', '-l', 'JavaScript', '-e', MAC, os.path.join(folder, 'clip.png'), *board).decode(errors='replace').partition(' ')
  held = held[:-1]  # osascript ends what it gives with a line break
  return (held, b'') if kind == 'file' else ('', held.encode())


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


def shown(path, found):
  """A PNG of an image, which is all that a terminal draws, or nothing when no program here makes one."""
  with tempfile.TemporaryDirectory() as folder:
    out = os.path.join(folder, 'shown.png')
    for edge in sorted({min(one, max(found[1:])) for one in SHOWN}, reverse=True) if found else SHOWN:
      for commands in see.tools(path, None, edge, 100, out):
        if all(subprocess.run(one, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0 for one in commands) and os.path.exists(out):
          with open(out, 'rb') as file:
            got = file.read()
          if see.light(got):
            return got
          break
  return b''


def main(path='', name=''):
  raw = os.path.join(see.FOLDER, name + '.raw')  # what the clipboard held at the paste, for a window that begins it anew: by then the clipboard holds something else
  with tempfile.TemporaryDirectory() as folder:
    if not path and name and os.path.exists(raw):
      path = raw
    given = bool(path)
    if not given:
      path, words = (mac if sys.platform == 'darwin' else linux)(folder)
      if not path:
        if not words:
          raise ValueError('the clipboard of this machine holds no image')
        yield {'text': words.decode(errors='replace')}
        return
    path = os.path.expanduser(path)
    with open(path, 'rb') as file:
      data = file.read()
    if name and not given:
      see.keep(name + '.raw', data)
    found, coded = see.known(data), lambda image: base64.b64encode(image).decode()
    first = data if found and found[0] == 'png' and len(data) <= RAW else shown(path, found)
    if first:
      yield {'first': coded(first)}
    image = see.made(path, None, data)
    small = b'' if see.known(image)[0] == 'png' else first if see.light(first) else shown(path, found)
    yield {'data': coded(image), 'shown': coded(small), 'from': '' if path.startswith(folder) or path == raw else path, 'whole': hashlib.sha256(data).hexdigest()}


if __name__ == '__main__':
  try:
    for line in main(*sys.argv[1:]):
      print(json.dumps(line), flush=True)
  except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as no:
    print(json.dumps({'why': str(getattr(no, 'strerror', None) or no), 'missing': isinstance(no, FileNotFoundError)}))
