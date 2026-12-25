"""What the past taught is asked while it is whole, once for each compaction, and no fault there keeps the past from shrinking. What cost the most is asked after each stretch of work, and never of an agent that did none."""
import json, os, pathlib, re, sqlite3, subprocess, sys, tempfile, time, types
TELLS = {"improve_work"}  # a person waits for the answer of the one who improves, and a program goes on
PLANTS = [
  ("a second one begins to improve the same work", 'if any(one["name"] == IMPROVER for one in await own.agents()): name = IMPROVER', "if False: pass"),
  ("who improves the work ends once he answered", '"me.kept = True", ', ""),
  ("a person who asked for it hears nothing", 'return await a if getattr(asking.get(), "who", "") else', "return"),
  ("a thing that nobody counted has one round", ' and "rounds" in r]', "]"),
  ("what is still open counts as taken", 'if r.get("state") == "done" and "rounds" in r', 'if "rounds" in r'),
  ("what stands on the list of tasks is not counted", 'if "tasks" in kits: rows', "if 0: rows"),
  ("the skill that says how is not brought", "  if brings: await own.skill(name)\n", ""),
  ("the skill that says how stays after the question", "    if brings and name in own._on(): own._let_go(name)", "    if False: own._let_go(name)"),
  ("a skill that was on before the question goes with it", "has and name not in own._on()\n", "has\n"),
  ("what is asked before a past shrinks names no cost", "{_cost() * (not ends and _steps()['replies'] >= FEW and bool(settings['minutes']))}", ""),
  ("a step of some seconds is named as one that costs", " if sum(one[1]) >= 60", ""),
  ("the wait that a kit makes counts as a step", " and a.kit not in kits:", ":"),
  ("a question that somebody stopped counts as answered", "  me.learned = row  #", "  pass  #"),
  ("nobody asks about the texts that the agent had", "{how}{had}", "{how}"),
  ("the skill that says how is asked about as one that it had", """ and name != f"skill {settings['skill']}\"""", ""),
  ("what the past taught before is asked again", "getattr(me, \"learned\", 0)", "0"),
  ("a past shrinks before it is asked what it taught", '@on("compact")\n', ""),
  ("work goes on and nobody steps back", '@on("done", "rest")', '@on("rest")'),
  ("a question comes while one is open", "a.kit in kits for a in", "False for a in"),
  ("what the question itself took brings the next one", "  finally: me.steps = {}", "  finally: pass"),
  ("a night with no work brings a question", "< FEW: return", "< 1: return"),
  ("a person who waits comes after a question", '(now["spoke"] if id else 0)', "0"),
  ("short talks bring no question for ever", '(now["spoke"] if id else 0)', 'now["spoke"]'),
  ("a copy is asked about the work of its source", '.get("of") != me.name', '.get("of") is None'),
  ("0 minutes ask all the time", 'not settings["minutes"] or ', ""),
  ("a model that fails is asked one thing more", "  if error or id", "  if id"),
  ("the end of a question brings the next one", ' or id.startswith("ask")', ""),
  ("a past that is kept in the cache counts as work", ' or id.startswith("reply") and not a', ""),
  ("an agent ends before it is asked what it learned", "  send(\"stop\", a.id)\n  _ENDS[name] = a\n", "  return\n"),
  ("who ends it again waits too", "  if name in _ENDS: return _ENDS.pop(name)\n", ""),
  ("an agent that did nothing is asked what it learned", "if _untaught() < FEW or", "if"),
  ("what an agent did goes on while it learns", "    if one != id: stop(one)", "    pass"),
  ("who ends a paused agent waits in vain", " or (held := getattr(me, \"paused\", None)) and not held.done(): return answer([], id)", ": return answer([], id)"),
  ("nobody hears where an agent that ended wrote", "  if paths: to_inbox(", "  if False: to_inbox("),
  ("nobody hears whether the last change helped", "  me.stepped = {", "  me.other = {"),
  ("the question names no cost", ".append(loop().time() - a.since)", ""),
]

