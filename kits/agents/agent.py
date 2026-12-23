"""agents: others beside you, which work while you do. A fresh one judges well, since it knows only what you tell it. A fork is you, with each name and turn, for the price of a cached read. Let one write a file and the others give back values."""

def start_agent(label, model="", first_programs=()):
  """Begin a fresh agent, for its name: await ask(str, brief, await start_agent("judge", "haiku")). first_programs run before anybody asks it, from one cache for agents with the same ones: ["me.cwd = 'crates/log'", "await skill('rust')"] makes the owner of a folder.
  await agents() lists all and who began each, read("agent:judge", span(-40)) shows what one did, and retire("judge") ends it."""
  return _begin(label, "", model, None, first_programs)

def fork(label="fork", keep=None, source="", model="", first_programs=()):
  """Begin a copy of you as you stand, for its name, or of source, an agent that has read much. keep picks what your copy reads of your past, as in forget(): fork(keep=lambda history: history[:40]) is you at an earlier point."""
  return _begin(label, source or me.name, model, keep, first_programs)

async def consult(answer_type, message, who=""):
  """Ask an agent for one answer, which ends it: a fresh one, or who, such as start_agent("judge", "haiku"). Three of you judge at once: await asyncio.gather(*[consult(bool, question, fork()) for _ in range(3)])."""
  created = who or start_agent("consult")
  if isinstance(created, str): (created := loop().create_future()).set_result(who)
  else: created.program = None  # a stop of this still ends it
  try: return await ask(answer_type, message, await created)
  finally: created.add_done_callback(_ended)

async def handover(label="work", keep=None):
  """Hand each ask that you owe to a fork, so that you are free to talk, as for long work. Its answers are yours."""
  name = await fork(label, keep)
  for p in [*asks.values()]:
    if p.id not in ("room", "setup"): loop().create_task(_hand(p, name))
  return name

def pause(name=""):
  """Ask no model for you, or for the agent of that name, until wake(name). What runs goes on."""
  return _pause(name, "/pause")

def wake(name=""):
  """End a pause."""
  return _pause(name, "/wake")

# What follows is in no text that you read at your start. await read("furb:kits/agents/agent.py", span()) shows it.
async def agents(ended=False):
  """Each agent of the session: who made it, its model, what it read and spent, and what each of its asks waits for. With ended also those whose past alone stands."""
  return [one for one in await talk("", look="", agents=True) if ended or not one.get("ended")]

def retire(name, delete=False):
  """End an agent. Its past stays, await read("agent:judge", span(-40)), unless you delete it."""
  return talk(name, end="delete" if delete else "keep")

async def cost():
  """What each agent of the session spent on each model, in tokens."""
  return {one["name"]: one["spent"] for one in await agents(ended=True)}

_cuts = vars(me).setdefault("cuts", {})

def _pause(name, command):
  """A pause is a question to people that holds the next reply, so the window shows who is paused, since when, and that anyone can end it."""
  if name not in ("", me.name): return talk(name, command=command)
  held = (a := getattr(me, "paused", None)) and not a.done()
  if held and command == "/wake": a.cancel()
  if not held and command == "/pause":
    me.paused = ask(None, f"{me.name} is paused, and /wake goes on. Answer to wake it", "@people")
    me.paused.before_reply = True

def _begin(label, source, model, keep, first_programs):
  """keep runs here and once, so its fault stands at the line that called it and no copy is made. The copy finds in its sandbox the parts that it must let go."""
  if keep is not None and source != me.name:
    if callable(keep): raise Refused("a function picks from your own past alone. Of another agent name the parts: keep=['ask12', 'reply14'], or cut there: first_programs=[\"forget(lambda history: history[:40], '')\"]")
    first_programs, keep = [f"forget({[*keep]!r}, '')", *first_programs], None
  given = {"by": me.name} | ({"first_programs": [*first_programs]} if first_programs else {})
  if keep is not None:
    own = {id(t) for t in _picked(keep)}
    given["cut"] = next(f"{n}" for n in range(len(_cuts) + 1) if f"{n}" not in _cuts)
    _cuts[given["cut"]] = [t for t in history if id(t) not in own]
  begin = {"model": model or ("" if source else me.model), "given": given, "source": source, "row": loop().row if source == me.name else 0}  # a copy of you is you at the end of this step, and of another one as it stands
  return talk(label, begin=begin, made=lambda name: (_cuts.pop(given.get("cut"), None), name)[1])

@on("created")
def _begun(*_):
  """A copy lets go of what its source left out for it, before anybody asks it."""
  me.paused = None
  cut = {id(t) for t in _cuts.get(getattr(me, "given", {}).get("cut"), ())}
  _cuts.clear()
  if (own := settings["first_programs"]) and "by" not in me.given: receive("ask", "setup", "None", "Your setup, by the settings.", [*own, "answer()"], me.name)
  for name, told in _stood.items():  # a skill that your copy does not read is off for it
    if any(id(part) in cut for part, _ in told): stays.pop(name, None)
  if cut: _leave([t for t in history if id(t) not in cut], f"{len(cut)} parts of this past were left out for you. The names that were bound in them still stand.")

def _ended(created):
  if not created.cancelled() and not created.exception(): retire(created.result()).heard = True

async def _hand(p, name):
  """An open ask waits for the copy as for any call, so a stop of it reaches the copy."""
  asking.set(p)
  try: got = await ask(p.answer_type, f"{p.id}, which you read above, is yours from here on. What already ran for it ends in {me.name}, so look at what stands before you start it again.", name)
  except Refused as why:
    if p.id in asks: to_inbox(p.id, f"{name} gave no answer to it: {why}")
  else:
    if p.id in asks: answer(got, p.id)
