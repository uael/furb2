"""What people want outlives a reply, a compaction and a session on one short list. A proof ends a task, or the word of a person, and nothing asks an agent twice."""
import re
import json
PATH = ".furb/tasks.jsonl"
PROGRAMS = ["await task('Red door', 'message 0')", "await task('Red door', proof='true', result='it is red')", "await task('Blue gate', result='look at it')\nsay('look')", "await goal('false', 'Green wall')\nsay('I go on')", "await drop_task('Red door')", "say(await tasks(every=True))"]
COMMANDS = ["/task Red door", "/end_task t1", "/drop_task t1 no more", "/add_to_task t1 with two coats", "/goal false"]
WAKES = "/goal ",
SAYS = ["the door is red"]
LINES = {"/task Paint the red door": {"title": "Paint the red door"}, "/goal cargo test -p furb": {"command": "cargo test -p furb"}, "/add_to_task t1 with two coats": {"id": "t1", "words": "with two coats"},
  "/rename_task t1 Red door": {"id": "t1", "title": "Red door"}, "/drop_task t1 it is gone": {"id": "t1", "why": "it is gone"}, "/end_task t1": {"id": "t1"}, "/tasks yes": {"every": True}, "/move_wishes a.toml": {"path": "a.toml"}}
WORDS = {**{(verb, "id"): ("t1", "t1") for verb in ("end_task", "drop_task", "add_to_task", "rename_task")}, ("move_wishes", "path"): ("older.toml", "older.toml")}
HIS = {"end_task": ""}
TELLS = {"end_task"}  # it says which one is done
def files(walk): return {".git/furb/tasks.jsonl": _line("Red door"), "older.toml": '[[wish]]\nid = "wish3"\nstate = "done"\nwords = "an old thing"\n'}  # what each door of a verb names. Where git is no write of a walk stays, so nothing here is open
PLANTS = [
  ("a result that he did not take is no round", ' or bool(r.get("result")) and not r.get("ended")', ""),
  ("what he adds in one breath counts as said again", 'if new and _now() - r["at"] > 600', "if new"),
  ("a proof that fails ends a task", "    if got[0] in (0, 141): return got[1]", "    if True: return got[1]"),
  ("a proof is never run", "    try: saw = _last(await _proof(proof, me.cwd))\n", "    try: saw = 'ok'\n"),
  ("an agent ends a task by its word", '  if not _person(): raise Refused("only a person', '  if False: raise Refused("only a person'),
  ("a result alone ends a task", '      for key in ("ended", "state", "by"): r.pop(key, None)\n      return r', '      return _ends(r, "done")'),
  ("what waits for a person is asked of the agent", 'if r["id"] in _own["mine"] and _open(r) and not _asks(r)]', 'if r["id"] in _own["mine"] and _open(r)]'),
  ("an agent at rest is asked again and again", '    _own["told"] = state\n', ""),
  ("an agent forgets at rest what it took", "  if state and state !=", "  if False and state !="),
  ("what an agent took is forgotten when nothing ends after it", ' and not (kind == "write" and words[0] == _own["list"]): return', ": return"),
  ("what a person puts there sets the agent to work", 'and not _person(): _own["mine"].append', ': _own["mine"].append'),
  ("a goal goes on after a stop", '@on("stop")\ndef _halts', "def _halts"),
  ("a goal runs once and never again", 'if one["at"] == turned or', 'if one["rounds"] or'),
  ("a goal with no progress asks nobody", 'if one["same"] > 4', 'if one["same"] > 400'),
  ("a goal that holds already is taken", '  else: raise Refused(f"`{command}` ends well already', '  else: why = str(f"`{command}` ends well already'),
  ("a goal that cannot run is taken", "in (126, 127)", "in (1260,)"),
  ("no window reads how far a goal is", "  me.goal_told = call(", "  return\n  me.goal_told = call("),
  ("a dropped goal runs on", '    if id not in open_: del _own["goals"][id]; continue', "    if False: continue"),
  ("a copy goes on with the tasks of its source", "  _own.update(mine=[], told=[], rests=None, goals={}, looks=False)\n", ""),
  ("a compaction takes the open tasks", '@on("forget")\n', ""),
  ("the open tasks are told at each event", 'others or in_history("tasks"): return', "others: return"),
  ("each agent that is begun reads the tasks of all", 'others = [] if "by" in _given() else', "others ="),
  ("a judge reads the tasks", 'if _given().get("bare"): return', "if False: return"),
  ("a change of somebody else is written over", "      continue\n    _own", "      return got\n    _own"),
  ("a broken line is lost", "raise Refused(f\"line {n} of", "continue; raise Refused(f\"line {n} of"),
  ("a worktree has a list of its own", '.partition("/worktrees/")[0]', ""),
  ("a list in a repository stands where git sees it", '    if path[-4:] == "HEAD": return', '    if path[-4:] == "HEAD": return _HERE\n    if False: return'),
  ("words that are said again open nothing", '("ended", "state", "result"', '("result"'),
  ("two tasks get one name", "1 + max((int(", "0 * max((int("),
  ("a long title goes on the list", "    if not who: raise Refused(\"a title is", "    if False: raise Refused(\"a title is"),
  ("a wish loses what was added to it", '    said = [r["words"], *r.get("also", [])]', '    said = [r["words"]]'),
  ("a wish loses its pictures", '    return said, notes + [', '    return said, notes or ['),
  ("a wish comes over twice", '      if old["id"] in had: continue\n', ""),
]

