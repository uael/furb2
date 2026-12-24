"""all.py [NAME[:CASE,..].. | --quick | --all | --long | --list] | --bench [NAME..]: what proves a change, as `cargo xtask check` and `cargo xtask bench` call it. It runs only what the change touches, all at once, and tells only faults.

A check is a file that says in its own head what it needs, in the form that `uv run` reads too (PEP 723). So a new check is one new file, no list names it, and a person runs it
alone by `uv run xtask/check/size.py`. Each table under `tool.furb` is a check:

  # /// script
  # requires-python = "==3.14.*"
  # dependencies = ["pyte"]
  # [tool.furb.window]
  # when = "after"           # commit: at each commit, in a second or two. change: while you work, with those of a commit. after: only on main, after a landing. bench: by `cargo xtask bench`. asked: only by its name
  # reads = ["crates/furb-agent/text", "kits"] # the places whose change calls for it, beside its own file and what that imports. With none it is all that stands here
  # builds = true            # it runs furb, which is built first, and it reads all that furb is made of. "tests": it runs tests of the workspace
  # args = ["80"]            # its words
  # ///

A check that held is a proof for the files that it reads. The proof stands in the git folder, so no working copy runs it again on the same files. Nor is one that failed: what it said comes at once, and its
name plays it again.

This is the one way to test furb, and it must stay fast, since everyone waits for it at each step. A check has 30 s by the clock, on a busy machine too, and those of a change start all at once, so they take no
longer together. One that takes more is stopped with all that it started, and is red: it says where it stood, whose it is and what it used. That is no verdict on the files, so the next run plays it
again, and what held is kept. The build of what changed is told apart and has no bound. SLOW names the checks that took longer when the bound came: each is a debt of its owner, and xtask/check/land.py lets none join them."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: a person or a program calls it
# ///
import os, sys
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", __file__, *sys.argv[1:]])
import contextlib, fnmatch, functools, hashlib, json, pathlib, re, shutil, signal, subprocess, threading, time, tomllib
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

for name in [name for name in os.environ if name.startswith("GIT_")]: del os.environ[name]  # git names its folder to a hook, and a `git init` of a check would then write into this repository
ROOT = pathlib.Path(__file__).resolve().parents[2]
LOGS = ROOT / "target/xtask"  # what each check said, for who follows it
RUST = ["crates/*.rs", "crates/*/Cargo.toml", "xtask/src", "xtask/Cargo.toml", "xtask/clippy.toml", "Cargo.toml", "Cargo.lock", "clippy.toml", "rust-toolchain.toml", ".cargo"]  # all that a build of the workspace reads
TEXTS = ["crates/furb-agent/text", "crates/furb-agent/interpreter", "kits", "crates/furb-window/widgets"]  # what the program reads as it runs
NAMED = re.compile("FAULT|NOT SEEN|Error|Broken")  # a line that names a fault can stand far above the end of what a check said
MOST = 30  # seconds by the clock for a check, from its start to its end
BIG = 6  # GB that a check may hold with all that it started. One grew by more than one each second, and the watch of the machine that ended it at 8 said nothing of what it played
SLOW = {  # the seconds of each check that took longer when that bound came, on 23 December 2026. A name leaves with its repair, and a number only falls: xtask/check/land.py refuses the rest
  "voice": 300, "repair": 300, "editor": 230, "dictation": 140, "laws": 120, "breaks": 250, "plants": 400, "rewind": 220, "control": 160, "bypath": 75, "night": 60, "claude": 65, "builds": 45, "kills": 90,
  "acp": 40, "placed": 70, "lives": 70, "window": 170, "run": 60,
}
LONG = [  # what only its name calls, and xtask/check/accept.py for a criterion: kills by the thousand, a session of a gigabyte, a model that is paid. These have the two hours of xtask/check/accept.py, and none joins them either
  "again", "alone", "aware", "better", "doors", "far", "flows", "interpreter", "open", "ready", "review", "sent", "silent", "steady", "teach", "uses", "voice-page", "voice-real",
]
CORES = os.cpu_count() or 4
FREE = max(2, int(CORES - os.getloadavg()[0]))  # what others leave of this machine
HOOK = """#!/bin/sh
# xtask/check/all.py writes this file. A working copy from before xtask/check/commit.py pushes alone. A copy for a try, whose origin is none or a folder, reaches nobody: what it holds is proved when it lands.
case "$(git config remote.origin.url)" in *:*) ;; *) exit 0 ;; esac
cd "$(git rev-parse --show-toplevel)" && if [ -f xtask/check/commit.py ]; then uv run -q --no-project xtask/check/commit.py; else git push -q origin HEAD >/dev/null 2>&1 </dev/null & fi
exit 0
"""
GUARD = """#!/bin/sh
# xtask/check/all.py writes this file. All who write share the folder of main, and a commit by hand there moves main with no build, and takes along what others staged. A copy for a try, whose origin is none or a folder, takes each commit.
case "$(git config remote.origin.url)" in *:*) [ "$(git branch --show-current)" != main ] || { echo "main takes no commit by hand. This commits your paths alone and lands them: cargo xtask land '<title>' <path>.. In a copy for a try, first: git remote remove origin" >&2; exit 1; } ;; esac
"""
NICE = ["nice", "-n", "10"]  # what a person does goes first. Past 14 macOS keeps a program on its 4 slow cores: there the walks took 11 s in place of 4, and 1.8 times the processor
CARGO, JOBS = [*NICE, "cargo"], str(max(4, FREE))
OWN = {  # what cargo itself proves. The tests of counts run apart. Clippy has a folder of its own, since cargo lets one build at a time into one, and it shares nothing with the others
  "lint": ["clippy", "--target-dir", "target/lint", "-j", JOBS, "--workspace", "--all-targets", "--message-format", "short"], "docs": ["doc", "-q", "-j", JOBS, "--no-deps", "--workspace"],
  "tests": ["test", "-j", JOBS, "--workspace", "--no-fail-fast", "--", "--skip", "counts::"],
}
USED, CODES = {}, {}  # the seconds of processor of each command that ran, with all that it started, and how it ended
RUNS, STOPPED = {}, {}  # the checks that run, and what is told of each one that was stopped

def git(*words, **env):
  got = subprocess.run(["git", *words], cwd=ROOT, env={**os.environ, **env}, capture_output=True, text=True)
  if got.returncode: sys.exit(f"git {words[0]}: {got.stderr.strip()}")
  return got.stdout

def tree(who):
  """Each file that git does not ignore with the digest of its content, committed or not. An index of its own reads them, so what a person staged stays as it is."""
  LOGS.mkdir(parents=True, exist_ok=True)
  own = LOGS / f"{who}.{os.getpid()}.index"  # two runs at once share this folder
  shutil.copyfile(git("rev-parse", "--path-format=absolute", "--git-path", "index").strip(), own)
  git("add", "-A", GIT_INDEX_FILE=str(own))
  rows = git("ls-files", "-s", "-z", GIT_INDEX_FILE=str(own))
  own.unlink()
  return {path: digest for digest, path in (row.split("\t", 1) for row in rows.split("\0") if row)}

def within(path, place):
  """Whether a path is this place or stands under it. The empty place holds all, and a star stands for any signs, as git reads it."""
  return not place or path == place or path.startswith(place + "/") or "*" in place and fnmatch.fnmatchcase(path, place)

def number(files, places):
  """One number for all that stands at these places. It changes with each byte, name and mode there."""
  return hashlib.sha256(repr([row for row in files.items() if any(within(row[0], place) for place in places)]).encode()).hexdigest()[:16]

def imports(files, path, places):
  """Adds a program and each one of xtask/check/ that it imports."""
  if path in places: return
  places.add(path)
  for word in re.findall(r"\w+", " ".join(re.findall(r"(?m)^\s*(?:import|from) .*", (ROOT / path).read_text()))):
    if f"xtask/check/{word}.py" in files: imports(files, f"xtask/check/{word}.py", places)

def declared(files, path):
  """The checks that a file says in its head. A ValueError says what is wrong with it."""
  head, checks = re.search(r"(?ms)^# /// script$(.*?)^# ///$", (ROOT / path).read_text()), {}
  if not head: raise ValueError(f"{path} does not say what it is. Begin it with a head as xtask/check/size.py has, or with an empty [tool.furb] when it is no check")
  try: tables = tomllib.loads(re.sub(r"(?m)^#", "", head[1]))["tool"]["furb"].items()
  except (tomllib.TOMLDecodeError, KeyError, AttributeError) as why: raise ValueError(f"the head of {path}: {why!r}")
  for name, needs in tables:
    if not isinstance(needs, dict) or needs.keys() - {"when", "reads", "builds", "args"} or needs.get("when") not in ("commit", "change", "after", "bench", "asked"): raise ValueError(f"the head of {path}: {name} takes when, reads, builds and args, and when is commit, change, after, bench or asked: {needs}")
    if gone := [place for place in needs.get("reads", []) if not any(within(file, place) for file in files)]: raise ValueError(f"{path} reads {gone[0]}, and nothing here has that name")
    if name in SLOW and needs["when"] in ("commit", "change"): raise ValueError(f"{path}: {name} is one of the slow checks, and nobody waits for those at a change: when = \"after\"")
    if name in LONG and needs["when"] != "asked": raise ValueError(f"{path}: {name} may take hours, so only its name calls it: when = \"asked\"")
    builds, places = needs.get("builds", False), {*needs.get("reads", [])}
    if builds: places |= {place for place in (*RUST, *TEXTS) if not place.startswith("xtask")}
    elif "reads" not in needs: places.add("")
    if path.startswith("kits/"): places.add(path.rsplit("/", 1)[0])
    imports(files, path, places)
    checks[name] = {"when": needs["when"], "builds": builds, "args": needs.get("args", []), "places": sorted(places), "file": path}
  return checks

def found(files, wrong=None):
  """Each check of this tree by its name, as its head says it. `wrong` gets what is wrong with a file by its path: many write in one folder, so one that is half written is red by itself and ends no other check. A name belongs to the file that was committed with it."""
  own = {"when": "change", "builds": False, "args": [], "places": RUST}
  checks, wrong = {name: {**own, "when": "after" if name == "docs" else "change"} for name in OWN}, {} if wrong is None else wrong  # a broken link in a doc hurts nobody before the landing
  known = {*git("ls-tree", "-r", "-z", "--name-only", "HEAD", "--", "xtask/check", "kits").split("\0")}
  for path in sorted(files, key=lambda path: (path not in known, path)):
    if not re.fullmatch(r"xtask/check/[^/.][^/]*\.py|kits/[^/]+/try[^/]*\.py", path): continue  # one that begins with a dot is a try of its author
    try: more = declared(files, path)
    except FileNotFoundError: continue  # its author took it away just now
    except (ValueError, OSError) as why: wrong[path] = f"{why}"; continue
    if twice := more.keys() & checks.keys(): wrong[path] = f"{path} takes the name {', '.join(sorted(twice))}, which another check has"
    else: checks |= more
  return checks

def processes():
  """Each process by its number: who began it, when, its seconds of processor, its command and the GB that it holds."""
  rows = {}
  for line in subprocess.run(["ps", "-axwwo", "pid=,ppid=,rss=,time=,lstart=,command="], capture_output=True, text=True, errors="replace", env={**os.environ, "LC_ALL": "C"}).stdout.splitlines():
    if len(row := line.split(None, 9)) == 10: rows[int(row[0])] = int(row[1]), " ".join(row[4:9]), sum(float(part) * 60 ** n for n, part in enumerate(re.split("[:-]", row[3])[::-1])), row[9], int(row[2]) / 1e6
  return rows

class Run:
  """A check that runs, with all that it started, also what left its parent since."""
  def __init__(self, name, pid, file):
    self.name, self.pid, self.file, self.own, self.began = name, pid, file, {}, time.monotonic()
    self.most = 7200 if name in LONG else SLOW.get(name, MOST) * (10 if "FURB_ALONE" in os.environ else 4 if "CI" in os.environ or "--long" in sys.argv else 1)  # nobody waits for a machine with four slow cores, for the long run on main, or for the judge of xtask/check/repair.py

  def look(self, rows):
    """Those of its processes that live. A number that the system gave to another process since is none of them."""
    rows = {pid: row for pid, row in rows.items() if "xtask/check/after.py" not in row[3]}  # it waits for the end of the check, and then takes its folders away
    lives, more = {pid for pid, (_, since, *_) in self.own.items() if pid in rows and rows[pid][1] == since}, {self.pid} & rows.keys()
    while more:
      lives |= more
      more = {pid for pid, (parent, *_) in rows.items() if parent in lives} - lives
    self.own |= {pid: rows[pid] for pid in lives}
    return lives

  def stop(self, held):
    """Ends it with all that it started, and keeps where it stood. One that holds too much still grows, so it has a second to say that."""
    log, took = LOGS / f"{self.name}.{os.getpid()}.log", time.monotonic() - self.began
    asked = [pid for pid in self.look(processes()) if self.file and self.file in self.own[pid][3] and re.match(r"\S*[Pp]ython", self.own[pid][3])]
    self.signal(asked, signal.SIGUSR1)  # xtask/check/stacks lets each Python say then where each of its threads stands
    end = time.monotonic() + (1 if held > BIG else 3)
    while asked and time.monotonic() < end and log.read_text(errors="replace").count("Current thread") < len(asked): time.sleep(0.05)
    while lives := self.look(processes()):
      if time.monotonic() > end + 5: break
      self.signal(lives, signal.SIGKILL)
      time.sleep(0.05)
    text, used = log.read_text(errors="replace"), sum(row[2] for row in self.own.values())
    at, cases = unended(text) if self.name == "tests" else (self.file or "crates", stood(text))
    STOPPED[self.name] = [f"FAULT {f'too large: {self.name} held {held:.1f} GB, and a check may hold {BIG}' if held > BIG else f'too slow: {self.name} did not end in {self.most} s'}, so it was stopped. It is of {owner(at)}, who owns {at}. It used {used:.0f} s of processor in {took:.0f} s, at a load of {os.getloadavg()[0]:.0f} on {CORES} cores", *(f"it stood at {case}" for case in cases[:12]), *(line[:300] for line in re.split(r"(?m)^(?:Current thread|Thread) 0x", text)[0].splitlines()[-5:])]

  def signal(self, pids, kind):
    for pid in pids:
      with contextlib.suppress(ProcessLookupError, PermissionError): os.kill(pid, kind)

def watch():
  """Looks each second at what the checks started, and stops one at the end of its time, or once it holds too much."""
  while True:
    time.sleep(1)
    rows = processes() if RUNS else {}
    for run in [*RUNS.values()]:
      held = sum(rows[pid][4] for pid in run.look(rows))
      if (time.monotonic() - run.began > run.most or held > BIG) and run.name not in STOPPED:
        STOPPED[run.name] = []
        threading.Thread(target=ended, args=[run, held]).start()

def ended(run, held):
  try: run.stop(held)
  finally: STOPPED[run.name] = STOPPED[run.name] or [f"FAULT too slow or too large: it did not end in {run.most} s or held {held:.1f} GB, and what it started could not be looked at"]

def owner(path):
  """The expert who owns a path, as .furb/furb.toml says it."""
  try: experts = tomllib.loads((ROOT / ".furb/furb.toml").read_text())["kits"]["team"]["experts"]
  except (OSError, KeyError): return "nobody"
  return max(((len(place), one["name"]) for one in experts for place in one["owns"] if within(path, place)), default=(0, "nobody"))[1]

def stood(text):
  """Where each thread of a check stood in this repository when it was stopped, the innermost place first."""
  places = (re.findall(rf'(?m)^  File "{re.escape(str(ROOT))}/([^"]+)", line (\d+) in (.+)', block) for block in re.split(r"(?m)^(?:Current thread|Thread) 0x", text)[1:])
  return [*dict.fromkeys(" < ".join(f"{path}:{row} in {name}" for path, row, name in block[:4]) for block in places if block)]

def unended(text):
  """The crate whose tests ran last, and those of them that did not end."""
  crate = (re.findall(r"(?:/deps/|Doc-tests )(furb\w*)", text) or [""])[-1].replace("_", "-")  # the other programs of a crate run after its own
  *_, program, told = ["", "", *re.split(r"(?m)^ +Running .*\((.*)\)$", text)]
  ran = {*re.findall(r"(?m)^test (\S+)", told)}
  names = subprocess.run([ROOT / program, "--list", "--format", "terse", "--skip", "counts::"], capture_output=True, text=True).stdout if (ROOT / program).is_file() else ""
  return f"crates/{crate}", [name for name in re.findall(r"(?m)^(\S+): test$", names) if name not in ran]

def said(name, *command, file=None, bound=False, **more):
  """Whether a command held, and all that it said, which also stays in a file that a person can follow. One with a bound is stopped at its end."""
  log, env = LOGS / f"{name}.{os.getpid()}.log", {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", **more}
  if file: env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "xtask/check/stacks"), *filter(None, [os.environ.get("PYTHONPATH")])])
  with open(log, "wb") as out: ran = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env)
  link = log.with_suffix(".link"); link.unlink(missing_ok=True); link.symlink_to(log.name); link.replace(LOGS / f"{name}.log")  # who follows it finds the last run under that name, and each run reads its own
  if bound: RUNS[ran.pid] = run = Run(name, ran.pid, file)
  _, status, use = os.wait4(ran.pid, 0)
  RUNS.pop(ran.pid, None)
  ran.returncode = CODES[name] = os.waitstatus_to_exitcode(status)
  USED[name] = use.ru_utime + use.ru_stime
  if name in STOPPED:
    while not STOPPED[name]: time.sleep(0.05)  # until all that it started is gone
    USED[name] = sum(row[2] for row in run.own.values())
  text = log.read_text(errors="replace")
  log.replace(LOGS / f"{name}.log")
  return not ran.returncode, text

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

@functools.cache
def landed():
  """The names that let a check play what landed last, when that is of the Rust that stands here: one case then waits for no build of anybody. Its link, since a landing may take the folder behind it away."""
  ready, rust = ROOT / "target/ready", ["crates/*.rs", "crates/*/Cargo.toml", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".cargo"]
  if "FURB" in os.environ or not (ready / "furb").exists(): return {}
  same = subprocess.run(["git", "diff", "--quiet", ready.resolve().name, "--", *rust], cwd=ROOT, stderr=subprocess.DEVNULL).returncode == 0
  new = subprocess.run(["git", "ls-files", "-o", "--exclude-standard", "--", *rust], cwd=ROOT, capture_output=True).stdout
  return {"FURB": str(ready / "furb"), "FURB_BIN": str(ready / "furb"), "FURB_ROOT": str(ROOT)} if same and not new else {}

@functools.cache
def compiled():
  """Builds the tests of the workspace once for all that run them."""
  good, text = said("compiled", *CARGO, "test", "-q", "-j", JOBS, "--workspace", "--no-run", "--message-format", "json-render-diagnostics")
  rows = [json.loads(line) for line in text.splitlines() if line[:1] == "{"]
  text = "\n".join(line for line in text.splitlines() if line[:1] != "{")
  programs = LOGS / f"tests.{os.getpid()}.json"
  programs.write_text(json.dumps([[row["executable"], os.path.dirname(row["manifest_path"])] for row in rows if row.get("executable") and row["profile"]["test"]]))
  os.environ["FURB_TESTS"] = str(programs)  # so a check runs these programs and asks cargo for nothing: that waits as long as anybody builds in this folder
  return [] if good else findings(text) or told(text)

def warm(files):
  """Builds all when what furb rests on is new in this working copy, as after a new version of Rust or in a new folder. No check pays for that."""
  mark, now = ROOT / "target/warm", number(files, ["Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".cargo"])
  if mark.exists() and mark.read_text() == now: return
  print("what furb rests on is new here, so all is built first, and no check pays for that", flush=True)
  with ThreadPoolExecutor() as pool: pool.submit(compiled); pool.submit(said, "cold", *CARGO, *OWN["lint"])
  mark.write_text(now)

def findings(text):
  """Each finding of clippy with its line of code, so nobody reads the file again to repair it."""
  code = lambda path, row: ((ROOT / path).read_text().splitlines()[int(row) - 1:int(row)] or [""])[0].strip()[:500]
  return [*dict.fromkeys(f"{path}:{row}:{why}\n    {code(path, row)}" for path, row, why in re.findall(r"(?m)^([^\s:]+):(\d+):\d+:(.*)", text) if (ROOT / path).is_file())]

def failed(text):
  """Each test of Rust that failed, with what it said, and nothing of those that held."""
  return [f"{name}: {why.strip()[:1500].replace(chr(10), chr(10) + '    ')}" for name, why in re.findall(r"(?ms)^---- (\S+)[^\n]* ----\n(.*?)(?=^---- |^failures:|^note: )", text)]

def faults(name, check, cases):
  """What is wrong, by the check itself."""
  ready = landed() if cases and check["builds"] is True else {}
  if check["builds"] and not ready or name == "tests":
    with BUILDING: wrong = compiled() if check["builds"] == "tests" or name == "tests" else build()
    if wrong: return wrong
  if name in OWN:
    good, text = said(name, *CARGO, *OWN[name], *(cases or []), bound=True)
    return [] if good else STOPPED.get(name) or (failed if name == "tests" else findings)(text) or told(text)
  good, text = said(name, *NICE, "uv", "run", "-q", "--no-project", check["file"], *(cases or check["args"]), file=check["file"], bound=check["when"] != "bench", **ready)
  if good and check["when"] == "bench": print(text, end="", flush=True)
  return [] if good else STOPPED.get(name) or told(text)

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
  if wrong and name in STOPPED: verdict += ", stopped"  # it says nothing of the files, so the next run plays it again
  elif wrong and not 0 <= CODES.get(name, 1) <= 128: verdict += ", ended by a signal, so this says nothing of the files"
  elif not cases and number(tree(name), check["places"]) == digest:  # an edit while it ran leaves it unknown which text this verdict is of
    good = proof(name, digest)
    now, other = (good.with_suffix(".fault"), good) if wrong else (good, good.with_suffix(".fault"))
    if other.exists(): verdict += f", and {'held' if wrong else 'failed'} before on the same files: chance or a busy machine breaks it"
    now.write_text("\n  ".join([f"{took:.1f} s in {ROOT}", *wrong[:40]]) + "\n")
    if wrong: good.unlink(missing_ok=True)  # a proof that a later run broke is none. A fault stays known, so the next verdict on these files says that they gave both
  if not cases and not wrong and name in SLOW and took < MOST: verdict += f", in less than {MOST} s, so its name can leave SLOW in xtask/check/all.py"
  if not cases and not wrong: (PROOFS / f"{name}.cost").write_text(f"{took:.1f} {USED.get(name, 0) / max(took, 0.1):.2f}\n")
  print("\n  ".join([f"{name}: {verdict} ({took:.1f} s, {USED.get(name, 0):.0f} of processor)", *wrong[:40]]), flush=True)
  return not wrong

def named(words):
  """The cases of each check that somebody names, or None for all of them: `window:a window:b` plays both, and `window window:a` the whole."""
  asked = {}
  for name, _, cases in (word.partition(":") for word in words):
    asked[name] = [*asked.get(name, []), *cases.split(",")] if cases and asked.get(name, []) is not None else None
  return asked

def main(words):
  bench, words = words[:1] == ["--bench"], [word for word in words if word != "--bench"]
  files = tree("all")
  checks = found(files, wrong := {})
  if words == ["--list"]: return print(*(f"{name:<12}{check['when']:<8}{' '.join(check['places'])}" for name, check in checks.items()), sep="\n")
  asked = named([word for word in words if word not in ("--quick", "--all", "--long")])
  if unknown := [name for name in asked if name not in checks]: sys.exit(f"nothing here has the name {unknown}. The checks are {' '.join(checks)}{''.join(f'. {why}' for why in wrong.values())}")
  wanted = ["bench"] if bench else ["commit", "change", "after"] if "--all" in words else ["after"] if "--long" in words else ["commit"] if "--quick" in words else ["commit", "change"]
  due = [(name, check, asked.get(name), number(files, check["places"])) for name, check in checks.items() if name in asked or not asked and check["when"] in wanted]
  if not due: sys.exit("no check here says when = \"bench\", so nothing is measured")
  held = [name for name, _, _, digest in due if name not in asked and not bench and proof(name, digest).exists()]
  if held: print("held before on the same files:", *held, flush=True)
  broke = {name: fault.read_text() for name, _, _, digest in due if name not in asked and not bench and name not in held and (fault := proof(name, digest).with_suffix(".fault")).exists()}
  for name, fault in broke.items(): print(f"{name}: fails, as before on the same files, and cargo xtask check {name} plays it again. It took {fault}", end="", flush=True)
  if not asked and not bench: print(*(f"{path}: fails\n  {why}\n" for path, why in wrong.items()), sep="", end="", flush=True)
  good = not broke and (bool(asked) or bench or not wrong)
  if any((check["builds"] or name in OWN) and name not in held and name not in broke for name, check, _, _ in due): warm(files)
  threading.Thread(target=watch, daemon=True).start()
  for short, room in (True, None), (False, 0 if bench else FREE): good &= played([row for row in due if row[0] not in held and row[0] not in broke and (row[1]["when"] in ("commit", "change")) == short], room)
  if not asked and "after" in wanted: print(f"{len(SLOW)} checks may still take longer than {MOST} s, {sum(SLOW.values())} s in sum, and no other can join them:", *(f"{name} {most} ({owner(checks[name]['file'])})" for name, most in SLOW.items() if name in checks))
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