def before(texts, Walk):
  """Past its limit an agent is asked what it learned, and then what stays, also when the first question fails, and in a copy that begins between the two."""
  for ends in [["AGENTS.md"], None], [None, "ada stopped it"], None:
    w = Walk(texts, ["compact", "learn"]); w.step("ask", "ask9", "int", "work", [])
    asked = lambda: [(name, a[2][1]) for name, a in w.open.items() if a[0] == "ask"]
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", 400_000, {"window": 1_000_000, "keeps": 300}])
    w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "x"])
    if [answer_type for _, answer_type in asked()] != ["list[str]"]: return f"at the limit there is asked {asked()}"
    known = re.search(r're\.match\(r"(.+?)", said\)', pathlib.Path("kits/learn/window.py").read_text())[1]
    if not re.match(known, said := next(a[2][2] for a in w.open.values() if a[0] == "ask")): return f"the window does not know its own question, so it stands there as any other: {said[:80]}"
    if ends: w.give(asked()[0][0], *ends)
    else: w.copy(); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["pass", 400_000, {"window": 1_000_000, "keeps": 300}])
    want = "{'keep': list[str], 'know': str}" if ends else "list[str]"
    if [answer_type for _, answer_type in asked()] != [want]: return f"after it learned with {ends} there is asked {asked()} and not {want}"

def taught(texts, Walk):
  """The skill of the person is there whole for the question, and gone after the compaction, but not when it was on already. A question that was stopped leaves its span to the next one."""
  skill = "---\nname: learn\ndescription: Use when asked to learn.\n---\nhow he wants it"
  for on in False, True:
    w = Walk(texts, []); w.disk["~/.agents/skills/learn/SKILL.md"] = skill
    def settle(stop=lambda a: False):
      while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply" and not stop(a)), None): w.give(found[0], "" if found[1][0] == "config" else w.good(found[1][0], found[1][2]))
    for kit in "compact", "learn", "skills":
      w.kits[kit] = [kit, texts[kit], {"folder": "/kits", "limit": 250_000, "limits": [], "keep": 50_000, "rest": 0, "start": 80_000, "skill": "learn", "minutes": 0}]; w.on.add(kit); w.step("kit", *w.kits[kit]); settle()
    w.step("ask", "ask9", "int", "work", []); settle()
    asks = lambda a: a[0] == "ask"
    give = lambda code, used=100: (w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, used, {"window": 1_000_000, "keeps": 300}]), settle(asks))
    if on: give("await skill('learn')")
    sinces = []
    for turn, end in enumerate(([], None, [])):
      give("await bash('x')", 400_000 * (turn + 1))
      [(name, (_, _, words))] = [(n, a) for n, a in w.open.items() if asks(a) and a[2][0] != "@people"]  # a kit can keep a state open, as which skills are on
      if sum(t[1].count("how he wants it") for t in w.furb.history + w.furb.inbox) != 1 or "The skill learn is in front of you" not in words[2]: return f"it is asked {words[2][:300]} and reads the skill {sum(t[1].count('how he wants it') for t in w.furb.history + w.furb.inbox)} times"
      since = int(words[2].partition("after row ")[2].split(" ")[0])
      if turn and (since == 0 or turn == 2 and since != sinces[-1]): return f"question {turn} is about what came after row {since}, and those before said {sinces}"
      sinces.append(since)
      w.give(name, end, None if end is not None else "ada stopped it"); settle(asks)
      [name] = [n for n, a in w.open.items() if asks(a) and a[2][0] != "@people"]
      w.give(name, {"keep": [], "know": "in short"} | ({"skills_off": []} if on else {})); settle(asks)
      w.say("ask9"); settle(asks); give("pass"); give("await bash('y')")
      if any("how he wants it" in t[1] for t in w.furb.history + w.furb.inbox) != on: return f"after the compaction the skill {'is gone, and it was on' if on else 'still stands'}"

