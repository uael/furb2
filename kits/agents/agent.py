"""agents: others beside you. Do the work of your own part yourself, and take one for a judgment, a large reading, or work that would hold you up. A fresh one knows only what you tell it, so it judges well. A fork is you, with each name and turn, for the price of a cached read. Let one write a file and the others give back values. A long list goes to a few, each with a share."""

def start_agent(label, model="", first_programs=(), bare=False):
  """Begin a fresh agent that you ask more than once, for its name: await ask(str, brief, await start_agent("judge", "cheap")). first_programs run before anybody asks it: ["me.cwd = 'crates/log'", "await skill('rust')"]. bare=True leaves out the instructions and skills that others begin with, as for a judge.
  One that answered rests out of sight until you ask again. await agents() lists all, read("agent://judge", span(-40)) shows what one did, and retire("judge") ends it."""
  return _begin(label, "", model, None, first_programs, bare)

def fork(label="", keep=None, source="", model="", first_programs=()):
  """Begin a copy of you as you stand, for its name, as main2, or of source, an agent that has read much. keep picks what your copy reads of your past, as in forget(): fork(keep=lambda history: history[:40]) is you at an earlier point."""
  return _begin(label, source or me.name, model, keep, first_programs)

async def consult(answer_type, message, who=""):
  """Ask an agent for one answer, which ends it: a fresh bare one, or who, such as start_agent("judge", "cheap"). Three of you judge at once: await asyncio.gather(*[consult(bool, question, fork()) for _ in range(3)])."""
  return await _consult(answer_type, message, who)

# What follows is in no text that you read at your start. await read("furb://kits/agents/agent.py", span()) shows it.
COMMANDS = {"agents": "See the agents and their work. Who works, who waits and for what, with the model of each", "models": "List the models. Those that can answer now, with the efforts of each", "cost": "See the tokens that were used. What each agent used on each model", "pause": "Pause the agent. It and those that it began ask no model until /resume or your next word", "resume": "Go on after a pause. The paused agent works again, and so do those that it began", "rename": "Rename an agent. It stays the same agent, with its past and its work", "recap": "See what happened since a moment. What was done, what is in work and what waits for you", "btw": "Ask something aside. A copy of the agent answers, and the work goes on", **dict.fromkeys("start_agent fork consult handover retire step".split(), ""), "wake": "/resume"}
WORDS = {"pause": {"name": "agent that goes on", "why": ""}, "resume": {"name": "paused agent"}, "step": {"name": "paused agent"}, "retire": {"name": "agent"}, "recap": {"since": ["today", "2h", "yesterday"]}, "btw": {"question": ""}, "rename": {"name": "agent", "new": ""}, "fork": {"source": "agent", "model": "model"}, "consult": {"who": "agent"}, "start_agent": {"model": "model"}}
import json, shlex as _shlex, time as _time

async def models():
  """The models that can answer now, as {name: its efforts}. One of another maker sees what you overlook."""
  return await _models()

async def handover(label="work", keep=None):
  """Hand each ask that you owe to a fork, so that you are free to talk, as for long work. Its answers are yours."""
  return await _handover(label, keep)

def pause(name="", why="", minutes=0):
  """Ask no model for that agent, or you, nor those that it began, until resume(name) or the minutes pass. What runs goes on, and a limit needs none."""
  return _pause(name, "pause", why, minutes)

def resume(name=""):
  """End a pause."""
  return _pause(name, "resume")

if (_asks := "# Who can answer beside you: ask() and start_agent() take these names\nprint(*await models())") not in _START: _START.append(_asks)

async def _models():
  return {one["name"]: one["efforts"] for one in await (vars(me).pop("who", None) or talk("", look="", models=True)) if one["ready"]}

@on("created")
def _asks_early(*_):
  """The programs of the providers take 4 s on a busy machine to say who can answer, and an agent that begins waits for it: they run while it looks at the folder."""
  if "setup" in asks and _asks in asks["setup"].first_programs: me.who = talk("", look="", models=True)

async def _handover(label, keep):
  owed = [p for p in asks.values() if p.id not in ("room", "setup")]
  name = await fork(label, _with(owed, keep))
  for p in owed: loop().create_task(_hand(p, name))
  return name

async def agents(ended=False):
  """Each agent of the session: who made it, its model, what it read and spent, and what each of its asks waits for. With ended also those whose past alone stands."""
  every = [_One(one) for one in await talk("", look="", agents=True)]
  shown = _All(one for one in every if ended or not one.get("ended"))
  shown.left = len(every) - len(shown)
  await _limits(shown)
  return shown

