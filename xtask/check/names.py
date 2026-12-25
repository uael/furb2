"""names: each name in the Python of this repository is bound somewhere and used, no def hides another one, each call gives what its function takes, somebody calls each function of a kit and a widget, and each command says what it does and has its play in xtask/check/doors.py. No short check runs a try.py or a
branch that only a fault takes, so a name or a call that a change left behind there breaks long after it. A kit runs under the names of furb, and its part of the window
under those of crates/furb-window/widgets/window.py alone.

  xtask/check/names.py         a fault of each rule is planted at each run and must be seen in each kind of file
  xtask/check/names.py --json [FILE...]  the lines alone, for a landing, which refuses those that main has not: of all, or of these files and of each that takes names from one of them, also when it is gone"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.names]
# when = "commit"
# ///
import ast, collections, concurrent.futures, hashlib, json, os, pathlib, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
KEPT = pathlib.Path.home() / ".cache/furb-v2/words.json"  # what idle() read of each file, by its text: to parse them all takes 2 s of processor, and on a full machine that was 40 s of each landing
RULES = "F401", "F811", "F821", "F823", "F841"
CALLS = "missing-argument", "too-many-positional-arguments", "unknown-argument", "parameter-already-assigned", "positional-only-parameter-as-kwarg"  # its rules on types find some 500 lines that are right
GIVES = "crates/furb-agent/text", "crates/furb-window/widgets", "crates/furb-agent/interpreter"  # what a file imports there is for those that run under it
PLANT = """
planted_late = 0
def planted(): return nothing_binds_this
def planted_twice(one): return one
def planted_twice(one): return one
def planted_call(): return planted_twice()
def planted_local():
  import zlib
  seen_never = planted()
