"""team: several agents work in this folder at once, in one worktree. Each part has an expert, and nobody leads. The skill team says how they work well."""

async def expert(about):
  """The name of who knows a part best and decides on it, by a path or by his name: await ask(str, "Can Log::copy take a row?", await expert("src/log.rs")). Ask him yourself, and pass nothing on for others."""
  return await _expert(about)

async def decide(question, options: list, about: list, minutes=10):
  """Decide with those alone whom it touches: you and the experts of the paths in about. Each gives each option 0 to 100 from his side with his reason, and 0 forbids it. All of you read what was taken and why."""
  return await _decide(question, options, about, minutes)

async def land(title, paths: list):
  """Bring what you changed at these paths to where all use it, and nothing else that is open in the folder. Land each thing by itself as soon as it holds, and go on meanwhile."""
  return await _land(title, paths)

async def report_delay(what, minutes=1):
  """Say in a few words what cost you time in the tools that all use, such as "check window: no word of which case failed", and go on. Waits and landings are counted already."""
  await _louder(await _program("slow", who=me.name, what=what, seconds=60 * minutes))

async def pace(repaired=""):
  """How long a change takes from its first edit until all use it, how many landings repair one of before, and what the time is lost on, the largest first. repaired="the build" says that this one is mended, and it counts from zero."""
  return await _program("pace", *[repaired] * bool(repaired))

# What follows is in no text that you read at your start. await read("furb://kits/team/agent.py", span()) shows it.
COMMANDS = {**dict.fromkeys("expert decide land report_delay pace alone".split(), ""), "slow": "/report_delay"}
import contextlib, json, shlex as _shlex

async def alone(step, paths: list, why="", minutes=20):
  """Do a step that many meet, such as a move of folders, while nobody else works at these paths. step is a command or an async def of yours. Each one with an open edit there, and each expert of them who works, first ends what he has open, sleeps through the step, and goes on after it with a word on how it ended, also when it failed. What is not ended after ten minutes goes along as it stands. Do all that moves nothing before you call it: who sleeps goes on by himself after minutes."""
  return await _alone(step, paths, why, minutes)

WRAP = 10  # minutes in which the others end what they have open
CLOSE = 10  # a smaller lead than this says that the two are as good as each other
_own = vars(me).setdefault("team", {"edits": {}})
_edits = _own["edits"]  # when you first changed a path since you landed it

def _under(path, top): return path == top or path.startswith(top.rstrip("/") + "/")
def _named(name):
  """Who an agent of that name is. The name that somebody has now goes before one that another had."""
  fits = lambda one, those: any(re.fullmatch(re.escape(own) + r"\d*", str(name)) for own in those)
  return next((one for one in settings["experts"] if fits(one, [one["name"]])), None) or next((one for one in settings["experts"] if fits(one, one.get("was", []))), None)
def _now(name):
  """The name that an expert shall have, from the one that he has."""
  one = _named(name)
  own = next((own for own in [one["name"], *one.get("was", [])] if re.fullmatch(re.escape(own) + r"\d*", str(name))), name) if one else name
  return one["name"] + str(name)[len(own):] if one else name
def _me(): return (_named(me.name) or {}).get("name")
def _table(): return "; ".join(f"{one['name']}{' (was ' * bool(one.get('was'))}{', '.join(one.get('was', []))}{')' * bool(one.get('was'))}: {', '.join(one.get('owns', []))}" for one in settings["experts"]) or "none"

def _owner(path):
  """Whose part a path is: the longest one that holds it."""
  tops = [(len(top), n, one) for n, one in enumerate(settings["experts"]) for top in one.get("owns", []) if _under(path, top)]
  return max(tops, key=lambda one: one[:2])[2] if tops else None

async def _with(name):
  """Another kit, which this agent takes when it has it not. One that a person turned off is refused with that reason."""
  if name not in kits: await kit(name)
  return kits[name]