async def _limits(every):
  """A model can be at its limit for days, and who waited 36 minutes for six such agents read that they are at work. The provider writes until when into its open reply. A wait of some minutes is usual, and nobody is told of it."""
  of = {f"{one.get('born') or one['name']}/jobs/{name}/out": one for one in every for ask in (one.get("asks") or {}).values() for name in ask.get("waits") or () if name[:5] == "reply"}
  if not of: return
  at = None
  for row in (await bash(f"""cd "$TMPDIR/../.." && for one in {_shlex.join(of)}; do echo "$one"; tail -n 20 "$one" | grep -E '"(waits|text|spent)":' | tail -n 1; done 2>/dev/null""", timeout=30, ok=None)).split("\n"):
    at = of.get(row, at)
    if row[:1] == "{" and at and (until := json.loads(row).get("until") or 0) > loop().time() + 600: at["limit"] = {"why": json.loads(row).get("waits"), "until": until}

class _All(list):
  """The list of agents, with how many ended ones it leaves out. Printed, one line says how each one stands that owes something or stands still, and the others are names: whole it was 18,000 tokens, and who printed it wanted a name. The value has all."""
  left = 0
  def __repr__(self):
    rows, rest = [], {"Idle": [], "At rest until a word comes": [], "Ended": []}
    asked = [(ask.get("who"), other["name"]) for other in self for ask in (other.get("asks") or {}).values()]
    for one in self:
      owes = " | ".join(_short(ask.get("text") or "") for id, ask in (one.get("asks") or {}).items() if id not in ("room", "setup"))
      runs, on = (one.get("open") or 0) - (one["name"] == me.name), [to for who, to in asked if who == one["name"]]  # this look itself is one of your calls
      state = "ended" if one.get("ended") else "rests" if one.get("rests") else "stands still" if one.get("halted") else f"waits for its model until {_time.strftime('%a %d %b %H:%M', _time.gmtime(one['limit']['until']))} UTC" if one.get("limit") else f"waits for {', '.join(dict.fromkeys(on))}" if on and runs <= len(on) else "at work" if owes or runs > 0 else "idle"
      if state not in ("idle", "rests", "ended"): rows.append(_short(f"{one['name']}  {state}  {one.get('model') or ''}  {(one.get('used') or 0) // 1000}k  {one.get('halted') or ' | '.join(filter(None, [one.get('limit', {}).get('why'), owes])) or ('' if state[:5] == 'waits' else f"{runs} call{'s' * (runs != 1)}")}".rstrip(), 240))
      else: rest[{"idle": "Idle", "rests": "At rest until a word comes", "ended": "Ended"}[state]].append(one["name"])
    more = [f"{state}, {len(names)}: {', '.join(names)}" for state, names in rest.items() if names] + [f"Ended, {self.left}: await agents(ended=True) tells them"] * bool(self.left)
    return "\n".join([*rows, *(row if len(row) <= 600 else f"{row[:600]} ..." for row in more)])
  __str__ = __repr__

class _One(dict):
  """An agent of the list. Printed, its name comes first, each long text is cut and what is empty is left out. The value has all."""
  def __repr__(self): return f"{self.get('name')}  {_cut(dict(self))}"

def _short(text, most=60):
  """The first words of a text, with a sign where more follow."""
  text = str(text).replace("\n", " ").strip()
  return text if len(text) <= most else (text[:most].rpartition(" ")[0] or text[:most]) + " …"

def _cut(value):
  if isinstance(value, str): return value if len(value) <= 80 else f"{value[:80]} ..."
  if isinstance(value, dict): return {k: _cut(v) for k, v in value.items() if v not in (None, False, "", 0, [], {})}
  return [_cut(v) for v in value] if isinstance(value, list) else value

def retire(name, delete=False):
  """End an agent. Its past stays, await read("agent://judge", span(-40)), unless you delete it."""
  me.begun.pop(name, None)
  return talk(name, end="delete" if delete else "keep", made=lambda _: f"{name} has ended" + ", and its past is gone" * delete)

def rename(name, new):
  """Give an agent another name. It stays the same agent, with its past, what it owes and what runs, and a word to the older name still reaches it."""
  a = talk(name, rename=new)
  a.add_done_callback(lambda _: a.cancelled() or a.exception() or name in me.begun and me.begun.update({new: me.begun.pop(name)}))
  return a

async def cost():
  """What each agent of the session spent on each model, in tokens."""
  return {one["name"]: _bill(one["spent"]) for one in await agents(ended=True)}

def _bill(spent):
  """What the replies on each model used and cost, and all of them when there are several. A price that no reply told is said to be unknown."""
  def price(*rows):
    replies, usd, priced, plan = (sum(one[what] for one in rows) for what in ("replies", "usd", "priced", "plan"))
    if not priced: return "No price is known."
    on = "" if not plan else ", on a subscription" if plan == priced else f", of which {plan} replies on a subscription"
    return f"${usd:.{4 if usd < .01 else 2}f} at list price{on}" + f", and {replies - priced} replies told no price" * (priced < replies) + "."
  lines = []
  for model, one in spent.items():
    share = one["read"] / max(one["read"] + one["written"] + one["new"], 1)
    lines.append(f"{model}, {one['replies']} replies: {one['read']:,} tokens read from the cache, {one['written']:,} written to it, {one['new']:,} read beside it, {one['out']:,} put out. {share:.0%} of the input came from the cache. {price(one)}")
  return "\n".join(lines + [f"In all: {price(*spent.values())}"] * (len(lines) > 1)) or "no model answered yet"

