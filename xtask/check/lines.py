"""lines.py: how many lines of Rust and of Python ship outside of the kits, for the walls that only the owner moves. size.py tells them for a tree, and land.py refuses what adds to them above WALLS. By its name it prints the HELD of this tree, as who lands a cut writes it."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: size.py plants the texts that judge this count
# ///
import pathlib, re, subprocess

WIDE = 140
ALLOWED = {"Rust": 12_000, "Python": 8_000}  # the owner alone moves these, 20,000 for both. Each has its own, so what goes from one language into the other is no cut
HELD = {"Rust": 16_212, "Python": 8_486}  # what main may hold until it is below those. Who lands a cut lowers it to the count of that moment, and until he does, the cut is room for others. land.py refuses one that raises it above what main holds
WALLS = {kind: max(most, HELD[kind]) for kind, most in ALLOWED.items()}
TEXTS = {"AGENTS.md": 8_000, "SKILL.md": 24_000}  # the most signs of each, four to a token: skills.py tells one that has more, and land.py refuses what adds to it
DOC = re.compile(r"//(!|/(?!/))")  # rustc takes four slashes for a plain comment

def split(name, text):
  """The lines of a Rust file as (those that ship, those of tests, those of documentation that ship). An item under #[cfg(test)] ends at its own indent, as rustfmt writes it."""
  counts, until = [0, 0, 0], None
  whole = {"tests", "benches", "examples"} & set(pathlib.Path(name).parts) or "#![cfg(test)]" in text.splitlines()
  for line in text.splitlines():
    bare = line.strip()
    indent = len(line) - len(line.lstrip())
    if until is None and bare == "#[cfg(test)]": until = indent
    counts[1 if whole or until is not None else 2 if DOC.match(bare) else 0] += 1 + (len(line) > WIDE)
    if bare and indent == until and bare[0] != "#" and bare[-1] in ";,}": until = None
  return counts

def ships(name, text):
  """The lines of a file that ship, by their language: all in crates/ but tests. A kit is no part of the core, and checks and tools stand in xtask."""
  if not name.startswith("crates/"): return {}
  if name.endswith(".rs"): return {"Rust": split(name, text)[0]}
  if name.endswith(".py") and "/tests/" not in name: return {"Python": sum(1 + (len(line) > WIDE) for line in text.splitlines())}
  return {}

def total(files):
  """What all these files hold of each language."""
  found = [ships(name, text) for name, text in files.items()]
  return {kind: sum(one.get(kind, 0) for one in found) for kind in ALLOWED}

if __name__ == "__main__":
  root = pathlib.Path(__file__).resolve().parents[2]
  names = subprocess.run(["git", "ls-files", "crates/*.rs", "crates/*.py"], cwd=root, check=True, capture_output=True, text=True).stdout.split()
  print("HELD = {" + ", ".join(f'"{kind}": {n:_}' for kind, n in total({name: (root / name).read_text() for name in names if (root / name).is_file()}).items()) + "}")