def spends(texts, Walk):
  """What an agent waited for with nothing else to do counts, and what ran beside a reply does not. A command that another program holds as JSON has its own name."""
  code = pathlib.Path((lambda: 0).__code__.co_filename).with_name("skills").joinpath("improve-work/logs.py").read_text(); counts = code.partition("_SPENDS = r'''")[2].rpartition("'''")[0]
  began, held = time.time() - 3000, json.dumps(["bash", "ask1", "python3 -B team.py heavy 9 3", json.dumps({"command": "cd /a/b && python3 x/window.py side"})])
  rows = [row for n in range(9) for row in ((2 * n + 1, began + 20 * n, "reply", None, ""), (2 * n + 2, began + 20 * n + 10, "done", f"done reply{2 * n + 1}", '["done","reply",[]]'))]
  rows += [(19, began + 170, "bash", None, held), (20, began + 171, "bash", None, '["bash", null, "of a kit"]'), (21, began + 770, "done", "done bash19", '["done","bash19",[124,""],null]'), (22, began + 770, "reply", None, ""), (23, began + 780, "bash", None, '["bash", "ask1", "cargo build -q"]'), (24, began + 800, "done", "done bash23", '["done","bash23",[0,""],null]'), (25, began + 900, "done", "done reply22", "")]
  with tempfile.TemporaryDirectory() as room:
    pathlib.Path(room, "main/tmp").mkdir(parents=True); db = sqlite3.connect(f"{room}/main/log")
    db.executescript("create table log(row, at, kind, key, said); create view entry as select * from log"); db.executemany("insert into log values (?, ?, ?, ?, ?)", rows); db.commit(); db.close()
    got = subprocess.run([sys.executable, "-", "1"], input=counts, text=True, capture_output=True, env={**os.environ, "TMPDIR": f"{room}/main/tmp"})
  if got.returncode or "1 agents with 8 replies" not in got.stdout or "0.1 h a model worked, 0.2 h they waited" not in got.stdout: return f"an agent that waited ten minutes: {got.stdout or got.stderr}"
  if not re.search(r"0\.2 h +1 +600 s +1  window\.py\n\nBy", got.stdout): return f"what it waited for is told as {got.stdout}"

def placed(texts, Walk):
  """The question names the rules and the skills that the agent had read, and none that it never read, nor the skill that says how."""
  w = Walk(texts, []); w.disk |= {"~/.agents/AGENTS.md": "of the person", "~/.agents/skills/own/SKILL.md": "---\nname: own\ndescription: d\n---\nhow", ".agents/skills/ours/SKILL.md": "---\nname: ours\ndescription: d\n---\nours", ".agents/skills/shut/SKILL.md": "---\nname: shut\ndescription: d\n---\nshut", "./AGENTS.md": "at the top", "lib/x/AGENTS.md": "of x"}
  def settle():
    while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None): w.give(found[0], "" if found[1][0] == "config" else w.good(found[1][0], found[1][2]))
  for kit in "learn", "memory", "skills": w.kits[kit] = [kit, texts[kit], {"folder": "/kits", "skill": "own" if kit == "learn" else "", "minutes": 0, "without": []}]; w.on.add(kit); w.step("kit", *w.kits[kit]); settle()
  w.now += 1.1; w.step("tick"); settle()
  w.step("ask", "ask9", "int", "work", []); settle()
  for code in "await skill('ours')\nawait skill('own')", "await learn()": w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100]); settle()
  [words] = [a[2][2] for a in w.open.values() if a[0] == "ask" and a[2][0] != "@people"]
  names = words.partition("texts that you had: ")[2].partition(". Which line")[0].split(", ")
  if not {*names} >= {"skill ours", "./AGENTS.md"} or {"skill own", "skill shut", "lib/x/AGENTS.md"} & {*names}: return f"of the texts that it had it names {names}"
  if not all(one in words for one in ("lowest place", "AGENTS.local.md", "helps without this project goes to ~/.agents", "[]")): return f"it says {words}"

def worker(texts, Walk, **settings):
  """An agent with this kit, and work(n): n replies, each with a command of 100 seconds, until a question comes. It gives the minutes of all that work."""
  w = Walk(texts, []); w.kits["learn"] = ["learn", texts["learn"], {"skill": "", "minutes": 15, **settings}]; w.step("kit", *w.kits["learn"])
  w.first = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None)
  def work(n, end=""):
    for _ in range(n):
      if w.first("ask"): break
      w.give(w.first("reply"), ["await bash('build')" + end, 100]); w.now += 100; w.give(w.first("bash"), [0, f"after {w.now} s"])
    return w.now / 60
  w.work = work
  return w

