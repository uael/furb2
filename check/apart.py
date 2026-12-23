"""apart.py: the core names no kit. It exits 1 on a hit.

What an agent runs, the instructions, the kernel and the orders hold no name of a kit in any form, and call no verb that a kit binds. In Rust and in the
window a word such as `start_agent` or `memory` has other meanings, so there a name counts where it is a value: a whole text between quotes, or a
setting of a kit. In the code of the window each name that it does not bind itself counts: a kit offers its verbs itself. A call such as `agent`
is a door of the core: any kit may send it, and `text/engine.py` stays right without the kit that does.
The control plants each name and each verb in each form: each one must be seen."""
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
words = [root / name for name in ("text/engine.py", "text/instructions.md", "interpreter/kernel.py", "check/orders.py")]
window = sorted(root.glob("window/*.py"))
rust = sorted(root.glob("crates/**/*.rs"))
verbs = [d.name for p in agents for d in ast.parse(p.read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and d.name[0] != "_"]
open_ = [d.name for p in agents for d in ast.parse(p.read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and not d.decorator_list and d.name[0] != "_"]
OURS = "agents"  # the core says this word of what it runs itself, so a kit of that name counts there as a path alone
OTHER = {("crates/furb-agent/src/host.rs", '"memory"'): "the memory of a WebAssembly module"}
if len(agents) < 2 or not window or len(rust) < 10 or not verbs: sys.exit("FAULT no kits or no files found")

names = [k for k in kits if k != OURS]
own = {getattr(d, "name", getattr(d, "id", "")) for p in window for d in ast.walk(ast.parse(p.read_text())) if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) or isinstance(d, ast.Name) and isinstance(d.ctx, ast.Store)}
foreign, others = [k for k in names if k not in own], [v for v in open_ if v not in own]
named = re.compile(r"\b(%s)s?\b|\bkits[./]%s\b|\b(%s)\(" % ("|".join(k.removesuffix("s") for k in names), OURS, "|".join(verbs)), re.I)
valued = re.compile(r"""(["'`])(%s)\1|\bkits[./](%s)\b""" % ("|".join([*names, *(k.removesuffix("s") for k in names), *open_]), "|".join(kits)))
offered = re.compile(r"\b(%s)s?\b|\b(%s)\b|\bkits[./](%s)\b" % ("|".join(k.removesuffix("s") for k in foreign), "|".join(others), "|".join(kits)), re.I)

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

found = [*hits(words, named), *hits(rust, valued), *hits(window, offered, code)]
missed = [plant for plant in [*names, f"kits/{OURS}"] + [f"{v}()" for v in verbs] if not named.search(f"  x = {plant}")]
missed += [plant for plant in [f'"{k}"' for k in names + open_] + [f"kits.{k}.on" for k in kits] if not valued.search(f"  x = {plant};")]
missed += [plant for plant in foreign + others + [f"kits.{k}.on" for k in kits] if not offered.search(f"  x = {plant}")]
print(*(f"FAULT the core names a kit: {hit}" for hit in found), *(f"FAULT not seen: {m}" for m in missed), f"{len(words)} files of the core, {len(rust)} of Rust and {len(window)} of the window, {len(kits)} kits, {len(verbs)} verbs, {len(found)} hits", *["the control is seen: each name and each verb, planted"] * (not missed), sep="\n")
sys.exit(bool(found or missed))
