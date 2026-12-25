"""Each question goes to who knows, a decision is made by those alone whom it touches, a landing is timed from its first edit, and a heavy command takes its turn by itself."""
import json, re
EXPERTS = [{"name": "store", "owns": ["src/store"], "skills": ["sqlite"]}, {"name": "door", "owns": ["src/door", "src/store/door.rs"], "model": "opus/high"}, {"name": "dx", "owns": ["check"], "tools": True}]
GIVEN = {"experts": EXPERTS, "land": "make land", "heavy": "^cargo ", "places": 4, "disk": 5, "next": "", "elsewhere": "", "elsewhere_for": "", "folder": "/kits/team"}
PROGRAMS = ["await write('src/store/a', 'x'); await land('a', ['src/store'])", "await report_delay('the build')", "print(await pace())", "await bash('cargo test')"]
COMMANDS = ["/pace", "/report_delay the build", "/expert src/store"]
LINES = {"/alone paths=['src'] git mv src lib": {"step": "git mv src lib", "paths": ["src"]}, "/report_delay the build": {"what": "the build"}, "/report_delay minutes=3 the build": {"minutes": 3.0, "what": "the build"}, "/decide which ['a','b'] src": {"question": "which", "options": ["a", "b"], "about": ["src"]}, "/pace the build": {"repaired": "the build"}, "/land paths=['x'] A title": {"title": "A title", "paths": ["x"]}}
WORDS = {("alone", "paths"): ("['x']", ["x"]), ("expert", "about"): ("agent1", "agent1"), ("land", "paths"): ("['x']", ["x"]), ("decide", "options"): ("['a','b']", ["a", "b"]), ("decide", "about"): ("['x']", ["x"])}