async def _expert(about):
  if about == me.name: return about
  one = _named(about) or _owner(about)
  if not one: raise Refused(f"{about} has no expert, so it is yours to change. Experts: {_table()}")
  if one["name"] == _me(): return me.name
  if living := await _living(one["name"]): return await _renamed(living[0])
  name = await (await _with("agents")).start_agent(one["name"], one.get("model", ""), [f"await skill({s!r})" for s in one.get("skills", [])])
  first = (await _living(one["name"]) or [name])[0]
  if first != name: (await _with("agents")).retire(name)  # somebody else began him at the same moment
  return first

async def _renamed(name):
  """An expert under the name that he has now. One that somebody else gave him a moment ago is no fault."""
  if (new := _now(name)) == name: return name
  try: await (await _with("agents")).rename(name, new)
  except Refused:
    if new not in [one["name"] for one in await (await _with("agents")).agents()]: raise
  return new

async def _decide(question, options, about, minutes):
  if len(options) < 2: raise Refused("one option is no choice: do it")
  who = [*dict.fromkeys([me.name, *await asyncio.gather(*[expert(p) for p in about if _named(p) or _owner(p)])])]
  said, text = {}, f"{question}\n" + "\n".join(f"{n}. {o}" for n, o in enumerate(options, 1)) + f"\nIt touches {', '.join(about)}. Give each option, in this order, 0 to 100 from the side of what you know best, where 0 forbids it, and why in two sentences."
  async def asks(name):
    with contextlib.suppress(Refused, TimeoutError):
      got = await asyncio.wait_for(ask({"weights": list[int], "why": str}, text, name), 60 * minutes)
      if len(got["weights"]) == len(options): said[name] = got
  await asyncio.gather(*[asks(name) for name in who])
  told = lambda: "\n".join(f"{name}: {', '.join(map(str, one['weights']))}. {one['why']}" for name, one in said.items())
  if not said: raise Refused(f"nobody weighed it in {minutes} minutes, so it is yours to decide")
  taken, lead = _lead(said, options)
  if taken is None: raise Refused(f"each option is forbidden by somebody, so find another one:\n{told()}")
  late = [name for name in who if name not in said]
  first = question.strip().partition("\n")[0]  # who weighed it has read all of it
  result = f"Decided: {options[taken]}\n{first[:200]}{'…' * (len(first) > 200)}\n{told()}" + f"\nNot heard in time: {', '.join(late)}" * bool(late) + "\nIt was close, so the option that nobody minds most was taken" * (lead < CLOSE)
  for name in who:
    if name != me.name: send("say", name, "", result)  # say() would tell it to who asks too, once for each of them
  return result

async def _land(title, paths):
  began, ok = loop().time(), False
  first = min([at for p, at in _edits.items() if any(_under(p, top) for top in paths)], default=None)
  try:
    said = await (bash(f"{settings['land']} {_shlex.join([title, *paths])}", timeout=86400) if settings["land"] else (await _with("git")).commit(title, [*paths]))
    ok = True
    for p in [p for p in _edits if any(_under(p, top) for top in paths)]: del _edits[p]
    _ends()
    return said
  finally:
    now = loop().time()
    got = await _program("landed", who=me.name, title=title, paths=[*paths], first=None if first is None else round(now - first), seconds=round(now - began), ok=ok)
    for who, those in got.get("took", {}).items(): say(f"My landing '{title}' took your open edit of {', '.join(those)} along. See whether it was whole.", who)
    await _louder(got)

async def _living(name):
  """The agents that are this expert, the first one first."""
  return sorted((one["name"] for one in await (await _with("agents")).agents() if (_named(one["name"]) or {}).get("name") == name), key=lambda one: (len(one), one))

def _lead(said, options):
  """The option that leads, by the mean of its weights, and by how much. One that somebody forbids is out. A close one goes by its lowest weight."""
  rows = [[one["weights"][n] for one in said.values()] for n in range(len(options))]
  left = sorted((n for n, row in enumerate(rows) if min(row) > 0), key=lambda n: -sum(rows[n]))
  if not left: return None, 0
  lead = (sum(rows[left[0]]) - sum(rows[left[1]])) / len(said) if left[1:] else 100
  return left[0] if lead >= CLOSE else max(left, key=lambda n: (min(rows[n]), sum(rows[n]))), lead

