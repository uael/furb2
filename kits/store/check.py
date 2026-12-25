"""A kit from a repository comes, is renewed and goes, and one that an agent makes serves this session alone until it moves out: its verbs, its commands and its part of the window."""
LINES = {"/make_kit tools on=no": {"name": "tools", "on": False}, "/make_kit tools place=mine": {"name": "tools", "place": "mine"}, "/install ada/kits kit=one": {"repository": "ada/kits", "kit": "one"}, "/publish tools license=Apache-2.0": {"name": "tools", "license": "Apache-2.0"}}
WORDS = {("make_kit", "place"): ("session", "session"), ("make_kit", "files"): ("{'a.txt':'x'}", {"a.txt": "x"}), ("install", "place"): ("session", "session"), ("install", "seen"): ("", "")}
WRITES = {"store.py install": '{"name": "some", "title": "Some", "sha": "abc1234", "date": "2 May 2026", "does": []}'}
PROGRAMS = ["def helps(): return 1\nprint(await make_kit('tools', helps))", "print(await make_kit('tools', on=False))", "print(await install('ada/furb-kit'))", "await upgrade()", "await uninstall('kit')", "await publish('kit')", "await install('ada/kits', kit='one', version='v1')"]
PLANTS = [
  ("a kit that does not run is told as running", 'if why := await _refused(name): raise Refused(f"The kit {name} is there', 'if why := "": raise Refused(f"The kit {name} is there'),
  ("a kit is gone and still on", '  await config(f"kits.{name}.on", "no")\n', ""),
  ("a line of settings stays for a kit that is gone", 'await config(key, "default", place=place)', "pass"),
  ("a kit that is tried here is on for all", '  if place == "session": await config(f"kits.{name}.on", "no", place="mine")', '  if False: await config(f"kits.{name}.on", "no", place="mine")'),
  ("an agent says that a person read its page", 'if not (seen and hearer(asking.get()).who[:1] == "@"):', "if not seen:"),
  ("he said no and it comes", 'if why and not await _agrees(why, "Install it"): raise', 'if why and await _agrees(why, "Install it") is None: raise'),
  ("he said no and what is new comes", 'if not await _agrees(said, "Take it"):', 'if await _agrees(said, "Take it") is None:'),
  ("he said no and it goes out", 'if not await _agrees(said, "Publish it", "What was public once nobody takes back."):', 'if await _agrees(said, "Publish it") is None:'),
  ("what goes out is not what he read", '"--seen=" + new, program', '"--seen=", program'),
  ("a kit of this session runs in each session of the folder", "default = false", "default = true"),
  ("another session of the folder writes over it", 'folder, key = f"{await _here()}/{name}"', 'folder, key = f".furb/kits/{name}"'),
  ("a kit that came with furb loses its place", "if name in kits and not there and not stands:", "if False:"),
  ("a kit is on for all though it was for some", '"default" if to else "yes"', '"yes"'),
  ("code that changed reaches nobody", "    if why := await _refused(name): raise Refused(f\"The kit {name} does not run, and", "    if why := '': raise Refused(f\"The kit {name} does not run, and"),
  ("a file of a kit goes to another folder", ' or ".." in one.split("/")', ""),
  ("a command that says nothing of itself goes to others", "if place in _PLACES and (bare := ", "if False and (bare := "),
  ("a script is left behind", "new = {**files, **({", "new = {**({"),
  ("off and on at once end in any order", "  async with _turns[name]: return", "  return"),
  ("two that change a kit at once are both refused", "          if tries == 3: raise", "          raise"),
  ("code that cannot run is given to each agent", 'compile(text, name, "exec")', "pass"),
  ("a kit that is taken back runs on", '  await config(key, "no", place=place)\n', ""),
  ("a kit of the project is written over", "if stands and (there or code or window or files):", "if False:"),
  ("who reads the project meets the name of an agent", "if place in _PLACES and f'{_FOR}\"' in toml:", "if False:"),
  ("a kit that moved is still set in the session", '  if here: await config(key, "default", place="session")\n', ""),
  ("a move that failed is told as done", "    if got[0]: raise", "    if False: raise"),
  ("a def that names a module of Python runs without it", "  code = _with_imports(code)\n", ""),
  ("an agent goes on before the others have the kit", "  if to: await asyncio.gather(", "  if to: asyncio.gather("),
]