PLANTS = [
  ("the same open lines wake him again and again", "new = [row for row in rows if _same(row) not in left]", "new = rows"),
  ("he takes the lines of another expert", "== _me()] if not said.code", "or True] if not said.code"),
  ("who waits for a call is given more", "or room.live(running) or room.live(calls))", "or room.live(running))"),
  ("two agents of one part take the same line", "or not _rests() or (await _living(_me()))[:1] != [me.name]: return", "or not _rests(): return"),
  ("an hour with no end is seen by nobody", "< STOOD or any(", "< 9 * STOOD or any("),
  ("a landing ends nothing", "    _ends()\n    return said", "    return said"),
  ("a landing by a command of his own ends nothing", "    if got[0] == 0: _ends()\n", ""),
  ("an answer ends nothing", 'if {*now["owed"]} - {*owed}: _ends()', "if False: _ends()"),
  ("a wait for a limit counts as work", "if at - a.since > 600: now", "if False: now"),
  ("rest counts as work", '  if over: now["at"] = None', "  if False: pass"),
  ("an agent that owns no part is asked too", 'if not _me() or id and id[:5]', 'if id and id[:5]'),
  ("a person reads no cause", "Why: {got['cause']} ", ""),
  ("the expert never reads what came of the change", "if looked and (at", "if False and (at"),
  ("a person reads numbers that say nothing to him", 'to_inbox("your change", f"', 'say(to="@people", text=f"'),
  ("what he is asked for by himself counts as an end", ' and p.asker != me.name]', "]"),
  ("after a step that failed they sleep on", "  finally:\n    for name in whom: say(", "  else:\n    for name in whom: say("),
  ("nobody sleeps through the step", "await asyncio.gather(*[talks.pause(name, why, minutes) for name in held], return_exceptions=True)", "pass"),
  ("one that never answers holds the step for ever", "text, name), 60 * WRAP)", "text, name), 6000 * WRAP)"),
  ("the pause of somebody else ends with the step", "and not (name in late and _waits_whole(now.get(name, {})))]", "]"),
  ("the step begins though one says no", 'if not one["ready"]]: raise', 'if False]: raise'),
  ("one who does nothing is asked too", 'near(name) and one.get("asks")]', "near(name)]"),
  ("the first agent is paused", 'if here[name].get("by") and not (name', "if not (name"),
  ("a text of nobody with a fault is repaired by nobody", 'to_inbox("untaken", told_); asks["room"].unread = True', 'to_inbox("untaken", told_)'),
  ("a person reads the whole fault", "and {who} repairs it.\"", "and {who} repairs it. {why}\""),
  ("the fault of a text goes to its expert without what it is", "see it run:\\n{why}", "see it run"),
  ("the shortest part that holds a path decides", "return max(tops, key=lambda one: one[:2])[2]", "return min(tops, key=lambda one: one[:2])[2]"),
  ("each change of the settings renames him again", "not in _did and", "not in () and"),
  ("his old name is of nobody", 'one.get("was", []))), None)', "[])), None)"),
  ("whoever needs him leaves him his old name", "return await _renamed(living[0])", "return living[0]"),
  ("each agent renames the experts", '"by" in getattr(me, "given", {}) or not any', "not any"),
  ("what was kept by his old name is lost", "if old != new: await", "if False: await"),
  ("each change of the settings is told by itself", 'inbox[:] = [t for t in inbox if', "[t for t in inbox if"),
  ("two experts of one part live on", '  if first != name: (await _with("agents")).retire(name)', "  if False: pass"),
  ("an expert begins without his craft", 'for s in one.get("skills", [])]', "for s in []]"),
  ("somebody whom it does not touch weighs too", "for p in about if", "for p in about + ['check'] if"),
  ("who weighed a question reads all of it again", "{first[:200]}{", "{question}{"),
  ("nobody reads what was decided", 'if name != me.name: send("say", name, "", result)', "if name != me.name: pass"),
  ("who asks reads what was decided once more for each expert", 'if name != me.name: send("say", name, "", result)', "if name != me.name: say(result, name)"),
  ("the mean decides a close one", "return left[0] if lead >= CLOSE else", "return left[0] if True else"),
  ("what one forbids can be taken", "if min(row) > 0)", ")"),
  ("an edit that landed counts again", ": del _edits[p]", ": pass"),
  ("a landing that was refused is told as one that landed", "ok=ok)", "ok=True)"),
  ("what reads words given to it goes to another machine", "if not stdin and settings", "if settings"),
  ("each heavy command goes to another machine", 're.search(settings["elsewhere_for"], command) else ""', 'True else ""'),
  ("a heavy command waits for no place", 'or not re.search(settings["heavy"], words[0]): return', "or True: return"),
  ("what gives a command its place waits for one itself", " or words[0].startswith(_PLACE)", ""),
  ("a wait is named by the program that waits for a place", "b.kit, b.command = True, a.kit, command", "b.kit = True, a.kit"),
  ("nobody reads who else changes the file", "; start(_meets, path)", ""),
  ("whose edit a landing took hears nothing", 'got.get("took", {})', "{}"),
  ("what one that its limit ended wrote is lost", "return [code, re.sub(", "return (None, 'late') if code == 124 else [code, re.sub("),
  ("a stop leaves the one that waits", "  def cancel(msg=None): b.cancel(msg); return", "  def cancel(msg=None): return"),
  ("a compaction takes who he is", '@on("look", "set")', '@on("created", "kit", "set")'),
  ("one that begins bare is told who the others are", ' or getattr(me, "given", {}).get("bare"): return  #', ": return  #"),
  ("an expert leaves the list after his answer", "  if _me(): me.kept = True", "  pass"),
  ("each agent stays as an expert does", "  if _me(): me.kept = True", "  me.kept = True"),
  ("a person reads nothing of what slows all", 'if got.get("slower"): start(', 'if False: start('),
  ("what is mended counts on", '"pace", *[repaired] * bool(repaired)', '"pace"'),
  ("the owner of the tools hears nothing", "and tools != _me() and", "and False and"),
]

def _w(texts, Walk, name="", given={}, **more):
  """An agent of the session, main or an expert, that has just been asked. says holds what it said to whom."""
  class One(Walk):
    says, label = [], "main"
    def sandbox(self):
      super().sandbox()
      step = self.kernel.step
      def heard(data):
        got = step(data)
        self.says = [*self.says, *(words[:3:2] for kind, _, *words in json.loads(got)["calls"] if kind == "say")]
        return got
      self.kernel.step = heard
    def step(self, *event): super().step(*(["created", self.label, *event[2:]] if event[0] == "created" else event))
  w = One(texts, ["agents", "git", "team"])
  w.kits["team"][2] = {**GIVEN, **more}; w.step("kit", *w.kits["team"])
  if name: w.label = name; w.copy({"by": "main", **given})
  _files(w); w.say(""); _files(w); return w
def _files(w, **found):
  for n in _open(w, "files"): w.give(n, [])
def _open(w, kind): return [n for n, a in w.open.items() if a[0] == kind]
def _does(w, code): w.give(_open(w, "reply")[0], [code, 100])
def _all(w): return "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
def _talks(w, word): return [(n, w.open[n][2]) for n in _open(w, "talk") if word in w.open[n][2][1]]
def _live(w, *names):
  for n, _ in _talks(w, "agents"): w.give(n, [{"name": name, "asks": {}, "spent": {}} for name in ("main", *names)])