async def _program(word, *words, **given):
  """What the program of this kit says: a text, or what its line of JSON holds when it was given something."""
  out = await bash(f"python3 -B {_shlex.quote(settings['folder'] + '/team.py')} {word} {_shlex.join(words)}", stdin=json.dumps(given), timeout=7200)
  return out if not given else json.loads(out) if out[:1] == "{" else {}

async def _louder(got):
  """Who owns the tools is told when one cause has cost all of them too much. Nobody is begun for that."""
  tools = next((one["name"] for one in settings["experts"] if one.get("tools")), None)
  if got.get("loud") and tools and tools != _me() and (living := await _living(tools)): say(f"This costs the others the most: {got['loud']}. Repair its cause, then pace(repaired=...)", living[0])
  if got.get("slower"): start(_slowed, got["slower"], tools)

async def _slowed(said, tools):
  """What is new and slows all: who owns the tools seeks what brought it and begins the repair, and a person reads both in one line. With none alive he who saw it does."""
  living = await _living(tools) if tools else []
  try: got = await ask({"cause": str, "doing": str}, f"Something new slows the work of all. {said}. Find what brought it and begin its repair now. Answer with both for a person who knows nothing of your work, one plain sentence each: what it is, and what is done about it.", living[0] if living else me.name)
  except Refused: got = {"cause": f"{said}.", "doing": "Nobody repairs it yet."}
  say(f"Something new slows the work of all. {got['cause']} {got['doing']}", "@people")

def _gave(b):
  """What came of a command that had a place, as a value or a fault, without the lines that told a person of its wait."""
  if b.exception(): return None, str(b.exception())
  code, out, *rest = b.result()
  return [code, re.sub(r"\A(?:\[waits for a place[^\n]*\]\n)+(\[has its place\]\n)?", "", out), *rest], None

async def _meets(path):
  """Who begins to change a file reads that somebody else has an open edit in it. The other one is told only when a landing took his."""
  got = await _program("edit", who=me.name, path=path)
  if got.get("alone"): to_inbox("team", f"{got['alone']}. So change nothing at {path} before it ended.")
  for who, since in got.get("others", {}).items(): to_inbox("team", f"{path} holds an edit of {who} since {since} that has not landed, and your landing takes it along: agree with {who} before you land.")