def makes(texts, Walk):
  """An agent makes a kit of its defs for this session, for some agents and then for all, changes it and takes it back. One that is not its own stays as it is."""
  w = Walk(texts, ["store"]); did = []
  good = lambda kind, words: [0, "/h/sessions/one"] if kind == "bash" and "TMPDIR" in words[0] else w.good(kind, words)
  w.step("ask", "ask9", "int", "work", [])
  def do(code, keep=()):
    did.clear(); was = len(w.furb.history)
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", *keep)), None):
      name, (kind, _, words) = found; did.append((kind, *words))
      w.give(name, True if kind == "ask" else good(kind, words))
    return "\n".join(text for _, text in (w.furb.history + w.furb.inbox)[was:])
  at, on = "$FURB_HOME/sessions/one/.furb/kits/tools/", lambda value: ("config", "kits.tools.on", value, "session")
  got = do("def land(branch):\n  'Land a branch.'\n  return branch\nprint(await make_kit('tools', land))")
  if {k: v for k, v in w.disk.items() if at in k} != {at + "kit.toml": "about = \"What agent1 made for this session\"\ndefault = false\n", at + "agent.py": "def land(branch):\n  'Land a branch.'\n  return branch\n"}: return f"it makes {w.disk}, and reads {got}"
  if on("yes") not in did or did[-1] != ("reload",): return f"the kit is new, and there ran {did}"
  got = do("print(await make_kit('tools', 'def land(): return 2'))")
  if "return 2" not in w.disk[at + "agent.py"] or ("reload",) not in did: return f"its code changed, and there ran {did}"
  got = do("print(await make_kit('tools', 'def land(): return 2', to=['kid', me.name]))")
  if on("default") not in did or on("yes") in did or ("kit", "tools") not in did or not any(one[:2] == ("ask", "kid") and "await kit('tools')" in str(one[-1]) for one in did): return f"it is for two agents, and there ran {did}"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print(await make_kit('tools', 'def land(): return 2', to=['kid'])); print('gone on')", 100])
  while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None): w.give(found[0], good(found[1][0], found[1][2]))
  if any("gone on" in t[1] for t in w.furb.history + w.furb.inbox if t[0][:5] == "from "): return "it goes on before the other agent has the kit"
  w.give(next(n for n, a in w.open.items() if a[0] == "ask"), True)
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["me.cwd = 'src'; print(await make_kit('tools', 'def land(): return 3'))", 100]); raced = False
  while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
    if found[1][0] == "write" and not raced: w.disk[at + "agent.py"] = "def land(): return 4"; raced = True
    w.give(found[0], good(found[1][0], found[1][2]))
  if w.disk[at + "agent.py"] != "def land(): return 3" or not raced: return f"another agent changed it meanwhile, and there stands {w.disk[at + 'agent.py']}"
  got = do("print(await make_kit('tools', on=False))")
  if on("no") not in did: return f"it is taken back, and there ran {did}"
  do("await make_kit('tools', 'def land(): return 3', files={'count.py': 'print(1)', 'skills/count/SKILL.md': 'how'})")
  if (w.disk.get(at + "count.py"), w.disk.get(at + "skills/count/SKILL.md")) != ("print(1)", "how"): return f"its script and its skill are left behind: {w.disk}"
  for code, stands in ("def lines(path):\n  'Count.'\n  return bash(shlex.join(['wc', path]) + json.dumps(1))", "import json, shlex\n{}"), ("import shlex\ndef lines(path): return shlex.quote(path)", "{}"), ("def lines(json): return json.x", "{}"), ("'What it gives.'\nfrom __future__ import annotations\ndef lines(path): return shlex.quote(path)", "'What it gives.'\nfrom __future__ import annotations\nimport shlex\ndef lines(path): return shlex.quote(path)"):
    got = do(f"await make_kit('tools', {code!r})")
    if w.disk[at + "agent.py"] != stands.format(code): return f"the code {code!r} stands as {w.disk[at + 'agent.py']!r}, and reads {got[-300:]}"
  for code, why in ("'tools', 'x = 1', files={'../a.py': 'x'}", "beside kit.toml"), ("'tools', 'x = 1', files={'agent.py': 'x'}", "beside kit.toml"), ("'store', 'x = 1'", "take another name"), ("'bad', 'def ('", "SyntaxError"), ("'none'", "give it code"), ("'none', on=False", "no kit none"):
    was = {**w.disk}; got = do(f"await make_kit({code})")
    if why not in got or w.disk != was: return f"make_kit({code}) reads {got[-300:]}"