async def recap(since="", everywhere=False) -> str:
  """Where things stand, for a person who asks, comes back, or wonders if the session can be closed: what came of his last wish, what waits for him, what each agent has in work, what ended, the commits, and what is still open. since is 2h, 09:00, yesterday or "monday 18:00", and without it the last time that he asked. everywhere=True takes all sessions of this machine. Any other words, as recap("red door"), say who has that work in whichever session and since when, or what came of it."""
  who, asked, now = getattr(asking.get(), "who", ""), vars(me).setdefault("recapped", {}), loop().time()
  given = {"since": since or asked.get(who) or "today", "everywhere": everywhere}
  if not everywhere: given |= {"work": await _in_work(), "wish": _last_wish(who)}
  out = await bash(f"python3 -B {_shlex.quote(settings['folder'] + '/look.py')}", json.dumps(given), timeout=60)
  if not everywhere and out[:3] != "Of ": asked[who] = now  # to seek one thing is no look at what is new
  return out.strip()

async def btw(question):
  """Ask something aside, for a person: a copy that knows all of this talk answers, also while the agent works. Nothing of it turns that work or stays in what the agent reads."""
  own = program.get() if getattr(asking.get(), "who", "")[:1] == "@" else None
  _unread(own)
  try: return await _asks_once(str, f"{question}\n\n(This is asked aside. Who asks reads your answer alone, and {me.name} goes on with the work: change nothing, and begin nothing that outlives your answer.)", _begin("btw", me.name, "", None, (), once=True))
  finally: loop().call_soon(_unread, own)  # what came of a command is told to who gave it, and then to the agent

def _unread(own): inbox[:] = [t for t in inbox if t[0] not in (own, f"from {own}")]

async def _in_work():
  """Each agent with all that it owes to others. One that stands still says so, since its work does not go on."""
  owes = lambda one: [ask["text"] for id, ask in (one.get("asks") or {}).items() if id != "room" and ask.get("who") != one["name"]]
  return [[one["name"] + ", stands still" * bool(one.get("halted")), those] for one in await agents() if (those := owes(one))]

def _last_wish(who):
  """What the person who asks wished last, by the kit that keeps it. An agent that asks for him reads the last one of anybody."""
  rows = [r for r in kits["wishes"]._all() if r["state"] != "rule" and (who[:1] != "@" or r.get("who") == who)] if "wishes" in kits else []
  if not rows: return None
  one = max(rows, key=lambda r: r.get("at") or 0)
  return {key: one.get(key) or "" for key in ("words", "state", "result")} | {"with": ", ".join(one.get("with") or [])}

_cuts = vars(me).setdefault("cuts", {})

def step(name=""):
  """Let an agent that is paused take one reply. Then it is paused again, as it was."""
  return _pause(name, "step")

def _pause(name, what, why="", minutes=0, sure=False):
  """A pause is an open ask to people that holds the next reply: it outlives a restart, and each window reads there that it is a state and no question, who paused, why, since when and until when. Anyone can end it."""
  who = getattr(asking.get(), "who", "") or me.name
  if who[0] == "@": why = re.sub(rf"^for {re.escape(who[1:])}(: |$)", "", why)
  if name not in ("", me.name) and why and who[0] == "@" and not sure: return _meant(name, what, why, minutes)
  if name not in ("", me.name): return talk(name, command=_order_of(what, who, why, minutes))
  held = (a := getattr(me, "paused", None)) and not a.done()
  if what == "pause" and who[0] != "@" and "by" not in me.given and not why.startswith("for "): raise Refused(f"only a person can pause {me.name}, the first agent of the session: /pause")
  if what == "step" and not held: raise Refused(f"{me.name} is not paused")
  if held and what != "pause": a.cancel()
  if what == "step": me.step = a.what[1][3][0]
  if what == "resume": me.step = None
  if what == "resume": start(_below)
  if what != "pause" or held: return
  _held(how := {"state": "paused", "who": who, "why": why.strip(), "until": minutes and loop().time() + 60 * minutes, "wake": "/resume"})
  start(_below, how)
  for p in [*asks.values()]: start(_waits_for, p, how)  # not as the person, whose words would ask a model there

def _order_of(what, who, why, minutes): return f"/{what}" + f" name= minutes={minutes} {f'for {who[1:]}: ' * (who[0] == '@')}{why}".rstrip(": ") * (what == "pause")

async def _below(how=None):
  """What this agent began is held with it, and goes on with it. Each of them passes it on, so nobody needs the whole tree. One that rests has nothing to hold."""
  asking.set(None)  # what comes of it wakes nobody
  line = _order_of("pause", how["who"], how["why"], how["until"] and max(1, round((how["until"] - loop().time()) / 60))) if how else "/resume"
  me.below = [one["name"] for one in await agents() if one.get("by") == me.name and not one.get("rests")]
  for name in me.below: talk(name, command=line)
  if not how: me.below = []

