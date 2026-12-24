#!/usr/bin/env python3
"""Keeps an image that a person gave his window, where the session runs, and says where it stands.

It gets what paste.py made, or the path alone of one that does not stand where the person sits. The name of the file is the digest of its bytes, so the same image twice is one file, and a name that says something else is refused.
"""
import base64, hashlib, json, os, re, sys
import see


def main(name='', data='', shown='', whole='', given='', **more):
  if given:  # it does not stand where the person sits, so it is here or nowhere
    path = os.path.expanduser(given)
    if not os.path.isfile(path):
      raise ValueError('there is no ' + given)
    with open(path, 'rb') as file:
      image = see.made(path, None, file.read())
    return {'path': see.keep('%s.%s' % (hashlib.sha256(image).hexdigest(), see.known(image)[0]), image), 'from': given}
  image, small, path = base64.b64decode(data), base64.b64decode(shown), more.get('from', '')
  if not re.match(r'[0-9a-f]{64}\.(png|jpeg|gif|webp)$', name) or hashlib.sha256(image).hexdigest() != name.split('.')[0] or (see.known(image) or [''])[0] != name.split('.')[1]:
    raise ValueError('it is no image of the name ' + name)
  kept = see.keep(name, image)
  if small and see.known(small) and not name.endswith('png'):
    kept = see.keep(name + '.png', small)
  same = False
  if path and os.path.isfile(path):  # the file itself is here too, so who reads the message can work with it
    with open(path, 'rb') as file:
      same = hashlib.sha256(file.read()).hexdigest() == whole
  home = os.path.expanduser('~')
  return {'path': kept, 'from': ('~' + path[len(home):] if path.startswith(home + '/') else path) if same else os.path.basename(path)}


if __name__ == '__main__':
  try:
    print(json.dumps(main(**json.load(sys.stdin))))
  except (OSError, ValueError, TypeError) as no:
    print(json.dumps({'why': str(getattr(no, 'strerror', None) or no)}))
