"""sight: a picture as you see it. A model that takes no images reads only its name and size."""
import shlex

def see(path, crop=""):
  """Look at an image, such as a screenshot: it stands in your next turn. A large one is made smaller, so take a part of it to read what is small: crop="800x600+0+200" is 800 wide and 600 high, from 0 right and 200 down."""
  a = bash(f"python3 -B {shlex.quote(settings.get('folder', '.') + '/see.py')} {shlex.quote(path)} {shlex.quote(crop)}", timeout=120, show=span())
  made = a.made
  a.made = lambda got: Text(path, made(got))
  return a
