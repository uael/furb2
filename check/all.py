"""all: the one command that says whether a change is right. What shares nothing runs at once, and only faults are told.

  python3 check/all.py            each check
  python3 check/all.py lint kills some of them, by name
  python3 check/all.py lint window:mouse,draws! breaks:tables
                                  while you work: some cases of window and of breaks, on a build of now, and none when it does not build

A finding of clippy comes with its line of code, so no second read is needed to repair it."""
import concurrent.futures, contextlib, fcntl, functools, pathlib, re, subprocess, sys, threading, time
from kills import TMP

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOCK = TMP / "furb-v2-build.lock"  # each working copy of this repository builds in turn
CARGO = ["cargo", "+1.100.1"]
UV = ["uv", "run", "--no-project"]
ONCE = threading.Lock()

def ran(*command):
  got = subprocess.run(["nice", "-n", "19", *command], cwd=ROOT, capture_output=True, text=True)
  return got.returncode, got.stdout + got.stderr

@contextlib.contextmanager
def alone():
  LOCK.parent.mkdir(parents=True, exist_ok=True)
  with open(LOCK, "a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    yield

def lint():
  with alone(): code, out = ran(*CARGO, "clippy", "-j", "4", "--workspace", "--all-targets", "--message-format", "short")
  found = dict.fromkeys(re.findall(r"(?m)^(\S+?):(\d+):\d+: (?:warning|error)(?:\[\w+\])?: (.+)$", out))
  told = []
  for path, line, why in found:
    lines = (ROOT / path).read_text().splitlines() if (ROOT / path).exists() else []
    told.append(f"{path}:{line}: {why}\n    {lines[int(line) - 1].strip()[:200] if int(line) <= len(lines) else ''}")
  return told or ([out[-1500:]] if code else [])

def docs():
  """Each link of a contract leads somewhere, each example of one compiles, and the tests of each crate pass."""
  with alone(): got = [ran(*CARGO, "doc", "-j", "4", "--no-deps", "--workspace"), ran(*CARGO, "test", "-q", "-j", "4", "--workspace")]
  return [out[-1500:] for code, out in got if code]


@functools.cache
def build():
  with alone(): return ["furb does not build: read lint"] if ran(*CARGO, "build", "-j", "4", "-p", "furb")[0] else []

def built():
  """The program, built once: on macOS cargo puts a new file in its place at each build, so a second one takes it from a check that runs."""
  with ONCE: return build()

def kills():
  if faults := built(): return faults
  code, out = ran(sys.executable, "-B", "check/kills.py", "80", str(int(time.time())), "4")
  return [out[-1500:]] if code else []

def breaks(*cases):
  if faults := built(): return faults
  code, out = ran(sys.executable, "-B", "check/breaks.py", *cases)
  return [out[-3000:]] if code else []

def control():
  if faults := built(): return faults
  code, out = ran(sys.executable, "-B", "check/kills.py", "--plant")
  return [out[-1500:]] if code else []

def walks():
  code, out = ran(*UV, "-p", "3.15", "python", "-B", "check/orders.py", "600", "1")
  bad = code or "no fault" not in out or "NOT SEEN" in out or "its place is gone" in out
  return [line[:400] for line in out.splitlines() if "planted" not in line or "NOT SEEN" in line or "its place is gone" in line][:12] if bad else []

def runs():
  if faults := built(): return faults
  code, out = ran(sys.executable, "-B", "check/run.py")
  return [out[-1500:]] if code else []

def tries():
  """Each program that a kit brings is proved by the try beside it, with nobody asked."""
  found = sorted(ROOT.glob("kits/*/try*.py"))
  told = [f"{path.relative_to(ROOT)}: {out[-1500:]}" for path in found for code, out in [ran(sys.executable, "-B", str(path))] if code]
  return told if found else ["no kit brings a try"]

def usage():
  if faults := built(): return faults
  code, out = ran(sys.executable, "-B", "check/usage.py")
  return [out[-1500:]] if code else []

def plain(*command, builds=False):
  """A check that is one command. One that runs furb builds it first, or it would judge the build before the change."""
  def check(*cases):
    if builds and (faults := built()): return faults
    code, out = ran(*command, *cases)
    return [out[-1500:]] if code else []
  return check

# Each list runs in its order, since its parts share a build. The lists run at once.
LANES = [
  [("lint", lint), ("kills", kills), ("settings", plain(*UV, "-p", "3.14", "--with", "taplo", "python", "-B", "check/settings.py", builds=True)), ("window", plain(*UV, "-p", "3.14", "--with", "pyte", "python", "-B", "check/window.py", builds=True)), ("breaks", breaks)],
  [("control", control)],  # by itself, since it takes the longest, and it kills sessions of its own
  [("walks", walks), ("run", runs), ("usage", usage)],
  [("shows", plain(*UV, "-p", "3.15", "python", "-B", "check/shows.py")), ("replies", plain(*UV, "-p", "3.15", "python", "-B", "check/replies.py")), ("commands", plain(*UV, "-p", "3.15", "python", "-B", "check/commands.py"))],
  [("tries", tries)],
  [("size", plain(*UV, "--with", "tiktoken", "python", "-B", "check/size.py"))],
  [("apart", plain(*UV, "-p", "3.14", "python", "-B", "check/apart.py"))],
  [("contracts", plain(*UV, "--with", "tree-sitter", "--with", "tree-sitter-rust", "python", "-B", "check/contracts.py")), ("docs", docs)],
]

def lane(checks, cases):
  told = []
  for name, check in checks:
    began = time.monotonic()
    told.append((name, check(*cases.get(name, [])), time.monotonic() - began))
  return told

def main():
  asked = dict((word.split(":") + [""])[:2] for word in sys.argv[1:])
  names, known, cases = {*asked}, {name for checks in LANES for name, _ in checks}, {name: some.split(",") for name, some in asked.items() if some}
  if names - known: sys.exit(f"no check {sorted(names - known)}: the names are {sorted(known)}")
  if wrong := cases.keys() - {"window", "breaks"}: sys.exit(f"only window and breaks take cases, and not {sorted(wrong)}")
  lanes = [[c for c in checks if not names or c[0] in names] for checks in LANES]
  with concurrent.futures.ThreadPoolExecutor(len(LANES)) as pool: told = [one for some in pool.map(lambda checks: lane(checks, cases), lanes) for one in some]
  for name, faults, took in told:
    print(f"{name}: {f'{len(faults)} faults' if faults else 'holds'} ({took:.1f} s)")
    for fault in faults[:40]: print("  " + fault)
  return any(faults for _, faults, _ in told)

if __name__ == "__main__": sys.exit(main())