def knows(texts, Walk):
  """A path leads to its expert by the longest part that holds it: one that lives is given, else he begins with his craft, and of two that began at once the first stays."""
  w = _w(texts, Walk); _does(w, "print('it is', await expert('src/store/door.rs'))"); _live(w, "store", "door")
  if "it is door" not in _all(w): return f"src/store/door.rs is of {_all(w)[-300:]}"
  w = _w(texts, Walk); _does(w, "print('it is', await expert('src/store/a.rs'))"); _live(w)
  [(n, (to, line))] = _talks(w, "begin")
  if to != "store" or line["begin"]["given"].get("first_programs") != ["await skill('sqlite')"]: return f"he begins as {to} with {line}"
  w.give(n, "store2"); _live(w, "store", "store2")
  if "it is store" not in _all(w) or "store2" in _all(w).split("it is")[-1] or [to for _, (to, _) in _talks(w, "end")] != ["store2"]: return f"of two at once {_talks(w, 'end')} ends"
  w = _w(texts, Walk); _does(w, "await expert('lib/x')")
  if "store: src/store" not in _all(w).split("has no expert")[-1]: return "who asks for a part of nobody does not read who there is"

def stays(texts, Walk):
  """An expert says of himself that he stays, also when the kit agents takes that from each new one first. Another agent says nothing."""
  texts = {**texts, "agents": texts["agents"] + "\n@on('created')\ndef _none_stays(*_): me.kept = False\n"}
  for name, kept in ("store", True), ("store2", True), ("reader", False), ("", False):
    if bool(getattr(_w(texts, Walk, name).furb.me, "kept", False)) != kept: return f"{name or 'main'} {'does not stay' if kept else 'stays'}"

def decides(texts, Walk):
  """Three options and two parts: only their experts and who asks weigh. What somebody forbids is out, and the others read the result."""
  w = _w(texts, Walk); _does(w, "print(await decide('which form?\\nall that speaks for each', ['a', 'b', 'c'], ['src/store/a', 'src/door']))"); _live(w, "store", "door", "dx"); _live(w, "store", "door", "dx")
  asked = {w.open[n][2][0]: n for n in _open(w, "ask")}
  if {*asked} != {"main", "store", "door"}: return f"these are asked: {[*asked]}"
  for name, weights in ("main", [98, 50, 10]), ("store", [0, 70, 20]), ("door", [99, 40, 5]): w.give(asked[name], {"weights": weights, "why": f"{name} knows"})
  if (often := _all(w).count("Decided: b")) > 1: return f"who asks reads what was decided {often} times"
  if "Decided: b" not in _all(w): return f"an option that one forbids is taken: {_all(w)[-300:]}"
  if sorted(to for to, text in w.says if "Decided: b\nwhich form?\nmain" in text) != ["door", "store"]: return f"the result goes to {w.says}"

def close(texts, Walk):
  """Of two that are close, the one that nobody minds most is taken at once. Who does not answer holds nobody up."""
  w = _w(texts, Walk, "dx"); _does(w, "print(await decide('which form?', ['a', 'b'], ['src/store/a', 'src/door']))"); _live(w, "store", "door", "dx"); _live(w, "store", "door", "dx")
  asked = {w.open[n][2][0]: n for n in _open(w, "ask")}
  w.give(asked["dx"], {"weights": [90, 72], "why": "dx says so"}); w.give(asked["store"], {"weights": [60, 70], "why": "store says so"})
  while w.clock is not None and _open(w, "ask"): w.tick()
  if "Decided: b" not in _all(w) or "Not heard in time: door" not in _all(w): return f"it ends {_all(w)[-400:]}"

def lands(texts, Walk):
  """A landing names its paths alone and is timed from the first edit there. One that was refused says why, and its edits stay open."""
  w = _w(texts, Walk, "store"); _does(w, "await asyncio.gather(write('src/store/a', 'x'), write('lib/b', 'y')); print('it', await land('a title', ['src/store']))")
  for n in _open(w, "bash"): w.give(n, [0, '{"others": {}}'])
  for n in _open(w, "write"): w.give(n, True)
  def ends(*said):
    [n] = _open(w, "bash"); command = w.open[n][2][0]; w.now += 60; w.give(n, [*said])
    [n] = _open(w, "bash"); kept = json.loads(w.open[n][2][1]); w.give(n, [0, '{"loud": null}'])
    return command, kept
  command, kept = ends(1, "E0308 in a.rs")
  if command != "make land 'a title' src/store" or kept["ok"] or not kept["first"]: return f"it lands by {command} and keeps {kept}"
  if "E0308" not in _all(w): return "who was refused does not read why"
  w.say(""); _does(w, "await land('a title', ['src/store'])"); first, second = kept["first"], ends(0, "main is abc")[1]
  if not second["ok"] or second["first"] <= first: return f"the edit of a landing that was refused is forgotten: {second}"
  w.say(""); _does(w, "await land('again', ['src/store'])")
  if ends(0, "main is abd")[1]["first"] is not None: return "an edit that landed counts again"
  w = _w(texts, Walk, "store", land=""); _does(w, "await land('a title', ['src/store'])"); [n] = _open(w, "bash")
  if "git commit" not in w.open[n][2][0] or w.open[n][2][1] != "a title": return f"with no command of the project it runs {w.open[n][2]}"