def _waits_for(p, how, asks_now=False):
  """Another agent that waits for this one reads that it is paused, but for the one that passed the pause on. It is in what that one reads next, and asks no model: the key of a person costs no reply."""
  if not p.asker or "@" in p.asker or p.asker in (me.name, how["who"]): return
  told = f"{me.name} is paused by {how['who'].lstrip('@')}{': ' * bool(how['why'])}{how['why']}. What you asked of it waits until it goes on."
  if asks_now: send("say", p.asker, "", told)  # it can still take another one
  else: talk(p.asker, command=f"/run pass  # {told}")  # who gets a command reads its line, and is not asked

@on("ask")
def _asked_paused(id, *_):
  if id in asks and (a := getattr(me, "paused", None)) and not a.done(): _waits_for(asks[id], a.what[1][3][0], True)

async def _meant(name, what, why, minutes):
  """What a person typed after /pause is a reason when no agent has its first word as a name."""
  known = name in [one["name"] for one in await agents()]
  return await _pause(name, what, why, minutes, True) if known else _pause("", what, f"{name} {why}", minutes)

def _held(how):
  me.step, until = None, how["until"]
  a = me.paused = call("ask", "@people", "None", f"{me.name} is paused by {how['who'].lstrip('@')}{f': ' * bool(how['why'])}{how['why']}. /resume goes on", [how], before_reply=True)
  if not until: return
  late = loop().call_later(max(0, until - loop().time()), lambda: a.done() or a.cancel())
  a.made = lambda got: late.cancel() or got
  a.cancel = lambda msg=None: late.cancel() or Call.cancel(a, msg)

@on("call")
def _stepped(kind, *_):
  """The one reply of a step is asked, so the next one waits again."""
  if kind == "reply" and getattr(me, "step", None): _held(me.step)

@on("say")
async def _carries(to, about, text):
  """Words to an agent of another session, as main@7f49a9f82298, go there by a command. When they do not arrive, its fault is told."""
  agent, _, session = to.rpartition("@")
  if agent: await bash(f'furb --in {_shlex.quote(session)} say "$(cat)"', f"@{agent} {f'(about {about}) ' * bool(about)}{text}", timeout=120)

_judges = set()  # one future for each consult() that has a place
vars(me).setdefault("begun", {})  # each agent that this one began, and whether it was never asked

async def _consult(answer_type, message, who):
  await _place()
  _judges.add(over := loop().create_future())
  created = who or _begin("consult", "", "", None, (), True, once=True)
  if isinstance(created, str): (created := loop().create_future()).set_result(who)
  try: return await _asks_once(answer_type, message, created)
  finally:
    _judges.discard(over)
    over.set_result(None)

async def _asks_once(answer_type, message, created):
  """Ask an agent that ends with its answer, also when nobody waits any more before it began."""
  if isinstance(created, Call): created.program = None  # a stop of this still ends it
  try: return await ask(answer_type, message, await created)
  finally: created.add_done_callback(_ended)

async def _place():
  """consult() waits here while as many work as the settings allow, so a program may ask a hundred at once. Who waits has no agent yet, and who works needs none of those that wait."""
  while 0 < settings["most"] <= len(_judges): await asyncio.wait({*_judges}, return_when=asyncio.FIRST_COMPLETED)

def _crowded():
  """Who begins too many reads so at the line that begins the first of them: 43 readers of one list stood in a session at once, and 27 had answered long ago. It is refused and does not wait, since what it waits for could be the very program that begins them all and asks them after."""
  asked = [to for a in calls.values() if a.what[0] == "ask" for to in a.what[1][:1]]
  owe = [name for name, fresh in me.begun.items() if fresh or name in asked]
  if 0 < settings["most"] <= len(owe): raise Refused(f"{len(owe)} agents that you began have not answered yet: {', '.join(owe)}. Do this one yourself, give one of them a longer list, or take consult(), which waits for a place. /config kits.agents.most says how many may work for you at once")

@on("call")
def _asked(kind, to="", *_):
  """An agent that this one began owes an answer from its beginning on. Once it is asked, the open ask itself says so."""
  if kind == "ask" and to in me.begun: me.begun[to] = False

@on("message")
def _spoken(who, to, *_):
  """An agent with which a person talks is his, so it stays where he sees it. What he says ends its pause too: he never has to say /resume. The word of another agent ends none."""
  if who[0] != "@" or to[:1] == "@": return
  me.talked = True
  if (a := getattr(me, "paused", None)) and not a.done():
    a.cancel()
    me.step = None
    say(f"The pause is over, since {who[1:]} spoke to me.{' What I began stays paused: /resume lets it go on.' * bool(me.below)}")

def _payer():
  """The kit whose code asks for an agent, so that its cost is told as that of the kit, or None when a program or a person asks."""
  f = inspect.currentframe()
  while f and f.f_globals.get("__name__") == __name__: f = f.f_back
  return name if f and (name := f.f_globals.get("__name__")) in kits else None

