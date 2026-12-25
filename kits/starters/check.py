"""What a person meets first: what stands open in the folder, a real piece of work with no account, what does not work and its repair, and what another program holds here."""
import hashlib, json, os, pathlib, runpy, shlex, subprocess, tempfile, tomllib

def first_things(w):
  """What stands open in the folder is offered below the keys, beside the sessions to go on with. A press or the arrow puts one into the input and sends nothing, words of his own let all go, and enter sends the one that stands there."""
  w.resize(100, 30); w.until("to main +script")
  subprocess.run("git init -q -b main . && git config user.email ada@example.com && git config user.name ada && echo 1 > door.py && git add . && git commit -qm 'Paint the door' && git checkout -qb red-door && echo 2 > door.py && git commit -qam 'Red' && echo 3 > hall.py", shell=True, cwd=w.room, check=True)
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  shop = w.base / "shop"; shop.mkdir(); other = furb("sessions", "new", str(shop)); furb("--in", other, "say", "Feed the cat"); furb("sessions", "rename", other, "Feed the cat")
  w.kill(); w.open(); w.until(r"(?s)Or go on with.*Feed the cat.*Or begin with +↓\n +Review my changes in hall.py\n +Commit my changes.*\n +Say what is left to do on the branch red-door\n.*Work continues", 60); w.rest(1); w.shown("first_things")
  assert "come with furb" not in w.text(), f"who worked here before is met as a new one:\n{w.text()}"
  at = w.find("Review my changes"); w.press(*at); w.until("┃ Review my changes in hall.py"); w.rest(1)
  assert "What shall we do" in w.text(), f"the press sent it:\n{w.text()}"
  assert w.find("^ +Review my changes")[1] == at[1], f"the rows moved under the pointer:\n{w.text()}"
  w.type(" now"); w.until("┃ Review my changes in hall.py now"); w.until(r"(?s)\A(?!.*Or begin with)"); w.type("\x15"); w.until("Or begin with"); w.until("┃ Describe a task")
  for key, stands in (("B", "Review my changes"), ("B", "Commit my changes"), ("A", "Review my changes"), ("A", "Describe a task"), ("B", "Review my changes")): w.type(f"\x1b[{key}"); w.until(f"┃ {stands}")
  w.type("\r"); w.until("Begun: Review my changes in hall.py"); assert "Or begin with" not in w.text(), w.text()

def first_page(w):
  """Who is new here connects his accounts, lets furb ask before what is risky, sees his kits and what another program left, by the keys and by a press. The page stays through all of it, until his first word."""
  w.resize(100, 40); w.until(r"Claude +.*\n +ChatGPT +your ChatGPT plan, no key +sign in\n +Others +OpenRouter.* add\n", 60)
  w.until(r"furb runs commands without asking +ask me before risky ones\n +\d+ kits are on, and \d+ more come with furb +see and change"); w.rest(1); w.shown("first_page"); assert w.text().count(" kits") == 1, w.text()
  toml = w.base / "home/furb.toml"
  def stays(): assert "What shall we do in" in w.text(), f"the page went away:\n{w.text()}"
  w.type("\t"); w.rest(0.3); w.type("\x1b[B\x1b[B\x1b[B"); w.rest(0.3); w.type("\r")
  w.until(r"furb asks you before risky commands +undo", 60); stays(); assert "guard" in toml.read_text(), toml.read_text()
  w.rest(2); w.press(*w.find("undo")); w.until("furb runs commands without asking +ask me before", 60); stays()
  w.press(*w.find("see and change")); w.until(r"Kits +\d+ on"); w.type("\x1b"); w.until("What shall we do in"); w.until("see and change")
  (w.room / "CLAUDE.md").write_text("Run the tests first.\n"); (w.room / ".claude").mkdir(); (w.room / ".claude/settings.json").write_text('{"permissions": {"deny": ["Bash(rm:*)"]}}')
  w.until("Claude Code was used here +see what furb can take over", 60); w.shown("first_page_import")
  for wide, high in (68, 56), (60, 20): w.resize(wide, high); w.until("What shall we do in"); w.until("Prompt +Python"); w.rest(0.5); w.shown(f"first_page_{wide}x{high}")
  w.resize(100, 40); w.until("Describe a task"); w.type("go\r"); w.until(r"\n    It is done"); assert "ChatGPT" not in w.text() and "see and change" not in w.text(), w.text()

