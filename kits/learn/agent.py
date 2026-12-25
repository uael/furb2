"""learn: before your past shrinks you are asked what it taught the next agent, and what cost you the most."""

# What follows is in no text that you read at your start. await read("furb://kits/learn/agent.py", span()) shows it.
COMMANDS = {"learn": "", "review_efficiency": "", "trend": "See whether the work gets better. Rounds until a thing is taken, how often it came back, repairs, and what each commit cost the agent", "step_back": "/review_efficiency", "improve_work": "Improve how the work is done. An agent finds why things take many tries, changes what causes it, and goes on by itself each day"}
WORDS = {"improve_work": {"goal": ""}}
import json as _json, shlex as _shlex

async def trend() -> str:
  """Whether the work here gets better, in four numbers for each day or week: the rounds until a person takes a thing, how often he came back to one, how many commits a fix had to follow soon, and the minutes until then. Below it whether you do from one compaction to the next: the tokens and the minutes of each commit, and what you changed in how you work."""
  return await _look()

async def _look(*words):
  """What look.py says: all of it, or one of the four numbers over the last hours, as `repaired 48`."""
  rows = kits["wishes"]._all() if "wishes" in kits else []
  if "tasks" in kits: rows = rows + await kits["tasks"]._load()
  things = [[r.get("ended", r.get("changed")), r["rounds"], r.get("again", 0)] for r in rows if r.get("state") == "done" and "rounds" in r]  # one from before those kits counted has none
  return (await bash(f"python3 -B {_shlex.quote(settings['folder'] + '/look.py')} \"$TMPDIR/../log\" {_shlex.join(words)}", _json.dumps(things), timeout=240)).strip()

async def learn() -> str:
  """Ask yourself what the work taught since the last time that stands in no text yet, and write it there. It starts by itself before your past shrinks."""
  return f"It wrote into {', '.join(got)}." if (got := await _learns()) else "It found nothing new that is worth a line."

async def _learns(ends=False):
  name, row, own, since = settings["skill"], loop().row, kits.get("skills"), getattr(me, "learned", 0)
  has = bool(name and own and name in await own.listed())
  brings = has and name not in own._on()
  if brings: await own.skill(name)
  try: got = await _asks(_teaches(name * has, since, row, ends))
  finally:
    if brings and name in own._on(): own._let_go(name)  # it is for this question, so the past that comes does not hold it
  me.untaught = {}
  me.learned = row  # a question that failed or that somebody stopped leaves its span to the next one
  return got

async def review_efficiency() -> str:
  """Ask yourself which step cost the most since the last time, and change what makes it cheaper. The question before a compaction holds it too, so it starts by itself only after an hour of work with none, or as settings say."""
  changed = await _asks(f"Step back. {_cost()}Look first whether it is there already or another agent just made it. Make one change, small enough for a few replies, and let one run show that it helps. Write no report and no plan. "
    "Answer with the paths or names that you changed, or at once with [] when no change would pay for itself.")
  return f"It changed {', '.join(changed)}." if changed else "It found no change that would pay for itself."

async def improve_work(goal="") -> str:
  """Let one agent stand back from the work, find why things take many tries or long, and change the instructions, tools and agents that make it so. It answers with the causes and what it changed, and measures again each day. goal is what must get better, in the words of who wants it. Begin it when several agents work and things come back, and not for one small task."""
  own = kits.get("agents")
  if not own: raise Refused("it needs the kit agents: await kit('agents')")
  if any(one["name"] == IMPROVER for one in await own.agents()): name = IMPROVER
  else: name = await own.start_agent(IMPROVER, first_programs=["me.kept = True", "await skill('improve-work')"])
  a = ask(str, f"Improve how the work is done here{': ' * bool(goal)}{goal or ', and not the work itself'}. Go by the skill improve-work. {me.name} asked, and others work on meanwhile. Your first changes stand today. "
    "Answer in at most 150 words, for somebody who read nothing of this: the causes that cost the most with their numbers, what you changed for each, and when you look again. Then stay, and go on by yourself.", name)
  return await a if getattr(asking.get(), "who", "") else f"{name} works on it, and {a.id} brings its answer"  # what comes of a command of a person wakes nobody, so that one stays open
