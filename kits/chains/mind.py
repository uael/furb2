"""chains: minds beside yours. A fresh one judges what your own past would bend, and a copy goes on from all that you know, for the price of a cached read."""

def chain(label, source="", model="", keep=None, craft=()):
  """Begin a chain, for its name: await prompt(str, brief, await chain("reader")). A fresh one knows only what you tell it. source=me.name copies you as you stand, each name and each turn, and what runs goes on in you alone.
  keep picks what the copy reads of your past, as in forget(): keep=lambda turns: turns[:40] is you at an earlier point. craft holds programs that it runs before anyone asks it, and chains with the same craft share what they read."""
  given = {"craft": [*craft]} if craft else {}
  if keep is not None:
    if source != me.name: raise Refused("keep picks from your own past. Give a copy of another chain craft=['forget(...)']")
    own = {id(t) for t in _picked(keep)}
    given["cut"] = key = f"{label} {len(turns)} {len(_cuts)}"
    _cuts[key] = [t for t in turns if id(t) not in own]
  return mind(label, source, model, given or None, made=lambda name: (_cuts.pop(given.get("cut"), None), name)[1])

async def consult(shape, message, source="", model="", keep=None, craft=()):
  """Ask a chain that is made for this one answer and then ends. Three judges of one moment: await asyncio.gather(*[consult(bool, question, me.name) for _ in range(3)])."""
  name = await chain("judge", source, model, keep, craft)
  try: return await prompt(shape, message, name)
  finally: await retire(name)

async def aside(label="work", keep=None):
  """Hand each prompt that you still owe to a copy of you, so that you are free to talk. What the copy answers is your answer."""
  name = await chain(label, me.name, keep=keep)
  for p in [*prompts.values()]:
    if p.id not in ("room", "setup"): loop().create_task(_hand(p, name))
  return name

# What follows is in no text that you read at your start.

_cuts = vars(me).setdefault("cuts", {})

@on("born")
def begun(*_):
  """A copy lets go of what its source left out for it, before anybody asks it."""
  cut = {id(t) for t in _cuts.get(getattr(me, "given", {}).get("cut"), ())}
  _cuts.clear()
  if cut: _leave([t for t in turns if id(t) not in cut], f"{len(cut)} parts of this past were left out when you were made. The names that you bound then still stand.")

async def _hand(p, name):
  mine.set(p)
  try: got = await prompt(p.shape, f"{p.id}, which you read above, is yours to answer from here on. What already runs for it goes on in {me.name}, which tells you if it matters.", name)
  except Refused as why:
    if p.id in prompts: say(p.id, f"{name} did not answer it: {why}")
  else:
    if p.id in prompts: close(got, p.id)
