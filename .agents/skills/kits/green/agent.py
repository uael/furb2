"""green: a command that must stay true while you work."""

async def green(command: str, keep=True) -> str:
  """Keep a command true, such as the tests of what you change: it must hold now, runs again after each write(), and wakes you when it breaks. So go on with your work and do not run it yourself. keep=False lets it go."""
  if not keep:
    if _kept.pop(command, None) is None: raise Refused(f"`{command}` is not kept. {_said() or 'Nothing is.'}")
    return f"`{command}` is let go."
  await _runs(command)  # what does not hold now raises here, in the program that asks, with what it wrote
  _kept[command] = ""
  return f"`{command}` holds, and runs again after each write()."

# What follows is in no text that you read at your start. await read("furb://kits/green/agent.py", span()) shows it.
_kept = vars(me).setdefault("green", {})  # each command, with why it broke, or "" while it holds

def _runs(command): return bash(command, timeout=60 * settings["minutes"])

def _said(): return "Kept true, and run again after each write(): " + "; ".join(f"`{command}` {'breaks' if why else 'holds'}" for command, why in _kept.items()) if _kept else ""

@on("done")
async def _wrote(id, value=None, error=None):
  """A run that began before this write says nothing of now, so it is stopped. What a kit writes for itself is no work, and names holds the calls of the agent alone."""
  if not id.startswith("write") or error or not isinstance(a := names.get(id), Call): return
  for old in [b for b in calls.values() if b.kit == "green" and not b.by]: old.cancel()
  await asyncio.gather(*[_again(command, a.by) for command in _kept])

async def _again(command, by):
  try: why = str(await _runs(command))[:0]
  except Refused as x: why = str(x)
  if command not in _kept or bool(why) == bool(_kept[command]): return
  _kept[command] = why
  to_inbox("green", f"`{command}` breaks since your last write: {why}" if why else f"`{command}` holds again.")
  if why: hearer(by).unread = True  # who hears for a command that a person typed is he himself, so no model wakes

@on("forget")
def _tells():
  """What is kept goes on, so it is told again when a compaction took it. The turns say whether they still hold it, and no note beside them."""
  if (now := _said()) and not any(t[1] == now for t in history + inbox): to_inbox("green", now)

if _kept: to_inbox("green", _said())  # this file runs again when the kit comes back