IMPROVER = "improver"

async def _asks(question):
  """Both questions name what took the longest since the last one, whichever that was."""
  took = {what: (len(each), sum(each)) for what, each in _steps()["took"].items() if what != "reply"}
  try: changed = await ask(list[str], question)
  finally: me.steps = {}  # what this took is no part of the next one
  me.stepped = {"of": me.name, "took": took if changed else {}}
  return changed

def _had():
  """The skills and agents files that this agent had read."""
  return ", ".join(dict.fromkeys(name for name, _ in history if name[:6] == "skill " and name != f"skill {settings['skill']}" or name.endswith(("AGENTS.md", "CLAUDE.md", ".local.md")) and name[:5] != "from "))

def _teaches(skill, since, row, ends=False):
  how = f"The skill {skill} is in front of you and says how. " * bool(skill)
  mark = f"A line `captured until` names {me.name}/{row}. " * bool(skill and "captured until" in _known(f"skill {skill}"))
  had = f"First ask the texts that you had: {had}. Which line was wrong or sent you wrong? What was there for nothing, and what brought it? What did you need and not find? Change these lines. " if (had := _had()) else ""
  # window.py and look.py know its first sentence
  return (f"{'You are ended' if ends else 'Your context is compacted'} after this. Write down what your work taught. A bound of your task holds here too: when it lets you change no text, answer []. {how}{had}"
    "Then take what a person said or corrected, a cause that was hard to find and a way that failed, and look for the line that comes nearest. Say it there, better than before. Add a line only when none comes near, and to a full text only when one leaves. "
    "Write no incident, date or number that decides nothing. "
    f"What is new since the last time stands after row {since} of agent://{me.name}. {mark}"
    "A point goes to the lowest place that all who need it load: a check or a refusal, the AGENTS.md of the folder, the skill of the task. What is private or under way goes to the AGENTS.local.md beside, and only what helps without this project goes to ~/.agents. "
    f"Others write there too, so read a file right before you change it. Commit nothing for these lines alone: they go with {'the next change of who ends you' if ends else 'your next change'}. "
    f"{_cost() * (not ends and _steps()['replies'] >= FEW and bool(settings['minutes']))}"
    "Answer with the paths that you changed, or with [], which is a good answer when all of it stands already.")

FEW = 5  # replies that show no cost which comes again, and in which a person has his answer

def _steps():
  """What this agent did since it last stepped back. A copy begins its own, since its source is asked about what they share."""
  if getattr(me, "steps", {}).get("of") != me.name: me.steps = {"of": me.name, "at": loop().time(), "replies": 0, "spoke": 0, "took": {}}
  return me.steps

def _helped():
  """What the change of the last question did to the command that had cost the most."""
  last, took = getattr(me, "stepped", {}), _steps()["took"]
  if me.name != last.get("of") or not last["took"]: return ""
  what, (times, seconds) = max(last["took"].items(), key=lambda one: one[1][1])
  return f"Before your last change {what} took {seconds:.0f} s in {times} times, and since then {sum(took.get(what, ())):.0f} s in {len(took.get(what, ()))}: mend what you changed for it, or take it back, when it did not help. "

def _cost():
  now, most = _steps(), sorted([one for one in _steps()["took"].items() if sum(one[1]) >= 60], key=lambda one: -sum(one[1]))[:3]
  if not most: return ""
  told = "; ".join(f"{len(took)} times {what}, {sum(took):.0f} s in all" for what, took in most)
  return (f"{_helped()}In the last {(loop().time() - now['at']) / 60:.0f} minutes these took the longest: {told}. "
    "Which step cost you the most, in seconds, tokens or tries, by what your past shows? Change now what makes it cheaper from here on, when that pays for itself: a def, a tool, a kit, a skill or a text that you may change. ")

@on("compact")
def _before(): return _learns()

@on("call")
def _counts(kind, *_):
  counts = kind == "reply" and any(a.what[0] == "reply" and a.by for a in calls.values())  # not what a kit asks for itself
  _steps()["replies"] += counts
  me.untaught = {"of": me.name, "replies": _untaught() + counts}

