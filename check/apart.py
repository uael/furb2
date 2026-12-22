"""apart.py: the core names no kit. No file of the core holds the name of a kit, nor calls a verb that a kit binds. It exits 1 on a hit.

The control plants a call of each verb and the name of each kit in the engine: each one must be seen."""
import ast, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
minds = sorted((root / "kits").glob("*/mind.py"))
core = [root / name for name in ("text/engine.py", "text/doctrine.md", "guest/kernel.py", "check/orders.py")]
verbs = [d.name for p in minds for d in ast.parse(p.read_text()).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef))]
named = re.compile(r"\b(%s)s?\b|\b(%s)\(" % ("|".join(p.parent.name.removesuffix("s") for p in minds), "|".join(verbs)), re.I)
if len(minds) < 2 or not verbs: sys.exit("no kits found")
hits = [f"{p.relative_to(root)}:{n}: {line.strip()[:110]}" for p in core for n, line in enumerate(p.read_text().splitlines(), 1) if named.search(line)]
missed = [plant for plant in [p.parent.name for p in minds] + [f"{v}()" for v in verbs] if not named.search(f"  x = {plant}")]
print(*hits, *(f"NOT SEEN: {m}" for m in missed), f"{len(core)} files of the core, {len(minds)} kits, {len(verbs)} verbs, {len(hits)} hits", sep="\n")
sys.exit(bool(hits or missed))
