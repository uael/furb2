"""improve: furb repairs its own faults, in a session whose folder holds its source. A person starts that by /repair_furb."""

# What follows is in no text that you read at your start. await read("furb://kits/improve/agent.py", span()) shows it.
COMMANDS = {"repair_furb": "See how furb repairs itself"}
# The file has a name of its own here, since the kit team gives each command with a check in it one of its few places, and this one runs for days and mostly waits
_LOOP = 'loop=xtask/check/repair.py; exec uv run -q --no-project "$loop" "$PWD"  # furb repairs itself'

def _loop(): return next((a for a in calls.values() if a.what[0] == "bash" and a.what[1][0] == _LOOP), None)

async def repair_furb(on=True) -> str:
  """Let furb repair its own faults: a program watches this session, an agent of its own repairs each fault of furb that shows, and what a judge out of its reach takes goes into main and into the open session. It works in a folder that holds the source of furb, and each repair asks a model. on=False ends it."""
  if not on:
    if not (a := _loop()): raise Refused(f"{me.name} runs no loop that repairs furb")
    stop(a)
    return "furb no longer repairs itself"
  there = await call("bash", "test -f xtask/check/repair.py", "", 60, ".", made=lambda got: got[0] == 0)
  if not there: raise Refused("furb repairs itself only in a session whose folder holds the source of furb, with xtask/check/repair.py")
  if _loop(): raise Refused("furb repairs itself already, and /repair_furb shows it. repair_furb(on=False) ends that")
  call("bash", _LOOP, "", 30 * 86400, ".", made=_ended).by = None  # it belongs to no ask, or that one would wait for days
  return "furb looks for its own faults in this session from now on, and /repair_furb shows each repair"

def _ended(got):
  """It never ends by itself, so people hear why it did. A stop does not come here."""
  send("say", "@people", "", f"furb no longer repairs itself: {shorten(got[1].strip(), 600) or f'its program ended with exit {got[0]}'}")