def in_turn(texts, Walk):
  """He turns a kit off and on again at once. Each takes some calls, and the second one ended first, so the kit stayed off."""
  w = Walk(texts, ["store"]); sets = []
  w.disk.update({"$FURB_HOME/sessions/one/.furb/kits/tools/kit.toml": 'about = "Tools"\ndefault = false\n', "$FURB_HOME/sessions/one/.furb/kits/tools/agent.py": "def land(): return 1"})
  w.command("/make_kit tools on=no"); w.command("/make_kit tools")
  while found := [(n, a) for n, a in w.open.items() if a[0] != "reply"]:
    name, (kind, _, words) = found[-1]; sets += words[1:2] * (kind == "config" and words[0] == "kits.tools.on")
    w.give(name, [0, "/h/sessions/one"] if kind == "bash" and "TMPDIR" in words[0] else w.good(kind, words))
  if sets != ["no", "yes"]: return f"off and then on set {sets}"

def moves(texts, Walk):
  """A kit that proved itself goes to the project or to the person with no code given again, and one that stands there stays as it is."""
  w = Walk(texts, ["store"]); did, fails = [], []
  w.step("ask", "ask9", "int", "work", [])
  def good(kind, words):
    if kind != "bash": return w.good(kind, words)
    if "TMPDIR" in words[0] and " mv " not in words[0]: return [0, "/h/sessions/one"]
    if fails: return [1, "mv: no space"]
    goal = words[0].split('"')[-2]
    for path in [path for path in w.disk if path.startswith(at)]: w.disk[f"{goal}/{path[len(at):]}"] = w.disk.pop(path)
    return [0, ""]
  def do(code):
    did.clear(); w.say(""); was = len(w.furb.history)
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"print(await make_kit({code}))", 100])
    while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
      name, (kind, _, words) = found; did.append((kind, *words)); w.give(name, good(kind, words))
    return "\n".join(text for _, text in (w.furb.history + w.furb.inbox)[was:])
  at, sets = "$FURB_HOME/sessions/one/.furb/kits/tools/", lambda: [one[1:] for one in did if one[0] == "config"]
  do('"tools", "def land(): \'Land.\'; return 1"'); held = {**w.disk}
  got = do("'tools', place='project'")
  if "say in about" not in got or w.disk != held: return f"with no about it reads {got}"
  fails.append(1); got = do("'tools', place='project', about='Lands a branch'"); fails.clear()
  if "no space" not in got or sets(): return f"the move failed, there ran {did}, and it reads {got}"
  got = do("'tools', place='project'")
  if {k: v for k, v in w.disk.items() if "kits/tools" in k} != {".furb/kits/tools/kit.toml": 'about = "Lands a branch"\ndefault = false\n', ".furb/kits/tools/agent.py": "def land(): 'Land.'; return 1"}: return f"it moved, and there stands {w.disk}, and it reads {got}"
  if sets() != [("kits.tools.on", "yes", "project"), ("kits.tools.on", "default", "session")] or did[-1] != ("reload",) or "all who work in this folder" not in got: return f"it moved, there ran {did}, and it reads {got}"
  held = {**w.disk}
  got = do("'tools', 'def land(): return 2', place='project', about='Lands'")
  if "stands in .furb/kits/tools already" not in got or w.disk != held or sets(): return f"one stands there, there ran {did}, and it reads {got}"
  do("'tools', on=False, place='project'"); off = sets()
  do("'tools', place='project'")
  if off != [("kits.tools.on", "no", "project")] or sets() != [("kits.tools.on", "yes", "project")] or w.disk != held: return f"off and on again set {off} and {sets()}"
  got = do("'tools', 'def land(): return 3', place='mine', about='Lands mine'")
  if "land says nothing" not in got or sets(): return f"its command says nothing of itself, there ran {did}, and it reads {got}"
  do("'tools', 'def land(): \"Land.\"; return 3', place='mine', about='Lands mine'")
  if w.disk.get("$FURB_HOME/kits/tools/agent.py") != 'def land(): "Land."; return 3' or sets() != [("kits.tools.on", "yes", "session"), ("kits.tools.on", "yes", "mine"), ("kits.tools.on", "default", "session")]: return f"it is for the person, and there stands {w.disk}"
  broken = lambda kind, words, good=good: "taken\nnot taken: the kit bad: NameError" if kind == "reload" else good(kind, words)
  good, held = broken, {path for path in w.disk if "sessions/" not in path}
  got = do("'bad', 'x = y', place='project', about='Bad'")
  if "NameError" not in got or {path for path in w.disk if "sessions/" not in path} != held or sets() != [("kits.bad.on", "yes", "session")]: return f"it does not run here, and there ran {did}, and it reads {got}"
  for code, why in ("'tools', place='user'", "session, project or mine"), ("'tools', 'x = 1', place='mine', to=['kid']", "stays in it"):
    if why not in (got := do(code)): return f"make_kit({code}) reads {got[-300:]}"