def rows(w): return [json.loads(line) for line in w.disk.get(PATH, "").splitlines() if line[:2] == '{"']
def _told(w): return [text for name, text in w.furb.history + w.furb.inbox if name == "tasks"]
def _goals(w): return [n for n, a in w.open.items() if a[0] == "ask" and "'goals'" in str(a[2])]
def _asked(w): return [n for n, a in w.open.items() if a[0] == "ask" and "'goals'" not in str(a[2])]
def _replies(w): return [n for n, a in w.open.items() if a[0] == "reply"]
def _read(w): return "\n".join(text for _, text in w.furb.history + w.furb.inbox)

def _ends(w, code=0, said="ok"):
  """End each call but a reply and a question, each command with this code. It gives the commands that ran."""
  ran = []
  for _ in range(80):
    if not (those := [n for n, a in w.open.items() if a[0] not in ("reply", "ask")]): break
    kind, _, words = w.open[those[0]]
    ran += [words[0]] * (kind == "bash")
    w.give(those[0], [code, said] if kind == "bash" and words[0][:5] != "work " else w.good(kind, words))
  return ran

def _begun(texts, Walk, given=None, **disk):
  class Here(Walk):
    def step(self, *event):
      self.now += 1  # no two turns of an agent have one time
      if event[0] == "created" and given: event = [*event[:3], given, *event[4:]]
      return super().step(*event)
  w = Here(texts, ["tasks"]); w.disk.update({path: text for path, text in disk.get("disk", {}).items()}); _ends(w)
  return w
def _does(w, code, *end):
  if not _replies(w): w.say(""); _ends(w)
  w.give(_replies(w)[0], [code, 100]); return _ends(w, *end)
def _line(title, id="t1", **more): return json.dumps({"id": id, "title": title, "words": ["his words"], "at": 5, "changed": 5, "agent": "agent1", **more}) + "\n"

def laws(walk):
  faults = [t for t in walk.furb.history + walk.furb.inbox if t[0] in ("_created", "_came", "_after", "_rests", "_halts")]
  walk.law(not faults, "tasks", "a hook fails:", faults)
  now = rows(walk)
  walk.law(len({r["id"] for r in now}) == len(now), "tasks", "two have one name:", now)
  walk.law(not {*getattr(walk, "tasks", ())} - {r["id"] for r in now}, "tasks", "one is gone from the list")
  walk.tasks = [r["id"] for r in now]
  for r in now: walk.law(r.get("state") != "done" or r.get("saw") or r["by"][:1] == "@", "tasks", r["title"], "is done with no proof and no word of a person")