async def _alone(step, paths, why, minutes):
  why = " ".join(str(why or (step if isinstance(step, str) else step.__name__)).split())
  at, busy = ", ".join(paths), (await _program("alone", who=me.name, paths=[*paths], why=why, minutes=WRAP + minutes)).get("busy")
  if busy: raise Refused(f"{busy}. Begin yours after it")
  talks, whom, held, end = await _with("agents"), [], [], "It was stopped"
  try:
    has = (await _program("open", who=me.name, paths=[*paths])).get("open", {})
    near = lambda name: any(_under(own, top) or _under(top, own) or top == "." for own in (_named(name) or {}).get("owns", []) for top in paths)
    here = {one["name"]: one for one in await talks.agents() if one["name"] != me.name}
    whom, said = [name for name, one in here.items() if name in has or near(name) and one.get("asks")], {}
    async def wraps(name):
      text = f"I do a step alone at {at}: {why}\nEnd what you have open there{': ' * (name in has)}{', '.join(has.get(name, []))}. Land what holds, and take the rest back or keep it in a draft. End each program and command of yours that writes there too, since a pause stops none. Then answer with ready=True. ready=False with why stops my step, so give it only when it must not be done now. What is not ended in {WRAP} minutes goes along as it stands. After your answer change nothing there until you read how it ended: you sleep until then, {minutes} minutes at most."
      with contextlib.suppress(Refused, TimeoutError): said[name] = await asyncio.wait_for(ask({"ready": bool, "why": str}, text, name), 60 * WRAP)
    await asyncio.gather(*map(wraps, whom))
    if no := [f"{name}: {one['why']}" for name, one in said.items() if not one["ready"]]: raise Refused("it did not begin, since not all are ready:\n" + "\n".join(no))
    late = [name for name in whom if name not in said]
    now = {one["name"]: one for one in await talks.agents()} if late else {}
    held = [name for name in whom if here[name].get("by") and not (name in late and _waits_whole(now.get(name, {})))]  # the first agent is paused by a person alone
    await asyncio.gather(*[talks.pause(name, why, minutes) for name in held], return_exceptions=True)
    if left := (await _program("open", who=me.name, paths=[*paths])).get("open", {}): to_inbox("team", "Still open there as your step began, so it went along: " + "; ".join(f"{name}: {', '.join(those)}" for name, those in left.items()))
    out = await (bash(step, timeout=60 * minutes) if isinstance(step, str) else asyncio.wait_for(step(), 60 * minutes))
    end = f"It is done\n{shorten(str(out or ''), 1500)}".strip()
    return out
  except Exception as x: end = f"It failed, so look at what stands there: {shorten(str(x) or type(x).__name__, 1500)}"; raise
  finally:
    for name in whom: say(f"My step at {at}: {why}\n{end}\nGo on. A file there can have changed, so read it again before you write it.", name)
    await asyncio.gather(*[talks.resume(name) for name in held], _program("alone", who=me.name, done=True), return_exceptions=True)

def _waits_whole(one):
  """Whether all that an agent owes waits for one question, as while somebody paused it. That pause is his who made it, so it is neither made nor ended here."""
  each = [{*ask["waits"]} for ask in one.get("asks", {}).values()]
  return any(name[:3] == "ask" for name in set.intersection(*each)) if each else False

_PLACE = "TEAM_WHO="  # what gives a command its place is no command that waits for one, whatever `heavy` finds in it

@on("call")
def _watches(kind, *words):
  """An edit is timed, and a heavy command waits for a place, so no agent has to remember either."""
  if kind == "write" and (path := words[0].removeprefix("./")) not in _edits: _edits[path] = loop().time(); start(_meets, path)
  if kind != "bash" or words[0].startswith(_PLACE) or not settings["heavy"] or not re.search(settings["heavy"], words[0]): return
  a = next((a for a in calls.values() if a.what == (kind, words) and not hasattr(a, "teamed")), None)
  if not a: return
  command, stdin, timeout, cwd, *rest = words
  away = settings["elsewhere"] if not stdin and settings["elsewhere_for"] and re.search(settings["elsewhere_for"], command) else ""  # what reads words given to it stays here
  b = a.space.run(call, "bash", f"{_PLACE}{_shlex.quote(me.name)} python3 -B {_shlex.quote(settings['folder'] + '/team.py')} heavy {timeout} {settings['places']}", json.dumps({"command": command, "stdin": stdin} | ({"there": away} if away else {}) | ({"disk": settings["disk"]} if settings["disk"] else {})), timeout + 7200, cwd, *rest)
  a.teamed, b.kit, b.command = True, a.kit, command  # what a wait is named by. Its `what` stays, since the guard walls the call that it finds by that
  del calls[a.id]; send("stop", a.id)
  b.add_done_callback(lambda _: a.done() or (a.cancel() if b.cancelled() else finish(a, *_gave(b))))
  def cancel(msg=None): b.cancel(msg); return Call.cancel(a, msg)
  a.cancel = cancel

@on("untaken")
async def _repairs(path, why):
  """A text that furb refused wakes its expert alone, with the whole fault. A person reads what is not in use and who repairs it. One of nobody asks the first agent, who hears this."""
  own = path.rpartition("/.build/")[2] if "/.build/" in path else path.removeprefix(me.cwd.rstrip("/") + "/")
  who = await _expert(own) if _owner(own) else me.name
  told_ = f"{path} is not taken, and the text before it runs on, so what changed there is not in use. Repair it, and see it run:\n{why}"
  if who == me.name: to_inbox("untaken", told_); asks["room"].unread = True
  else: say(told_, who)
  say(f"The last change of {own} has a fault and is not in use. The version before it runs on, and {who} repairs it.", "@people")