def _comer(texts, Walk):
  """An agent beside a store that plays its part, with what then ran. what holds the question of the store and the answer of a person."""
  w = Walk(texts, ["store"]); did, what = [], {"asks": "", "yes": True, "news": "abc\nTake what is new in Hails?\n", "looks": "d1\nPublish Hails for everyone?\n"}
  w.step("ask", "ask9", "int", "work", [])
  def runs(works=True):
    while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
      name, (kind, _, words) = found; ours = kind == "bash" and next((one for one in ("asks", "uninstall", "install", "news", "upgrade", "holds", "looks", "goes") if f".py {one} " in words[0] + " "), "")
      did.append(" ".join(filter(None, map(str, words))) if kind == "config" else f"{kind} {words[0]}" if kind == "ask" else f"store {ours}" if ours else kind)
      if ours: got = [0, what["asks"] if ours == "asks" else "hails is gone.\n" if ours == "uninstall" else what["news"] if ours == "news" else "hails is at abc.\n" if ours == "upgrade" else what["looks"] if ours == "looks" else ("Hails is public" if "--seen=d1" in words[0] else "nothing named") if ours == "goes" else 'It takes the place of another.\n{"name": "hails", "title": "Hails", "sha": "abc", "date": "2026-12-01", "does": ["/hail"]}\n']
      elif kind == "ask": got = words[1].split("'")[1 if what["yes"] else 3]
      elif kind == "reload": got = "taken" + "\nnot taken: the kit hails: NameError: x" * (not works)
      elif kind == "config" and not words[1]: got = 'kits.hails.on = false  (h/furb.toml:5)\n    Greets\nkits.hails.size = 3  (h/furb.toml:6)\nkits.hails.way = "a"  (default)\n'
      else: got = w.good(kind, words)
      w.give(name, got)
  def do(code, works=True):
    did.clear(); was = len(w.furb.history)
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"print(await {code})", 100]); runs(works)
    return "\n".join(text for _, text in (w.furb.history + w.furb.inbox)[was:])
  return w, did, what, do, runs

def comes(texts, Walk):
  """A kit of a repository is turned on once it came, and what does not run says why, with the way out. One that goes is turned off before its folder is gone, and leaves no line in a file of settings, which would be a fault there."""
  w, did, what, do, _ = _comer(texts, Walk)
  comes_ = ["store asks", "store install", "kits.hails.on yes mine", "reload"]
  for code, runs, says, acts in (
    ("install('ada/hails')", True, "Hails is on, at abc of 2026-12-01. It adds /hail. It takes the place of another. /uninstall hails takes it away.", comes_), ("install('ada/hails')", False, "/upgrade hails takes a repaired one", comes_),
    ("install('ada/hails', place='session')", True, "Hails is on in this session, at abc", ["store asks", "store install", "kits.hails.on no mine", "kits.hails.on yes session", "reload"]),
    ("install('ada/hails', place='project')", True, "and not in project", []),
    ("upgrade('hails')", True, "What is new runs from now on", ["store news", "ask @people", "store upgrade", "reload"]), ("upgrade()", False, "the text before it runs on: the kit hails: NameError", ["store news", "ask @people", "store upgrade", "reload"]),
    ("uninstall('hails')", True, "The kit hails is gone", ["store holds", "kits.hails.on no", "kits.hails", *[f"kits.hails.{key} default {place}" for key in ("on", "size") for place in ("session", "mine")], "store uninstall"])):
    if says not in (got := do(code, runs)) or did != acts: return f"{code} does {did} and not {acts}, and reads {got[-600:]}"