def first_notes(w):
  """Who is new here is told a thing once, at the moment when it first matters: what the program did, his changes and the agents. A press opens or hides it, his next words end it, the next session is silent, and /help shows them all."""
  subprocess.run("git init -q -b main . && git config user.email ada@example.com && git config user.name ada && echo 1 > a.py && git add . && git commit -qm 'Paint the door'", shell=True, cwd=w.room, check=True)
  toml = w.base / "home/furb.toml"
  w.resize(100, 40); w.until("see and change", 60); w.type("look\r"); w.until("Looked"); w.until("Press a line of the work to see what it did +hide"); assert "what changed" not in w.text(), w.text()
  w.type("write\r"); w.until("Wrote"); w.until("Read what changed, by file +read +turn /changes off +hide"); assert "Press a line" not in w.text(), w.text()
  w.press(*w.find("turn /changes off")); w.until("/changes is off +undo +hide", 60); w.press(*w.find("undo")); w.until("read +turn /changes off", 60); w.resize(68, 56); w.until("read +turn /changes off +hide"); w.rest(1); w.shown("first_notes_68x56"); w.resize(100, 40); w.until("read +turn"); w.rest(2)
  w.press(*w.find("read +turn")); w.until("door.py"); w.until("next change"); w.type("\x1b"); w.until("Message main"); assert "by file" not in w.text(), w.text()
  w.type("call\r"); w.until("Called"); w.until("Each agent has a talk of its own. Press one to go there +hide"); w.rest(1); w.type("\x1b"); w.until(r"(?s)\A(?!.*Each agent has)")
  for _ in range(60):
    if 'told = ["program", "changes", "agents"]' in toml.read_text(): break
    w.rest(0.5)
  else: raise AssertionError(f"what he had is not kept: {toml.read_text()}")
  assert "kits.starters.told" not in w.text(), w.text()
  w.type("/help\r"); w.until("What furb tells once"); w.until("Read what changed, by file +read")

BEGUN_ = 'said = [t[1] for t in history if t[0][:1] == "@"][-1]\nsay(f"Begun: {said}")'
WINDOWS = {"first_things": (BEGUN_, first_things), "first_page": ('say("It is done.")', first_page, {".keep": ""}), "first_notes": ("""said = [t[1] for t in history if t[0][:1] == "@"][-1]
if "look" in said: await bash("ls"); say("Looked")
elif "write" in said: await write("door.py", "red = 1"); say("Wrote")
else: await start_agent("judge"); say("Called")""", first_notes, {".keep": ""})}
WINDOW_PLANTS = {"first_things": ('if said: emit("fill", said)', 'if said: emit("fill", said); press("enter")'), "first_notes": ("if name not in had and", "if"), "first_page": ('return bool(re.match(r"/(config', 'return bool("" and re.match(r"/(config')}

# /demo

def demo(w):
  """The first page offers the demo while no model can answer. A press opens a session in which one kept run plays again: each step is told, the agents, the files and the tests are real, a word of his gets an answer, and the end names the way to a model of his own and back."""
  w.resize(100, 40); w.until("to main +script"); w.kill()
  toml = w.base / "home/furb.toml"
  toml.write_text(toml.read_text().replace('"script"', '"openrouter/maker/one"')); w.env = {**w.env, "OPENROUTER_API_KEY": ""}
  w.daemon(); w.open(); w.until("openrouter/maker/one answers once you are signed in to OpenRouter"); w.until("furb plays a real piece of work, no account +watch it"); w.rest(1); w.shown("demo_offer")
  w.press(*w.find("watch it")); w.until("Demo  The words of the model are kept|The demo stands", 90)
  if "The demo stands" in w.text(): w.press(*w.find("The demo stands"))
  w.until("Demo  The words of the model are kept", 60); w.shown("demo_begins")
  w.until(r"Play the tests +2 of 5", 60); w.shown("demo_tests")
  w.until(r"Repair the files, all at the same time +4 of 5", 60); w.rest(4)
  for wide, high in (60, 55), (150, 40), (198, 66): w.resize(wide, high); w.until("Demo  The words"); w.rest(0.5); w.shown(f"demo_{wide}x{high}")
  w.resize(100, 40)
  w.until("That was a real piece of work", 120); w.until("All 6 tests pass"); w.rest(1); w.shown("demo_over")
  assert "/login  sign in to a model of your own" in w.text(), w.text()
  shop = next((w.base / "home/state/starters").glob("*/shop"))
  assert subprocess.run(["python3", "-m", "unittest"], cwd=shop, stdin=subprocess.DEVNULL, capture_output=True).returncode == 0, "the tests of the project fail"
  w.type("are you there?\r"); w.until("nobody reads what you write here", 60); w.rest(1); w.shown("demo_answers")
  w.press(*w.find("/login  sign in")); w.until("Search providers"); w.shown("demo_login"); w.type("\x1b"); w.until("That was a real piece of work")
  w.press(*w.find("back  to your session")); w.until("openrouter/maker/one answers once", 60)