def steps(texts, Walk):
  """Work of an hour: a question after 15 minutes with what took the longest, none while it is open, the next one 15 minutes after its end, and no timer in between."""
  w = worker(texts, Walk); w.step("ask", "ask9", "int", "work", [])
  w.give(w.first("reply"), ["await bash('look')", 100]); w.now += 5; w.give(w.first("bash"), [0, "seen"])
  if not 15 <= w.work(20) < 17: return f"the first question comes after {w.now / 60:.1f} minutes"
  if w.clock is not None: return "a timer runs"
  if "9 times `build`, 900 s in all" not in w.open[w.first("ask")][2][2]: return f"the question is {w.open[w.first('ask')][2]}"
  if "`look`" in w.open[w.first("ask")][2][2]: return "a step of 5 seconds is named as one that costs"
  for _ in range(12): w.give(w.first("reply"), ["a = bash('heavy'); a.command = 'build'; await a", 100]); w.now += 100; w.give(w.first("bash"), [0, f"after {w.now} s"])
  if (n := sum(a[0] == "ask" for a in w.open.values())) != 1: return f"{n} questions are open at once"
  w.give(w.first("ask"), ["a def"]); ended = w.now / 60
  if not 15 <= w.work(20) - ended < 17: return f"the next question comes after {w.now / 60 - ended:.1f} minutes"
  if "Before your last change `build` took 900 s in 9 times, and since then 900 s in 9:" not in (told := w.open[w.first("ask")][2][2]): return f"the next question says {told}"
  w.give(w.first("ask"), None, "ada stopped it")
  if any("Traceback" in t[1] for t in w.furb.history + w.furb.inbox): return "a question that a person stops is told as a fault"

def once(texts, Walk):
  """The question before a past shrinks names what took the longest, but no wait that a kit made, and the hour begins anew after it."""
  w = worker(texts, Walk); w.kits["compact"] = ["compact", texts["compact"], {"limit": 250_000, "limits": [], "keep": 50_000, "rest": 0, "start": 80_000}]; w.step("kit", *w.kits["compact"])
  w.kits["waits"] = ["waits", "\"\"\"waits: waits.\"\"\"\n@on('call')\ndef _w(kind, *words):\n  if words[:1] == ('build',): [*names.values()][-1].space.run(bash, 'place')", {}]; w.step("kit", *w.kits["waits"])
  w.step("ask", "ask9", "int", "work", [])
  def work(n, used=100):
    for _ in range(n):
      w.give(w.first("reply"), ["await bash('build')", used]); w.now += 100
      while w.first("bash"): w.give(w.first("bash"), [0, f"after {w.now} s"])
  work(7); work(1, 400_000); told = w.open[w.first("ask")][2][2]
  if "7 times `build`, 700 s in all" not in told or "`place`" in told: return f"before a compaction it is asked {told}"
  w.give(w.first("ask"), ["a def"]); w.give(w.first("ask"), {"keep": [], "know": "in short"}); work(6)
  if w.first("ask"): return f"10 minutes after that question the next one comes: {w.open[w.first('ask')][2][2][:300]}"

def quiet(texts, Walk):
  """No question after a night with no work, for a copy, with 0 minutes, and after a model that failed."""
  w = worker(texts, Walk); w.say(""); w.work(1, "; say('done')"); w.now += 36_000; w.say(""); w.work(1, "; say('again')")
  if w.first("ask"): return "after a night with no work there is a question"
  w = worker(texts, Walk); w.step("ask", "ask9", "int", "work", []); w.work(8); w.copy(); w.step("ask", "ask8", "int", "work", []); w.work(6)
  if w.first("ask"): return "a copy is asked about the work of its source"
  w = worker(texts, Walk, minutes=0); w.step("ask", "ask9", "int", "work", []); w.work(40)
  if w.first("ask"): return "with 0 minutes there is a question"
  w = worker(texts, Walk); w.step("ask", "ask9", "int", "work", []); w.work(8); w.now += 200; w.give(w.first("reply"), None, "needs a person: nobody is signed in")
  if (asked := [a[2][0] for a in w.open.values() if a[0] == "ask"]) != ["@people"]: return f"after a model that failed there is asked {asked}"
  w = worker(texts, Walk); w.kits["claude"] = ["claude", texts["claude"], {"keep": 2}]; w.step("kit", *w.kits["claude"]); w.step("set", "model", "opus", None, None, None)
  w.step("ask", "ask9", "int", "work", []); w.work(8); w.give(w.first("reply"), ["answer(1)", 100, {"keeps": 300}])
  while w.clock is not None and not w.first("reply"): w.tick()
  if not w.first("reply"): return "nobody keeps the past at rest"
  w.give(w.first("reply"), ["", 100, {"keeps": 300}])
  if w.first("ask"): return "an agent at rest is asked to step back, since its past was kept"