def _begin(label, source, model, keep, first_programs, bare=False, once=False):
  """keep runs here and once, so its fault stands at the line that called it and no copy is made. The copy finds in its sandbox the parts that it must let go."""
  person = (getattr(asking.get(), "who", "") or "")[:1] == "@"
  deep = 1 if person else me.given.get("deep", 0) + 1
  if not person and 0 < settings["deep"] < deep: raise Refused(f"you stand {deep - 1} agents below the first one, each begun by the one above it, and /config kits.agents.deep lets no more. Do this work yourself, or answer who asked you with what is left, so that he shares it out")
  if not label: label = me.given["by"] if source == me.name and re.fullmatch(re.escape(me.given.get("by") or "\n") + r"\d+", source) else source  # the host adds the number, and a copy of main2 is main3
  if not once and not person: _crowded()
  if keep is not None and source != me.name:
    if callable(keep): raise Refused("a function picks from your own past alone. Of another agent name the parts: keep=['ask12', 'reply14'], or cut there: first_programs=[\"forget(lambda history: history[:40], '')\"]")
    first_programs, keep = [f"forget({[*keep]!r}, '')", *first_programs], None
  given = {"by": me.name, "deep": deep} | ({"kept": True} if person else {}) | ({"first_programs": [*first_programs]} if first_programs else {}) | ({"bare": True} if bare else {}) | ({"own": bool(model) or _own_model()} if model or source in ("", me.name) else {})
  if kit := _payer(): given["kit"] = kit
  if keep is not None:
    own = {id(t) for t in _picked(keep)}
    given["cut"] = next(f"{n}" for n in range(len(_cuts) + 1) if f"{n}" not in _cuts)
    _cuts[given["cut"]] = [t for t in history if id(t) not in own]
  begin = {"model": model or ("" if source else re.sub(r"/max$", "/high", me.model)), "given": given, "source": source, "row": loop().row if source == me.name else 0}  # a copy of you is you at the end of this step, and of another one as it stands
  a = talk(label, begin=begin, made=lambda name: (_cuts.pop(given.get("cut"), None), name)[1])
  if (held := getattr(me, "paused", None)) and not held.done(): a.add_done_callback(lambda _: start(_below, held.what[1][3][0]))  # a program of a paused agent can still begin one
  if once or person: return a
  me.begun[key := f"{label} ({a.id})"] = True  # its name comes with the end of this call: a label that was there before gets a number
  a.add_done_callback(lambda _: (me.begun.pop(key, None), a.cancelled() or a.exception() or me.begun.update({a.result(): True})))
  return a

@on("created")
def _begun(*_):
  """A copy lets go of what its source left out for it, before anybody asks it."""
  me.paused = me.step = me.idle = None
  me.below = []
  me.kept, me.talked, me.begun, me.cleaned = False, False, {}, loop().time()
  me.own_model = "by" in me.given and me.given.get("own", getattr(me, "own_model", True))
  _judges.clear()
  cut = {id(t) for t in _cuts.get(getattr(me, "given", {}).get("cut"), ())}
  _cuts.clear()
  if (own := settings["first_programs"]) and "by" not in me.given:
    if "setup" in asks: asks["setup"].first_programs[-1:-1] = own  # behind those with which each agent begins
    else: receive("ask", "setup", "None", "This is your setup, by the settings.", [*own, "answer()"], me.name)
  for t in history:  # a skill that your copy does not read is off for it
    if id(t) in cut: [stays.pop(name, None) for name in _gives(t)]
  if cut: _leave([t for t in history if id(t) not in cut], f"{len(cut)} parts of this past were left out for you. The names that were bound in them still stand.")

def _own_model():
  """Whether a model was named for this agent alone, by who began it or since. The first agent always takes that of the settings."""
  return "by" in me.given and getattr(me, "own_model", True)

@on("call")
def _named_model(kind, *words):
  if kind == "model" and words[:1] != (me.model,): me.own_model = True

@on("set")
def _follows(key, value, *_):
  """A new model of the settings is that of each agent for which nobody named one. The engine changes the first agent alone, since it knows of no other."""
  if key == "model" and "by" in me.given and not _own_model(): _take(re.sub(r"/max$", "/high", value))

def _idle():
  """Nobody waits for this agent and nothing of its own runs, no clock of a program either. The first agent, one that a person began or talks with, and one that a kit keeps by me.kept, such as an expert, are there to stay."""
  return "by" in me.given and not me.given.get("kept") and not getattr(me, "kept", False) and not getattr(me, "talked", False) and [*asks] == ["room"] and asks["room"].state == "rests" and not running and not any(h._context.get(asking) for _, _, h in loop().timers if not h.cancelled())