def planted_early(): planted_twice(planted_late); planted_late = 1
"""

def bound(path):
  """Each name that a file gives to what runs under it."""
  for n in ast.walk(ast.parse(path.read_text())):
    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store): yield n.id
    elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): yield n.name
    elif isinstance(n, (ast.Import, ast.ImportFrom)): yield from (a.asname or a.name.split(".")[0] for a in n.names)

def under(path):
  """The names that this file finds bound already: those of the kernel and the engine, those of the window, or those that breaks.py gives a case."""
  if path.parent.name == "cases": return "case"
  if path.name in ("agent.py", "renew.py") or path.parent.name == "text" or {"kits", "skills"} <= {*path.parts}: return "agent"
  if path.parent.name == "widgets": return "window"
  return "part" if path.name == "window.py" and path.parent.name != "check" else "nothing"  # a kit sees window.py alone, and none of the files beside it

def given(kind):
  """What a file of this kind runs under, and the names beside those that it finds there."""
  if kind == "agent": return [ROOT / "crates/furb-agent/text/engine.py", ROOT / "crates/furb-agent/interpreter/kernel.py"], {"settings", "source"}
  if kind == "case": return [], {"law", "json", "os", "time"}
  if kind == "nothing": return [], set()
  return [ROOT / "crates/furb-window/widgets/window.py", *(p for p in sorted((ROOT / "crates/furb-window/widgets").glob("*.py")) if kind == "window" and p.name != "window.py"), ROOT / "crates/furb-agent/interpreter/kernel.py"], {"settings", "source", "blame"}

def look(kind, files, box, few):
  """What ruff and ty say of these files and of a planted one, or of the few that are named, each as path:line:column and what is wrong."""
  box.mkdir()
  (paths, names), stub, verbs = given(kind), ["from typing import Any"], {}
  for path in paths:
    (box / f"under_{path.name}").write_text(path.read_text())
    for n in ast.parse(path.read_text()).body:
      if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name not in verbs: verbs[n.name] = n; stub.append(f"from under_{path.stem} import {n.name} as {n.name}")
    names |= {*bound(path)}
  if names: (box / "__builtins__.pyi").write_text("\n".join([*stub, *(f"{name}: Any" for name in sorted(names - {*verbs}) if not name.startswith("__"))]) + "\n")
  takes = next((name for name, n in verbs.items() if isinstance(n, ast.FunctionDef) and not n.decorator_list and len(n.args.args) > len(n.args.defaults)), "planted_twice")
  for top in {p.relative_to(ROOT).parts[0] for p in files}: (box / top).symlink_to(ROOT / top)  # a copy of all 661, written and deleted, was 17 of 23 s in each landing
  copies = {box / "planted/first.py": files[0].read_text() + PLANT + f"def planted_verb(): return {takes}()\n",
            box / "planted/beside.py": "def planted(): return clock()\n"}  # a name of crates/furb-window/widgets/widgets.py
  for at, text in copies.items(): at.parent.mkdir(parents=True, exist_ok=True); at.write_text(text)
  asked = [*map(str, copies), *(str(box / p.relative_to(ROOT)) for p in files if not few or p in few)]
  (box / "xtask/check").mkdir(parents=True, exist_ok=True)
  for tool in (["ruff", "check", "--isolated", "--no-cache", "--target-version", "py314", "--select", ",".join(RULES), "--config", f"builtins = {json.dumps(sorted(names))}"],
               ["ty", "check", "--project", str(box), "--python-version", "3.14", "--exit-zero", "--extra-search-path", str(box / "xtask/check"), *(word for rule in CALLS for word in ("--error", rule))]):
    got = subprocess.run(["uvx", "-q", *tool, "--output-format", "concise", *asked], cwd=box, capture_output=True, text=True)
    if got.returncode not in (0, 1): sys.exit(got.stderr[-1000:])
    for line in got.stdout.splitlines():
      if re.search(rf": (?:{'|'.join(RULES)}|invalid-syntax)\b|\[(?:{'|'.join(CALLS)})\]", line): yield line.removeprefix(f"{box}/")

def hollow(root):
  """Each kit that says what it is and has nothing that it can do: every session says in red that it could not be read. A landing once brought a kit.toml and forgot the file that had moved beside it."""
  for path in sorted(root.glob("kits/*/kit.toml")):
    if not any((path.parent / one).exists() for one in ("agent.py", "window.py", "skills")) and not re.search(r"(?m)^program *=", path.read_text()): yield f"{path.relative_to(root)}:1:1: this kit has no agent.py, window.py, skills or program, so every session says that it could not be read"

def idle(root):
  """Each Python function of a kit or a widget that nobody calls, as Rust tells one of its own. What furb calls by itself counts as called: what stands under a decorator such as @on, a verb of an agent.py and each method of what a verb gives, and a door that Rust or a text names."""
  plain = {"property", "staticmethod", "classmethod", "cache", "lru_cache", "contextmanager", "asynccontextmanager"}
  own = (ast.FunctionDef, ast.AsyncFunctionDef)
  def words(tree):
    """The names that a piece of code uses. A text counts, since a door is taken by its name, and what says what a function does calls nothing."""
    told = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (*own, ast.ClassDef, ast.Module)) and n.body and isinstance(n.body[0], ast.Expr)}
    for n in ast.walk(tree):
      if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load): yield n.id
      elif isinstance(n, ast.Attribute): yield n.attr
      elif isinstance(n, ast.alias): yield n.name
      elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in told: yield from {*re.findall(r"[A-Za-z_]\w+", n.value)}
  def one_of(path, text):
    """The names that a file uses, and each function of it that somebody must call: its name, its line, and how often it names itself."""
    tree, defs = ast.parse(text), []
    for n in tree.body if path.parts[-3] == "kits" or path.parent.name == "widgets" else []:
      for one in [n] if isinstance(n, own) else n.body if isinstance(n, ast.ClassDef) and not n.bases else []:
        by = {ast.unparse(d).partition("(")[0].rpartition(".")[2] for d in getattr(one, "decorator_list", [])}
        if isinstance(one, own) and by <= plain and one.name[:2] != "__" and not (path.name == "agent.py" and n.name[0] != "_" and one.name[0] != "_"): defs.append([one.name, one.lineno, collections.Counter(words(one))[one.name]])
    return [collections.Counter(words(tree)), defs]
  try: had = json.loads(KEPT.read_text())
  except (OSError, ValueError): had = {}
  now, uses, faults, rules = {}, collections.Counter(), [], pathlib.Path(__file__).read_text()
  for path in sorted([*root.glob("kits/**/*.py"), *root.glob("crates/**/*.py")]):
    if path.name.startswith("try") or path.name == "check.py": continue  # what a proof alone calls is used by nobody
    text = path.read_text(); key = hashlib.sha256("\0".join((rules, *path.parts[-3:], text)).encode()).hexdigest()
    now[key] = had.pop(key, None) or one_of(path, text); uses.update(now[key][0]); faults += [(path, *one) for one in now[key][1]]
  for path in root.glob("crates/**/*.rs"): uses.update({*re.findall(r"[A-Za-z_]\w+", path.read_text())})
  KEPT.parent.mkdir(parents=True, exist_ok=True); (part := KEPT.with_suffix(f".{os.getpid()}")).write_text(json.dumps(dict([*had.items(), *now.items()][-2000:]))); part.replace(KEPT)
  for path, name, line, itself in faults:
    if uses[name] < 9 and uses[name] <= itself: yield f"{path.relative_to(root)}:{line}:1: nobody calls {name}()"

def windows(root):
  """Each command that only a window has, with the file that gives it."""
  for path in sorted([*root.glob("crates/furb-window/widgets/*.py"), *root.glob("kits/*/window.py")]):
    for name in re.findall(r"(?m)^(?:@command\n(?:async )?def |command\()(\w+)", path.read_text()): yield name.rstrip("_"), path

def wordy(says):
  """Whether what a command says of itself is too long for a row of the list, or speaks to a model."""
  first, _, rest = says.partition(". ")
  return says[:1] not in ("", "/") and (len(first.split()) > 6 or not says[0].isupper() or says[-1] == "." or re.search(r"\byou\b", first) or re.search(r"[()]|(?<![/\w])\w+_", says) or len(rest.split()) > 20)

def untold(root):
  """Each new command that a check of minutes would refuse after it landed: three came to main in one night, and each turned two checks red there."""
  played = {*re.findall(r'"(\w+)": \("/', (root / "xtask/check/doors.py").read_text())}
  for name, path in windows(root):
    if name not in played: yield f"{path.relative_to(root)}:1:1: /{name} of a window has no case in CASES of xtask/check/doors.py: say there what he then sees"
  for path in sorted([*root.glob("kits/*/agent.py"), *root.glob("crates/furb-agent/text/engine.py")]):
    for n in ast.parse(path.read_text()).body:
      if not (isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) in ("COMMANDS", "_COMMANDS")): continue
      for name, says in [pair for one in ast.walk(n.value) if isinstance(one, ast.Dict) for pair in zip(one.keys, one.values)]:
        if isinstance(says, ast.Constant) and wordy(says.value): yield f"{path.relative_to(root)}:{says.lineno}:1: /{ast.literal_eval(name)} says {says.value!r}: six words at most before its first point, the first with a capital, no name of a function and no `you`, and twenty words at most behind it"

def wider(files, few):
  """The kinds of files in which one of these can have broken a name, and which files of them to look at: these, each that imports one, and all that run under one."""
  words = "|".join(re.escape(path.stem) for path in few if path.parent == ROOT / "xtask/check")
  beside = {folder: "|".join(re.escape(path.stem) for path in few if path.parent == folder) for folder in {path.parent for path in few}}
  takes = lambda path: any(some and re.search(rf"(?m)^\s*(?:import|from)\b.*\b(?:{some})\b", path.read_text()) for some in {words, beside.get(path.parent, "")})
  lost = {"window"} if any(path.parent == ROOT / "crates/furb-window/widgets" and not path.exists() for path in few) else set()  # given() finds no file that is gone, and all widgets ran under it
  found = {kind: [path for path in those if path in few or kind in lost or few & {*given(kind)[0]} or takes(path)] for kind, those in files.items()}
  return {kind: files[kind] for kind, those in found.items() if those}, {path for those in found.values() for path in those}

def main():
  files, faults, few = {}, [*hollow(ROOT), *untold(ROOT)], {ROOT / name for name in sys.argv[2:]}
  for path in subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split():
    if (ROOT / path).is_file(): files.setdefault(under(ROOT / path), []).append(ROOT / path)
  if not few or any(path.is_relative_to(ROOT / one) for path in few for one in ("kits", "crates")): faults += idle(ROOT)
  if few: files, few = wider(files, few)
  else:  # what breaks a name far from the file that changed, as xtask/check/parts.py for land.py, must be among what a landing looks at
    for one, other, no in ("xtask/check/parts.py", "xtask/check/land.py", "kits/web/agent.py"), ("crates/furb-window/widgets/window.py", "kits/choose/window.py", "xtask/check/land.py"), ("crates/furb-agent/text/engine.py", "kits/web/agent.py", "kits/choose/window.py"):
      if not (found := wider(files, {ROOT / one})[1]) >= {ROOT / one, ROOT / other} or ROOT / no in found: faults.append(f"after a change of {one} a landing looks at {len(found)} files, and not at {other} without {no}")
    if ROOT / "crates/furb-window/widgets/stopped.py" not in wider(files, {ROOT / "crates/furb-window/widgets/planted_gone.py"})[1]: faults.append("after a widget file is gone a landing does not look at those that ran under it")
  with tempfile.TemporaryDirectory() as at, concurrent.futures.ThreadPoolExecutor() as pool:
    (planted := pathlib.Path(at) / "hollow/kits/planted").mkdir(parents=True); (planted / "kit.toml").write_text('about = "Nothing"\n')
    if not [*hollow(pathlib.Path(at) / "hollow")]: faults.append("a kit that brings its kit.toml alone was not seen")
    (planted / "agent.py").write_text("def verb(): return _used()\ndef _used(): pass\ndef _nobody(): return _nobody()\n@on('say')\ndef _hook(): pass\nclass Given:\n  def step(self): pass\n  def _left(self): pass\n")
    if (found := [line.rpartition(" ")[2] for line in idle(pathlib.Path(at) / "hollow")]) != ["_nobody()", "_left()"]: faults.append(f"of planted functions these count as called by nobody: {found}, and not _nobody() and _left()")
    (planted / "window.py").write_text("@command\ndef unplayed(): pass\n"); (planted / "agent.py").write_text('COMMANDS = {"long": "Say in this row more than six words", "good": "Say it"}\n')
    (doors := planted.parents[1] / "xtask/check/doors.py").parent.mkdir(parents=True); doors.write_text("CASES = {}\n")
    if (found := [line.split()[1] for line in untold(planted.parents[1])]) != ["/unplayed", "/long"]: faults.append(f"of planted commands these count as wrong: {found}, and not /unplayed and /long")
    for kind, said in zip(files, pool.map(lambda kind: [*look(kind, files[kind], pathlib.Path(at).resolve() / kind, few)], files)):
      planted = [line for line in said if line.startswith("planted/")]
      faults += [line for line in said if line not in planted and not ("F401" in line and line.startswith(tuple(f"{folder}/" for folder in GIVES)))]
      for rule in (*RULES, "missing-argument"):
        if not any(rule in line and "first.py" in line for line in planted): faults.append(f"the planted fault of {rule} was not seen in the files under {kind}")
      if sum("missing-argument" in line for line in planted) < 2: faults.append(f"a wrong call of what the files under {kind} find there was not seen")
      if kind == "part" and not any("clock" in line for line in planted): faults.append("a kit that uses a name of crates/furb-window/widgets/widgets.py was not seen")
  if sys.argv[1:2] == ["--json"]: return print(json.dumps(faults))
  print(*faults[:40], f"{sum(map(len, files.values()))} files, {len(faults)} names or calls that are wrong", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