def talks(texts, Walk):
  """A person who speaks while the question is due has his answer first, and the question comes at rest, also when all the work is short talks."""
  w = worker(texts, Walk); w.step("ask", "ask9", "int", "work", []); w.work(8); w.say(""); w.work(3)
  if w.first("ask"): return "a person waits and a question comes before his answer"
  if not w.work(20) or not w.first("ask"): return "after his answer no question comes"
  w = worker(texts, Walk)
  for _ in range(12):
    if w.first("ask"): break
    w.say(""); w.work(1, "; say('done')")
  if not 15 <= w.now / 60 < 17: return f"with short talks alone a question comes after {w.now / 60:.1f} minutes, or never"

def ended(texts, Walk):
  """Who ends an agent waits until that wrote down what it learned, and ends it at once by a second word. The agent that ends lets all else go, and one that did little or judges alone writes nothing."""
  def ender():
    w = Walk(texts, ["learn"]); w.furb.me.name = "main"
    w.talks = lambda: [(n, "asked" if a[0] == "ask" else a[2][1]) for n, a in w.open.items() if a[0] in ("ask", "talk")]
    w.step("ask", "ask9", "int", "work", []); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["over = talk('judge', end='keep', made=lambda _: 'judge has ended')", 100])
    return w
  w = ender()
  if [line for _, line in w.talks()] != ["asked"]: return f"to end an agent sends {w.talks()}"
  w.give(w.talks()[0][0], ["lib/AGENTS.md"])
  if [line for _, line in w.talks()] != [{"end": "keep"}] or not any("lib/AGENTS.md" in t[1] for t in w.furb.history + w.furb.inbox): return f"once it learned there is sent {w.talks()}"
  w.give(w.talks()[0][0], True)
  if not (over := w.furb.names["over"]).done() or w.talks(): return "who ended it waits for ever"
  if over.result() != "judge has ended. It wrote what it learned into lib/AGENTS.md": return f"who ended it reads {over.result()!r}"
  for how in (None, "judge has ended"), ([],), "again":
    w = ender()
    if how == "again":
      w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["talk('judge', end='keep')", 100])
      if [line for _, line in w.talks()][1:] != [{"end": "keep"}]: return f"a second word sends {w.talks()}"
      w.give(w.talks()[1][0], True); w.give(w.talks()[0][0], None, "judge has ended")
    else: w.give(w.talks()[0][0], *how); w.give(w.talks()[0][0], True)
    if not w.furb.names["over"].done() or w.talks(): return f"after {how} there is {w.talks()}"
  for did, given, held in (8, {}, False), (2, {}, False), (8, {"bare": True}, False), (8, {}, True):
    w = worker(texts, Walk, minutes=0); w.furb.me.given = given; w.step("ask", "ask9", "int", "work", []); w.work(did)
    if held: w.furb.me.paused = types.SimpleNamespace(done=lambda: False)
    law = w.law; w.law = lambda good, name, *x: name in ("answered", "waits") or law(good, name, *x)  # here an ask and its reply are stopped on purpose
    w.step("ask", "ask98", "list[str]", "You are ended after this. Answer.", ["answer(await kits['learn']._learns(True) if 'learn' in kits else [])"], "main")
    for name in [n for n, a in w.open.items() if a[0] == "first_programs"]: w.give(name, [w.open[name][2][0], 0])
    asked = [a[2][2] for a in w.open.values() if a[0] == "ask"]
    if bool(asked) != (did > 2 and not given and not held): return f"after {did} replies, as {given} and paused {held} it is asked {asked}"
    if asked and (asked[0][:26] != "You are ended after this. " or "ask9" in w.furb.asks): return f"it is asked {asked[0][:80]}, and {[*w.furb.asks]} go on"

