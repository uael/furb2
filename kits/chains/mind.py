"""chains: minds beside yours, which work while you do. Take a fresh one to judge or review, since it knows only what you tell it, and a copy of you to go on or to try another way, for the price of a cached read. One writes a file, the others give back values."""

def chain(label, source="", model="", keep=None, craft=()):
  """Begin a chain, for its name: await prompt(str, brief, await chain("reader")). source=me.name copies you as you stand, with each name and turn.
  keep picks what your copy reads of your past, as in forget(): keep=lambda turns: turns[:40] is you at an earlier point. craft holds programs that it runs before anybody asks it: chains with one craft read it from one cache.
  await minds() lists all, read("mind:reader", span(-40)) shows what one did, and retire("reader") ends it."""
  return _begin(label, source, model, keep, craft)

async def consult(shape, message, source="", model="", keep=None, craft=()):
  """Ask a chain that ends with its answer. Three at once, from one moment of you: await asyncio.gather(*[consult(bool, question, me.name) for _ in range(3)])."""
  name = await chain("consult", source, model, keep, craft)
  try: return await prompt(shape, message, name)
  finally: retire(name).heard = True

async def handover(label="work", keep=None):
  """Hand each prompt that you still owe to a copy of you, so that you are free to talk. Its answers are yours."""
  name = await chain(label, me.name, keep=keep)
  for p in [*prompts.values()]:
    if p.id not in ("room", "setup"): loop().create_task(_hand(p, name))
  return name

# What follows is in no text that you read at your start. await read("furb:kits/chains/mind.py", span()) shows it.
_cuts = vars(me).setdefault("cuts", {})

def _begin(label, source, model, keep, craft):
  """keep runs here and once, so its fault stands at the line that called it and no copy is made. The copy finds in its heap the parts that it must let go."""
  given = {"craft": [*craft]} if craft else {}
  if keep is not None:
    if source != me.name: raise Refused("keep picks from your own past. A copy of another chain cuts its own: craft=[\"forget(lambda turns: turns[:40], '')\"]")
    own = {id(t) for t in _picked(keep)}
    given["cut"] = next(f"{n}" for n in range(len(_cuts) + 1) if f"{n}" not in _cuts)
    _cuts[given["cut"]] = [t for t in turns if id(t) not in own]
  return mind(label, source, model or ("" if source else me.model), given or None, made=lambda name: (_cuts.pop(given.get("cut"), None), name)[1])

@on("born")
def _begun(*_):
  """A copy lets go of what its source left out for it, before anybody asks it."""
  cut = {id(t) for t in _cuts.get(getattr(me, "given", {}).get("cut"), ())}
  _cuts.clear()
  if cut: _leave([t for t in turns if id(t) not in cut], f"{len(cut)} parts of this past were left out for you. The names that were bound in them still stand.")

async def _hand(p, name):
  """An open prompt waits for the copy as for any act, so a stop of it reaches the copy."""
  mine.set(p)
  try: got = await prompt(p.shape, f"{p.id}, which you read above, is yours from here on. What already ran for it ends in {me.name}, so look at what stands before you start it again.", name)
  except Refused as why:
    if p.id in prompts: say(p.id, f"{name} gave no answer to it: {why}")
  else:
    if p.id in prompts: close(got, p.id)