def proves(texts, Walk):
  """Only a command that ends well, or his word, ends a task. Words that he says later open it again."""
  w = _begun(texts, Walk); _does(w, "print(await task('Red door', 'paint the door red'))\nsay('I paint')")
  if [(r["title"], r["words"], r.get("ended")) for r in rows(w)] != [("Red door", ["paint the door red"], None)]: return f"the list holds {rows(w)}"
  ran = _does(w, "await task('Red door', proof='test door', result='The door is red')", 1, "it is grey")
  if ran[:1] != ["test door"] or rows(w)[0].get("ended") or "Red door stays open, since its proof does not end well: exit 1" not in _read(w) or "it is grey" not in _read(w): return f"a proof that fails leaves {rows(w)}, and the agent reads {w.furb.inbox}"
  _does(w, "print(await task('red door', proof='test door', result='The door is red'))\nsay('done')", 0, "it is red")
  r = rows(w)[0]
  if (r.get("state"), r.get("result"), r.get("proof"), r.get("saw")) != ("done", "The door is red", "test door", "it is red"): return f"a proof that holds leaves {r}"
  _does(w, "await task('Red door', 'the frame too')\nsay('once more')")
  r = rows(w)
  if len(r) != 1 or r[0].get("ended") or r[0].get("result") or r[0]["words"] != ["paint the door red", "the frame too"]: return f"new words leave {r}"
  _does(w, "await task('Red dor', result='it is')"); 
  if "Near it: Red door" not in _read(w): return "a title that is on no list is not told what stands near it"
  _does(w, "await task('Paint the door of the house red and the frame of the window too', 'x')")
  if len(rows(w)) != 1 or "2 to 7 plain words" not in _read(w): return f"a title of a whole sentence is taken: {rows(w)}"

def looks(texts, Walk):
  """With no command that shows it the person says whether it is done. The agent is not asked for it meanwhile, and cannot say it in his place."""
  w = _begun(texts, Walk); _does(w, "await task('Soft hinge', 'it slams')\nprint(await task('Soft hinge', result='Shut the door'))\nsay('try it')")
  if rows(w)[0].get("ended") or rows(w)[0].get("result") != "Shut the door": return f"a result alone leaves {rows(w)}"
  if _replies(w): return f"it waits for a person, and the agent is asked: {w.furb.history[-2:]}"
  _does(w, "await end_task('Soft hinge')")
  if rows(w)[0].get("ended") or "only a person ends" not in _read(w): return f"the word of an agent leaves {rows(w)}"
  _does(w, "say('sorry')"); w.command("/end_task t1"); _ends(w)
  if rows(w)[0].get("state") != "done" or rows(w)[0]["by"] != "@ada" or _replies(w): return f"his word leaves {rows(w)} with {w.open}"

def rests(texts, Walk):
  """An agent that rests with a task of its own is woken once for each state of them, and one that talks reads nothing of this kit."""
  w = _begun(texts, Walk); _does(w, "say('hello')")
  if _told(w) or w.open: return f"after mere talk it reads {_told(w)} with {w.open}"
  _does(w, "await task('Red door', 'x')\nsay('later')")
  if not _replies(w) or "You rest, and these are open: Red door." not in _told(w)[-1]: return f"at rest it reads {_told(w)}"
  _does(w, "say('it waits for paint')")
  if _replies(w): return "it is asked twice"
  _does(w, "say('hm')")
  if _replies(w): return "after another word it is asked again for the same"
  w.command("/task Blue gate"); _ends(w)
  if _replies(w) or [r["title"] for r in rows(w)] != ["Red door", "Blue gate"]: return f"what he puts there wakes the agent: {rows(w)}"
  _does(w, "say('fine')")
  if _replies(w): return "what he puts there sets the agent to work"
  w.command("/add_to_task t1 with two coats"); _ends(w); _does(w, "say('fine')")
  if not _replies(w) or rows(w)[0]["words"] != ["x", "with two coats"]: return f"more words on its own task wake it not: {rows(w)}"
  _does(w, "await drop_task('Red door')\nsay('gone')")
  if _replies(w) or rows(w)[0].get("state") != "dropped": return f"a dropped task leaves {rows(w)}"
  w.command("/task " + "a door that is as red as the one of the neighbour in the street and a gate"); _ends(w)
  if len((r := rows(w)[-1])["title"]) > 63 or not r["words"][0].endswith("and a gate"): return f"a long line of his leaves {r}"

