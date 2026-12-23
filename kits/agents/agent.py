"""agents: others beside you, which work while you do. A fresh one judges well, since it knows only what you tell it. A fork is you, with each name and turn, for the price of a cached read. Let one write a file and the others give back values."""

def start_agent(label, model="", first_programs=(), bare=False):
  """Begin a fresh agent, for its name: await ask(str, brief, await start_agent("judge", "haiku")). first_programs run before anybody asks it, from one cache for agents with the same ones: ["me.cwd = 'crates/log'", "await skill('rust')"] makes the owner of a folder. bare=True leaves out the instructions and skills that others begin with, as for one that judges what you send it.
  await agents() lists all and who began each, read("agent:judge", span(-40)) shows what one did, and retire("judge") ends it."""
  return _begin(label, "", model, None, first_programs, bare)

def fork(label="fork", keep=None, source="", model="", first_programs=()):
  """Begin a copy of you as you stand, for its name, or of source, an agent that has read much. keep picks what your copy reads of your past, as in forget(): fork(keep=lambda history: history[:40]) is you at an earlier point."""
  return _begin(label, source or me.name, model, keep, first_programs)

async def consult(answer_type, message, who=""):
  """Ask an agent for one answer, which ends it: a fresh bare one, or who, such as start_agent("judge", "haiku"). Three of you judge at once: await asyncio.gather(*[consult(bool, question, fork()) for _ in range(3)])."""
  created = who or start_agent("consult", bare=True)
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

def pause(name="", why="", minutes=0):
  """Ask no model for that agent, or for you, until wake(name) or the minutes pass. What runs goes on. A limit needs no pause: requests wait there."""
  return _pause(name, "pause", why, minutes)

def wake(name=""):
  """End a pause."""
  return _pause(name, "wake")

# What follows is in no text that you read at your start. await read("furb:kits/agents/agent.py", span()) shows it.
async def agents(ended=False):
  """Each agent of the session: who made it, its model, what it read and spent, and what each of its asks waits for. With ended also those whose past alone stands."""
  return [one for one in await talk("", look="", agents=True) if ended or not one.get("ended")]

def retire(name, delete=False):
  """End an agent. Its past stays, await read("agent:judge", span(-40)), unless you delete it."""
  return talk(name, end="delete" if delete else "keep")

async def models():
  """The models that can answer now, each with its efforts. One of another maker sees what you overlook: await consult(str, question, start_agent("critic", "codex/gpt-6.3-astra/high")), with a name of this list."""
  return {one["name"]: one["efforts"] for one in await talk("", look="", models=True) if one["ready"]}

async def cost():
  """What each agent of the session spent on each model, in tokens."""
  return {one["name"]: one["spent"] for one in await agents(ended=True)}

_cuts = vars(me).setdefault("cuts", {})

def step(name=""):
  """Let an agent that is paused take one reply. Then it is paused again, as it was."""
  return _pause(name, "step")

def _pause(name, what, why="", minutes=0, sure=False):
  """A pause is an open ask to people that holds the next reply: it outlives a restart, and each window reads there that it is a state and no question, who paused, why, since when and until when. Anyone can end it."""
  who = getattr(asking.get(), "who", "") or me.name
  if name not in ("", me.name) and why and who[0] == "@" and not sure: return _meant(name, what, why, minutes)
  if name not in ("", me.name): return talk(name, command=f"/{what}" + f" name= minutes={minutes} {f'for {who[1:]}: ' * (who[0] == '@')}{why}".rstrip(": ") * (what == "pause"))
  held = (a := getattr(me, "paused", None)) and not a.done()
  if what == "step" and not held: raise Refused(f"{me.name} is not paused")
  if held and what != "pause": a.cancel()
  if what == "step": me.step = a.what[1][3][0]
  if what == "wake": me.step = None
  if what == "pause" and not held: _held({"state": "paused", "who": who, "why": why.strip(), "until": minutes and loop().time() + 60 * minutes, "wake": "/wake"})

async def _meant(name, what, why, minutes):
  """What a person typed after /pause is a reason when no agent has its first word as a name."""
  known = name in [one["name"] for one in await agents()]
  return await _pause(name, what, why, minutes, True) if known else _pause("", what, f"{name} {why}", minutes)

def _held(how):
  me.step, until = None, how["until"]
  a = me.paused = call("ask", "@people", "None", f"{me.name} is paused by {how['who'].lstrip('@')}{f': ' * bool(how['why'])}{how['why']}. /wake goes on", [how], before_reply=True)
  if not until: return
  late = loop().call_later(max(0, until - loop().time()), lambda: a.done() or a.cancel())
  a.made = lambda got: late.cancel() or got
  a.cancel = lambda msg=None: late.cancel() or Call.cancel(a, msg)

@on("call")
def _stepped(kind, *_):
  """The one reply of a step is asked, so the next one waits again."""
  if kind == "reply" and getattr(me, "step", None): _held(me.step)

def _begin(label, source, model, keep, first_programs, bare=False):
  """keep runs here and once, so its fault stands at the line that called it and no copy is made. The copy finds in its sandbox the parts that it must let go."""
  if keep is not None and source != me.name:
    if callable(keep): raise Refused("a function picks from your own past alone. Of another agent name the parts: keep=['ask12', 'reply14'], or cut there: first_programs=[\"forget(lambda history: history[:40], '')\"]")
    first_programs, keep = [f"forget({[*keep]!r}, '')", *first_programs], None
  given = {"by": me.name} | ({"first_programs": [*first_programs]} if first_programs else {}) | ({"bare": True} if bare else {})
  if keep is not None:
    own = {id(t) for t in _picked(keep)}
    given["cut"] = next(f"{n}" for n in range(len(_cuts) + 1) if f"{n}" not in _cuts)
    _cuts[given["cut"]] = [t for t in history if id(t) not in own]
  begin = {"model": model or ("" if source else me.model), "given": given, "source": source, "row": loop().row if source == me.name else 0}  # a copy of you is you at the end of this step, and of another one as it stands
  return talk(label, begin=begin, made=lambda name: (_cuts.pop(given.get("cut"), None), name)[1])

@on("created")
def _begun(*_):
  """A copy lets go of what its source left out for it, before anybody asks it."""
  me.paused = me.step = None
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