def demo_stop(w):
  """/demo works from any session, and a press stops it for good: the kept words never tell of work that was cut."""
  w.resize(60, 24); w.until("What shall we do in"); w.type("/demo\r")
  w.until("[1-5] of 5|The demo stands", 90)
  if "The demo stands" in w.text(): w.press(*w.find("The demo stands"))
  w.until("[1-5] of 5", 60); w.shown("demo_low")
  w.until("4 of 5", 90); w.rest(2); w.press(*w.find("■  stop")); w.until("The demo stopped here", 60); w.rest(1); w.shown("demo_stopped")
  w.type("/resume\r"); w.until("This replay was stopped and does not go on", 60); w.until("The demo stopped here", 60)
  w.rest(8); assert "All 6 tests pass" not in w.text() and "4 of 5" not in w.text(), f"it tells what did not happen:\n{w.text()}"
  w.press(*w.find("back  to your session")); w.until("What shall we do in", 60)

WINDOWS |= {"demo": ('say("ok")', demo), "demo_stop": ('say("ok")', demo_stop)}
WINDOW_PLANTS |= {"demo": ('bool(lacks and not me.far or begins_())', 'bool(begins_())'), "demo_stop": ('order(f"/stop agent={me.first}")', 'pass')}

# /doctor: what nobody reads in a file of settings becomes a comment, and all else of the file stays as it is

FILE = "~/.config/furb/furb.toml"
TOML = """model = "sonnet"  # mine
[kits.skins]
on = true
rows = [
  "a # [b",
  "c",
]

[kits.team]
on = true
"skins" = "kits.skins"
[project."~/src/a.b".kits.skins]
on = false
[limits]
in = { x = 1 }
"""
PROGRAMS = [f"await mend_setting('kits.skins', {FILE!r})"]
WORDS = {("mend_setting", "key"): ("kits.skins", "kits.skins"), ("mend_setting", "file"): (FILE, FILE)}
COMMANDS = [f"/mend_setting key=kits.skins {FILE}"]
LINES = {f"/mend_setting key=kits.skins {FILE}": {"key": "kits.skins", "file": FILE}}
PLANTS = [
  ("only the first line of a long value goes", "yield [*table, *_path(name[0] + \" 0\")], n, last", "yield [*table, *_path(name[0] + \" 0\")], n, n"),
  ("the part of a folder keeps what is gone", 'path[2:] if path[:1] == ["project"] else path', "path"),
  ("another setting goes along", "_without(tomllib.loads(new), []) != _without(was, want)", "False"),
  ("a file that nobody can read is written", "raise Refused(f\"{file} cannot be read at all: {no}. Mend that line first\") from None", "was, those = {}, [(0, 0)]"),
  ("it stands in the file and is read no more until a new start", "  await reload()\n", ""),
]

def files(walk): return {FILE: TOML}

def _asked(texts, Walk, text, key="kits.skins"):
  """The one write of the verb, as (what it wrote or None, all that its agent reads)."""
  w = Walk(texts, ["starters"]); w.say(""); of = lambda kind: [name for name, call in w.open.items() if call[0] == kind]
  w.give(of("reply")[0], [f"await mend_setting({key!r}, {FILE!r})", 100]); w.give(of("read")[0], text)
  wrote = w.open[of("write")[0]][2][1] if of("write") else None
  if wrote is not None: w.give(of("write")[0], True)
  if wrote is not None and not of("reload"): return None, "the settings are not read again"
  if wrote is not None: w.give(of("reload")[0], True)
  return wrote, str(w.furb.history + w.furb.inbox)

def commented(texts, Walk):
  """A kit that is gone takes its table, its long values and the part of one folder along. A word of the same name elsewhere stays."""
  want = TOML
  for part in '[kits.skins]\non = true\nrows = [\n  "a # [b",\n  "c",\n]', '[project."~/src/a.b".kits.skins]\non = false': want = want.replace(part, "\n".join("# " + row for row in part.split("\n")))
  got, reads = _asked(texts, Walk, TOML)
  if got != want: return f"it wrote {got}, and its agent reads {reads}"
  if (got := _asked(texts, Walk, TOML, "limits.in")[0]) != TOML.replace("in = {", "# in = {"): return f"one value: {got}"

def unmendable(texts, Walk):
  for text, key, why in (("a = [", "a", "cannot be read at all"), (TOML, "kits.gone", "stands nowhere"), ('kits = { skins = { on = true }, team = { on = true } }\n', "kits.skins", "stands nowhere"), (TOML, "limits.in.x", "stands nowhere"), ("[[a.b]]\nx = 1\n[[a.b]]\nx = 2\n", "a.b.x", "together with other")):
    got, reads = _asked(texts, Walk, text, key)
    if got is not None or why not in reads or "Refused" not in reads: return f"{key} in {text!r}: it wrote {got}, and its agent reads {reads}"