@on("created", "kit", "set", "call", "done", "stop", "rest")
def _quiet(*_):
  """One clock, from the moment since which nobody used this agent. What a kit does for itself or a new text of furb does not begin it again. At once is five seconds, so a second ask, or the first one of a new agent, finds it awake."""
  since, clock = getattr(me, "idle", None) or (None, None)
  if clock: clock.cancel()
  if settings["rest"] < 0 or not _idle(): me.idle, me.refused = None, 0; return
  if since is not None and not clock: return  # it is at rest until somebody uses it
  since = loop().time() if since is None else since
  def rings(): me.idle = since, None; start(_rests)  # both in one step: an ask that came before the first line of _rests() had taken the time away
  me.idle = since, loop().call_later(max(0, since + (60 * settings["rest"] or 5) * 2 ** min(getattr(me, "refused", 0), 9) - loop().time()), rings)

async def _rests():
  """The daemon lets the sandbox go and keeps all else, so a word, an ask, the end of a call or a copy finds this agent as it was."""
  asking.set(None)  # what comes of it wakes nobody
  try: await talk(me.name, end="rest")
  except Refused as why:
    if "so it does not rest now" not in str(why): raise
    me.idle, me.refused = None, getattr(me, "refused", 0) + 1  # an ask came meanwhile. A cause that stays is asked about ever more seldom: three agents asked each 8 s for hours
    _quiet()

@on("message")
async def _cleans(*_):
  """Once a day, when somebody speaks to the first agent. What an agent leaves is mostly its scratch folder, the output of its commands and the spare copies of its log, 95 MB in 135 for each of 144: its log alone holds its words."""
  now, old = loop().time(), 86400 * settings["clean"]
  if old < 0 or "by" in me.given or now - getattr(me, "cleaned", 0) < 86400: return
  me.cleaned = now
  gone = [one for one in await agents(ended=True) if (one.get("ended") or one.get("rests")) and now - one["at"] > old]
  await asyncio.gather(*[retire(one["name"]) for one in gone if not one.get("ended")])
  if gone: await bash('cd "$TMPDIR/../.." || exit\n' + "\n".join(f"[ ! -f {at}/log ] || rm -rf {at}/tmp {at}/jobs {at}/spares" for at in [_shlex.quote(f"./{one['name']}") for one in gone]))

@on("message", "ask")
async def _bounds(*_):
  """Once a day a scratch folder over its bound is told to its agent. A day later the oldest that nobody touched since goes, until the folder is under it: seven agents held 27 GB."""
  now, most = loop().time(), settings["scratch"] * 1024 * 1024
  me.bounded = getattr(me, "bounded", now)
  if (note := getattr(me, "large", "")) and (not getattr(me, "told", False) or ["agents", note] in inbox):  # it comes with a word that has it read, so its day begins now
    if ["agents", note] not in inbox: to_inbox("agents", note)
    me.told, me.bounded = True, now
    return
  if most < 0 or now - me.bounded < 86400: return
  me.bounded = now
  rows = [row.split(" ", 2) for row in (await bash(_SIZES, timeout=120, ok=None)).lines if row[:1].isdigit()]  # past its time, what it has so far
  told, me.told, me.large, left, gone = getattr(me, "told", False), False, "", sum(int(size) for size, _, _ in rows), []
  if told:
    for size, used, name in rows:
      if left > most and used == "0": gone.append(name); left -= int(size)
    if gone: await bash('cd "$TMPDIR" && rm -rf -- ' + _shlex.join(f"./{name}" for name in gone)); to_inbox("agents", f"These went from $TMPDIR, as you read a day ago: {', '.join(gone)}")
  if left <= most: return
  big = sorted((row for row in rows if row[2] not in gone), key=lambda row: -int(row[0]))[:5]
  me.large = (f"$TMPDIR holds {left / 1048576:.1f} GB and may hold {settings['scratch']}: " + ", ".join(f"{name} {int(size) / 1048576:.1f}" for size, _, name in big) + ". Delete what you need no more. A day from now what nobody touched since goes, the oldest first.")

_SIZES = """cd "$TMPDIR" && ls -Atr | sed 's|^|./|' | tr '\\n' '\\0' | xargs -0 -n 64 du -sk 2>/dev/null | while IFS= read -r row; do size=${row%%\t*}; one=${row#*\t}; [ "$size" -lt 1024 ] || echo "$size $(find "$one" -mtime -1 -print -quit 2>/dev/null | grep -c .) ${one#./}"; done"""  # one du for 64 names, and find for what holds 1 MB: with five programs for each of 3,595 names the look met its 600 s

@on("message", "ask", "done")
async def _sweeps(*_):
  """Each hour, and each ten minutes while less than 60 GB of the disk are free, the first agent clears the caches in the scratch folders of all, also of those at rest. A build folder of 1 to 5 GB for each try came to 17 GB at one agent within a day, before the bound above had said a word."""
  now = loop().time(); me.swept, me.eyed = getattr(me, "swept", now), getattr(me, "eyed", now)
  if settings["scratch"] < 0 or "by" in me.given or now - me.eyed < 600: return
  me.eyed = now
  if due := now - me.swept >= 3600: me.swept = now
  await bash(f"due={due:d}\n{_UNUSED}", timeout=540, ok=None)  # over before the next look

