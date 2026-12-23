"""all.py [NAME[:CASE,..].. | --quick | --all | --long | --list] | --bench [NAME..]: what proves a change, as `cargo xtask check` and `cargo xtask bench` call it. It runs only what the change touches, all at once, and tells only faults.

A check is a file that says in its own head what it needs, in the form that `uv run` reads too (PEP 723). So a new check is one new file, no list names it, and a person runs it
alone by `uv run check/size.py`. Each table under `tool.furb` is a check:

  # /// script
  # requires-python = "==3.14.*"
  # dependencies = ["pyte"]
  # [tool.furb.window]
  # when = "after"           # commit: at each commit, in a second or two. change: while you work, with those of a commit. after: only on main, after a landing. bench: by `cargo xtask bench`. asked: only by its name
  # reads = ["text", "kits"] # the places whose change calls for it, beside its own file and what that imports. With none it is all that stands here
  # builds = true            # it runs furb, which is built first, and it reads all that furb is made of
  # args = ["80"]            # its words
  # ///

A check that held is a proof for the files that it reads. The proof stands in the git folder, so no working copy runs it again on the same files. Nor is one that failed: what it said comes at once, and its
name plays it again.

This is the one way to test furb, and it must stay fast, since everyone waits for it at each step: the checks of a change take 30 s at most on four cores. The run fails when they took
more, and names the heaviest. It counts the time of the processor, which a busy machine changes little. A check that cannot be made cheaper says `when = "after"`."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: a person or a program calls it
# ///
import os, sys
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", __file__, *sys.argv[1:]])
import functools, hashlib, pathlib, re, shutil, subprocess, threading, time, tomllib
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

for name in [name for name in os.environ if name.startswith("GIT_")]: del os.environ[name]  # git names its folder to a hook, and a `git init` of a check would then write into this repository
ROOT = pathlib.Path(__file__).resolve().parent.parent
LOGS = ROOT / "target/xtask"  # what each check said, for who follows it
RUST = ["crates", "xtask", "Cargo.toml", "Cargo.lock", "clippy.toml", "rust-toolchain.toml", ".cargo"]  # all that a build of the workspace reads
TEXTS = ["text", "interpreter", "kits", "window"]  # what the program reads as it runs
NAMED = re.compile("FAULT|NOT SEEN|Error|Broken")  # a line that names a fault can stand far above the end of what a check said
MOST = 30 * 4  # seconds of processor for all the checks of a change: 30 s on four cores
CORES = os.cpu_count() or 4
FREE = max(2, int(CORES - os.getloadavg()[0]))  # what others leave of this machine
HOOK = """#!/bin/sh
# check/all.py writes this file. A working copy from before check/commit.py pushes alone.
cd "$(git rev-parse --show-toplevel)" && if [ -f check/commit.py ]; then uv run -q --no-project check/commit.py; else git push -q origin HEAD >/dev/null 2>&1 </dev/null & fi
exit 0
"""
GUARD = """#!/bin/sh
# check/all.py writes this file. All who write share the folder of main, and a commit by hand there moves main with no build, and takes along what others staged.
[ "$(git branch --show-current)" != main ] || { echo "main takes no commit by hand. This commits your paths alone and lands them: cargo xtask land '<title>' <path>.." >&2; exit 1; }
"""
NICE = ["nice", "-n", "10"]  # what a person does goes first. Past 14 macOS keeps a program on its 4 slow cores: there the walks took 11 s in place of 4, and 1.8 times the processor
CARGO, JOBS = [*NICE, "cargo"], str(max(4, FREE))
OWN = {  # what cargo itself proves. The tests of counts run apart. Clippy has a folder of its own, since cargo lets one build at a time into one, and it shares nothing with the others
  "lint": ["clippy", "--target-dir", "target/lint", "-j", JOBS, "--workspace", "--all-targets", "--message-format", "short"], "docs": ["doc", "-q", "-j", JOBS, "--no-deps", "--workspace"],
  "tests": ["test", "-q", "-j", JOBS, "--workspace", "--no-fail-fast", "--", "--skip", "counts::"],
}
USED, CODES = {}, {}  # the seconds of processor of each command that ran, with all that it started, and how it ended

def git(*words, **env):
  got = subprocess.run(["git", *words], cwd=ROOT, env={**os.environ, **env}, capture_output=True, text=True)
  if got.returncode: sys.exit(f"git {words[0]}: {got.stderr.strip()}")
  return got.stdout

def tree(who):
  """Each file that git does not ignore with the digest of its content, committed or not. An index of its own reads them, so what a person staged stays as it is."""
  LOGS.mkdir(parents=True, exist_ok=True)
  own = LOGS / f"{who}.index"
  shutil.copyfile(git("rev-parse", "--path-format=absolute", "--git-path", "index").strip(), own)
  git("add", "-A", GIT_INDEX_FILE=str(own))
  rows = git("ls-files", "-s", "-z", GIT_INDEX_FILE=str(own))
  own.unlink()
  return {path: digest for digest, path in (row.split("\t", 1) for row in rows.split("\0") if row)}

def within(path, place):
  """Whether a path is this place or stands under it. The empty place holds all."""
  return not place or path == place or path.startswith(place + "/")

def number(files, places):
  """One number for all that stands at these places. It changes with each byte, name and mode there."""
  return hashlib.sha256(repr([row for row in files.items() if any(within(row[0], place) for place in places)]).encode()).hexdigest()[:16]

def imports(files, path, places):
  """Adds a program and each one of check/ that it imports."""
  if path in places: return
  places.add(path)
  for word in re.findall(r"\w+", " ".join(re.findall(r"(?m)^\s*(?:import|from) .*", (ROOT / path).read_text()))):
    if f"check/{word}.py" in files: imports(files, f"check/{word}.py", places)

def found(files):
  """Each check of this tree by its name, as its head says it."""
  own = {"when": "change", "builds": False, "args": [], "places": RUST}
  checks = {name: {**own, "when": "after" if name == "docs" else "change"} for name in OWN}  # a broken link in a doc hurts nobody before the landing
  for path in files:
    if not re.fullmatch(r"check/[^/]+\.py|kits/[^/]+/try[^/]*\.py", path): continue
    head = re.search(r"(?ms)^# /// script$(.*?)^# ///$", (ROOT / path).read_text())
    if not head: sys.exit(f"{path} does not say what it is. Begin it with a head as check/size.py has, or with an empty [tool.furb] when it is no check")
    try: tables = tomllib.loads(re.sub(r"(?m)^#", "", head[1]))["tool"]["furb"]
    except (tomllib.TOMLDecodeError, KeyError) as why: sys.exit(f"the head of {path}: {why!r}")
    for name, needs in tables.items():
      if needs.keys() - {"when", "reads", "builds", "args"} or needs.get("when") not in ("commit", "change", "after", "bench", "asked"): sys.exit(f"the head of {path}: {name} takes when, reads, builds and args, and when is commit, change, after, bench or asked: {needs}")
      if gone := [place for place in needs.get("reads", []) if not any(within(file, place) for file in files)]: sys.exit(f"{path} reads {gone[0]}, and nothing here has that name")
      if name in checks: sys.exit(f"{path} takes the name {name}, which another check has")
      builds, places = needs.get("builds", False), {*needs.get("reads", [])}
      if builds: places |= {*RUST, *TEXTS} - {"xtask"}
      elif "reads" not in needs: places.add("")
      if path.startswith("kits/"): places.add(path.rsplit("/", 1)[0])
      imports(files, path, places)
      checks[name] = {"when": needs["when"], "builds": builds, "args": needs.get("args", []), "places": sorted(places), "file": path}
  return checks

def said(name, *command):
  """Whether a command held, and all that it said, which also stays in a file that a person can follow."""
  log = LOGS / f"{name}.log"
  with open(log, "wb") as out: ran = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
  _, status, use = os.wait4(ran.pid, 0)
  ran.returncode = CODES[name] = os.waitstatus_to_exitcode(status)
  USED[name] = use.ru_utime + use.ru_stime
  return not ran.returncode, log.read_text(errors="replace")

def told(text):
  """What a check that failed said: each line that names a fault, then its end. A line that holds a whole screen leaves room for the others."""
  lines = text.splitlines()
  return [line[:500] for line in [line for line in lines[:-40] if NAMED.search(line)][:12] + lines[-40:]] or ["it failed and said nothing"]

BUILDING = threading.Lock()
@functools.cache
def build():
  """Builds furb once for all that run it, and runs it once: macOS reads a new program whole before its first run, which can take 15 s."""
  good = said("build", *CARGO, "build", "-q", "-j", JOBS, "-p", "furb")[0] and said("first", str(ROOT / "target/debug/furb"), "--help")[0]
  return [] if good else ["furb does not build: lint says why, and target/xtask/build.log"]

def findings(text):
  """Each finding of clippy with its line of code, so nobody reads the file again to repair it."""
  code = lambda path, row: ((ROOT / path).read_text().splitlines()[int(row) - 1:int(row)] or [""])[0].strip()[:500]
  return [*dict.fromkeys(f"{path}:{row}:{why}\n    {code(path, row)}" for path, row, why in re.findall(r"(?m)^([^\s:]+):(\d+):\d+:(.*)", text) if (ROOT / path).is_file())]

def failed(text):
  """Each test of Rust that failed, with what it said, and nothing of those that held."""
  return [f"{name}: {why.strip()[:1500].replace(chr(10), chr(10) + '    ')}" for name, why in re.findall(r"(?ms)^---- (\S+)[^\n]* ----\n(.*?)(?=^---- |^failures:|^note: )", text)]

def faults(name, check, cases):
  """What is wrong, by the check itself."""
  if name in OWN:
    good, text = said(name, *CARGO, *OWN[name], *(cases or []))
    return [] if good else (failed if name == "tests" else findings)(text) or told(text)
  if check["builds"]:
    with BUILDING: wrong = build()
    if wrong: return wrong
  good, text = said(name, *NICE, "uv", "run", "-q", "--no-project", check["file"], *(cases or check["args"]))
  if good and check["when"] == "bench": print(text, end="", flush=True)
  return [] if good else told(text)

def proof(name, digest): return PROOFS / f"{name}-{digest}"

def cost(name):
  """The seconds that a check took when it last ran here, and how many cores it kept busy. One that never ran counts as a minute on two."""
  at = PROOFS / f"{name}.cost"
  return tuple(map(float, at.read_text().split())) if at.exists() else (60.0, 2.0)

def short_of_memory():
  """Whether the system says that memory is short. Only macOS is asked, where each daemon and window of a check would push out what others use."""
  return sys.platform == "darwin" and subprocess.run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"], capture_output=True, text=True).stdout.strip() not in ("1", "")

def played(rows, room):
  """Plays checks side by side, the longest first, and says whether all hold. One more starts while the cores that those of now keep busy leave room for it, and memory is not short.
  With no room given all start at once."""
  waits, runs, good = sorted(rows, key=lambda row: -cost(row[0])[0]), {}, True
  with ThreadPoolExecutor(len(rows) or 1) as pool:
    while waits or runs:
      fits = lambda row: not runs or room is None or sum(runs.values()) + cost(row[0])[1] <= room and not short_of_memory()
      while row := next(filter(fits, waits), None):
        waits.remove(row)
        runs[pool.submit(one, *row)] = cost(row[0])[1]
      for ended in wait(runs, return_when=FIRST_COMPLETED).done:
        del runs[ended]
        good &= ended.result()
  return good

def one(name, check, cases, digest):
  """Plays a check, says its verdict and keeps it with the files that it is of."""
  began = time.monotonic()
  wrong = faults(name, check, cases)
  took, verdict = time.monotonic() - began, "fails" if wrong else "holds"
  if wrong and not 0 <= CODES.get(name, 1) <= 128: verdict += ", ended by a signal, so this says nothing of the files"
  elif not cases and number(tree(name), check["places"]) == digest:  # an edit while it ran leaves it unknown which text this verdict is of
    good = proof(name, digest)
    now, other = (good.with_suffix(".fault"), good) if wrong else (good, good.with_suffix(".fault"))
    if other.exists(): verdict += f", and {'held' if wrong else 'failed'} before on the same files: chance or a busy machine breaks it"
    now.write_text("\n  ".join([f"{took:.1f} s in {ROOT}", *wrong[:40]]) + "\n")
    if wrong: good.unlink(missing_ok=True)  # a proof that a later run broke is none. A fault stays known, so the next verdict on these files says that they gave both
  if not cases and not wrong: (PROOFS / f"{name}.cost").write_text(f"{took:.1f} {USED.get(name, 0) / max(took, 0.1):.2f}\n")
  print("\n  ".join([f"{name}: {verdict} ({took:.1f} s, {USED.get(name, 0):.0f} of processor)", *wrong[:40]]), flush=True)
  return not wrong

def main(words):
  bench, words = words[:1] == ["--bench"], [word for word in words if word != "--bench"]
  files = tree("all")
  checks = found(files)
  if words == ["--list"]: return print(*(f"{name:<12}{check['when']:<8}{' '.join(check['places'])}" for name, check in checks.items()), sep="\n")
  asked = {name: cases.split(",") if cases else None for name, _, cases in (word.partition(":") for word in words if word not in ("--quick", "--all", "--long"))}
  if unknown := [name for name in asked if name not in checks]: sys.exit(f"nothing here has the name {unknown}. The checks are {' '.join(checks)}")
  wanted = ["bench"] if bench else ["commit", "change", "after"] if "--all" in words else ["after"] if "--long" in words else ["commit"] if "--quick" in words else ["commit", "change"]
  due = [(name, check, asked.get(name), number(files, check["places"])) for name, check in checks.items() if name in asked or not asked and check["when"] in wanted]
  if not due: sys.exit("no check here says when = \"bench\", so nothing is measured")
  held = [name for name, _, _, digest in due if name not in asked and not bench and proof(name, digest).exists()]
  if held: print("held before on the same files:", *held, flush=True)
  broke = {name: fault.read_text() for name, _, _, digest in due if name not in asked and not bench and name not in held and (fault := proof(name, digest).with_suffix(".fault")).exists()}
  for name, fault in broke.items(): print(f"{name}: fails, as before on the same files, and cargo xtask check {name} plays it again. It took {fault}", end="", flush=True)
  good, cold = not broke, not all((ROOT / "target" / one).exists() for one in ("debug/furb", "lint"))
  for short, room in (True, None), (False, 0 if bench else FREE): good &= played([row for row in due if row[0] not in held and row[0] not in broke and (row[1]["when"] in ("commit", "change")) == short], room)
  short = {name: USED[name] for name, check, _, _ in due if check["when"] in ("commit", "change") and name in USED}
  if not asked and not cold and "CI" not in os.environ and sum(short.values()) > MOST:  # the first build of all that furb rests on is none of ours, and nobody waits for CI
    print(f"too slow: the checks of a change took {sum(short.values()):.0f} s of processor, and {MOST} at most:", *(f"{name} {used:.0f}" for name, used in sorted(short.items(), key=lambda one: -one[1])[:4]))
    good = False
  return not good

if __name__ == "__main__":
  PROOFS = pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()) / "xtask"
  PROOFS.mkdir(exist_ok=True)
  for name, text in ("post-commit", HOOK), ("pre-commit", GUARD):
    hook = PROOFS.with_name("hooks") / name
    if hook.exists() and hook.read_text() == text: continue
    hook.write_text(text)  # git takes no hook from a clone
    hook.chmod(0o755)
  sys.exit(main(sys.argv[1:]))

