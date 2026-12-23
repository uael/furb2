"""apart.py: the core names no kit. No file of the core holds the name of a kit, nor calls a verb that a kit binds. It exits 1 on a hit.
Rust has words of its own such as `start_agent(` and `memory`, so there a verb counts between quotes and a kit as `kits.<name>` or as a path.
The window has functions of its own such as `look`, so there each other verb counts wherever it stands: a kit offers its verbs itself.

The control plants a call of each verb and the name of each kit in the engine, in Rust and in the window: each one must be seen."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.apart]
# when = "change"
# reads = ["text", "interpreter/kernel.py", "crates", "window", "kits", "check/orders.py"]
# ///
import ast, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
agents = sorted((root / "kits").glob("*/agent.py"))
rust = sorted((root / "crates").glob("**/*.rs"))
core = [root / name for name in ("text/engine.py", "text/instructions.md", "interpreter/kernel.py", "check/orders.py")]
window = sorted((root / "window").glob("*.py"))
kits, verbs = [p.parent.name for p in agents], [d.name for p in agents for d in ast.parse(p.read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and d.name[0] != "_" and not d.decorator_list]
OURS = "agents"  # the core says this word of what it runs itself, so a kit of that name counts there as a path alone
named = re.compile(r"\b(%s)s?\b|\bkits[./]%s\b|\b(%s)\(" % ("|".join(k.removesuffix("s") for k in kits if k != OURS), OURS, "|".join(verbs)), re.I)
spelled = re.compile(r"\bkits[./](%s)\b|[\"`](%s)[\"`]" % ("|".join(kits), "|".join(verbs)))
own = {getattr(d, "name", getattr(d, "id", "")) for p in window for d in ast.walk(ast.parse(p.read_text())) if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) or isinstance(d, ast.Name) and isinstance(d.ctx, ast.Store)}
foreign, others = [k for k in kits if k != OURS and k not in own], [v for v in verbs if v not in own]
offered = re.compile(r"\b(%s)s?\b|\b(%s)\b" % ("|".join(k.removesuffix("s") for k in foreign), "|".join(others)), re.I)
if len(agents) < 2 or not others or not rust or not window: sys.exit("no kits, no Rust or no window found")
hits = [f"{p.relative_to(root)}:{n}: {line.strip()[:110]}" for form, files in ((named, core), (spelled, rust), (offered, window)) for p in files for n, line in enumerate(p.read_text().splitlines(), 1) if form.search(line)]
missed = [plant for form, plants in ((named, [k if k != OURS else f"kits/{k}" for k in kits] + [f"{v}()" for v in verbs]), (spelled, [f"kits/{k}" for k in kits] + [f'"{v}"' for v in verbs]), (offered, foreign + others)) for plant in plants if not form.search(f"  x = {plant}")]
print(*hits, *(f"NOT SEEN: {m}" for m in missed), f"{len(core)} files of the core and {len(rust)} of Rust and {len(window)} of the window, {len(agents)} kits, {len(verbs)} verbs, {len(hits)} hits", sep="\n")
sys.exit(bool(hits or missed))
