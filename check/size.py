"""size.py: the tokens (o200k) of what a model reads before its first turn, against the walls that only the owner moves. It exits 1 past one.

uv run --no-project --with tiktoken python check/size.py"""
import pathlib, sys, tiktoken, tomllib

root = pathlib.Path(__file__).resolve().parent.parent
WALLS = {"doctrine": (2000, ["text/doctrine.md"]), "engine with its kits": (5000, ["text/engine.py", *sorted(str(p.relative_to(root)) for p in (root / "kits").glob("*/mind.py") if tomllib.loads((p.parent / "kit.toml").read_text())["default"])])}
count = lambda name: len(tiktoken.get_encoding("o200k_base").encode((root / name).read_text()))
past = 0
for part, (wall, names) in WALLS.items():
  sizes = {name: count(name) for name in names}
  print(f"{part}: {sum(sizes.values())} of {wall}, {sizes}")
  past += not sizes or sum(sizes.values()) > wall
sys.exit(past > 0)