def meets(texts, Walk):
  """Who begins to change a file reads who else has an open edit there, once and with no reply for it, and who had one hears of the landing that took it."""
  w = _w(texts, Walk, "store"); _does(w, "say('I begin'); a = write('src/store/a', 'x'); b = write('src/store/a', 'xy')"); asks = _open(w, "bash")
  if len(asks) != 1 or json.loads(w.open[asks[0]][2][1]) != {"who": "store", "path": "src/store/a"}: return f"it asks {[w.open[n][2] for n in asks]}"
  replies = len(_open(w, "reply")); w.give(asks[0], [0, '{"others": {"door": "23:50"}}'])
  if "holds an edit of door since 23:50" not in _all(w): return "he does not read who else changes it"
  if len(_open(w, "reply")) != replies: return "that he is told asks the model"
  for n in _open(w, "write"): w.give(n, True)
  w.say(""); _does(w, "await land('a title', ['src/store'])")
  for said in "main is abc", '{"loud": null, "took": {"door": ["src/store/a"]}}': [n] = _open(w, "bash"); w.give(n, [0, said])
  if not any(to == "door" and "src/store/a" in text for to, text in w.says): return f"who had the edit hears nothing: {w.says}"

def waits(texts, Walk):
  """A heavy command waits for a place by itself, and gives what it gives. A stop of it reaches the one that waits."""
  w = _w(texts, Walk); _does(w, "print('got', (await bash('cargo test', stdin='in', timeout=90)).code)"); [n] = _open(w, "bash")
  command, stdin, timeout, *_ = w.open[n][2]
  if "heavy 90 4" not in command or json.loads(stdin) != {"command": "cargo test", "stdin": "in", "disk": 5} or timeout < 3600: return f"it runs {w.open[n][2]}"
  if (named := getattr(w.furb.calls[n], "command", "")) != "cargo test": return f"a wait for it is named {named!r}"
  w.give(n, [0, "ok"])
  if "got 0" not in _all(w): return "what it gave is lost"
  w.say(""); _does(w, "got = await bash('cargo test', timeout=90, ok=None); print('it gave', got.code, got[:5])"); [n] = _open(w, "bash"); w.give(n, [124, "[waits for a place: 1 place, held by ada]\n[waits for a place: 4 GB free on the disk, 5 needed]\n[has its place]\nbegan\n\n[ended after 90 s, its timeout]\n[it waited 11 s for a place]\n"])
  if "it gave 124 began" not in _all(w): return f"one that its limit ended reads as {_all(w)[-300:]}"
  w.say(""); _does(w, "say('it runs'); c = bash('cargo test')"); w.say(""); _does(w, "c.cancel()")
  if _open(w, "bash"): return "a stop leaves the one that waits"
  w.say(""); _does(w, "say('once more'); c = bash('cargo test')"); w.say(""); _does(w, "stop(c.id)")
  if _open(w, "bash") or "nothing named" in _all(w): return "a stop by its name leaves the one that waits"
  w.say(""); _does(w, "stop(c.id)")
  if "nothing named" not in _all(w): return "a stop of one that is over says nothing"
  w = _w(texts, Walk, heavy="cargo|python3"); kit, more = w.furb.kits["team"], [1, 1]; real = kit.call
  kit.call = lambda *words, **given: more.pop() and real(*words, **given)  # one that wraps itself has no end
  _does(w, "print('got', (await bash('cargo test')).code)")
  if len(those := _open(w, "bash")) != 1 or json.loads(w.open[those[0]][2][1])["command"] != "cargo test": return f"a pattern that fits what gives a place makes {[w.open[n][2][:2] for n in those]}"