STOOD = 3600  # seconds of work that end nothing before their cause is sought

def _work():
  """Since when this expert ended nothing, while he worked. A copy begins its own."""
  if getattr(me, "work", {}).get("of") != me.name: me.work = {"of": me.name, "at": None, "owed": [], "looked": None}
  return me.work

def _ends():
  now = _work()
  now["at"] = loop().time()
  if now["looked"]: now["looked"]["ended"] += 1

@on("call")
def _lands(kind, *words):
  """A landing that he runs as a command of his own ends something too, as land() does."""
  if kind != "bash" or not settings["land"] or settings["land"] not in words[0]: return
  a = next((a for a in calls.values() if a.what == (kind, words) and a.kit != __name__ and not hasattr(a, "lands")), None)
  if not a: return
  made, a.lands = a.made, True
  def ends(got):
    if got[0] == 0: _ends()
    return made(got) if made else got
  a.made = ends

@on("done", "rest")
async def _stands(id="", *_):
  """An expert who worked for an hour with no landing and no answer seeks the cause at once and changes it. A person reads both. What came of the change only he reads: to a person its numbers say nothing. No timer runs, so who rests is asked nothing."""
  now, a, at = _work(), names.get(id), loop().time()
  if not _me() or id and id[:5] != "reply": return
  owed = [p.id for p in asks.values() if p.id != "room" and p.asker != me.name]
  if {*now["owed"]} - {*owed}: _ends()
  now["owed"], looked, over = owed, now["looked"], not id and not owed
  if looked and (at - looked["at"] >= STOOD or over and looked["ended"]):
    now["looked"] = None
    to_inbox("your change", f"{looked['changed']} In the {(at - looked['at']) / 60:.0f} minutes after it you ended {looked['ended']} of your landings and answers, and none in the {looked['stood']} minutes before it.")
  if over: now["at"] = None
  if not isinstance(a, Call): return
  if now["at"] is None: now["at"] = a.since
  if at - a.since > 600: now["at"] += at - a.since  # a reply that long waited for a limit or a pause
  if at - now["at"] < STOOD or any(a.what[0] == "ask" and a.what[1][0] == me.name and a.kit in kits for a in calls.values()): return
  stood = round((at - now["at"]) / 60)
  try: got = await ask({"cause": str, "changed": str}, f"You worked for {stood} minutes and ended nothing: no landing and no answer. {f'What you changed for it before did not help: ' + looked['changed'] + ' ' if looked else ''}Look now at what holds you, by what your past shows: too much in one piece, a wait for a place or for somebody, a check that is red for another reason, a way that does not work. "
    "Then change that cause before you go on: land the part that holds, give a piece to who can take it, repair the tool, or take the other way. Answer with the cause and with what you changed, one plain sentence each, for a person who knows nothing of your work.")
  except Refused: return  # who stopped it knows
  finally: _work()["at"] = loop().time()
  _work()["looked"] = {"at": loop().time(), "stood": stood, "ended": 0, "changed": got["changed"]}
  say(f"{me.name} worked for {stood} minutes and ended nothing. Why: {got['cause']} What is changed: {got['changed']}", "@people")

AIR, AGAIN = 5, 30  # minutes of rest before an expert looks for his next work, and between two looks that found nothing new

def _rests():
  """Whether nobody waits for this agent and nothing runs for it, also no plan of a person who said that nothing may be done yet."""
  room = asks["room"]
  return not (room.unread or inbox and room.words or room.live(running) or room.live(calls)) and getattr(me, "plan", None) not in calls.values()

@on("rest", "kit", "created", "set")
def _is_free(*_):
  if settings["next"] and _me(): _looks_in(AIR)