def asks_first(texts, Walk):
  """The first kit of somebody comes after a person said yes to what it can do. His own press on its page is that yes, and an agent that says so for him is asked all the same."""
  w, did, what, do, runs = _comer(texts, Walk)
  what["asks"] = "Install Hails, your first kit from ada?"; question = "ask @people"
  what["yes"] = False; got = do("install('ada/hails')")
  if did != ["store asks", question] or "since a person said no" not in got: return f"he said no, there ran {did}, and it reads {got[-600:]}"
  what["yes"] = True
  for code in "install('ada/hails')", "install('ada/hails', seen='abc')":
    if (got := do(code)) and did[:3] != ["store asks", question, "store install"]: return f"{code} of an agent does {did}, and reads {got[-600:]}"
  did.clear(); w.command("/install ada/hails seen=abc"); runs()
  if did != ["store install", "kits.hails.on yes mine", "reload"]: return f"he read its page, and there ran {did}"

def news_first(texts, Walk):
  """What is new in a kit runs after a person read it and said yes, also when an agent asks for it. With nothing new nobody is asked."""
  w, did, what, do, runs = _comer(texts, Walk)
  what["yes"] = False; got = do("upgrade('hails')")
  if did != ["store news", "ask @people"] or "since a person said no" not in got: return f"he said no, there ran {did}, and it reads {got[-600:]}"
  did.clear(); w.command("/upgrade hails"); runs()
  if did != ["store news", "ask @people"]: return f"he said no to his own command, and there ran {did}"
  what["news"] = "\nhails is at its newest commit, abc.\n"; got = do("upgrade()")
  if did != ["store news"] or "newest commit" not in got: return f"nothing is new, there ran {did}, and it reads {got[-600:]}"

def goes_out(texts, Walk):
  """A kit of his goes to GitHub after he read what goes out and said yes, and with nothing new nobody is asked."""
  w, did, what, do, runs = _comer(texts, Walk)
  got = do("publish('hails')")
  if did != ["store looks", "ask @people", "store goes", "reload"] or "Hails is public" not in got: return f"he said yes, there ran {did}, and it reads {got[-600:]}"
  if "It does not run here any more" not in (got := do("publish('hails')", False)): return f"it runs no more, and it reads {got[-600:]}"
  what["yes"] = False; got = do("publish('hails')")
  if did != ["store looks", "ask @people"] or "hails stays here alone, since a person said no" not in got: return f"he said no, there ran {did}, and it reads {got[-600:]}"
  what["looks"] = "\nAll of hails is there already.\n"; got = do("publish('hails')")
  if did != ["store looks"] or "already" not in got: return f"nothing is new, there ran {did}, and it reads {got[-600:]}"

SCENES = {"a kit of his goes out after his yes": goes_out, "a kit of a repository comes and goes": comes, "the first kit of somebody waits for a yes": asks_first, "what is new in a kit waits for a yes": news_first, "an agent makes a kit": makes, "a kit moves out of its session": moves, "off and on at once end in their order": in_turn}

def marks(w):
  """An agent adds a widget to the window of this session, changes it and takes it back, with no restart and with the draft in its place."""
  w.until("to main +script"); w.type("Mark it\r"); w.type("a draft"); w.until("MARK one"); w.until("it is there"); w.until("a draft"); w.shown("made")
  w.type("\x15" + "/run await make_kit('mark', window=mark.replace('one', 'two'))\r"); w.until("MARK two")
  w.type("\x15" + "/make_kit mark on=no\r"); w.rest(2)
  assert "MARK" not in w.text(), w.text()

