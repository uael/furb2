"""onename.py: no file of crates/furb-window/widgets/ takes a name of another one without a word. They run in one space, so the later one won in silence: `opened()` of the palette took the place of the
fold of inner.py, and each question that a kit asks its own agent failed. A file that means to replace a name reads it first, as `put_in = change`. It exits 1 on a hit.
The control plants such a name at the end of each file that has one before it: each must be seen."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.onename]
# when = "commit"
# reads = ["crates/furb-window/widgets"]
# ///
import ast, pathlib, sys

folder = pathlib.Path(__file__).resolve().parents[2] / "crates/furb-window/widgets"
FIRST = ["window.py", "widgets.py"]  # the doors, then the page. The others run after these, by name
OURS = {"ended", "asks", "past", "marked", "over"}  # window.py keeps its own of these, since the page gets a copy of its names and says these words of other things
files = [*FIRST, *sorted(p.name for p in folder.glob("*.py") if p.name not in (*FIRST, "kernel.py"))]

def bound(row):
  """The names that a statement of a file gives a value."""
  if isinstance(row, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): return {row.name}
  return {one.id for one in ast.walk(row) if isinstance(one, ast.Name) and isinstance(one.ctx, ast.Store)} if isinstance(row, (ast.Assign, ast.AnnAssign)) else set()

def taken(texts):
  """Each name that a file takes from one before it, and that it did not read first."""
  held, found = {}, []
  for name, text in texts.items():
    mine, read = {}, set()
    for row in ast.parse(text).body:
      for one in sorted(bound(row) - {"_"}):
        if one in held and one not in mine and one not in read and not (held[one] == FIRST[0] and one in OURS): found.append(f"FAULT crates/furb-window/widgets/{name}:{row.lineno} takes the name {one} of crates/furb-window/widgets/{held[one]}, and nothing said so")
        mine[one] = name
      if not isinstance(row, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): read |= {one.id for one in ast.walk(row) if isinstance(one, ast.Name) and isinstance(one.ctx, ast.Load)}
    held |= mine
  return found

texts = {name: (folder / name).read_text() for name in files}
found = taken(texts)
some = next(row.name for row in ast.parse(texts["widgets.py"]).body if isinstance(row, ast.FunctionDef) and row.name != "_")
missed = [name for name in files[2:] if len(taken({**texts, name: texts[name] + f"\ndef {some}(): pass\n"})) != len(found) + (f"takes the name {some} " not in "".join(one for one in found if f"/{name}:" in one))]
if missed or len(files) < 4: sys.exit(f"FAULT the control is not seen in {missed}, of {len(files)} files")
print("\n".join(found) or f"{len(files)} files of crates/furb-window/widgets/, no name is taken in silence. The control was seen in {len(files) - 2}")
sys.exit(bool(found))