def tells(texts, Walk):
  """An expert reads what is his and who else there is, once, and again after a compaction. The owner of the tools is told what costs all the most."""
  w = _w(texts, Walk, "store")
  if _all(w).count("the expert of src/store") != 1: return f"he reads who he is {_all(w).count('the expert of src/store')} times"
  _does(w, "forget([], 'short')"); _files(w); w.say("")
  if _all(w).count("the expert of src/store") != 1: return "after a compaction he does not know what is his"
  _does(w, "print(await pace('the build'))"); [n] = _open(w, "bash")
  if not w.open[n][2][0].endswith("/team.py pace 'the build'"): return f"what is mended is told by {w.open[n][2][0]}"
  w.give(n, [0, "The last 20 landings"]); w.say("")
  if "The last 20 landings" not in _all(w): return "who asks how fast the work goes reads nothing"
  _does(w, "await report_delay('the build')"); [n] = _open(w, "bash"); w.give(n, [0, json.dumps({"loud": "the build: 15 minutes"})]); _live(w, "dx")
  if not any(to == "dx" and "15 minutes" in text for to, text in w.says): return "the owner of the tools hears nothing"
  _does(w, "await report_delay('the build')"); [n] = _open(w, "bash"); w.give(n, [0, json.dumps({"slower": "the build: 20 minutes"})]); _live(w, "dx")
  asked = [n for n in _open(w, "ask") if w.open[n][2][0] == "dx"]
  if len(asked) != 1 or "20 minutes" not in w.open[asked[0]][2][2]: return f"who owns the tools is not asked what is new: {w.open}"
  w.give(asked[0], {"cause": "The build is made twice.", "doing": "The second one goes."})
  if [text for to, text in w.says if to == "@people"] != ["Something new slows the work of all. The build is made twice. The second one goes."]: return f"a person reads {w.says}"
  w.says.clear(); _does(w, "await report_delay('the lock')"); [n] = _open(w, "bash"); w.give(n, [0, json.dumps({"slower": "the lock: 20 minutes"})]); _live(w, "dx")
  w.give(next(n for n in _open(w, "ask") if w.open[n][2][0] == "dx"), None, "Refused: not mine")
  if not any(to == "@people" and "the lock: 20 minutes. Nobody repairs it yet." in text for to, text in w.says): return f"nobody repairs it, and a person reads {w.says}"
  if "Experts:" in _all(_w(texts, Walk, "judge", {"bare": True})) or "Experts:" not in _all(_w(texts, Walk, "judge")): return "one that begins bare reads who the others are, or nobody does"

def renames(texts, Walk):
  """An expert whose name changes in the settings stays the same agent: the first agent renames each that lives, once, whoever needs him first does it too, and nobody begins a second one."""
  texts = {**texts, "agents": texts["agents"] + "\nasync def rename(old, new, *_):\n  me.renamed = [*getattr(me, 'renamed', []), [old, new]]\n  return new\n"}
  new = {"experts": [{**EXPERTS[0], "name": "vault", "was": ["store"]}, *EXPERTS[1:]]}
  did = lambda w: getattr(w.furb.me, "renamed", [])
  w = _w(texts, Walk)
  for more in {}, {"was": ["tools"]}:  # a change of the settings can come as several events
    w.kits["team"][2] = {**GIVEN, "experts": [*new["experts"][:2], {**EXPERTS[2], **more}]}; w.step("kit", *w.kits["team"]); w.now += 1.1; w.step("tick"); _files(w)
  _live(w, "store", "store2", "door"); _live(w, "vault", "vault2", "door")
  if did(w) != [["store", "vault"], ["store2", "vault2"]]: return f"the first agent renames {did(w)}"
  w.say(""); _files(w)
  if (n := _all(w).count("vault (was store): src/store")) != 1: return f"he reads the new names {n} times"
  for about in "src/store/a", "store", "vault":
    w = _w(texts, Walk, "judge", {}, **new)
    if _open(w, "talk"): return "one that another agent began renames too"
    _does(w, f"print('it is', await expert({about!r}))"); _live(w, "store", "door")
    if did(w) != [["store", "vault"]] or "it is vault" not in _all(w) or _talks(w, "begin"): return f"who asks for {about} renames {did(w)} and reads {_all(w)[-200:]}"
  refuses = {**texts, "agents": texts["agents"] + "\nasync def rename(old, new, *_): raise Refused('the name is taken')\n"}
  for living, reads in (["store"], "the name is taken"), (["store", "vault"], "it is vault"):  # somebody else gave it to him a moment ago
    w = _w(refuses, Walk, "judge", {}, **new); _does(w, "print('it is', await expert('vault'))"); _live(w, "store"); _live(w, *living)
    if reads not in _all(w): return f"with {living} alive after the name was refused he reads {_all(w)[-300:]}"
  w = _w(texts, Walk, "store", {}, **new)
  if "You are store, the expert of src/store" not in _all(w): return "before his new name he does not know what is his"
  w.step("named", "vault", "@ann"); [n] = _open(w, "bash")
  if json.loads(w.open[n][2][1]) != {"old": "store", "new": "vault"}: return f"what is kept by his old name is told {w.open[n][2]}"
  if not getattr(w.furb.me, "kept", False): return "with his new name he does not stay"