def made_kit(w):
  """A kit that an agent made stands as one that came with furb: its command in the list with what it does, what it gives with no program over it, and its switch in the settings with what the kit is for."""
  w.until("to main +script"); w.type("Make it\r"); w.until("it is there")
  w.type("/por"); w.until("/port +The port on which a service listens here +ports"); w.type("\x15/port web\r"); w.until("4300 for web"); w.rest(0.3)
  assert "Ran " not in w.text() and "echo" not in w.text(), "the command shows how it is made:\n" + w.text()
  w.type("/config\r"); w.until("Settings"); w.type("ports"); w.until(r"\n +ports +yes"); w.press(*w.find("ports +yes")); w.until("Which service listens on which port")

def _hub(w, filled=False):
  """A stand-in for GitHub, that the session of the window asks from now on."""
  import importlib.util, pathlib
  spec = importlib.util.spec_from_file_location("store_github", pathlib.Path(_hub.__code__.co_filename).with_name("try_github.py")); spec.loader.exec_module(its := importlib.util.module_from_spec(spec))
  hub = its.GitHub(w.base / "hub")
  if filled: its.some(hub)
  w.until("to main +script"); w.kill(); w.daemon(); w.env = {**w.env, **hub.signs_in()}; w.open(); w.until("to main +script")
  return hub

def finds_all(w):
  """He tried two changes of his window and finds both at the top of the list of kits, with what each changes. enter turns one off, which leaves the page at once, and on again, and the page of the other keeps it for all his sessions."""
  import time
  _hub(w); w.type("Try both\r"); w.until("MARK one"); w.until("CLOCK two"); w.until("both are there")
  w.type("/kits\r"); w.until("None yet"); w.until(r"\n +On here[\s▐]*\n"); w.until(r"Made here[\s▐]*\n +clock +on +Tells the hour +f7, a line at the top.*\n +mark +on +It changes a line at the top"); w.until("MARK one"); w.shown("finds_all")
  w.type("mark"); w.until("mark +on"); w.type("\r"); w.until(r"(?s)\A(?!.*MARK one)"); w.until("mark +off"); w.type("\r"); w.until("MARK one"); w.until("mark +on")
  w.type("\t"); w.until("It adds +a line at the top of the window"); w.until("mark +on in this session"); w.until("made here, for this session alone"); w.shown("finds_all_page"); w.type("k"); kept, end = w.base / "home/kits/mark", time.monotonic() + 60
  while not (kept / "kit.toml").is_file() and time.monotonic() < end: w.rest(0.3)
  w.until("yours, in all your sessions"); assert (kept / "window.py").is_file() and "It changes a line at the top of the window" in (kept / "kit.toml").read_text(), [*(w.base / "home").glob("kits/*")]
  w.type("\x1b"); w.until("Kits +\\d"); w.type("\x15"); w.until(r"(?s)Made here[\s▐]*\n +clock[^\n]*\n[\s▐]*\n"); w.type("\x1b"); w.until("MARK one")

def takes_one(w):
  """What others published stands in one row of the list of kits until he opens it. The page of one says who made it, what it adds and what it can do before any of it runs, one press installs it and one removes it, with nothing left of it."""
  import time
  link, settings = w.base / "home/kits/pocket", w.base / "home/furb.toml"
  w.resize(120, 40); hub = _hub(w, True); was = settings.read_text()
  w.type("/kits\r"); w.until(r"Kits +\d+ on "); w.until("2 kits on GitHub"); w.type("\r"); w.until(r"Subtitles +by maker, who makes furb +✶ 41"); w.until(r"Pocket +by someone +✶ 7 .*5mo"); w.shown("takes_one")
  assert "furb-old" not in w.text() and w.text().count("✶ 41") == 1, "one that came with furb stands among those to fetch:\n" + w.text()
  w.type("phone"); w.until(r"Kits +\d+ found"); w.press(*w.find("Pocket +by someone")); w.until("It adds +/pocket, a line at the top"); w.until("Version +" + time.strftime("%-d %B %Y", time.localtime(time.time() - 150 * 86400))); w.until("esc all kits.*\n(?s:.*)enter install"); w.until("the program pocket.js and commands of the shell"); w.until("all that you can do on this machine"); w.until("Your first kit from someone"); w.shown("takes_one_page")
  assert not link.exists() and not any("info/refs" in path for path in hub.asked), "it came before he said so"
  w.type("\r"); w.until("POCKET stands"); w.until(r"Pocket +on +by someone"); w.until(r"enter settings +o turn off +x remove"); w.until("It came from +someone/furb-pocket"); assert (link / "pocket.js").is_file(); w.shown("takes_one_on")
  w.type("\x1b"); w.until(r"Kits +\d+ found"); w.until(r"Pocket +by someone +on"); w.type("\t"); w.until("x remove"); w.press(*w.find("x remove")); w.until(r"Kits +\d+ found"); w.until(r"(?s)\A(?!.*POCKET stands)"); w.until("Pocket +by someone +✶ 7")
  assert not link.is_symlink() and [line for line in settings.read_text().split("\n") if line and line[0] != "["] == [line for line in was.split("\n") if line and line[0] != "["], settings.read_text()
  w.type("\x1b"); w.until(r"(?s)\A(?!.*Kits +\d+ found)"); assert "Could not read furb.toml" not in w.text(), w.text()

