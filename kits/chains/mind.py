"""chains: minds beside yours, which work while you do. A fresh one judges well, since it knows only what you tell it. A fork is you, with each name and turn, for the price of a cached read. Let one write a file and the others give back values. To go on yourself with a short past, forget()."""

def chain(label, model="", craft=()):
  """Begin a fresh chain, for its name: await prompt(str, brief, await chain("judge", "haiku")). craft holds programs that it runs before anybody asks it: chains with one craft read it from one cache.
  await minds() lists all and who began each, read("mind:judge", span(-40)) shows what one did, and retire("judge") ends it."""
  return _begin(label, "", model, None, craft)

def fork(label="fork", keep=None, source="", model="", craft=()):
  """Begin a copy of you as you stand, for its name, or of source, such as a chain that has read much. keep picks what your copy reads of your past, as in forget(): fork(keep=lambda turns: turns[:40]) is you at an earlier point."""
  return _begin(label, source or me.name, model, keep, craft)

async def consult(shape, message, who=""):
  """Ask a chain for one answer, which ends it: a fresh one, or who. Three of you judge at once: await asyncio.gather(*[consult(bool, question, fork()) for _ in range(3)])."""
  born = who or chain("consult")
  if isinstance(born, str): (born := loop().create_future()).set_result(who)
  try: return await prompt(shape, message, await asyncio.shield(born))
  finally: born.add_done_callback(_ended)  # also when this is stopped before the chain is born

async def handover(label="work", keep=None):
  """Hand each prompt that you still owe to a fork of you, so that you are free to talk. Its answers are yours."""
  name = await fork(label, keep)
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
  return mind(label, source, model, given or None, made=lambda name: (_cuts.pop(given.get("cut"), None), name)[1])

@on("born")
def _begun(*_):
  """A copy lets go of what its source left out for it, before anybody asks it."""
  cut = {id(t) for t in _cuts.get(getattr(me, "given", {}).get("cut"), ())}
  _cuts.clear()
  if cut: _leave([t for t in turns if id(t) not in cut], f"{len(cut)} parts of this past were left out for you. The names that were bound in them still stand.")

def _ended(born):
  if not born.cancelled() and not born.exception(): retire(born.result()).heard = True

async def _hand(p, name):
  """An open prompt waits for the copy as for any act, so a stop of it reaches the copy."""
  mine.set(p)
  try: got = await prompt(p.shape, f"{p.id}, which you read above, is yours from here on. What already ran for it ends in {me.name}, so look at what stands before you start it again.", name)
  except Refused as why:
    if p.id in prompts: say(p.id, f"{name} gave no answer to it: {why}")
  else:
    if p.id in prompts: close(got, p.id)
