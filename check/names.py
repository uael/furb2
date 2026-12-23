"""names: each name in the Python of this repository is bound somewhere, and no def hides another one before anything used it. No short check runs a try.py or a branch that only a fault takes, so a
name that a change left behind there breaks long after it. A kit runs under the names of furb, and its part of the window under those of window/window.py alone.

  python3 check/names.py         the control is planted at each run: a name that nothing binds must be seen in each kind of file"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.names]
# when = "commit"
# ///
import ast, json, pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLANT = "\ndef planted(): return nothing_binds_this\n"

def bound(path):
  """Each name that a file gives to what runs under it."""
  for n in ast.walk(ast.parse(path.read_text())):
    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store): yield n.id
    elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): yield n.name
    elif isinstance(n, (ast.Import, ast.ImportFrom)): yield from (a.asname or a.name.split(".")[0] for a in n.names)

def under(path):
  """The names that this file finds bound already: those of the kernel and the engine, those of the window, or those that breaks.py gives a case."""
  if path.parent.name == "cases": return "case"
  if path.name in ("agent.py", "renew.py") or path.parent.name == "text": return "agent"
  if path.parent.name == "window": return "window"
  return "part" if path.name == "window.py" and path.parent.name != "check" else "nothing"  # a kit sees window.py alone, and none of the files beside it

def unbound(files):
  names = {"nothing": set(), "case": {"law", "json", "os", "time"}, "agent": {"settings", "source"} | {x for p in ("text/engine.py", "interpreter/kernel.py") for x in bound(ROOT / p)},
    **{kind: {"settings", "source", "blame"} | {x for p in (*(ROOT / "window").glob(which), ROOT / "interpreter/kernel.py") for x in bound(p)} for kind, which in (("window", "*.py"), ("part", "window.py"))}}
  for kind, given in names.items():
    those = [str(p) for p in files if under(p) == kind]
    got = subprocess.run(["uvx", "-q", "ruff", "check", "--isolated", "--no-cache", "--target-version", "py314", "--select", "F821,F811", "--output-format", "concise", "--config", f"builtins = {json.dumps(sorted(given))}", *those], capture_output=True, text=True)
    if got.returncode not in (0, 1): sys.exit(got.stderr[-1000:])
    yield from (line.removeprefix(f"{ROOT}/") for line in got.stdout.splitlines() if any(sign in line for sign in ("F821", "F811", "invalid-syntax")))

def main():
  files = [ROOT / p for p in subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split() if (ROOT / p).is_file()]
  faults, plants = [*unbound(files)], [*{under(p): p for p in files}.values()]
  with tempfile.TemporaryDirectory() as box:
    for p in plants: (at := pathlib.Path(box) / p.parent.name / p.name).parent.mkdir(exist_ok=True); at.write_text(p.read_text() + PLANT)
    (at := pathlib.Path(box) / "beside/window.py").parent.mkdir(); at.write_text("def planted(): return clock()\ndef planted(): return 1\n")  # a name of window/widgets.py, and one name for two
    seen_all = [*unbound([*pathlib.Path(box).rglob("*.py")])]
    if not any("clock" in line and "beside" in line for line in seen_all): faults.append("a kit that uses a name of window/widgets.py was not seen")
    if not any("F811" in line for line in seen_all): faults.append("a def that hides another one of its name was not seen")
    if (seen := sum("nothing_binds_this" in line for line in seen_all)) != len(plants): faults.append(f"the planted name was seen in {seen} of {len(plants)} files")
  print(*faults[:20], f"{len(files)} files, {len(faults)} names that nothing binds", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
