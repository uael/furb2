"""apart.py: the core names no kit. No file of the core holds the name of a kit, nor calls a verb that a kit binds. It exits 1 on a hit.
It names no second agent either: one log is one agent, and a kit alone knows several.
Rust has words of its own such as `start_agent(` and `memory`, so there a verb counts between quotes and a kit as `kits.<name>` or as a path.
The window has functions of its own such as `look`, so there each other verb counts wherever it stands: a kit offers its verbs itself.

The control plants a call of each verb and the name of each kit in the engine, in Rust and in the window, and each form of a second agent: each one must be seen."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.apart]
# when = "change"
# reads = ["text", "interpreter/kernel.py", "crates", "window", "kits", "check/orders.py"]
# ///
import ast, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
kits = sorted(p.parent.name for p in (root / "kits").glob("*/kit.toml"))
agents = sorted((root / "kits").glob("*/agent.py"))
rust = sorted((root / "crates").glob("**/*.rs"))
core = [root / name for name in ("text/engine.py", "text/instructions.md", "interpreter/kernel.py", "check/orders.py")]
window = sorted((root / "window").glob("*.py"))
own = {d.name for d in ast.parse(core[0].read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef))}  # a kit can say such a verb again for more, as the cost of all agents, and the core keeps its own
kits, verbs = [p.parent.name for p in agents], [d.name for p in agents for d in ast.parse(p.read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and d.name[0] != "_" and not d.decorator_list and d.name not in own]
FIELDS = {"agents"}  # a field of the protocol has the name of this verb, so Rust says it between quotes and calls no kit
OURS = "agents"  # the core says this word of what it runs itself, so a kit of that name counts there as a path alone
named = re.compile(r"\b(%s)s?\b|\bkits[./]%s\b|\b(%s)\(" % ("|".join(k.removesuffix("s") for k in kits if k != OURS), OURS, "|".join(verbs)), re.I)
spelled = re.compile(r"\bkits[./](%s)\b|[\"`](%s)[\"`]" % ("|".join(kits), "|".join(v for v in verbs if v not in FIELDS)))
drawn = {getattr(d, "name", getattr(d, "id", "")) for p in window for d in ast.walk(ast.parse(p.read_text())) if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) or isinstance(d, ast.Name) and isinstance(d.ctx, ast.Store)}
foreign, others = [k for k in kits if k != OURS and k not in drawn], [v for v in verbs if v not in drawn]
offered = re.compile(r"\b(%s)s?\b|\b(%s)\b" % ("|".join(k.removesuffix("s") for k in foreign), "|".join(others)), re.I)
# A second agent, as the engine or the log would name it. The table `life` of a log has one row, for the agent whose log it is.
SECOND = {
  "text/engine.py": (r"\b(create_agent|retire|parent|minds)\b|\bagents\(", ["def create_agent(name):", "retire(name)", "parent", "minds", "await agents()"]),
  "crates/furb-log/src/*.rs": (r"\bagent: &?[a-zA-Z]+\b[^.]*[,;)]|\bagent text\b|\bagent\b *(=|!=|in) *[?('{]|[(, ]agent, (row|name|key|kind|k|path|model|said)\b|\b(parent|minds)\b|\bfn (agents|retire|kin)\b",
    ["pub fn last(&self, agent: &str) -> i64", "  pub agent: String,", "agent text not null", "where agent = ?1", "select agent, name from call", "unique(agent, row)", "parent text", "pub fn agents(&self)", "fn retire("]),
}
def lines(p):
  """The lines of a file. What a docstring of the window says is read by nobody who uses it, so it offers no kit."""
  found = p.read_text().splitlines()
  for d in ast.walk(ast.parse(p.read_text())) if p in window else []:
    if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and ast.get_docstring(d) is not None: found[d.body[0].lineno - 1:d.body[0].end_lineno] = [""] * (d.body[0].end_lineno - d.body[0].lineno + 1)
  return found
if len(agents) < 2 or not others or not rust or not window: sys.exit("no kits, no Rust or no window found")
hits = [f"{p.relative_to(root)}:{n}: {line.strip()[:110]}" for form, files in ((named, core), (spelled, rust), (offered, window)) for p in files for n, line in enumerate(lines(p), 1) if form.search(line)]
protocol = (root / "crates/furb-protocol/src/lib.rs").read_text()
if stale := [f for f in FIELDS if f not in verbs or f'"{f}"' not in protocol]: sys.exit(f"no verb and field of the protocol is {stale}: take it out of FIELDS")
missed = [plant for form, plants in ((named, [k if k != OURS else f"kits/{k}" for k in kits] + [f"{v}()" for v in verbs]), (spelled, [f"kits/{k}" for k in kits] + [f'"{v}"' for v in verbs if v not in FIELDS]), (offered, foreign + others)) for plant in plants if not form.search(f"  x = {plant}")]
second = 0
for where, (form, plants) in SECOND.items():
  files = sorted(root.glob(where))
  if not files: sys.exit(f"no file is {where}")
  second += len(files)
  hits += [f"{p.relative_to(root)}:{n}: it names a second agent: {line.strip()[:110]}" for p in files for n, line in enumerate(p.read_text().splitlines(), 1) if re.search(form, line)]
  missed += [f"{where}: {plant}" for plant in plants if not re.search(form, plant)]
print(*(f"FAULT {hit}" for hit in hits), *(f"FAULT NOT SEEN: {m}" for m in missed), f"{len(core)} files of the core and {len(rust)} of Rust and {len(window)} of the window, {len(agents)} kits, {len(verbs)} verbs, {second} files that hold one agent, {len(hits)} hits", *["the control is seen: each name, each verb and each form of a second agent, planted"] * (not missed), sep="\n")
sys.exit(bool(hits or missed))