def _untaught():
  """The replies of this agent since it last wrote what it learned. A copy begins its own count."""
  one = getattr(me, "untaught", {})
  return one["replies"] if one.get("of") == me.name else 0

_ENDS = {}  # who is asked now what it learned, before it ends
@on("call")
def _ending(kind, name="", line=None, *_):
  """An agent that is ended is asked first what its work taught. Who ends it once more ends it at once."""
  if kind != "talk" or (line or {}).get("end") != "keep" or name == me.name: return
  if name in _ENDS: return _ENDS.pop(name)
  a = next((a for a in reversed([*calls.values()]) if a.what == (kind, (name, line))), None)
  if not a or getattr(a, "asked", False): return
  del calls[a.id]  # a call that is stopped in the step that made it never began
  send("stop", a.id)
  _ENDS[name] = a
  return _lets(a, name, line)

async def _lets(a, name, line):
  who, b = getattr(a.by, "who", "") or "", a.space.run(ask, list[str], "You are ended after this. Answer with the paths where you wrote what you learned, or at once with [].", name, ["answer(await kits['learn']._learns(True) if 'learn' in kits else [])"])  # whose end this ask awaits
  b.kit = a.kit
  try:
    if who[:1] == "@" and not (await asyncio.wait([b], timeout=3))[0]: a.space.run(send, "say", who, a.by.id, f"{name} first writes down what it learned. The same command once more ends it at once")
    paths = await asyncio.wait_for(b, 900)
  except (Refused, TimeoutError): paths = []  # it has ended, or no model answers it
  if _ENDS.get(name) is not a: return a.done() or finish(a, True)  # somebody ended it at once
  if paths and (made := a.made): a.made = lambda got: f"{end}. It wrote what it learned into {', '.join(paths)}" if isinstance(end := made(got), str) else end  # a person and an agent read it with the end
  if paths: to_inbox(f"from {name}", f"It wrote what it learned into {', '.join(paths)}. Nobody else commits that, so it goes with your next change")
  c = a.space.run(call, *a.what[:1], *a.what[1])
  c.kit, c.asked, _ = a.kit, True, _ENDS.pop(name)
  c.add_done_callback(lambda _: a.done() or (a.cancel() if c.cancelled() else finish(a, None, f"{c.exception()}") if c.exception() else finish(a, c.result())))

@on("ask")
def _leaves(id, answer_type="", text="", *_):
  """The last thing that this agent does: all else of it stops, also a reply under way, and the first program of this ask writes down what it learned. One that did little, judges alone or is paused has nothing to write."""
  if text[:26] != "You are ended after this. " or id not in asks or asks[id].asker == me.name: return
  if _untaught() < FEW or getattr(me, "given", {}).get("bare") or (held := getattr(me, "paused", None)) and not held.done(): return answer([], id)
  for one in [*asks]:
    if one != id: stop(one)

@on("message")
def _spoke(who, to, *_):
  if who[0] == "@" and to != "@people": _steps()["spoke"] = _steps()["replies"]

@on("done", "rest")
async def _due(id="", value=None, error=None):
  """No timer runs: only work that ends brings the question, so an agent at rest, or off for a night, is asked nothing. While it works, a person who just spoke comes first. At rest he has his answer."""
  now, a = _steps(), names.get(id)  # the end of a question is no work, and _steps() still holds what came before it
  if isinstance(a, Call) and a.what[0] in ("bash", "reply") and a.kit not in kits:  # a wait that a kit makes is none that its agent can change
    now["took"].setdefault(a.what[0] if a.what[0] == "reply" else f"`{' '.join(getattr(a, 'command', a.what[1][0]).split())[:80]}`", []).append(loop().time() - a.since)
  if error or id.startswith("ask") or id.startswith("reply") and not a or not settings["minutes"] or loop().time() - now["at"] < 60 * settings["minutes"] or now["replies"] - (now["spoke"] if id else 0) < FEW: return
  if any(a.what[0] == "ask" and a.what[1][0] == me.name and a.kit in kits for a in calls.values()): return  # one question of a kit at a time, also of the one that shrinks the past
  try: await review_efficiency()
  except Refused: pass  # who stopped it knows
