"""sight: see("shot.png") puts an image into your next turn."""
# What follows is in no text that you read at your start. await read("furb://kits/sight/agent.py", span()) shows it.
COMMANDS = {"see": ""}
import shlex as _shlex

def see(path, crop=""):
  """Look at an image, such as a screenshot: it stands in your next turn. A large one is made smaller, so take a part of it to read what is small: crop="800x600+0+200" is 800 wide and 600 high, from 0 right and 200 down."""
  a = bash(f"python3 -B {_shlex.quote(settings['folder'] + '/see.py')} {_shlex.quote(path)} {_shlex.quote(crop)}", timeout=120, show=span())
  made = a.made
  a.made = lambda got: Text(path, made(got))
  return a
