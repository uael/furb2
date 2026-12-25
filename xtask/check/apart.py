"""apart.py: the core names no kit, and no two kits keep a thing of their own under one name of `me`, nor two files of the window one name of a press, or of a widget that takes other words. It exits 1 on a hit.
It names no second agent either: one log is one agent, and a kit alone knows several.

What an agent runs, the instructions, the kernel and the orders hold no name of a kit in any form, and call no verb that a kit binds and the file does not bind itself. In Rust and in the
window a word such as `start_agent` or `memory` has other meanings, so there a name counts where it is a value: a whole text between quotes, or a
setting of a kit, and no program that it starts. In the code of the window each name that it does not bind itself counts: a kit offers its verbs itself. A call such as `agent`
is a door of the core: any kit may send it, and `crates/furb-agent/text/engine.py` stays right without the kit that does.
The control plants each name and each verb in each form, and each form of a second agent: each one must be seen."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.apart]
# when = "commit"
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "crates/*.rs", "crates/*/Cargo.toml", "crates/furb-client/widgets", "kits", "xtask/check/orders.py"]
# lands = ["crates/*.rs", "crates/furb-agent/text/*", "crates/furb-agent/interpreter/kernel.py", "crates/furb-client/widgets/*.py", "kits/*/agent.py", "kits/*/window.py", "kits/*/kit.toml", "xtask/check/orders.py"]
# ///
import ast, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parents[2]
kits = sorted(p.parent.name for p in (root / "kits").glob("*/kit.toml"))
agents = sorted((root / "kits").glob("*/agent.py"))
words = [root / name for name in ("crates/furb-agent/text/engine.py", "crates/furb-agent/text/instructions.md", "crates/furb-agent/interpreter/kernel.py", "xtask/check/orders.py")]
window = sorted(root.glob("crates/furb-client/widgets/*.py"))
rust = sorted(root.glob("crates/**/*.rs"))
core = {d.name for d in ast.parse(words[0].read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef))}  # a kit can say such a verb again for more, as the cost of all agents, and the core keeps its own
FIELDS = {"agents", "models", "rename"}  # a field of the protocol or of a setting has the name of this verb, so Rust says it between quotes and calls no kit
verbs = [d.name for p in agents for d in ast.parse(p.read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and d.name[0] != "_" and d.name not in core]
open_ = [d.name for p in agents for d in ast.parse(p.read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and not d.decorator_list and d.name[0] != "_" and d.name not in core]
OURS = "agents", "tasks"  # the core says these words of what it runs itself, so a kit of such a name counts there as a path alone
OTHER = {**{("crates/furb-client/widgets/widgets.py", word): "a way that quit() offers only where a kit gives that command" for word in ("pause", "Pause", "/pause")},
  ("crates/furb-client/widgets/window.py", "guard"): "a word of Swift", ("crates/furb-client/widgets/window.py", "away"): "whether the terminal has lost the front", ("crates/furb-config/tests/suite/main.rs", '"away"'): "a folder of a test", ("crates/furb-config/tests/suite/main.rs", '"later"'): "a value of a test", ("crates/furb-agent/text/engine.py", "Store"): "a class of the module ast",
  **{(f"crates/furb-agent/src/{file}.rs", '"memory"'): "the memory of a WebAssembly module" for file in ("host", "exports")}, ("crates/furb-agent/text/engine.py", "guard"): "a word of Swift, which begins no definition",
  **{(f"crates/furb-agent/src/{file}.rs", '"step"'): "the function of the kernel that takes an event" for file in ("host", "sandbox")}, ("crates/furb-log/src/lib.rs", "`step`"): "a function there, which keeps an event",
  ("crates/furb-client/widgets/widgets.py", "away"): "a person whose window is not open", ("crates/furb-client/widgets/widgets.py", "wake"): "the field of a state that says which command ends it", ("crates/furb-client/widgets/widgets.py", "/resume"): "the command for a state that names none",
  ("crates/furb-agent/interpreter/kernel.py", "Task("): "a class of asyncio", ("crates/furb-session/src/host/counts.rs", '"task"'): "a key of a test", ("crates/furb-client/widgets/widgets.py", "task"): "what a kit may say that an agent has in work",
  ("crates/furb-agent/text/engine.py", "git"): "the program git, whose searches in a command it knows", ("xtask/check/orders.py", "git"): "the same program, in the commands of a scene",
  ("crates/furb-agent/text/instructions.md", "plan"): "a plan that a drawing shows", ("crates/furb-log/src/entries.rs", "'plan'"): "a field: a subscription covers some of the cost",
  ("crates/furb-log/src/events.rs", "'plan'"): "the same field", ("crates/furb-log/tests/suite/main.rs", '"plan"'): "the same field", ("crates/furb-log/tests/suite/main.rs", '"memory"'): "a folder of a test", ("crates/furb-log/tests/suite/main.rs", '"away"'): "a folder of a test", ("crates/furb-log/tests/suite/main.rs", '"alone"'): "a folder of a test",
  ("crates/furb-log/src/lib.rs", "`plan`"): "the same field", ("crates/furb-protocol/src/lib.rs", "`plan`"): "the same field", ("crates/furb-protocol/src/lib.rs", '"choose"'): "the field by which a person says to whom he speaks",
  ("crates/furb-log/src/spares.rs", "`prove`"): "a function there, which reads a spare whole",
  **{(path, word): "how much memory of the machine a command may hold, a setting of the core" for path, word in [("crates/furb-config/src/config.rs", '"memory"'), ("crates/furb-config/tests/suite/main.rs", '"memory"'), ("crates/furb-machine/tests/suite/job.rs", '"memory"'), ("crates/furb-session/src/work.rs", "`memory`"), ("xtask/check/orders.py", "memory")]},
  **{(path, word): "the repository or the folder that a session, a setting or a yes belongs to, a word of the core before the kit was" for path, word in [("crates/furb-agent/text/instructions.md", "project"), ("crates/furb/src/main.rs", '"project"'), ("crates/furb/src/sessions.rs", "`project`"), ("crates/furb/src/sessions.rs", '"project"'), ("crates/furb-config/src/config/trust.rs", '"project"'), ("crates/furb-config/src/config.rs", '"project"'), ("crates/furb-config/src/lib.rs", "`project`")]},
  **{(path, '"theme"'): "the word by which the window hands its looks to Rust" for path in ("crates/furb-client/src/window.rs", "crates/furb-client/src/window/counts.rs")},
  ("xtask/check/orders.py", "theme"): "a setting that a scene makes up",
  ("crates/furb-config/src/config.rs", '"skills"'): "the folder of its skills that each kit can have",
  ("crates/furb-client/widgets/chips.py", "skill"): "a kind of chip, for a word that begins with $, whoever reads it", ("crates/furb-client/widgets/chips.py", "git"): "the first words of a diff of the program git", ("crates/furb-client/widgets/widgets.py", "git"): "the same program, as the first word of a command"}
if len(agents) < 2 or not window or len(rust) < 10 or not verbs: sys.exit("FAULT no kits or no files found")

def keeps(text):
  """The names of `me` that the code of a kit sets. `me` is one for all of them, so a second one that sets such a name breaks the first."""
  return {d.attr for d in ast.walk(ast.parse(text)) if isinstance(d, ast.Attribute) and isinstance(d.ctx, ast.Store) and isinstance(d.value, ast.Name) and d.value.id == "me"}

SHARED = {"kept": "agents and team"}  # kits/agents offers it: a kit that sets it keeps an agent on the list

def twice(texts):
  held = {}
  for kit, text in texts.items():
    for name in keeps(text): held.setdefault(name, []).append(kit)
  return [f"me.{name} is set by {' and '.join(those)}" for name, those in sorted(held.items()) if len(those) > 1 and SHARED.get(name) != ' and '.join(those)]

def pressed(texts):
  """The names of a press that two files of the window take. The first of them that hears one ends it, so the other one stands dead with no word of it."""
  held = {}
  for file, text in texts.items():
    for d in ast.walk(ast.parse(text)):
      if not isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)): continue
      doors = [one for one in d.decorator_list if isinstance(one, ast.Call) and isinstance(one.func, ast.Name)]
      taken = [a.value for one in doors if one.func.id == "click" for a in one.args if isinstance(a, ast.Constant)]
      if any(one.func.id == "key" and [a.value for a in one.args if isinstance(a, ast.Constant)] == ["click"] for one in doors):  # it hears each press, and compares the name of one with its own
        taken += [word.value for c in ast.walk(d) if isinstance(c, ast.Compare) for word in ast.walk(c) if isinstance(word, ast.Constant) and isinstance(word.value, str)]
      for name in {*taken}: held.setdefault(name, set()).add(file)
  return [f"a press on {name!r} is taken by {' and '.join(sorted(files))}" for name, files in sorted(held.items()) if len(files) > 1]

def drawn(texts):
  """The names of a widget for which two files ask other words. The later one takes the place of the first, so each show() of the first fails or draws nothing."""
  held = {}
  for file, text in texts.items():
    for d in ast.walk(ast.parse(text)):
      for one in getattr(d, "decorator_list", ()):
        if isinstance(one, ast.Call) and getattr(one.func, "id", "") == "widget" and isinstance(name := getattr(one.args[0], "value", None), str):
          held.setdefault(name, {})[file] = len(d.args.posonlyargs + d.args.args) - len(d.args.defaults)
  return [f"the widget {name!r} takes other words in {' and '.join(sorted(files))}" for name, files in sorted(held.items()) if len({*files.values()}) > 1]

texts = {p.parent.name: p.read_text() for p in agents}
views = {str(p.relative_to(root)): p.read_text() for p in [*window, *sorted((root / "kits").glob("*/window.py"))]}
names = [k for k in kits if k not in OURS]
# A second agent, as the engine or the log would name it. The table `life` of a log has one row, for the agent whose log it is.
SECOND = {
  "crates/furb-agent/text/engine.py": (r"\b(create_agent|retire|parent|minds)\b|\bagents\(", ["def create_agent(name):", "retire(name)", "parent", "minds", "await agents()"]),
  "crates/furb-log/src/*.rs": (r"\bagent: &?[a-zA-Z]+\b[^.]*[,;)]|\bagent text\b|\bagent\b *(=|!=|in) *[?('{]|[(, ]agent, (row|name|key|kind|k|path|model|said)\b|(?<!\.)\bparent\b|\bminds\b|\bfn (agents|retire|kin)\b",
    ["pub fn last(&self, agent: &str) -> i64", "  pub agent: String,", "agent text not null", "where agent = ?1", "select agent, name from call", "unique(agent, row)", "parent text", "pub fn agents(&self)", "fn retire("]),
}
own = {getattr(d, "name", getattr(d, "id", "")) for p in window for d in ast.walk(ast.parse(p.read_text())) if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) or isinstance(d, ast.Name) and isinstance(d.ctx, ast.Store)}
foreign, others = [k for k in names if k not in own], [v for v in open_ if v not in own]
def binds(p):
  """The functions and methods that a file makes itself: its own `step(` calls no verb of a kit, and neither does `asyncio.Queue(`."""
  return {d.name for d in ast.walk(ast.parse(p.read_text())) if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef))} if p.suffix == ".py" else set()

def named(bound=()): return re.compile(r"\b(%s)s?\b|\bkits[./](%s)\b|(?<!\basyncio\.)\b(%s)\(" % ("|".join(k.removesuffix("s") for k in names), "|".join(OURS), "|".join(v for v in verbs if v not in bound)), re.I)
valued = re.compile(r"""(?<!\[)(?<!Command::new\()(?<!\bprinted\()(["'`])(%s)\1|\bkits[./](%s)\b""" % ("|".join([*names, *(k.removesuffix("s") for k in names), *(v for v in open_ if v not in FIELDS)]), "|".join(kits)))
offered = re.compile(r"\b(%s)s?\b|(?:^|/)(%s)$|/(%s)\b|\b(%s)\(|\bkits[./](%s)\b" % ("|".join(k.removesuffix("s") for k in foreign), *["|".join(others)] * 3, "|".join(kits)), re.I)  # a verb is also English, as in `older messages`, so it counts as a whole name, a command or a call

def lines(p): return enumerate(p.read_text().splitlines(), 1)

def code(p):
  """Each name and each text of a Python file, but its docstrings: a word such as `page` is English there."""
  nodes = [*ast.walk(ast.parse(p.read_text()))]
  told = {id(d.value) for d in nodes if isinstance(d, ast.Expr)}
  for d in nodes:
    said = d.id if isinstance(d, ast.Name) else d.attr if isinstance(d, ast.Attribute) else d.value if isinstance(d, ast.Constant) and id(d) not in told else None
    if isinstance(said, str): yield d.lineno, said

def hits(paths, form, parts=lines):
  for p in paths:
    name = str(p.relative_to(root))
    for n, line in parts(p):
      if (found := form.search(line)) and (name, found[0]) not in OTHER: yield f"{name}:{n}: {found[0].strip()} in {line.strip()[:110]}"

found = [*(hit for p in words for hit in hits([p], named(binds(p)))), *hits(rust, valued), *hits(window, offered, code)]
missed = [plant for plant in [*names, *(f"kits/{k}" for k in OURS)] + [f"{v}()" for v in verbs] if not named().search(f"  x = {plant}")]
missed += [plant for plant in [f'"{k}"' for k in names + [v for v in open_ if v not in FIELDS]] + [f"kits.{k}.on" for k in kits] if not valued.search(f"  x = {plant};")]
missed += [plant for plant in foreign + [form.format(v) for v in others for form in ("{}", "/{} now", "x = {}()")] + [f"kits.{k}.on" for k in kits] if not offered.search(plant)]
missed += ["a program that Rust starts is no kit"] * any(valued.search(f'{door}("git", command') for door in ("Command::new", "= printed"))
clashes = twice(texts) + pressed(views) + drawn(views)
missed += ["two kits that set one name of me"] * (twice({"one": "me.word = 1", "two": "me.other, me.word = 2, 3"}) != ["me.word is set by one and two"])
missed += ["two files that take one press"] * any(len(pressed({"one": '@click("aside")\ndef _(_): pass', "two": f'@key("click")\ndef _(name):\n  if {test}: return False'})) != 1 for test in ('name != "aside"', '"aside" == name', 'name not in ("aside", "other")'))
missed += ["two widgets of one name that take other words"] * (len(drawn({"one": '@widget("aside")\ndef _(a, n=0): pass', "two": '@widget("aside")\ndef _(a, n): pass'})) != 1)
holds = 0
for where, (form, plants) in SECOND.items():
  files = sorted(root.glob(where))
  if not files: sys.exit(f"FAULT no file is {where}")
  holds += len(files)
  found += [f"{p.relative_to(root)}:{n}: it names a second agent: {line.strip()[:110]}" for p in files for n, line in lines(p) if re.search(form, line)]
  missed += [f"{where}: {plant}" for plant in plants if not re.search(form, plant)]
print(*(f"FAULT {clash}: give it another name in one of them" for clash in clashes), *(f"FAULT the core names a kit or a second agent: {hit}" for hit in found), *(f"FAULT not seen: {m}" for m in missed), f"{len(words)} files of the core, {len(rust)} of Rust and {len(window)} of the window, {len(kits)} kits, {len(verbs)} verbs, {holds} files that hold one agent, {len(found)} hits", *["the control is seen: each name and each verb, planted"] * (not missed), sep="\n")
sys.exit(bool(found or missed or clashes))
