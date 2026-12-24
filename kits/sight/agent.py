"""sight: view_image("shot.png") puts an image into your next turn."""
# What follows is in no text that you read at your start. await read("furb://kits/sight/agent.py", span()) shows it.
COMMANDS = {"view_image": "", "see": "/view_image"}
WORDS = {"view_image": {"path": "file"}}
import re as _re, shlex as _shlex
_SENT = _re.compile(r"/furb/images/([0-9a-f]{64})\.jpeg\.png\)")

def view_image(path, crop=""):
  """Look at an image, such as a screenshot: it stands in your next turn. A large one is made smaller, so take a part of it to read what is small: crop="800x600+0+200" is 800 wide and 600 high, from 0 right and 200 down."""
  a = bash(f"python3 -B {_shlex.quote(settings['folder'] + '/see.py')} {_shlex.quote(path)} {_shlex.quote(crop)}", timeout=120, show=span())
  made = a.made
  a.made = lambda got: Text(path, made(got))
  return a

@on("message", "ask")
async def _comes(*words):
  """A person sends his message while its image is still on the way, so the reply waits for it. look.py keeps it, or says why none comes. A window that he closed says nothing, so the wait has an end."""
  names = dict.fromkeys(name for one in words if isinstance(one, str) for name in _SENT.findall(one))
  if not names: return
  a = bash(f"""cd "${{XDG_STATE_HOME:-$HOME/.local/state}}" || exit
for one in {' '.join(names)}; do at=furb/images/$one n=0
  until [ -e $at.jpeg ] || [ -e $at.why ] || [ $n = 600 ]; do sleep 0.05; n=$((n + 1)); done
  [ -e $at.jpeg ] || {{ cat $at.why 2> /dev/null || printf 'it did not come from his window'; echo; }}
done""", timeout=120)
  a.before_reply = True
  try: lost = (await a).strip()
  except Refused as why: lost = str(why)
  if lost: to_inbox("sight", f"An image of what was said to you is not there: {lost}. Ask for it again when you need it.")
