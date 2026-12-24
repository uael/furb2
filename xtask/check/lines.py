"""lines.py: how many lines of Rust ship, for the wall that only the owner moves. size.py tells it for a tree, and land.py refuses what adds to them above WALL."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: size.py plants the texts that judge this count
# ///
import pathlib, re

RUST, WIDE = 12_000, 140
HELD = 16_734  # what main may hold until it is below RUST. Who lands a cut lowers it to the count of that moment, and until he does, the cut is room for others. land.py refuses one that raises it
WALL = max(RUST, HELD)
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