def _round(w, code, said): return _does(w, f"await bash('work {w.now}')\nsay('a try')", code, said)  # with no new work the engine itself asks a person

def reaches(texts, Walk):
  """The command of a goal runs at each rest and wakes the agent with why it fails, until it ends well."""
  w = _begun(texts, Walk); w.command("/goal check"); _ends(w, 1, "2 fail")
  if [r.get("goal") for r in rows(w)] != ["check"] or not _replies(w) or "gave you a goal. Now it fails:" not in _read(w): return f"/goal leaves {rows(w)} with {w.open}"
  far = lambda: [w.open[n][2][3][0]["goals"]["t1"][::2] for n in _goals(w)]
  if far() != [[0, "2 fail"]]: return f"a window reads {far()}"
  for n in 1, 2:
    ran = _round(w, 1, f"test {n} is red")
    if ran[1:] != ["check"] or not _replies(w) or f"in round {n}:\nexit 1: check\ntest {n} is red" not in _told(w)[-1] or far() != [[n, f"test {n} is red"]]: return f"round {n} ran {ran}, a window reads {far()}, and the agent {_told(w)}"
  _round(w, 0, "all green")
  if _replies(w) or _goals(w) or rows(w)[0].get("state") != "done" or rows(w)[0]["proof"] != "check": return f"a goal that is reached leaves {rows(w)} with {w.open}"
  w = _begun(texts, Walk)
  for code, said in (0, "ends well already"), (127, "it cannot run"):
    w.command("/goal check"); _ends(w, code)
    if rows(w) or said not in _read(w): return f"a goal that ends with {code} at once leaves {rows(w)}"

def stuck(texts, Walk):
  """Five rounds that change nothing but numbers are asked of a person, once."""
  w = _begun(texts, Walk); w.command("/goal check"); _ends(w, 1)
  for n in range(6):
    _round(w, 1, f"{'abcdef'[n]} is red")
    if _asked(w): return f"a person is asked after {n + 1} rounds that each changed something"
  for n in range(5):
    if _asked(w): return f"a person is asked after {n} rounds with no change"
    _round(w, 1, f"red in 0.{n} s")
  if not _asked(w) or _replies(w): return f"after five rounds with no change open is {w.open}"
  if "check" in _does(w, "say('I wait')") or len(_asked(w)) != 1: return f"while he thinks open is {w.open}"
  w.give(_asked(w)[0], "go on")
  if not _replies(w) or "People were asked, and say: go on" not in _told(w)[-1]: return f"his word does not go on with it: {_told(w)}"
  w = _begun(texts, Walk); w.command("/goal check"); _ends(w, 1)
  for n in range(6): _round(w, 1, "red") if not _asked(w) else None
  w.give(_asked(w)[0], None, "Refused: nobody answers"); _ends(w)
  if _replies(w) or any(name == "_rests" for name, _ in w.furb.history + w.furb.inbox): return f"a question that nobody answers sets the agent to work: {w.furb.inbox}"

