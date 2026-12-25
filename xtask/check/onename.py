"""onename.py: no file of crates/furb-client/widgets/ takes a name of another one without a word. They run in one space, so the later one won in silence: `opened()` of the palette took the place of the
fold of inner.py, and each question that a kit asks its own agent failed. A file that means to replace a name reads it first, as `put_in = change`. It exits 1 on a hit.
Nor does a file of a kit or of the window bind one name twice with no use between: `_ended` of kits/choose was an event and, 48 lines below, a hook, so each end of a call failed in each session.
Nor does one name a color by hand: each stands in inks() and looks_on() of widgets.py alone, which make it readable on the paper of each terminal, and a widget says its word, such as "accent". What `PAPERS` and `GROUNDS` name is drawn nowhere: a color is judged on it.
The control plants such a color in each of these files, such a name at the end of each file that has one before it, and a second def of its first def in each file: each must be seen."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.onename]
# when = "commit"
# reads = ["crates/furb-client/widgets", "kits/*/*.py"]
# lands = ["crates/furb-client/widgets/*.py", "kits/*/*.py"]
# ///
import ast, functools, gc, pathlib, re, sys

gc.disable()  # it keeps the trees of all files, and each look for garbage would walk through them

folder = pathlib.Path(__file__).resolve().parents[2] / "crates/furb-client/widgets"
FIRST = ["window.py", "widgets.py"]  # the doors, then the page. The others run after these, by name
OURS = {"ended", "asks", "past", "marked", "over"}  # window.py keeps its own of these, since the page gets a copy of its names and says these words of other things
files = [*FIRST, *sorted(p.name for p in folder.glob("*.py") if p.name not in (*FIRST, "kernel.py"))]

def bound(row):
  """The names that a statement of a file gives a value."""
  if isinstance(row, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): return {row.name}
  return {one.id for one in ast.walk(row) if isinstance(one, ast.Name) and isinstance(one.ctx, ast.Store)} if isinstance(row, (ast.Assign, ast.AnnAssign)) else set()

@functools.cache
def rows(text):
  """Each statement at the top of a file: its line, the names that it binds, and those that it reads as the file runs. Kept, since each planted name asks all files again."""
  return [(row.lineno, sorted(bound(row) - {"_"}), set() if isinstance(row, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else {one.id for one in ast.walk(row) if isinstance(one, ast.Name) and isinstance(one.ctx, ast.Load)}) for row in ast.parse(text).body]

@functools.cache
def body(text): return ast.parse(text).body

def twice(where, body):
  """Each name that a file binds again though nothing at its top used the first: only the later one is there when a def runs. What a comprehension names is its own."""
  had, found = {}, []
  for row in body:
    own = set()
    if not isinstance(row, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):  # a def binds its own name alone, so nobody walks through it: that took most of the time
      for one in ast.walk(row):
        if isinstance(one, ast.comprehension): own |= {name.id for name in ast.walk(one.target) if isinstance(name, ast.Name)}
        if isinstance(one, ast.Name) and isinstance(one.ctx, ast.Load): had.pop(one.id, None)
    for one in sorted(bound(row) - own - {"_"}):
      if one in had: found.append(f"FAULT {where}:{row.lineno} binds {one} again, which hides that of line {had[one]}: nothing used it before")
      had[one] = row.lineno
  return found

def taken(texts):
  """Each name that a file takes from one before it, and that it did not read first."""
  held, found = {}, []
  for name, text in texts.items():
    mine, read = {}, set()
    for line, binds, loads in rows(text):
      for one in binds:
        if one in held and one not in mine and one not in read and not (held[one] == FIRST[0] and one in OURS): found.append(f"FAULT crates/furb-client/widgets/{name}:{line} takes the name {one} of crates/furb-client/widgets/{held[one]}, and nothing said so")
        mine[one] = name
      read |= loads
    held |= mine
  return found

def inked(where, body):
  """Each color that stands in a widget as a number: nobody made it for the paper of this terminal."""
  return [f"FAULT {where}:{one.lineno} names the color {found[0]} by hand: give it a word in looks_on() of crates/furb-client/widgets/widgets.py" for row in body if not (bound(row) & {"inks", "looks_on", "seen_on", "me", "PAPERS", "GROUNDS"})
    for one in ast.walk(row) if isinstance(one, ast.Constant) and isinstance(one.value, str) and (found := re.search(r"#[0-9a-fA-F]{6}\b", one.value))]

texts = {name: (folder / name).read_text() for name in files}
found = taken(texts)
some = next(row.name for row in ast.parse(texts["widgets.py"]).body if isinstance(row, ast.FunctionDef) and row.name != "_")
missed = [name for name in files[2:] if len(taken({**texts, name: texts[name] + f"\ndef {some}(): pass\n"})) != len(found) + (f"takes the name {some} " not in "".join(one for one in found if f"/{name}:" in one))]
if missed or len(files) < 4: sys.exit(f"FAULT the control is not seen in {missed}, of {len(files)} files")
root = folder.parents[2]
every = {str(path.relative_to(root)): path.read_text() for path in sorted([*root.glob("kits/*/*.py"), *folder.glob("*.py")])}
for where, text in every.items():
  found += (own := twice(where, body(text)))
  first = next((row.name for row in body(text) if isinstance(row, (ast.FunctionDef, ast.AsyncFunctionDef)) and row.name != "_"), None)
  if first and len(twice(where, [*body(text), *body(f"{first} = 1\ndef {first}(): pass")])) <= len(own): sys.exit(f"FAULT the control of a name that is bound twice is not seen in {where}")
inks = {where: text for where, text in every.items() if where.startswith("crates") or where.endswith("/window.py")}
for where, text in inks.items():
  found += (own := inked(where, body(text)))
  if len(inked(where, [*body(text), *body('def _(): return text(("a", "#c9849b"))')])) != len(own) + 1: sys.exit(f"FAULT the control of a color by hand is not seen in {where}")
if len(every) < 100: sys.exit(f"FAULT only {len(every)} files of kits and the window were read")
print("\n".join(found) or f"{len(every)} files bind no name twice. {len(files)} files of crates/furb-client/widgets/, no name is taken in silence. No color stands by hand in {len(inks)} files. The control was seen in {len(files) - 2}")
sys.exit(bool(found))
