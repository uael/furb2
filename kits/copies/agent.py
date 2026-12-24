"""copies: a person had this session copied to a second disk or machine while it works. `await copies()` says how old the copy is and how it comes back."""

# What follows is in no text that you read at your start. await read("furb://kits/copies/agent.py", span()) shows it.
COMMANDS = {"copies": "See where sessions are copied"}
_own = vars(me).setdefault("copies", {"new": False, "at": 0, "why": ""})
_tasks = {}

async def copies() -> str:
  """Where this session is copied, how old the copy of each agent is, and how it comes back."""
  if not settings["to"]: return "No place is set: config('kits.copies.to', '/Volumes/Disk/furb'), or a folder of another machine as home:furb"
  return str(await _runs("--say"))

def _runs(words=""): return bash(f"python3 -B {settings['folder']}/copies.py {_quoted(settings['to'])} {words}", timeout=3600, ok=(0, 3))

def _quoted(text): return "'" + text.replace("'", "'\\''") + "'"

@on("ask", "message", "set", "kit", "undone")
async def _works(*_):
  """One timer, from the first event after a copy until the next one. A copy that failed is tried again, also at rest: the disk may be there by then."""
  _own["new"] = True
  if (old := _tasks.get("copy")) and not old.done(): return
  _tasks["copy"] = asyncio.current_task()
  while settings["to"] and _own["new"]:
    await asyncio.sleep(max(0, _own["at"] + 60 * settings["minutes"] - loop().time()))
    _own["new"], _own["at"] = False, loop().time()
    try: told = await _runs()
    except Refused as x:  # the program itself did not run, so it noted nothing that keeps it from being told again
      _own["new"], was, _own["why"] = True, _own["why"], str(x)
      if not was: send("say", "", "", f"This session is not copied to {settings['to']}: {x}")
      continue
    _own["why"], _own["new"] = "", _own["new"] or told.code != 0
    if told.strip(): send("say", "", "", told.strip())

@on("done")
async def _ends(id="", *_):
  """What the agent itself ran. The end of a call of a kit, such as that of a copy, would ask for the next copy for ever."""
  if id in names: await _works()
