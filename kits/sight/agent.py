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

def _waits(names, times, every):
  """Wait until each of these images stands or somebody said why it does not come. Each that is not there gives a line. The image of a window that is slow
  or gone stands here as his clipboard gave it, when he sits at this machine: then it is made light without him."""
  return bash(f"""cd "${{XDG_STATE_HOME:-$HOME/.local/state}}" || exit
for one in {' '.join(names)}; do at=furb/images/$one n=0
  until [ -e $at.jpeg ] || [ -e $at.why ] || [ $n = {times} ]; do
    [ $n = {min(200, times // 2)} ] && [ -e $at.raw ] && printf '{{"name": "%s", "given": "%s"}}' $one "$PWD/$at.raw" | python3 -B {_shlex.quote(settings['folder'] + '/look.py')} > /dev/null
    sleep {every}; n=$((n + 1)); done
  [ -e $at.jpeg ] || {{ [ -e $at.why ] && printf 'no ' && cat $at.why || printf 'late %s' $one; echo; }}
done""", timeout=times * every * 4 + 120)

@on("message", "ask")
async def _comes(*words):
  """A person sends his message while its image is still on the way, so the reply waits for it. look.py keeps it, or says why none comes. After half a minute
  the agent answers without it and knows that it still comes, and it wakes with it."""
  names = [*dict.fromkeys(name for one in words if isinstance(one, str) for name in _SENT.findall(one))]
  if not names: return
  a = _waits(names, 600, 0.05)
  a.before_reply = True
  late = await _told(a)
  if not late: return
  to_inbox("sight", "An image of what was said to you is still on its way from his window. It is not lost, so say no such thing: answer what needs no image, and say that you wait for it. You are woken once it is here.")
  gone = await _told(_waits(late, 1800, 1))
  if gone: to_inbox("sight", "An image of what was said to you did not come within half an hour, and his window is most likely closed. Ask for it again when you need it.")
  if came := [name for name in late if name not in gone]:
    at = (await bash('printf %s "${XDG_STATE_HOME:-$HOME/.local/state}/furb/images"')).strip()
    for name in came: to_inbox("sight", f"The image that was still on its way is here: ![image]({at}/{name}.jpeg.png)")
  asks["room"].unread = True

async def _told(a):
  """The names that did not come in this wait. Why another one never comes, the agent reads."""
  try: rows = (await a).strip().splitlines()
  except Refused as why: rows = [f"no {why}"]
  if lost := [row[3:] for row in rows if row[:3] == "no "]: to_inbox("sight", f"An image of what was said to you is not there: {'. '.join(lost)}. Ask for it again when you need it.")
  return [row[5:] for row in rows if row[:5] == "late "]
