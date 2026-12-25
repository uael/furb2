#!/usr/bin/env python3
"""Keeps an image that a person gave his window, where the session runs, and says where it stands.

It gets what paste.py made, or the path alone of one that does not stand where the person sits. The window gives the name, 64 signs of hex, since his message
names the image and can be here before it. NAME.jpeg is what a model gets, of whatever kind, and NAME.jpeg.png beside it is what a terminal draws. What stands there already
stays, so nobody puts another image into a message that was sent. When none comes, NAME.why says why, for the agent that waits for it.
"""
import base64, contextlib, hashlib, json, os, re, sys
import film, paste, see


def drawable(seen):
  """What an agent looked at, as the PNG that a terminal draws. It is made once a window shows it, so a look that nobody opens costs nothing."""
  kept = os.path.join(see.FOLDER, seen)
  if seen.endswith('.png') and os.path.exists(kept):
    return {'path': kept}
  if not os.path.exists(kept + '.png'):
    with open(kept, 'rb') as file:
      small = paste.shown(kept, see.known(file.read()))
    if not see.known(small):
      raise ValueError('nothing here makes a PNG of it')
    see.keep(seen + '.png', small)
  return {'path': kept + '.png'}


def main(name='', data='', shown='', whole='', given='', lost='', **more):
  kept = os.path.join(see.FOLDER, name + '.jpeg')
  if not lost and os.path.exists(kept):
    return {'path': kept + '.png', 'from': given or os.path.basename(more.get('from', ''))}
  image, small, path = base64.b64decode(data), base64.b64decode(shown), given or more.get('from', '')
  if lost:
    raise ValueError(lost)
  if given:  # it does not stand where the person sits, so it is here or nowhere
    if not os.path.isfile(os.path.expanduser(given)):
      raise ValueError('there is no ' + given)
    with open(os.path.expanduser(given), 'rb') as file:
      whole = file.read()
    image = see.made(os.path.expanduser(given), None, whole)
    small = b'' if see.known(image)[0] == 'png' else paste.shown(os.path.expanduser(given), see.known(whole))
  if not see.known(image) or not see.light(image):
    raise ValueError('it is no image that a model takes')
  see.keep(name + '.jpeg.png', small if small and see.known(small) else image)
  see.keep(name + '.jpeg', image)
  with contextlib.suppress(FileNotFoundError):
    os.remove(os.path.join(see.FOLDER, name + '.raw'))
  same = bool(given) and not given.endswith(name + '.raw')
  if not given and path and os.path.isfile(path):  # the file itself is here too, so who reads the message can work with it
    with open(path, 'rb') as file:
      same = hashlib.sha256(file.read()).hexdigest() == whole
  home = os.path.expanduser('~')
  return {'path': kept + '.png', 'from': ('~' + path[len(home):] if path.startswith(home + '/') else path) if same else os.path.basename(path)}


if __name__ == '__main__':
  said = json.load(sys.stdin)
  if 'film' in said:
    try:
      sys.exit(print(json.dumps(film.told(said['film']))))
    except (OSError, ValueError) as no:
      sys.exit(print(json.dumps({'why': str(getattr(no, 'strerror', None) or no)})))
  if re.match(r'[0-9a-f]{64}\.\w+$', str(said.get('seen'))):
    try:
      sys.exit(print(json.dumps(drawable(said['seen']))))
    except (OSError, ValueError) as no:
      sys.exit(print(json.dumps({'why': str(getattr(no, 'strerror', None) or no)})))
  if not re.match(r'[0-9a-f]{64}$', str(said.get('name'))):
    sys.exit(print(json.dumps({'why': 'it is no name of an image'})))
  try:
    print(json.dumps(main(**said)))
  except (OSError, ValueError, TypeError) as no:
    why = str(getattr(no, 'strerror', None) or no)
    see.keep(said['name'] + '.why', why.encode())
    print(json.dumps({'why': why, 'over': True}))
