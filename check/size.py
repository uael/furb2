"""size.py: the tokens (o200k) of what a model reads before its first turn, against the walls that only the owner moves. It exits 1 past one.

uv run --no-project --with tiktoken python check/size.py"""
import pathlib, sys, tiktoken

text = pathlib.Path(__file__).resolve().parent.parent / "text"
WALLS = {"doctrine": (2000, ["doctrine.md"]), "engine with its kits": (5000, sorted(p.name for p in text.glob("*.py")))}
count = lambda name: len(tiktoken.get_encoding("o200k_base").encode((text / name).read_text()))
past = 0
for part, (wall, names) in WALLS.items():
  sizes = {name: count(name) for name in names}
  print(f"{part}: {sum(sizes.values())} of {wall}, {sizes}")
  past += not sizes or sum(sizes.values()) > wall
sys.exit(past > 0)
