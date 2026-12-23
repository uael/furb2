"""apart.py: the core names no kit. No file of the core holds the name of a kit, nor calls a verb that a kit binds. It exits 1 on a hit.
Rust has words of its own such as `start_agent(` and `memory`, so there a verb counts between quotes and a kit as `kits.<name>` or as a path.

The control plants a call of each verb and the name of each kit in the engine and in Rust: each one must be seen."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.apart]
# when = "change"
# reads = ["text", "interpreter/kernel.py", "crates", "kits", "check/orders.py"]
# ///
import ast, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
agents = sorted((root / "kits").glob("*/agent.py"))
rust = sorted((root / "crates").glob("**/*.rs"))
core = [root / name for name in ("text/engine.py", "text/instructions.md", "interpreter/kernel.py", "check/orders.py")]
own = {d.name for d in ast.parse(core[0].read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef))}  # a kit can say such a verb again for more, as the cost of all agents, and the core keeps its own
kits, verbs = [p.parent.name for p in agents], [d.name for p in agents for d in ast.parse(p.read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and d.name[0] != "_" and not d.decorator_list and d.name not in own]
OURS = "agents"  # the core says this word of what it runs itself, so a kit of that name counts there as a path alone
named = re.compile(r"\b(%s)s?\b|\bkits[./]%s\b|\b(%s)\(" % ("|".join(k.removesuffix("s") for k in kits if k != OURS), OURS, "|".join(verbs)), re.I)
spelled = re.compile(r"\bkits[./](%s)\b|[\"`](%s)[\"`]" % ("|".join(kits), "|".join(verbs)))
if len(agents) < 2 or not verbs or not rust: sys.exit("no kits or no Rust found")
hits = [f"{p.relative_to(root)}:{n}: {line.strip()[:110]}" for form, files in ((named, core), (spelled, rust)) for p in files for n, line in enumerate(p.read_text().splitlines(), 1) if form.search(line)]
missed = [plant for form, plants in ((named, [k if k != OURS else f"kits/{k}" for k in kits] + [f"{v}()" for v in verbs]), (spelled, [f"kits/{k}" for k in kits] + [f'"{v}"' for v in verbs])) for plant in plants if not form.search(f"  x = {plant}")]
print(*hits, *(f"NOT SEEN: {m}" for m in missed), f"{len(core)} files of the core and {len(rust)} of Rust, {len(agents)} kits, {len(verbs)} verbs, {len(hits)} hits", sep="\n")
sys.exit(bool(hits or missed))