SCENES = {"a kit that is gone": commented, "what cannot be taken out alone": unmendable}

def repairs(w):
  """What does not work stands in /doctor with why. One press repairs each, the list stays, and at the end one row says that all works."""
  file = w.base / "home/furb.toml"; had = file.read_text(); w.kill()
  for name, text in ("dead", "raise ValueError('no such thing')"), ("gauges", "@wrap('checks')\ndef _(below): return [*(below or []), {'name': 'the pump', 'why': own.no, 'says': 'start it', 'does': lambda: setattr(own, 'no', '')}]\nown = state('gauges', no='it stands')"):
    (kit := w.base / "home/kits" / name).mkdir(parents=True); (kit / "kit.toml").write_text('about = "one more"\ndefault = true\n'); (kit / "window.py").write_text(text)
  file.write_text(had + 'kits.agents.long_wait = "many"\n[kits.skins]\nlook = "red"\n[limits]\nx = 1\n'); w.open()
  w.until("to main +script"); w.type("/doctor\r")
  w.until(r"(?s)To repair.*kits\.dead.*no such thing.*kits\.agents\.long_wait.*kits\.skins.*limits.*the pump.*It stands"); w.shown("doctor")
  w.type("\r"); w.until(r"(?s)^(?!.*kits\.dead  )"); assert "kits.dead.on = false" in file.read_text() or "dead" in file.read_text()
  w.type("\r"); w.until(r"(?s)^(?!.*kits\.agents\.long_wait  )"); assert "many" not in file.read_text(), file.read_text()
  w.type("skins\r"); w.until(r"(?s)^(?!.*kits\.skins  )")
  assert '# [kits.skins]\n# look = "red"\n' in file.read_text() and "\n[limits]\nx = 1" in file.read_text(), file.read_text()
  w.type("\x15"); w.until("the pump"); w.type("\r"); w.until(r"(?s)^(?!.* limits  )"); w.type("\r"); w.until("All works"); w.type("\x1b"); w.until("(?s)^(?!.*All works)")

WINDOWS |= {"doctor_repairs": ('say("heard")', repairs)}
WINDOW_PLANTS |= {"doctor_repairs": ("stays=not one", "stays=one")}

# /import: what another program holds becomes what furb holds by the yes of a person alone, exactly as he saw it, and what he takes back leaves the folder as it was

HELD = {"kits.guard.rules": [{"do": "ask", "words": "sudo"}], "kits.guard.on": False, "kits.guard.keeps": [], "kits.guard.others": "run", "kits.mcp.on": False, "kits.mcp.servers": [], "kits.memory.also": []}
FILES = {".claude/settings.json": json.dumps({"permissions": {"deny": ["Bash(git push:*)", "Read(./.env)"], "ask": ["Bash(npm publish)"]}, "hooks": {"PostToolUse": [{"matcher": "Edit", "hooks": []}]}}),
  ".cursor/mcp.json": '{"mcpServers": {"docs": {"command": "npx", "args": ["-y", "docs-mcp"]}, "shut": {"url": "https://x", "headers": {"Authorization": "Bearer abc"}}}}', "GEMINI.md": "Use tabs.\n", "CLAUDE.md": "Be short.\n"}