def halts(texts, Walk):
  """After a stop a goal rests until somebody speaks. A copy has none of it, and one that was dropped runs no more."""
  w = _begun(texts, Walk); w.command("/goal check"); _ends(w, 1)
  w.step("stop", w.reply() if hasattr(w, "reply") else _replies(w)[0]); _ends(w, 1); w.step("stop", "x", "@ada"); _ends(w, 1)
  if _replies(w): return "after a stop the goal goes on by itself"
  for _ in range(3):
    for name in _goals(w): w.give(name, 1)
    _ends(w, 1)
  if _goals(w): return "what windows read of a goal is answered, and stands there again at once, without end"
  if "check" not in _round(w, 1, "red"): return "after his next word the goal is forgotten"
  _does(w, "say('no')", 1); w.command("/drop_task t1"); _ends(w, 1)
  if "check" in _round(w, 1, "red") or _goals(w): return "a dropped goal runs on"
  w = _begun(texts, Walk); w.command("/goal check"); _ends(w, 1); w.copy(); _ends(w, 1); 
  if "check" in _does(w, "say('hello')", 1): return "a copy works on the goal of its source"

def lasts(texts, Walk):
  """A later session reads the open titles once, and again after a compaction. An agent that was begun for a part, or as a judge, reads none."""
  disk = {PATH: _line("Red door") + _line("Blue gate", "t2", ended=9, state="done", by="@ada") + "".join(_line(f"Wall {n}", f"t{n}") for n in range(3, 20))}
  w = _begun(texts, Walk, disk=disk); w.step("kit", *w.kits["tasks"]); _ends(w)
  if len(_told(w)) != 1 or "each waits for a word of people: Red door; Wall 3;" not in _told(w)[0] or "and 6 more" not in _told(w)[0] or "Blue gate" in _told(w)[0]: return f"a later session reads {_told(w)}"
  _does(w, "say('hello')")
  if _replies(w): return "what was open before sets the agent to work"
  w.command("/forget keep=[] in short"); _ends(w)
  if len(_told(w)) != 1 or "Red door" not in _told(w)[0]: return f"after a compaction it reads {_told(w)}"
  for given in {"by": "main"}, {"bare": True}:
    w = _begun(texts, Walk, given, disk=disk); _does(w, "say('hello')")
    if _told(w): return f"an agent with {given} reads {_told(w)}"
  w = _begun(texts, Walk, {"by": "main"}); _does(w, "await task('Red door', 'x')\nsay('later')"); _does(w, "say('ok')"); w.command("/forget keep=[] in short"); _ends(w)
  if not any("You work on: Red door." in text for text in _told(w)): return f"after a compaction one with a task of its own reads {_told(w)}"

def reads(texts, Walk):
  """tasks() gives each open one with all that people said of it and who has it, with every also what is over and why, and says so when none is open."""
  disk = {PATH: _line("Red door", words=["paint it", "the frame\ntoo"], result="It is red", notes=["from the older list"]) + _line("Oil the hinge", "t2") + _line("Blue gate", "t3", ended=9, state="dropped", by="@ada", why="no gate")}
  w = _begun(texts, Walk, disk=disk); _does(w, "kept = [await tasks(), await tasks(every=True)]\nsay('read')"); some, every = w.furb.names["kept"]
  if some != "- Red door [t1, waits for the word of a person, agent1]\n  > paint it\n  > the frame too\n  from the older list\n  It is red\n- Oil the hinge [t2, open, agent1]\n  > his words": return f"it reads {some!r}"
  if every != some + "\n- Blue gate [t3, dropped, agent1]\n  > his words\n  no gate": return f"with every it reads {every!r}"
  w = _begun(texts, Walk); _does(w, "kept = await tasks()\nsay('read')")
  if w.furb.names["kept"] != "No task is open.": return f"with none it reads {w.furb.names['kept']!r}"

