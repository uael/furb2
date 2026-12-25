"""headroom: this machine stays usable. A command of yours can be slow or stand still while it is full, and goes on by itself."""

COMMANDS = {"full_pace": ""}

def full_pace(name):
  """Let a running command of yours, such as bash12, go before other work of this machine: only while a person waits for its result."""
  return bash(f'touch "$TMPDIR/../jobs/{getattr(name, "id", name)}/ahead"')

# What follows is in no text that a model reads: it runs all the same.
import shlex

_START = '''args=$(ps -o args= -p $PPID); session=${args#* keep }; session=${session%/*/jobs/*}
case ${session##*/} in *-*) echo "a run guards no machine"; exit 0;; esac
exec python3 -B '''

@on("created", "kit")
async def _guards(*_):
  """The first agent of each session keeps the program that looks after the machine. One of all sessions works, and the others wait for its lock. One that began with other settings or an older text ends."""
  if "by" in (getattr(me, "given", None) or {}): return
  me.guards, wait = (line := object()), 5
  await asyncio.sleep(0)  # each kit brings this event at a landing, and the last one goes on
  command = _START + shlex.quote(settings["folder"] + "/headroom.py") + ' "${session%/*}" ' + shlex.join([f"{settings['reserve']:g}", *settings["first"]])
  while me.guards is line:
    mine = [a for a in calls.values() if a.what[0] == "bash" and a.what[1][0].startswith(_START)]
    for a in mine:
      if a.what[1][0] != command: a.cancel()
    try: ended = await (next((a for a in mine if a.what[1][0] == command), None) or bash(command, timeout=1e9, ok=None))
    except Refused: ended = None
    if ended is not None and not ended.code: return
    await asyncio.sleep(wait)
    wait = min(wait * 2, 600)