LOOK, SESSION, MADE = (runpy.run_path(str(pathlib.Path((lambda: 0).__code__.co_filename).with_name(name))) for name in ("project.py", "session.py", "made.py"))  # beside this file, from whatever folder a check runs it
KIT = {".furb/kits/pretty/kit.toml": 'about = "Formats"\n', ".furb/kits/pretty/agent.py": "COMMANDS = {}\n"}
PRETTY = f"await propose_import('pretty', 'Format it', 'A hook does it', files={KIT!r}, sets={{'kits.pretty.on': True}})"
PROGRAMS += [PRETTY]
COMMANDS += ["/take_import at=2026-12-25 rules:0", "/leave_import rules", "/undo_import", "/import_session"]
LINES |= {"/import_session 3f2a": {"id": "3f2a"}, "/take_import at=2026-12-25 rules:0 servers:1": {"at": "2026-12-25", "which": "rules:0 servers:1"}, "/leave_import id=rules on=no": {"id": "rules", "on": False}, "/undo_import id=rules": {"id": "rules"}, "/propose_import id=pretty title=Format a hook does it": {"id": "pretty", "title": "Format", "why": "a hook does it"}}
HIS = dict.fromkeys(("take_import", "leave_import", "undo_import"), "")  # an agent proposes, and a person alone takes, leaves and takes back
TELLS = {*HIS}
OURS = {("propose_import", "files"): ("{'.furb/kits/new/kit.toml':''}", {".furb/kits/new/kit.toml": ""}), ("propose_import", "sets"): ("{'kits.new.on':True}", {"kits.new.on": True})}
WRITES = {"session.py": json.dumps({"sessions": []}), "look.py": json.dumps({"found": [], "left": [], "taken": [], "record": "/home/imports/a.json", "kept": {"proposed": {}, "left": [], "taken": {}}, "base": None}), "config": "x"}
PLANTS += [
  ("an agent takes what a person alone may take", "  _his(\"takes it\")\n", ""),
  ("what he did not see is written", "if sha != one[\"sha\"]", "if False"),
  ("a file goes before the settings, which nobody can read then", "in [each for one in those for each in reversed(taken[one][\"sets\"])]:", "in [each for one in those for each in ([await _puts(path, new, old) for path, (old, new) in taken[one][\"files\"].items()] and []) + [*reversed(taken[one][\"sets\"])]]:"),
  ("what somebody changed since goes along", "if now != after: stays.append(key); continue", "pass"),
  ("a file that somebody changed since is written over", "if now != old: raise", "if False: raise"),
  ("a kit of an agent stays off, and nobody says so", "if lacks := [name for name in new if", "if lacks := [name for name in () if"),
  ("a change that fails half way stays half", "    for back in reversed(done): await back()\n", ""),
  ("the empty file stays, and the folder asks for a yes", "  await _clears(got)\n", ""),
  ("what the person said there is said by nobody", 'to_inbox(him if name == "@" else name', "to_inbox(name"),
  ("a second time brings all of it", '"since": since}', '"since": ""}'),
  ("a long session is cut", "text, 1 << 30)", "text, 400)"),
  ("what an agent proposed is gone once it was taken back", "{**again, **got", "{**got"),
]