# What a program can make again bears CACHEDIR.TAG, as each `target` of cargo. One goes when nobody wrote a file in it or read one for six hours, or for one while the disk is nearly full. Two folders more in depth took 154 s in place of 65 and found 4 more of 89.
_UNUSED = r"""cd "$TMPDIR/../.." || exit
if [ "$(df -Pk . | awk 'NR == 2 { print $4 }')" -lt 58593750 ]; then most=60; elif [ "$due" = 1 ]; then most=360; else exit 0; fi
find ./*/tmp -mindepth 2 -maxdepth 4 \( -name .git -o -name node_modules \) -prune -o -name CACHEDIR.TAG -print 2>/dev/null | while IFS= read -r tag; do
  one=${tag%/CACHEDIR.TAG}; [ -n "$(find "$one" -maxdepth 3 \( -mmin -$most -o -type f -amin -$most \) -print 2>/dev/null | head -1)" ] || rm -rf "$one"
done"""

def _ended(created):
  if not created.cancelled() and not created.exception(): retire(created.result()).heard = True

def _with(owed, keep):
  """What a copy keeps that takes over these asks: the words of each stand in its past, whatever else was left out."""
  if keep is None: return
  own = {id(t) for t in _picked(keep)}
  return lambda history: [t for t in history if id(t) in own or t[0] in {p.id for p in owed}]

async def _hand(p, name):
  """An open ask waits for the copy as for any call, so a stop of it reaches the copy."""
  if asks.get(p.id) is not p: return  # it was answered or stopped before the copy stood
  asking.set(p)
  try: got = await ask(p.answer_type, f"{p.id}, which you read above, is yours from here on. What already ran for it ends in {me.name}, so look at what stands before you start it again.", name)
  except Refused as why:
    if p.id in asks: to_inbox(p.id, f"{name} gave no answer to it: {why}")
  else:
    if p.id in asks: answer(got, p.id)

def _unworked():
  """What you owe and nothing runs for."""
  return [p.id for p in asks.values() if p.id != "room" and not any(x.ask is p for x in (calls | running).values())]

def _next():
  """The time at which a wait is asked about, sooner while you owe what nothing runs for, and the command that is shown then. A wait on a person or on another agent is theirs, and one that nothing can end is not armed, since furb ends it. A timer counts only when a program of yours sleeps by it: that of a kit had agents asked every 15 minutes about a wait on another one.
  Or the time at which a model that gave way is open again, while no reply runs whose end would bring it back."""
  p, found = asks.get("room"), [] if any(a.id.startswith("reply") for a in calls.values()) else [(one[1] + 1, "opens") for one in vars(me).get("gave_way", []) if one[1]]
  found += [(a.since + 60 * settings["long_command"], a) for a in calls.values() if settings["long_command"] > 0 and a.id.startswith("reply") and a.by and not hasattr(a, "seen")]
  if not p or p.state not in ("works", "waits"): return min(found, key=lambda one: one[0], default=None)
  on = [a for a in calls.values() if a.by is p]
  if not any(a.before_reply for a in on) and (any(a.what[0] != "ask" for a in on) or any(one[2].get_context().get(program) in running and not one[2].cancelled() for one in loop().timers)):
    found.append((getattr(p, "asked", loop().time()) + 60 * settings["long_wait"] * 2 ** min(max(p.idle - 1, 0), 3) / (5 if _unworked() else 1), None))
  for a in calls.values():  # its timeout says how long it may take, and not that nothing else can be done: one run lost its task by two waits of 11 minutes that had one. What a kit runs tells of itself
    if settings["long_command"] > 0 and a.what[0] == "bash" and a.kit not in kits and not hasattr(a, "seen") and _awaited(a): found.append((a.since + 60 * settings["long_command"], a))
  return min(found, key=lambda one: one[0], default=None)

def _runs(a): return str(getattr(a, "command", a.what[1][0]))[:100]  # a kit that runs it in a way of its own says which command it is

def _awaited(a): return a.id in calls and a.by and not a.by.who and a.by.state == "works" and getattr(a.by, "asked", 0) <= a.since

@on("created", "kit", "call", "done", "stop")
async def _watch(*_):
  """One timer. Each reply that brings nothing new doubles the time to the next question."""
  for a in calls.values():
    if a.id.startswith("reply") and a.by: a.by.asked = a.since
  old, me.watch = getattr(me, "watch", None), asyncio.current_task()  # before it waits, so of two that begin at once one stays
  if old: old.cancel(); await asyncio.sleep(0)
  while due := _next():
    if due[0] > loop().time(): await asyncio.sleep(due[0] - loop().time()); continue
    if due[1] == "opens": return _back()
    if a := due[1]:
      a.seen = start(_tells_limit if a.id.startswith("reply") else _shows_long, a)
      continue
    p, now, idle = asks["room"], loop().time(), _unworked()
    runs = [f"{x.id} ({(now - x.since) / 60:.0f} min{': ' + _runs(x) if hasattr(x, 'what') and x.what[1] else ''})" for x in (calls | running).values() if x.by is p]
    to_inbox("agents", f"You have waited {(now - p.asked) / 60:.0f} minutes on {', '.join(runs)}. " + (f"Nothing runs for {', '.join(idle)}: go on with it now, ask() the agent that must act first, or write pass to wait on." if idle else "Is that right? Do now what needs none of it, stop what will not come, or write pass to wait on."))
    p.unread, p.now, p.asked = True, True, now
    return