def repairs(texts, Walk):
  """A text with a fault asks its expert alone, with all of it, and a person reads one line with his name. One that is of nobody asks the first agent."""
  why = "Traceback (most recent call last):\n  File a.py, line 3\nSyntaxError: a word is missing"
  for path, who in ("/x/.build/src/store/a.py", "store"), ("/x/.build/lib/a.py", "main"):
    w = _w(texts, Walk); _does(w, "say('I rest')"); w.says = []
    w.step("untaken", path, why)
    if who == "store": _live(w, "store", "door")
    asked, told = len(_open(w, "reply")), [text for to, text in w.says if to == "@people"]
    if asked != (who != "store") or [to for to, text in w.says if why in text] != ["store"] * (who == "store"): return f"a fault of {who} asks {asked} replies here and says {w.says}"
    if len(told) != 1 or who not in told[0] or "\n" in told[0] or "Traceback" in told[0]: return f"a person reads {told}"
    if who != "store" and why not in _all(w): return "the first agent does not read the fault"

def stands(texts, Walk):
  """An expert who worked for an hour and ended nothing is asked at once for the cause. A person reads it with what was changed, and an hour later the expert alone reads how much he ended since. A landing, an answer, rest or a wait for a limit brings no question."""
  said = lambda w: [text for to, text in w.says if to == "@people"]
  asked = lambda w: [n for n in _open(w, "ask") if w.open[n][2][0] == w.furb.me.name]
  def works(w, code="await bash('ls')", minutes=9, first=0):
    if not _open(w, "reply"): w.say("ask99")
    for n in _open(w, "bash") if not _open(w, "reply") else []: w.give(n, [0, ""])  # where git stands is looked at before a reply
    w.now += 60 * first; _does(w, code); w.now += 60 * minutes
    for n in _open(w, "bash"): w.give(n, [0, '{"loud": null}'])
  def begun(name="store"):
    w = _w(texts, Walk, name); _does(w, "say('I begin')"); w.step("ask", "ask99", "str", "work", []); return w
  for how, name in ("nothing", "store"), ("landed", "store"), ("landed by hand", "store"), ("answered", "store"), ("nothing for others", "store"), ("limit", "store"), ("rested", "store"), ("no expert", "judge"):
    w = begun(name)
    for n in range(6 if how == "limit" else 8):
      if n == 4 and how == "answered": w.step("ask", "ask98", "str", "more", [])
      if n == 4 and how == "nothing for others": w.step("ask", "ask98", "str", "a question of its own", [], "store")
      code = "await land('a title', ['src/store'])" if n == 4 and how == "landed" else "await bash('make land it src/store')" if n == 4 and how == "landed by hand" else "answer('it holds', 'ask98')" if n == 5 and how in ("answered", "nothing for others") else "answer('it holds')" if n == 4 and how == "rested" else "await bash('ls')"
      works(w, code, first=60 if n == 4 and how == "limit" else 0)
      if n == 4 and how == "rested": w.now += 7200; w.step("ask", "ask99", "str", "work", [])
      if asked(w): break
    if bool(asked(w)) != (how[:7] == "nothing"): return f"{how}: after {n + 1} replies it is asked {[w.open[a][2][2][:80] for a in asked(w)]}"
    if how != "nothing": continue
    [one] = asked(w)
    known = re.search(r're\.match\(r"(.+?)", ', open("kits/team/window.py").read())[1]
    if not re.match(known, w.open[one][2][2]): return "the window does not know its own question"
    w.give(one, {"cause": "It was one large piece.", "changed": "It lands in parts now."})
    if len(said(w)) != 1 or not all(word in said(w)[0] for word in ("store", "one large piece", "in parts now")): return f"a person reads {said(w)}"
    for n in range(4): works(w, "await land('a title', ['src/store'])", 16)
    works(w)
    if asked(w) or len(said(w)) != 1: return f"an hour later a person reads {said(w)[1:]}"
    if not re.search(r"in parts now\. In the \d+ minutes after it you ended 4 of", _all(w)): return "the expert does not read what came of his change"
    for n in range(8): asked(w) or works(w)
    if not asked(w): return "a second hour with nothing is not looked into"

