"""What another program holds in a project becomes what furb holds by the yes of a person alone, exactly as he saw it, and what he takes back leaves the folder as it was."""
import hashlib, json, os, pathlib, runpy, shlex, tempfile, tomllib
HELD = {"kits.guard.rules": [{"do": "ask", "words": "sudo"}], "kits.guard.on": False, "kits.guard.keeps": [], "kits.guard.others": "run", "kits.mcp.on": False, "kits.mcp.servers": [], "kits.memory.also": []}
FILES = {".claude/settings.json": json.dumps({"permissions": {"deny": ["Bash(git push:*)", "Read(./.env)"], "ask": ["Bash(npm publish)"]}, "hooks": {"PostToolUse": [{"matcher": "Edit", "hooks": []}]}}),
  ".cursor/mcp.json": '{"mcpServers": {"docs": {"command": "npx", "args": ["-y", "docs-mcp"]}, "shut": {"url": "https://x", "headers": {"Authorization": "Bearer abc"}}}}', "GEMINI.md": "Use tabs.\n", "CLAUDE.md": "Be short.\n"}
LOOK, SESSION, MADE = (runpy.run_path(str(pathlib.Path((lambda: 0).__code__.co_filename).with_name(name))) for name in ("look.py", "session.py", "made.py"))  # beside this file, from whatever folder a check runs it
KIT = {".furb/kits/pretty/kit.toml": 'about = "Formats"\n', ".furb/kits/pretty/agent.py": "COMMANDS = {}\n"}
PRETTY = f"await propose_import('pretty', 'Format it', 'A hook does it', files={KIT!r}, sets={{'kits.pretty.on': True}})"
PROGRAMS = [PRETTY]
COMMANDS = ["/take_import at=2026-12-25 rules:0", "/leave_import rules", "/undo_import", "/import_session"]
LINES = {"/import_session 3f2a": {"id": "3f2a"}, "/take_import at=2026-12-25 rules:0 servers:1": {"at": "2026-12-25", "which": "rules:0 servers:1"}, "/leave_import id=rules on=no": {"id": "rules", "on": False}, "/undo_import id=rules": {"id": "rules"}, "/propose_import id=pretty title=Format a hook does it": {"id": "pretty", "title": "Format", "why": "a hook does it"}}
HIS = dict.fromkeys(("take_import", "leave_import", "undo_import"), "")  # an agent proposes, and a person alone takes, leaves and takes back
TELLS = {*HIS}
OURS = {("propose_import", "files"): ("{'.furb/kits/new/kit.toml':''}", {".furb/kits/new/kit.toml": ""}), ("propose_import", "sets"): ("{'kits.new.on':True}", {"kits.new.on": True})}
WRITES = {"session.py": json.dumps({"sessions": []}), "look.py": json.dumps({"found": [], "left": [], "taken": [], "record": "/home/imports/a.json", "kept": {"proposed": {}, "left": [], "taken": {}}, "base": None}), "config": "x"}
PLANTS = [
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
    self.w = Walk(texts, ["adopt"])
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

def refused(texts, Walk):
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

SCENES = {"a session goes on": goes_on, "all of it, and back": whole, "only what he saw": seen, "what somebody changed": stays, "half way": fails, "a list of his own": own, "what an agent may not propose": refused}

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

WINDOWS = {"import_session": ("""said = str(history)
say("They begin at 7301" if "numbered from 7301" in said and "Read a file with no header" in said else "I know nothing of it")""", goes_over, {".claude/.keep": ""}), "import_takes": (f"{PRETTY}\nsay('It waits for him.')", takes)}
WINDOW_PLANTS = {"import_session": ("send(command=f\"/import_session {one['id'][:8]}\"", "send(command=f\"/import_session\""), "import_takes": ("if took and took == own.find", "if False and took == own.find")}