class _Room:
  """A folder on the disk with the settings of it, for the calls of one agent. As in furb, what stands in .furb and was not changed by a setting waits for a yes, and nothing of it counts till then."""
  def __init__(self, texts, Walk, files=FILES, here=None):
    self.top = tempfile.TemporaryDirectory(); self.root = pathlib.Path(self.top.name).resolve() / "room"; self.here, self.agreed, self.fails = here or {}, "", ""
    for path, text in files.items(): self.puts(path, text)
    self.w = Walk(texts, ["starters"])
  def puts(self, path, text): (at := self.root / path).parent.mkdir(parents=True, exist_ok=True); at.write_text(text)
  def files(self): return {str(at.relative_to(self.root)): at.read_text() for at in sorted(self.root.rglob("*")) if at.is_file()}
  def stands(self): return {path: text for path, text in self.files().items() if path[:6] == ".furb/"}
  def waits(self): return bool(self.stands()) and str(self.stands()) != self.agreed
  def ours(self): return tomllib.loads(self.stands().get(".furb/furb.toml", ""))
  def value(self, key):
    got = {} if self.waits() else self.ours()
    for part in key.split("."): got = got.get(part) if isinstance(got, dict) else None
    if key in self.here: return self.here[key], "~/.config/furb/furb.toml:3"
    if got is not None: return got, ".furb/furb.toml:2"
    return HELD.get(key, False if f".furb/kits/{key[5:-3]}/kit.toml" in self.stands() and not self.waits() else None), ""
  def config(self, key, value, place):
    if key == "trust": return "trust = []  (default)" + "\n.furb waits\n    a line" * self.waits()
    if value == "":
      if (now := self.value(key))[0] is None: raise ValueError(f"furb has no setting {key}")
      return f"{key} = {_toml(now[0])}  ({now[1] or 'default'})"
    if key == self.fails: raise ValueError("the disk is full")
    if place == "here": self.here.pop(key, None); self.here.update({key: value} if value != "default" else {}); return key
    if self.waits() and not (value is True and f".furb/kits/{key[5:-3]}/kit.toml" in self.stands()): raise ValueError("what stands in .furb of this folder waits for a yes")
    all_, (_, kit, name) = self.ours(), key.split(".")
    part = all_.setdefault("kits", {}).setdefault(kit, {}); part.pop(name, None); part.update({name: value} if value != "default" else {})
    self.puts(".furb/furb.toml", "".join(f"[kits.{kit}]\n" + "".join(f"{name} = {_toml(one)}\n" for name, one in part.items()) for kit, part in all_["kits"].items()))
    self.agreed = str(self.stands()); return key
  def serves(self):
    """Each open call but that of the model, one after the other, as the machine would."""
    while name := next((name for name, call in self.w.open.items() if call[0] != "reply"), ""):
      kind, _, words = self.w.open[name]
      try: self.w.give(name, getattr(self, "does_" + kind)(*words))
      except ValueError as no: self.w.give(name, None, str(no))
  def does_config(self, key, value="", place=""): return self.config(key, value, place)
  def does_files(self, paths, *_): return [[path, (self.root / path).read_text()] for path in paths if (self.root / path).is_file()]
  def does_write(self, path, text, at, base):
    now = (self.root / path).read_text() if (self.root / path).is_file() else None
    if base != (None if now is None else hashlib.sha256(now.encode()).hexdigest()): raise ValueError(f"{path} was changed since you read it")
    self.puts(path, text); return True
  def does_bash(self, command, stdin, *_):
    """look.py runs in this very process, since a scene asks it often. The scenario of the window runs the true lines."""
    was = os.getcwd(), os.environ.get("FURB_SESSION"); os.chdir(self.root); os.environ["FURB_SESSION"] = str(self.root.parent / "home/sessions/a")
    try:
      if "session.py" in command:
        held = {name: os.environ.get(name) for name in ("CLAUDE_CONFIG_DIR", "TMPDIR")}; os.environ.update(CLAUDE_CONFIG_DIR=str(self.root.parent / "claude"), TMPDIR=str(self.root.parent / "home/sessions/a/tmp"))
        try: return [0, json.dumps(SESSION["main"](json.loads(stdin)))]
        finally:
          for name, value in held.items(): os.environ.pop(name); os.environ.update({name: value} if value is not None else {})
      if "look.py" in command: return [0, json.dumps(LOOK["main"](json.loads(stdin)))]
      at = pathlib.Path(shlex.split(command)[3]); at.unlink()
      while (at := at.parent) != pathlib.Path(".") and not any(at.iterdir()): at.rmdir()
      return [0, ""]
    finally:
      os.chdir(was[0]); os.environ.pop("FURB_SESSION")
      if was[1] is not None: os.environ["FURB_SESSION"] = was[1]
  def sees(self):
    """What the window shows him, by its id."""
    got = json.loads(self.does_bash("look.py", json.dumps({"keys": {key: self.value(key) for key in [*HELD, "kits.pretty.on"]}}))[1])
    return {one["id"]: one for one in got["found"]}, got
  def says(self, line): self.w.command(line); self.serves(); return str(self.w.furb.inbox) + str(self.w.asks)
  def runs(self, code):
    """What its agent reads after a program of its own."""
    self.w.say(""); self.w.give(next(name for name, call in self.w.open.items() if call[0] == "reply"), [code, 100]); self.serves()
    return str(self.w.furb.history + self.w.furb.inbox)
  def takes(self, *ids): seen = self.sees()[0]; return self.says("/take_import at=2026-12-25 " + " ".join(f"{id}:{seen[id]['sha']}" for id in ids or seen))

def _toml(one): return json.dumps(one) if not isinstance(one, (list, dict)) else "[" + ", ".join(map(_toml, one)) + "]" if isinstance(one, list) else "{ " + ", ".join(f"{name} = {_toml(each)}" for name, each in one.items()) + " }"

def whole(texts, Walk):
  """All of it is taken, with a kit that an agent proposed, and all goes back: no file and no setting is left."""
  r = _Room(texts, Walk); r.runs(PRETTY); seen, got = r.sees()
  if [*seen] != ["rules", "servers", "instructions", "pretty"] or r.files() != FILES or "abc" in json.dumps(got["found"]) or got["asks"] != ["1 hook"]: return f"before a yes it shows {got}, and the folder holds {r.files()}"
  r.takes()
  holds = {key: r.value(key)[0] for key in [*HELD, "kits.pretty.on"]}
  if holds != {**{key: value for id in seen for key, value, _ in seen[id]["sets"]}, "kits.guard.others": "run"} or {"do": "refuse", "words": "git push"} not in holds["kits.guard.rules"] or r.waits() or {**FILES, **KIT}.items() - r.files().items(): return f"taken, and it holds {holds} with {r.files()}"
  if "servers" in r.sees()[0]: return "what was taken is proposed again"
  said = r.says("/undo_import")
  if r.files() != FILES or {key: r.value(key)[0] for key in HELD} != HELD or "changed this since" in said: return f"taken back, and the folder holds {r.files()}. It says {said}"
  if [*r.sees()[0]] != [*seen]: return f"taken back, and it proposes {[*r.sees()[0]]}"