def takes_newer(w):
  """The page of a kit says when its repository holds a newer commit. A press shows what changes, and only his yes brings it."""
  import shutil
  w.resize(120, 44); hub, code = _hub(w, True), w.base / "home/kits/pocket/window.py"
  w.type("/install someone/furb-pocket\r"); w.until("your first kit from someone"); w.until("enter"); w.type("\r"); w.until("Pocket is on, at"); w.until(r"\A(?s:.{0,400})POCKET stands")
  hub.put("someone/furb-pocket", {"window.py": '@wrap("top")\ndef _(below): return column(below, text("POCKET " + "newer"))\n@key("f8")\ndef _(): "It opens the page"\n'}, "Say more at the top"); shutil.rmtree(w.base / "home/repos/.seen", ignore_errors=True)
  w.type("/kits pocket\r"); w.until("Pocket +by someone +on"); w.type("\t"); w.until(r"Newer +\d+ \w+ \d+, see what is new"); w.shown("takes_newer_page")
  w.press(*w.find("see what is new")); w.until("Take what is new in Pocket"); w.until("Say more at the top"); w.until("New in Pocket: f8"); w.shown("takes_newer"); assert "newer" not in code.read_text(), "it runs before he said so"; w.until("enter +answer")  # a question gets the keys after a second
  w.until("enter answer"); w.type("\r"); w.until("POCKET newer"); w.until("What is new runs from now on")
  w.type("/kits pocket\r"); w.until("Pocket +by someone +on"); w.type("\t"); w.until(r"(?s)\A(?=.*Version +\d+)(?!.*Newer +\d+)"); assert "newer" in code.read_text()

def publishes(w):
  """He opens a kit of his own and presses p. He reads what goes out, with its page, and one yes makes the repository, from which the kit runs on."""
  w.resize(120, 44); hub, kit = _hub(w, True), w.base / "home/kits/tally"
  kit.mkdir(parents=True); (kit / "agent.py").write_text('def tally():\n  """How many files stand here"""\n  return "3 files"\n'); (kit / "kit.toml").write_text('title = "Tally"\nabout = "Counts the files of a folder."\n')
  w.type("/kits tally\r"); w.until("Tally +off"); w.type("\t"); w.until("yours, in all your sessions"); w.until("p publish"); w.shown("publishes_page")
  w.type("p"); w.until("Publish Tally for everyone, as ada/furb-tally"); w.until("No key, private path or name of yours was found"); w.until("Try it in a minute"); w.until("What was public once nobody takes back"); w.until("Choose above"); w.shown("publishes")
  w.type("\r"); w.until("choose an answer first"); assert "ada/furb-tally" not in hub.repos, "it goes out before he said so"
  w.type("1"); w.until("enter +answer"); w.rest(0.6); w.type("\r"); w.until("Tally is public: "); w.shown("publishes_done")
  assert hub.repos["ada/furb-tally"]["topics"] == ["furb-kit"] and kit.is_symlink(), hub.repos
  w.type("/kits tally\r"); w.until("Tally +by ada"); w.type("\t"); w.until("It came from +ada/furb-tally")