def alones(texts, Walk):
  """A step that many meet begins once each one whom it touches has ended what he has open, or after ten minutes. Each of them sleeps through it, and is woken and told how it ended, also when it failed or when one of them says no. The first agent is asked and never paused, and one whom somebody else paused stays so."""
  one = lambda name, by="main", waits=("bash1",): {"name": name, "by": by, "asks": {"ask7": {"waits": [*waits]}} if waits else {}, "spent": {}}
  for how in "well", "failed", "no", "late", "held":
    w = _w(texts, Walk, "dx"); w.now, open_ = 1000.0, {"store": ["src/store/a"], "main": ["src/store/b"], "gone": ["src/store/c"]}
    waits = ["ask55"] if how == "held" else ["bash1"]
    def gives():
      """What is outside answers, but for the step and what is asked of the others."""
      for _ in range(9):
        for n in _open(w, "bash"):
          word = re.search(r"team\.py (\w+)", w.open[n][2][0])
          if word: w.give(n, [0, json.dumps({"open": open_} if word[1] == "open" else {})])
        for n, _ in _talks(w, "agents"): w.give(n, [one("main", None), one("dx"), one("store", waits=waits), one("door"), one("bench"), one("door2", waits=())])
    sent = lambda: [(words[0], words[1]["command"].split()[0]) for _, words in _talks(w, "command")]
    _does(w, "try: print('it ' + 'gave', await alone('git mv src lib', ['src'], 'the folders get new names'))\nexcept Refused as x: print('it refused', x)"); gives()
    asked = {w.open[n][2][0]: n for n in _open(w, "ask")}
    if {*asked} != {"main", "store", "door"}: return f"it asks {[*asked]}"
    if "src/store/a" not in w.open[asked["store"]][2][2] or sent() or any(w.open[n][2][0] == "git mv src lib" for n in _open(w, "bash")): return "it begins before they are ready, or who has an open edit does not read which"
    for name in ("main", "door"): w.give(asked[name], {"ready": not (how == "no" and name == "door"), "why": "my build runs"}); gives()
    if how in ("late", "held"): w.now = 1601.0; w.step("tick"); gives()
    else: w.give(asked["store"], {"ready": True, "why": ""}); gives()
    slept = [] if how == "no" else ["door"] if how == "held" else ["store", "door"]
    if how != "no" and sorted(sent()) != sorted((name, "/pause") for name in slept): return f"{how}: before the step it says {sent()}"
    if how != "no" and (told := [to for to, _ in w.says if to]): return f"{how}: before the end it tells {told}"
    for n, _ in _talks(w, "command"): w.give(n, "")
    gives()
    step = [n for n in _open(w, "bash") if w.open[n][2][0] == "git mv src lib"]
    if len(step) != (how != "no"): return f"{how}: the step runs {len(step)} times"
    for n in step: w.give(n, [int(how == "failed"), "src is lib now"])
    gives()
    if sorted(name for name, word in sent() if word == "/resume") != sorted(slept): return f"{how}: after the step it says {sent()}"
    for n, _ in _talks(w, "command"): w.give(n, "")
    gives()
    told = {to: text for to, text in w.says if to}
    want = {"failed": "It failed", "no": "my build runs"}.get(how, "It is done\nsrc is lib now")
    if {*told} != {"main", "store", "door"} or not all(want in text for text in told.values()): return f"{how}: how it ended is told as {told}"
    if ("it gave" in _all(w)) != (how in ("well", "late", "held")): return f"{how}: who called it reads {_all(w)[-300:]}"
    if "gone: src/store/c" not in _all(w) and how != "no": return "he does not read what stayed open"