def seen(texts, Walk):
  """An agent takes nothing, and he takes only what stood on his screen."""
  r = _Room(texts, Walk); sha = r.sees()[0]["rules"]["sha"]
  for code in f"await take_import('rules:{sha}')", "await leave_import('rules')", "await undo_import()":
    if "a person" not in r.runs(code) or r.stands(): return f"its agent runs {code}, and the folder holds {r.stands()}"
  r.puts(".claude/settings.json", '{"permissions": {"deny": ["Bash(rm:*)"]}}')
  if "it changed since you saw it" not in r.says(f"/take_import at=2026-12-25 rules:{sha}") or r.stands(): return f"what he did not see is written: {r.stands()}"

def stays(texts, Walk):
  """What somebody changed after the yes outlives the undo, and is named. What he leaves out goes to its own place."""
  r = _Room(texts, Walk); r.runs(PRETTY); r.takes(); r.config("kits.guard.keeps", [".env", "mine"], "project"); r.puts(".furb/kits/pretty/agent.py", "mine = 1\n"); r.agreed = str(r.stands())
  said = r.says("/undo_import")
  if r.stands().get(".furb/kits/pretty/agent.py") != "mine = 1\n" or r.ours()["kits"]["guard"] != {"keeps": [".env", "mine"]} or "kits.guard.keeps; .furb/kits/pretty/agent.py" not in said: return f"it holds {r.stands()}, and he reads {said}"
  r = _Room(texts, Walk); r.says("/leave_import rules"); got = r.sees()[1]
  if [one["id"] for one in got["left"]] != ["rules"]: return f"left out: {got['left']}"
  r.says("/leave_import id=rules on=no")
  if "rules" not in r.sees()[0]: return "he brings it back, and it stays out"

def fails(texts, Walk):
  """One setting cannot be written: what went before it goes back, and it is not taken."""
  r = _Room(texts, Walk); r.fails = "kits.guard.on"; said = r.takes("rules")
  if r.value("kits.guard.rules")[0] != HELD["kits.guard.rules"] or r.sees()[1]["taken"] or "the disk is full" not in said: return f"it holds {r.stands()}, and he reads {said}"

def own(texts, Walk):
  """A list that his own file gives grows there, and the file that all share says nothing of it."""
  r = _Room(texts, Walk, here={"kits.mcp.servers": [{"name": "mine", "url": "https://mine"}]}); r.takes("servers")
  if [one["name"] for one in r.here["kits.mcp.servers"]] != ["mine", "docs"] or "mine" in str(r.stands()): return f"his own holds {r.here}, and all read {r.stands()}"

def unproposed(texts, Walk):
  """What an agent may not propose is refused with the way that works."""
  for code, why in (("'rules', 'a', 'b', sets={'kits.mcp.on': True}", "is no id"), ("'x', 'a', 'b'", "changes nothing"), ("'x', 'a', 'b', files={'src/a.py': ''}", "writes below .furb/kits/"), ("'x', 'a', 'b', files={'.furb/kits/../../a': ''}", "writes below .furb/kits/"),
    ("'x', 'a', 'b', files={'.furb/kits/new/agent.py': ''}", "would stay off"), ("'x', 'a', 'b', sets={'kits.none.on': True}", "no setting kits.none.on")):
    r = _Room(texts, Walk)
    if why not in (reads := r.runs(f"await propose_import({code})")) or r.sees()[1]["kept"]["proposed"]: return f"{code}: it reads {reads[-900:]}"

def goes_on(texts, Walk):
  """A person goes on here with a session of Claude Code. No model is asked for that, and with his next message the agent reads what he said there in his name, and what was answered. An agent does the same, and a second time brings what is new."""
  r = _Room(texts, Walk); talk = MADE["ledger"](str(r.root), "The invoices are numbered from 7301 on. " + "So it was since the year began. " * 40); talk.write(str(r.root.parent / "claude"))
  said = r.says("/import_session 3f2a")
  if any(call[0] == "reply" for call in r.w.open.values()): return "a model is asked before he says anything"
  if "3 messages of yours" not in said or "has no header" not in said: return f"he reads {said[-900:]}"
  r.w.say(""); r.serves(); reads = [part[:2] for part in r.w.furb.history]
  his = [text for name, text in reads if name[:1] == "@" and name != "@"]
  if len(his) != 4 or "7301" not in his[1] or len(his[1]) < 1200 or his[2] != "Now read the file of March.": return f"the agent reads of him {his}"
  if not any(name == "Claude Code" and "I have not repaired that yet" in text for name, text in reads) or "Read a file with no header" not in str(reads): return f"the agent reads {reads}"
  r.w.give(next(name for name, call in r.w.open.items() if call[0] == "reply"), ["say('done')", 100]); r.serves()
  talk.him("Then April."); talk.write(str(r.root.parent / "claude")); reads = r.runs("print(await import_session('3f2a'))")
  if reads.count("Then April.") != 1 or "1 message of a person" not in reads or reads.count("Now read the file of March.") != 1: return f"a second time it reads {reads[-1500:]}"
  if "Nothing new" not in r.runs("await import_session('3f2a')"): return "nothing is new there, and it reads no word of that"