def shares(texts, Walk):
  """Two agents change the list at once, and a line that somebody broke by hand is never lost."""
  class Quick(Walk):
    quick = True
    def put(self, path, text, *rest):
      if path == PATH and self.quick: self.quick = False; self.disk[path] = _line("Blue gate")
      return super().put(path, text, *rest)
  w = _begun(texts, Quick); _does(w, "await task('Red door', 'x')\nsay('later')")
  if [(r["id"], r["title"]) for r in rows(w)] != [("t1", "Blue gate"), ("t2", "Red door")]: return f"two at once leave {rows(w)}"
  broken = _line("Red door") + "{by hand\n"
  w = _begun(texts, Walk, disk={PATH: broken}); _does(w, "await task('Blue gate', 'x')")
  if w.disk[PATH] != broken or "line 2 of .furb/tasks.jsonl is no task" not in _read(w): return f"a broken line leaves {w.disk[PATH]!r}"
  w = _begun(texts, Walk); _does(w, "await task('Red door', 'x')\nbox = asyncio.Event()\nasyncio.create_task(box.wait())"); w.disk[PATH] += "{by hand\n"; _does(w, "say('later')")
  if _replies(w) or any(name == "_rests" for name, _ in w.furb.history + w.furb.inbox): return f"a line that broke meanwhile is told at rest: {w.furb.inbox}"

def places(texts, Walk):
  """The list stands in the folder of git, for a worktree in that of its main folder, and in the project only for who has it there."""
  for files, want in ({".git/HEAD": "ref: x"}, ".git/furb/tasks.jsonl"), ({"~/up/.git/HEAD": "ref: x"}, "~/up/.git/furb/tasks.jsonl"), ({".git": "gitdir: /w/shop/.git/worktrees/look\n"}, "/w/shop/.git/furb/tasks.jsonl"), ({".git": "gitdir: ../.git/modules/a\n"}, "../.git/modules/a/furb/tasks.jsonl"), ({".git/HEAD": "ref: x", PATH: _line("Red door")}, PATH), ({}, PATH):
    w = _begun(texts, Walk, disk=files); wrote = []
    good = w.good; w.good = lambda kind, words, wrote=wrote: (wrote.append(words[0]) if kind == "write" else None, good(kind, words))[1]
    _does(w, "await task('Blue gate', 'x')\nsay('later')")
    if wrote != [want]: return f"with {files} the list stands at {wrote}, and not at {want}"

WISHES = """[[wish]]
id = "wish1"
state = "open"
words = "paint the door red and do it soon please since the guests come on Sunday at noon"
also = ["the frame too"]
images = ["/a/door.png"]
steps = ["Sand it", "Paint it"]
reached = 1
at = 7
[[wish]]
id = "wish2"
state = "open"
words = "the gate"
title = "Blue gate"
until = "true"
[[wish]]
id = "wish3"
state = "done"
words = "an old thing"
[[wish]]
id = "rule1"
state = "rule"
words = "never slam"
"""
def moves(texts, Walk):
  """Each open wish comes over with all of its texts, once, and names itself when it has no title."""
  w = _begun(texts, Walk, disk={".furb/wishes/list.toml": WISHES}); _does(w, "print(await move_wishes())\nprint(await move_wishes())")
  got = rows(w)
  if [r["title"] for r in got] != ["paint the door red and do it soon please since the guests …", "Blue gate"]: return f"the list holds {got}"
  if got[0]["words"] != ["paint the door red and do it soon please since the guests come on Sunday at noon", "the frame too"] or not {"Done: Sand it", "To do: Paint it", 'images: ["/a/door.png"]'} <= {*got[0]["notes"]} or got[0]["at"] != 7: return f"the first came over as {got[0]}"
  if "until: true" not in got[1]["notes"] or got[1].get("goal"): return f"the second came over as {got[1]}"
  if w.disk[".furb/wishes/list.toml"] != WISHES or "2 open wishes are tasks" not in _read(w) or "rename_task(id, title): t1" not in _read(w) or "- never slam" not in _read(w): return f"the agent reads {_read(w)}"
  _does(w, "await rename_task('t1', 'Red door.')\nsay('ok')")
  if rows(w)[0]["title"] != "Red door" or _replies(w): return f"after another title the list holds {rows(w)}, with {w.open}"