def takes_next(texts, Walk):
  """An expert with nothing left takes the open lines of his part by himself. The same lines wake him no more, and a new one does. Who owes an answer, waits for a call, is a second agent of the part or has no command to ask is left alone."""
  asked = lambda w: [n for n in _open(w, "ask") if w.open[n][2][0] == w.furb.me.name]
  def looks(w, *rows, minutes=6, cut=0):
    """What it is asked while these lines are open and nobody speaks for so long. The first lists can be cut."""
    end = w.now + 60 * minutes
    while w.clock is not None and w.clock <= end and not asked(w):
      w.tick()
      for _ in range(3):
        _live(w, "store", "store2")
        for n in _open(w, "bash"):
          if cut and w.open[n][2][0].startswith("list "): cut -= 1; w.give(n, None, "it took more than 120 s")
          elif w.open[n][2][0] != "long": w.give(n, [0, "\n".join(rows) if w.open[n][2][0].startswith("list ") else ""])
    w.now = max(w.now, end); return [w.open[n][2][2] for n in asked(w)]
  ours, his = "now   opens   src/store/a.rs ✗ It opens at once.\n          FAULT too slow", "now   opens   src/store/door.rs · It has a door."
  def rests(name="store", code="say('I begin')", **more): w = _w(texts, Walk, name, **{"next": "list {part}", **more}); _does(w, code); w.step("tick"); return w
  w = rests()
  got = looks(w, ours, his)
  if len(got) != 1 or not all(word in got[0] for word in ("src/store/a.rs", "FAULT too slow")) or "door.rs" in got[0]: return f"at rest it is asked {got}"
  if "list src/store" not in w.ran.values(): return f"it asks for no list of its part: {w.ran}"
  w.give(asked(w)[0], "a.rs waits for a key of a person")
  if got := looks(w, ours.replace("too slow", "slower"), his, minutes=90): return f"the same line wakes it again: {got}"
  got = looks(w, ours, "now   opens   src/store/b.rs · It is new.", minutes=40)
  if len(got) != 1 or "b.rs" not in got[0] or "a.rs" in got[0]: return f"a new line gives {got}"
  if len(got := looks(rests(), ours, minutes=90, cut=1)) != 1: return f"a list that was cut ends its looks: {got}"
  owes = rests(); owes.step("ask", "ask99", "str", "work", [])
  for how, w in {"it owes an answer": owes, "a call of it runs": rests(code="bash('long')\nsay('I begin')"), "it is the second of its part": rests("store2"), "no command is named": rests(next=""), "it is no expert": rests("reader")}.items():
    if got := looks(w, ours): return f"while {how} it is asked {got}"

def goes_there(texts, Walk):
  """The program for another machine is given the commands that its pattern names, and none that reads words given to it. With no program or no pattern all stay here."""
  def there(command, stdin="", **more):
    w = _w(texts, Walk, **more); _does(w, f"await bash({command!r}, stdin={stdin!r})"); [n] = _open(w, "bash"); return json.loads(w.open[n][2][1]).get("there")
  both = {"elsewhere": "far --only", "elsewhere_for": "^cargo test"}
  got = [there("cargo test", **both), there("cargo run", **both), there("cargo test", "in", **both), there("cargo test", elsewhere="far"), there("cargo test", elsewhere_for="^cargo")]
  if got != ["far --only", None, None, None, None]: return f"these go to another machine: {got}"

SCENES = {"a command for another machine": goes_there, "an expert with nothing left": takes_next, "an hour with no end": stands, "a step alone": alones, "a text with a fault": repairs, "an expert has a new name": renames, "an expert stays": stays, "who knows a part": knows, "a decision of those whom it touches": decides, "a close decision": close, "a landing": lands, "two change one file": meets, "a place for what is heavy": waits, "who is who": tells}

def heavy_waits(w):
  """A heavy command that finds no place shows once, under the words that the agent wrote, and says that it waits. What it wrote then stands alone."""
  import fcntl, subprocess
  subprocess.run(["git", "init", "-q", str(w.room)], check=True); (w.room / ".git/team").mkdir()
  settings = w.base / "home/furb.toml"; settings.write_text(settings.read_text() + "kits.team.places = 1\nkits.team.heavy = '^echo '\n")
  with open(w.room / ".git/team/place0", "w") as place:
    fcntl.flock(place, fcntl.LOCK_EX)
    w.until("to main +script"); w.rest(1); w.type("go\r"); w.until("waits: 1 place, other commands go first +echo"); w.until("Waiting for a place, 1 command"); w.shown("heavy_waits")
    assert "stopped" not in w.text() and "team.py" not in w.text(), f"the command does not show as his own:\n{w.text()}"
    w.rest(1.5); w.kill(); w.open(); w.until("to main +script"); w.rest(1); w.until("waits: 1 place", 25)
    assert "Waiting for a place, " in w.text() and "team.py" not in w.text(), f"a window that opens while it waits shows what it is made of:\n{w.text()}"
  w.until("It is done"); w.rest(1)
  assert not any(word in w.text() for word in ("stopped", "team.py", "has its place")), f"after its wait it shows what it is made of:\n{w.text()}"
  w.press(*w.find("echo loudly")); w.until(r'"ly"\) +loudly')
  assert "[waits for a place" not in w.text(), f"what it wrote does not stand alone:\n{w.text()}"

WINDOWS = {"heavy_waits": ('got = await bash("echo loud" + "ly")\nassert got.startswith("loudly"), got\nsay("It is " + "done")', heavy_waits)}
WINDOW_PLANTS = {"heavy_waits": ('a.words[0], a.heavy = json.loads(a.words[1])["command"], True', "a.heavy = True")}