def by_pointer(w):
  """Before the first words the pointer alone chooses all in the row of the input: a project, in which a new session begins, then the model, its effort and the kits. A kit that he turns off is off in the session, and the words that he then sends are answered there."""
  import os, re, subprocess
  hub = _hub(w)
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, **hub.env, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  shop = w.base / "shop"; shop.mkdir(); other = furb("sessions", "new", str(shop)); furb("--in", other, "say", "Feed the cat"); furb("sessions", "rename", other, "Feed the cat")
  w.kill(); w.size = 150, 40; w.open(); w.until(r"to main +script.*▪ .*\d+ kits", 60); w.until("Or go on with"); w.shown("by_pointer")
  row = r"(?<=▪ )" + w.room.name + r"(?= +\d+ kits)"
  w.press(*w.find(row)); w.until("Search your projects"); w.until("shop +.*1 session"); w.shown("by_pointer_project"); w.press(*w.find("shop +.*1 session")); w.until("What shall we do in shop", 60); w.until(r"to main +script.*▪ shop +\d+ kits", 30)
  w.press(*w.find("(?<=to main   )script")); w.until("script +current", 60); w.shown("by_pointer_model"); w.press(*w.find("script +current")); w.until(r"(?s)What shall we do in shop.*to main +script.*▪ shop +\d+ kits"); w.until("(?s)^(?!.*script +current)")
  w.rest(1); w.press(*w.find("(?<=script  )(default )?effort")); w.until("high"); w.shown("by_pointer_effort"); w.press(*w.find(r"\bhigh\b")); w.until(r"to main +script +high.*▪ shop")
  kits = int(re.search(r"(\d+) kits", w.text())[1]); w.press(*w.find(r"\d+ kits")); w.until("Search kits"); w.shown("by_pointer_kits"); w.type("plan mode"); w.until("Kits +1 found (?s:.*)Plan mode +on"); w.press(*w.find("Plan mode +on")); w.until("Plan mode +off")
  w.type("\x1b"); w.until(rf"▪ shop +{kits - 1} kits"); assert "false" in furb("--in", max((w.base / "home/sessions").iterdir(), key=lambda one: one.stat().st_ctime).name, "say", "/config kits.plan.on").lower(), "the session still has it on"
  w.type("Paint the door\r"); w.until("Begun: Paint the door"); assert not re.search(r"\d+ kits", w.text()), f"the row still offers the kits:\n{w.text()}"

BEGUN_ = 'said = [t[1] for t in history if t[0][:1] == "@"][-1]\nsay(f"Begun: {said}")'
WINDOWS = {"by_pointer": (BEGUN_, by_pointer), "takes_one": (BEGUN_, takes_one), "takes_newer": (BEGUN_, takes_newer), "publishes": (BEGUN_, publishes), "finds_all": ("""mark = "@wrap('top')\\ndef _(below): return column(below, text('MARK one'))"
clock = "@wrap('top')\\ndef _(below): return column(below, text('CLOCK two'))\\n@key('f7')\\ndef _(): return None"
await make_kit('mark', window=mark)
await make_kit('clock', window=clock, about='Tells the hour')
say('both are ' + 'there')""", finds_all), "made_kit": ("def port(name):\n  'The port on which a service listens here.'\n  return bash(f'echo 4{len(name)}00 for {name}')\nawait make_kit('ports', port, about='Which service listens on which port')\nsay('it is ' + 'there')", made_kit), "marks": ("""mark = "@wrap('foot')\\ndef _(below): return column(below, text('MARK one'))"\nawait make_kit('mark', window=mark)
say('it is ' + 'there')""", marks)}
WINDOW_PLANTS = {"publishes": ('if act in ("upgrade", "publish"): closes_()', 'if act == "upgrade": closes_()'), "takes_newer": ('new["sha"] != from_["base"][0] and', "False and"), "finds_all": ('" on=no" * (act == "off")', '""'), "by_pointer": ("""'yes' if act == 'on' else 'no'""", "'yes'"), "takes_one": ("""if "is gone" in str(said) and (p := Shelf.shown())""", "if False"), "made_kit": ("json.dumps(about or f'What", "json.dumps(f'What", "agent.py")}