_USED = r'''export LC_ALL=C; ps -wwaxo pid=,ppid=,time=,command= | awk -v id=%s -v load="$(uptime | sed 's/.*averages*: *//; s/[, ].*//')" -v cores="$(getconf _NPROCESSORS_ONLN)" '
  { n = split($3, t, /[-:]/); s = 0; for (i = 1; i <= n; i++) s = s * (i == 2 && $3 ~ /-/ ? 24 : 60) + t[i]; up[$1] = $2; took[$1] = s; if ($0 ~ "/jobs/" id "$") top = $1 }
  END { if (top) { for (p in up) { for (q = p; q in up && q != top; q = up[q]); if (q == top && p != top) all += took[p] } printf "%%d %%s %%s", all, load, cores } }' '''  # the time of all that its supervisor started and that still runs

async def _tells_limit(a):
  """Six agents waited for a limit that ended four days later, and who waited for them saw them at work. Its provider marks such a wait by `down`, and each agent that asked this one hears it once for this reply."""
  said = (await bash(f'tail -n 1 "$TMPDIR/../jobs/{a.id}/out"', ok=None)).strip()
  one = json.loads(said) if said[:1] == "{" and said[-1:] == "}" else {}
  if a.id not in calls or not one.get("down") or not one.get("waits", "").startswith("limit"): return
  for who in sorted({p.asker for p in asks.values() if p.asker and "@" not in p.asker and p.asker != me.name}): send("say", who, "", f"{me.name} cannot go on with what you asked of it: {one['waits']}. Another model for it alone: talk({me.name!r}, command=\"/model NAME\")")

async def _shows_long(a):
  """A test of four minutes held the work where others read and wrote on meanwhile: its agent gets one turn with what it wrote so far."""
  wrote = (await a.so_far()).strip()
  used = None if wrote else re.fullmatch(r"(\d+) ([\d.]+) (\d+)", (await bash(_USED % a.id, ok=None)).strip())  # one that waits and one that gets no turn are both silent
  if not _awaited(a): return
  held = re.search(r"\|\s*(tail|sort|wc)\b[^|;&]*$", str(getattr(a, "command", a.what[1][0])))  # a run lost 900 s so, with a turn every four minutes that had nothing to show
  to_inbox("agents", f"{a.id} runs for {round((loop().time() - a.since) / 60)} min and goes on: {_runs(a)}\n" + (f"Its last lines:\n{wrote[-600:]}" if wrote else "It wrote nothing yet." + (f" What runs of it used {used[1]} s of the processor, and the load of the machine is {float(used[2]):.0f} on {used[3]} cores." if used else "")) + (f" What it writes shows only at its end, since `| {held[1]}` holds it back: to follow it, stop it and run it without that, with show=span(-80)." if held else "") + "\nDo now what needs none of it, stop it when it will not end, or write pass to wait on.")
  a.by.unread = a.by.now = True

def _back(ended=False):
  """The most wanted model that is open again answers from now on."""
  gone = vars(me).setdefault("gave_way", [])  # [model, when it opens, who went on], the most wanted first
  if gone and me.model != gone[-1][2]: gone.clear()  # somebody took another model since
  if open_ := [n for n, one in enumerate(gone) if (loop().time() > one[1] if one[1] else ended)]:
    model, gone[open_[0]:] = gone[open_[0]][0], []
    return _take(model)

@on("done")
def _gives_way(id, value=None, error=None):
  """A provider at its limit ends with `limit: why [when it opens, the model that goes on]`. That one may meet a limit too, so each that gave way is kept, and the first that is open again comes back.
  A reply that a safety check stopped ends with `refused: why [0 model]`: that model gives this one reply, and then the one before goes on, since the same words would be stopped again."""
  if _back(id.startswith("reply") and not error): return
  gone, full = me.gave_way, re.search(r"^(limit|refused): (.*) \[(\d+) (\S+)\]\s*$", error or "", re.S)
  if not full or full[4] in (me.model, *(one[0] for one in gone)): return  # two that name each other would ask in turn for ever
  gone.append([me.model, float(full[3]), full[4]])
  to_inbox("agents", f"{me.model} is at its limit: {full[2]}. {full[4]} goes on in its place until then." if full[1] == "limit" else f"A reply of {me.model} was {full[2]}. {full[4]} gives this one in its place.")
  for p in asks.values():
    if p.why.startswith("refused"): p.why = ""  # no person has to say what now
  _take(full[4])
