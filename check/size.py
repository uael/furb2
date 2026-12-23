"""size.py: the tokens (o200k) of what a model reads before its first turn, against the walls that only the owner moves. It exits 1 past one,
and then it names the heaviest definitions, each with the tokens of its docstring: a wall asks for shorter words, never for a lost power.

uv run --no-project --with tiktoken python check/size.py"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["tiktoken"]
# [tool.furb.size]
# when = "change"
# reads = ["text", "kits"]
# ///
import ast, pathlib, sys, tiktoken, tomllib

root = pathlib.Path(__file__).resolve().parent.parent
WALLS = {"instructions": (2000, ["text/instructions.md"]), "engine with its kits": (6000, ["text/engine.py", *sorted(str(p.relative_to(root)) for p in (root / "kits").glob("*/agent.py") if tomllib.loads((p.parent / "kit.toml").read_text())["default"])])}
code = tiktoken.get_encoding("o200k_base")
count = lambda text: len(code.encode(text.partition("\n# What follows is in no text")[0]))  # the engine says there what a model does not read at its start

def heavy(names):
  """The definitions of these files as (tokens, those of its docstring, name), the heaviest first."""
  found = []
  for name in names:
    text = (root / name).read_text()
    rows = text.splitlines(True)
    for one in ast.parse(text).body if name.endswith(".py") else ():
      if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        first = min([one.lineno, *(d.lineno for d in one.decorator_list)])
        found.append((count("".join(rows[first - 1:one.end_lineno])), count(ast.get_docstring(one) or ""), one.name))
  return sorted(found, reverse=True)

past = 0
for part, (wall, names) in WALLS.items():
  sizes = {name: count((root / name).read_text()) for name in names}
  print(f"{part}: {sum(sizes.values())} of {wall}, {sizes}")
  if not sizes or sum(sizes.values()) > wall:
    past += 1
    print("heaviest:", ", ".join(f"{name} {all_} ({doc})" for all_, doc, name in heavy(names)[:16]))
sys.exit(past > 0)