def comes_back(texts, Walk):
  """The list counts the rounds until he takes a thing, and how often he comes back to it, for the numbers of the kit learn."""
  w = _begun(texts, Walk); got = lambda: [rows(w)[0].get(k) for k in ("rounds", "again")]
  _does(w, "await task('Soft hinge', 'it slams')\nawait task('Soft hinge', 'at night too')\nawait task('Soft hinge', result='Shut the door')\nsay('try it')")
  if got() != [1, None]: return f"what he said in one breath counts as {got()}"
  w.now += 700; _does(w, "await add_to_task('Soft hinge', 'it slams still')\nsay('once more')")
  if got() != [2, 1]: return f"a result that he did not take counts as {got()}"
  _does(w, "await task('Soft hinge', proof='test hinge')\nawait task('Soft hinge', 'and it creaks')\nsay('once more')")
  if got() != [3, 2]: return f"a task that was done and opened again counts as {got()}"

SCENES = {"the rounds of a task": comes_back, "a proof ends a task": proves, "a person looks": looks, "an agent rests": rests, "a goal is reached": reaches, "a goal is stuck": stuck, "a goal is stopped": halts, "a later session": lasts, "the list is read": reads, "two at once": shares, "where it stands": places, "the older list comes over": moves}

# In the real window: what waits for him stands first, what he types finds or adds one, and each act of his shows at once and stands in the list.

_LIST = """import json
now = int(loop().time())
await write(".furb/tasks.jsonl", "".join(json.dumps({"id": id, "title": title, "words": [words], "at": now - 900, "agent": "main", "changed": now - 600, **more}) + "\\n" for id, title, words, more in [
  ("t1", "Paint the door", "The door must be red", {"result": "Open the page: the door is red"}),
  ("t2", "Oil the hinge", "It creaks each morning", {}),
  ("t3", "Sweep the hall", "Dust everywhere", {"ended": now - 500, "state": "done", "by": "main", "result": "The hall is clean"})]))
say("It stands.")"""

def tasks(w):
  """He sees what waits for his look, ends it, finds one by a word of his, adds one and gives another more words."""
  w.until("to main +script"); w.kill(); settings = w.base / "home/furb.toml"
  settings.write_text(settings.read_text() + "kits.tasks.on = true\nkits.wishes.on = false\n"); w.open()
  w.until("to main +script"); w.type("go\r"); w.until("It stands"); w.until("1 to review")
  w.type("/tasks\r"); w.until("(?s)To review.*Paint the door.*Open.*Oil the hinge.*Done.*Sweep the hall")
  w.until(r"Paint the door.*  (\d\d:\d\d|[A-Z][a-z][a-z])\n")  # its hour stands whole
  w.type("\r"); w.until("(?s)“The door must be red”.*the door is red.*It is done")
  w.type("\r"); w.until("(?s)Open[\\s▐]*\\n.*Oil the hinge.*Done.*Paint the door"); assert "To review" not in w.text(), w.text()
  w.type("creaks"); w.until("Add “creaks”"); assert "Sweep" not in w.text(), w.text()
  w.type("\r"); w.until("“It creaks each morning”")
  w.type("The left one too\r"); w.until("“The left one too”")
  w.type("\x1b"); w.until("Find or add a task")
  w.type("Wax the floor"); w.until("Add “Wax the floor”"); w.type("\r"); w.until("(?s)Open[\\s▐]*\\n.*Wax the floor.*Done")
  w.rest(7)  # what he did shows at once for six seconds, and then the list alone says it
  shown = re.sub(r"[ ▐]+\n", "\n", w.text())  # the bar of a long talk behind the sheet ends a row
  assert shown.rindex("Wax the floor") < shown.rindex("Done\n") < shown.rindex("Paint the door") and "To review" not in shown, shown
  w.type("\x1b"); w.until("to main +script"); assert "Find or add" not in w.text(), w.text()
WINDOWS = {"tasks": (_LIST, tasks)}
WINDOW_PLANTS = {"tasks": ('verb} {r[', 'verb}s {r[')}