def improves(texts, Walk):
  """One agent stays and improves how the work is done, for an agent and for a person, who reads its answer."""
  w = Walk(texts, ["learn"]); w.step("ask", "ask9", "int", "work", []); first = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None)
  w.give(first("reply"), ["""begun = []
class Own:
  async def start_agent(name, first_programs=()): begun.append((name, first_programs)); return name
  async def agents(): return [{"name": name} for name, _ in begun]
kits["agents"] = Own
print(await improve_work("the door sticks each week"))
print(await improve_work())
print("begun", begun)""", 100])
  asked, read = [a[2] for a in w.open.values() if a[0] == "ask"], str(w.furb.history + w.furb.inbox)
  if [one[0] for one in asked] != ["improver"] * 2 or "the door sticks each week" not in asked[0][2] or "skill improve-work" not in asked[0][2]: return f"it is asked {asked}"
  if read.count("await skill(") != 1 or "me.kept = True" not in read or "brings its answer" not in read: return f"it begins as {read[-600:]}"
  w.command("/improve_work the gate too")
  if not (last := [n for n, a in w.open.items() if a[0] == "ask"][2:]): return "a command of a person asks nobody"
  if not (typed := [id for id in w.furb.running if id[:7] == "command"]): return "the command of a person is over before the answer comes, so he reads none"
  w.give(last[0], "The hinge was dry.")
  if typed[0] in w.furb.running or "The hinge was dry." not in str(w.furb.inbox + w.furb.history): return "with the answer the command of a person still runs"

def seeks(texts, Walk):
  """A word is found in each log of the session once, also when a copy has the past of its source, and a log that nobody can read is named."""
  code = pathlib.Path((lambda: 0).__code__.co_filename).with_name("skills").joinpath("improve-work/logs.py").read_text(); finds = re.search(r'_FINDS = r"""(.*?)"""', code, re.S)[1]
  with tempfile.TemporaryDirectory() as room:
    for name, upto, rows in ("main", 0, [(1, "ask", "the red door"), (2, "reply", "red door")]), ("copy", 1, [(1, "ask", "the red door"), (2, "say", "a Red door\nshut")]):
      pathlib.Path(room, name, "tmp").mkdir(parents=True); db = sqlite3.connect(f"{room}/{name}/log")
      db.executescript("create table entry(row, at, kind, said); create table inherited(one, upto)")
      db.executemany("insert into entry values (?, ?, ?, ?)", [(row, 1e9 + row, kind, said) for row, kind, said in rows]); db.execute("insert into inherited values (1, ?)", (upto,)); db.commit(); db.close()
    pathlib.Path(room, "torn").mkdir(); pathlib.Path(room, "torn/log").write_text("no log" * 99)
    said = lambda *words: subprocess.run([sys.executable, "-", *words], input=finds, text=True, capture_output=True, env={**os.environ, "TMPDIR": f"{room}/main/tmp"})
    got = said("red door", "", "ask,say", "60")
    if got.returncode or "2 rows of 3 logs" not in got.stdout or "copy 2 say: a Red door shut" not in got.stdout or "not read: torn" not in got.stdout: return f"two agents said it once each, and it finds {got.stdout or got.stderr}"
    if "1 rows of 1 logs" not in (one := said("red door", "main", "ask", "60").stdout): return f"in the log of one agent it finds {one}"

def numbered(texts, Walk):
  """What a person took goes to the program that counts, from both lists. One from before they counted, one that is open and one that he dropped are left out."""
  w = Walk(texts, ["learn"]); w.step("ask", "ask9", "int", "work", []); first = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None)
  w.give(first("reply"), ["""class Wishes:
  def _all(): return [{"state": "done", "ended": 7, "rounds": 3, "again": 1}, {"state": "done", "ended": 8}, {"state": "open", "rounds": 2}, {"state": "dropped", "ended": 9, "rounds": 1}]
class Tasks:
  async def _load(): return [{"state": "done", "ended": 11, "rounds": 1}]
kits["wishes"], kits["tasks"] = Wishes, Tasks
print(await trend())""", 100])
  asked = [a[2] for a in w.open.values() if a[0] == "bash"]
  if [(one[1], "look.py" in one[0]) for one in asked] != [("[[7, 3, 1], [11, 1, 0]]", True)]: return f"the program gets {asked}"
  w.give(first("bash"), [0, "**All work here**"])
  if "**All work here**" not in str(w.furb.inbox + w.furb.history): return "the agent does not read the numbers"