SCENES |= {"a session goes on": goes_on, "all of it, and back": whole, "only what he saw": seen, "what somebody changed": stays, "half way": fails, "a list of his own": own, "what an agent may not propose": unproposed}

def takes(w):
  """What another program holds here stands in /import. A press shows a change whole, one more writes it, and /import undo leaves the folder as it was, also after a kit of an agent."""
  room = w.base / "room"; ours = room / ".furb/furb.toml"
  for path, text in FILES.items(): (at := room / path).parent.mkdir(parents=True, exist_ok=True); at.write_text(text)
  w.until("to main +script"); w.type("go\r"); w.until("It waits for him"); w.type("/import\r")
  w.until(r"(?s)furb can take over.*Rules on commands.*MCP servers.*Project instructions.*GEMINI\.md.*Format it.*1 hook"); w.shown("import")
  w.type("Rules\r"); w.until(r"(?s)Commands +kits.guard.rules.*\+ refuse git push.*more lines below.*take all 4"); assert not ours.exists(); w.shown("import-change")
  stood = w.find("Commands +kits.guard.rules"), w.find("more lines below"); w.type("\r"); w.until(r"Writing \d of 3"); assert stood == (w.find("Commands +kits.guard.rules"), w.find("more lines below")), "the page moves while it is written"; w.shown("import-writing")
  w.until("Rules on commands +On ")
  w.type("\r"); w.until(r"(?s)MCP servers +1 of 3.*docs-mcp"); assert "Taking it back" not in w.text(); w.type("\x1b"); w.until("Rules on commands +On ")  # the same key once more leads to the next one, and never back
  assert 'words = "git push"' in ours.read_text() and ".env" in ours.read_text(), ours.read_text()
  w.type("\x15Format\r"); w.until("The kit pretty"); w.type("\r"); w.until("Format it +On "); assert (room / ".furb/kits/pretty/agent.py").exists()
  w.type("\x15MCP\r"); w.until("docs-mcp"); w.type("l"); w.type("\x15"); w.until(r"(?s)Left out.*MCP servers"); w.type("\x1b"); w.until("(?s)^(?!.*Left out)")
  w.type("/import undo\r"); w.until("All that was taken over is taken back")
  assert not (room / ".furb").exists(), [str(at) for at in room.rglob("*")]
  (at := room / ".furb/kits/other/kit.toml").parent.mkdir(parents=True); at.write_text('about = "Of somebody else"\n')  # what waits for a yes lets nothing in, and the row says why
  w.type("/import MCP\r"); w.until("MCP servers +docs"); w.type("\t"); w.until("MCP servers +What stands in .furb of this folder waits"); assert not ours.exists()

def goes_over(w):
  """The sessions that he had here with Claude Code stand in /import session. A press goes on with one: he reads what it was and its last answer, and the agent knows a fact of its middle."""
  room, top = os.path.realpath(w.base / "room"), w.base / "person/.claude"
  MADE["ledger"](room).write(str(top)); MADE["ledger"](room, id="4" * 8, entrypoint="sdk-cli").write(str(top))
  w.until("to main +script"); w.type("/import\r"); w.until("Sessions of Claude Code"); w.type("\x1b"); w.until("(?s)^(?!.*Sessions of Claude Code)")
  w.type("/import session\r"); w.until("Add up the invoices.*Now read the file of March"); assert "4444" not in w.text(); w.shown("import-session")
  w.type("\r"); w.until("3 messages of yours"); w.until("its first line was taken for one"); w.shown("import-session-taken")
  w.type("From which number on?\r"); w.until("They begin at 7301")

WINDOWS |= {"import_session": ("""said = str(history)
say("They begin at 7301" if "numbered from 7301" in said and "Read a file with no header" in said else "I know nothing of it")""", goes_over, {".claude/.keep": ""}), "import_takes": (f"{PRETTY}\nsay('It waits for him.')", takes)}
WINDOW_PLANTS |= {"import_session": ("send(command=f\"/import_session {one['id'][:8]}\"", "send(command=f\"/import_session\""), "import_takes": ("if took and took == import_own.find", "if False and took == import_own.find")}