def _looks_in(minutes):
  """One timer for each agent: the newest counts."""
  _own["due"] = due = _own.get("due", 0) + 1
  loop().call_later(60 * minutes, lambda: start(_takes_next, due))

async def _open_work():
  """The open work of this part, as the command of the project lists it: a line for each, with those below it that are indented. One that names a path of another expert first is his."""
  try: said = await bash("; ".join(settings["next"].replace("{part}", _shlex.quote(part)) for part in (_named(me.name) or {}).get("owns", [])), timeout=120, ok=None)
  except Refused: return []
  whose = lambda row: next((own["name"] for word in re.findall(r"[\w./-]+", row) if (own := _owner(word))), _me())
  return [row for row in dict.fromkeys(re.findall(r"^\S.*(?:\n[ \t]+\S.*)*", said, re.M)) if whose(row.split("\n")[0]) == _me()] if not said.code else []

def _same(row):
  """What a line is about, whatever its last run said."""
  return " ".join(re.findall(r"\w+", row.split("\n")[0]))

async def _takes_next(due):
  """An expert with nothing left takes the next work of his part by himself. What he said that he cannot do now wakes him again only once other lines stand there."""
  if _own.get("due") != due or not _rests() or (await _living(_me()))[:1] != [me.name]: return
  rows, left = await _open_work(), _own.get("left", [])
  new = [row for row in rows if _same(row) not in left]
  if _own.get("due") != due or not _rests(): return
  if not new: return _looks_in(AGAIN)
  try: await ask(str, "Nobody waits for you, so take the next work of your part yourself: nobody hands it out, and you ask nobody for leave. What stands open there, the most wanted first:\n" + "\n".join(new[:20]) + f"\nand {len(new) - 20} more, which come after these" * (len(new) > 20) + "\nTake the first that can be done now, do the whole of it, land it, and go on with the next. Answer once none is left that you can bring further, with one line for each that stays and what it waits for.")
  except Refused: pass  # he was stopped, so the same lines wake him no more
  _own["left"] = [_same(row) for row in rows if _same(row) in left or row in new[:20]]
  _looks_in(AIR)

@on("kit", "created", "set")
def _stays(*_):
  """An expert stays where people see him, also after his answer. kits/agents loads first, so on a copy this comes after its word."""
  if _me(): me.kept = True

_did = set()  # a change of the settings comes as several events, and each living expert is renamed once
@on("kit", "created", "set")
async def _renames(*_):
  """The first agent gives each living expert his new name, also one that rests and hears of no setting. Who begins with an old name by then is found by expert()."""
  if "by" in getattr(me, "given", {}) or not any(one.get("was") for one in settings["experts"]): return
  for one in await (await _with("agents")).agents():
    if (name := one["name"]) not in _did and _now(name) != name: _did.add(name); await _renamed(name)

_own.setdefault("name", me.name)
@on("created")
def _born(name, *_): _own["name"] = name  # a copy came with that of its source
@on("named")
async def _keeps(new, *_):
  """What the program of this kit keeps by the old name counts for the new one."""
  old, _own["name"] = _own["name"], new
  if old != new: await _program("named", old=old, new=new)

@on("look", "set")
async def _tells(*_):
  """Who you are here and who knows what, told again when a compaction took it."""
  if not settings["experts"] or getattr(me, "given", {}).get("bare"): return  # who begins bare knows only what he is told
  one = _named(me.name)
  pace_ = dict(await files([".git/team/pace.txt"], before_reply=2)).get(".git/team/pace.txt", "")
  now = (f"You are {me.name}, the expert of {', '.join(one.get('owns', []))}: what changes there is yours to decide, to test and to keep good." if one else "You own no part here. Give each thing to its expert.") + f"\nExperts: {_table()}"
  inbox[:] = [t for t in inbox if t[0] != "team" or "\nExperts: " not in t[1]]  # several changes of the settings are read as one
  if not any(now in t[1] for t in history + inbox): to_inbox("team", "\n".join([now, pace_] if pace_ else [now]))