def judges(texts, Walk):
  """A change is counted before and after with no model: one that lowered its number wakes nobody, one that did not wakes its agent with the way back, and one with nothing to lower is refused."""
  code = pathlib.Path((lambda: 0).__code__.co_filename).with_name("skills").joinpath("improve-work/logs.py").read_text()
  w = Walk(texts, ["learn", "schedule"]); w.step("ask", "ask9", "int", "work", []); kept, told = [], lambda: "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
  def runs(*values):  # the end of each command: a count, or a row that is kept
    values = [*values]
    while name := next((n for n, a in w.open.items() if a[0] == "bash"), None):
      asked = w.open[name][2]
      if "changes" not in asked[0]: w.give(name, [0, values.pop(0)])
      elif "cat >>" in asked[0]: kept.append(json.loads(asked[1])); w.give(name, [0, ""])
      else: w.give(name, [0, "".join(json.dumps(row) + "\n" for row in kept)])
  reply = lambda program: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [program, 100])
  reply(code + """
print(await try_change('one', 'count doors', 'git revert 1', called='Doors that stick'))
print(await try_change('two', 'repaired', 'git revert 2', after='1d'))
for more in {}, {'called': 'none'}:
  try: await try_change('three', 'count none', 'x', **more)
  except Refused as why: print(why)"""); runs("12 lines\n9", "40.0", "0")
  if [(row["what"], row["hours"], row["before"], row["after"]) for row in kept] != [("one", 48, 9, None), ("two", 24, 40, None)]: return f"it keeps {kept}: {told()[-900:]}"
  if "nothing can lower it" not in told() or "in up to six words for people" not in told(): return f"a number that is zero, or one that no person can read, is taken: {told()[-900:]}"
  w.now += 86401; w.step("tick"); runs("41.5")
  if "This change lowered nothing: two. repaired was 40 and is 41.5. Take it away now: git revert 2." not in told(): return f"its agent reads {told()[-900:]}"
  if not any(a[0] == "reply" for a in w.open.values()): return "nobody is woken"
  reply("await took_away('two')\nawait took_away('nine')"); runs()
  if kept[-1].get("gone") is not True or "no change has these words. There are: one; two" not in told(): return f"what is gone is kept as {kept[-1]}: {told()[-600:]}"
  if any(a[0] == "reply" for a in w.open.values()): reply("pass")
  w.now += 86401; w.step("tick"); runs("8")
  if (kept[-1]["what"], kept[-1]["after"]) != ("one", 8) or "lowered nothing: one" in told(): return f"a change that helped is kept as {kept[-1]}"

SCENES = {"a change that lowers nothing goes away": judges, "the numbers of all work": numbered, "a word in the logs": seeks, "one who improves the work": improves, "an agent that ends": ended, "a past that teaches": before, "the skill of the person": taught, "the texts that it had": placed, "an hour of work": steps, "one question for both": once, "no work": quiet, "a person talks": talks}

def steps_back(w):
  """A look at what slows the work is one row that says what the agent did, and a press names the files."""
  w.until("to main +script"); w.type("/review_efficiency\r"); w.until("Looking for a faster way to work"); w.until("Changed how it works, to be faster +1 file")
  if "Step back." in w.text(): raise AssertionError("the question of the kit stands there as talk")
  w.until(r"It changed HARBOR\.md\."); assert "['HARBOR" not in w.text(), w.text()  # the answer to his command
  w.press(*w.find("Changed how it works")); w.until(r"HARBOR\.md(.|\n)*HARBOR\.md")
SCENES["what the time went into"] = spends
WINDOWS = {"steps_back": ("""if asking.get().id == "room": say("heard")
else:
  await bash("sleep 1")
  answer(["HARBOR" + ".md"])""", steps_back)}
WINDOW_PLANTS = {"steps_back": ('said[:11] != "Step back. "', "True")}
