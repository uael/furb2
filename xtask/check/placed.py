"""placed: does a landing put a program and its texts in place together, whole at each moment, and leave alone what runs?

  xtask/check/placed.py [PART]..

Each part plays in a small copy of this repository, whose build is a program that names its commit. Another one has two texts half written in the main folder meanwhile, and a reader looks at target/ready all the time.
`turns` lands seven times beside a furb that runs, a session that rests and one that reads its texts there, `refuses` one that does not live, by a stand-in for xtask/check/lives.py, `judges` one with a slow window or a broken judge, by one for xtask/check/judged.py,
`kept` the same program four times, `together` some in the 30 minutes after a move of target/ready, `broken` one whose trial breaks, `hears` some that wait for a build, `stands` one that hangs, `misnamed` one with a name that nothing binds, `told` one that breaks a check of texts, `reuses` one whose Rust a try has built, `saves` one beside which another saves, and `links` one whose push does not go. Each planted fault is one in land.py, and the part that holds its law must see it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.placed]
# when = "after"
# reads = ["xtask/check/land.py", "xtask/check/parts.py", "xtask/check/kills.py"]
# ///
import fcntl, functools, json, os, pathlib, re, shutil, signal, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
import parts as shared
from kills import ROOT, TMP, goes, sweep

LIVES = """import pathlib, sys
with open(pathlib.Path(sys.argv[1]).parents[2] / "tries", "a") as note: note.write("one\\n")
sys.exit("planted" if "broken" in (pathlib.Path(sys.argv[1]).parent / "crates/furb-agent/text/engine.py").read_text() else 0)
"""
JUDGED = """import pathlib, sys
window = (pathlib.Path(sys.argv[1]).parent / "crates/furb-client/widgets/window.py").read_text()
if "crash" in window: sys.exit("planted crash")
print("planted slow" if "slow" in window else "")
sys.exit(3 if "slow" in window else 0)
"""
NAMES = """import json, pathlib, sys, time
few, engine, kit, taken = sys.argv[2:], "crates/furb-agent/text/engine.py", "kits/web/agent.py", "xtask/check/parts.py"
text = {name: (pathlib.Path(__file__).resolve().parents[2] / name).read_text() for name in (engine, kit, taken)}
if "nolook" in text[engine]: raise SystemExit("planted nolook")
sees = {engine: engine in few, kit: few == [kit], taken: taken in few}
print(json.dumps([*[f"kits/old.py:{time.time_ns()}:1: F401 planted old"] * ("bound" in text[engine]), *(f"{name}:1:1: F821 planted unbound" for name in sees if sees[name] and "unbound" in text[name])]))
"""
RM = """#!/bin/sh
case "$*" in */builds/[0-9a-f]????????) echo "$*" >> "$0.seen" ;; esac
exec /bin/rm "$@"
"""
TELLS = """# /// script
# [tool.furb.tells]
# lands = ["kits/web/tells.md"]
# ///
import pathlib, sys
text = pathlib.Path(__file__).resolve().parents[2].joinpath("kits/web/tells.md")
sys.exit("\\n".join(f"planted: it is {word}" for word in ("wrong", "worse") if text.exists() and word in text.read_text()) or 0)
"""
CP = """#!/bin/sh
# A landing runs on macOS alone. Here `-c` goes, which only that one knows, so its laws are proved on Linux too.
case "$1" in -cp) shift; exec /bin/cp -p "$@" ;; -Rc) shift; exec /bin/cp -R "$@" ;; esac
exec /bin/cp "$@"
"""
CARGO = """#!/bin/sh
mkdir -p target/release
echo "$*" >> "$0.count"
grep -q unbuilt crates/furb-agent/built.rs && { echo planted unbuilt; exit 1; }
[ "$1" = check ] && exit 0
echo written by a build > Cargo.lock
case "$*" in *--release*) how=fast ;; *) how=slow ;; esac
printf '#!/bin/sh\\n# %s '$how'\\n[ "$1" = serve ] && sleep 300\\nexit 0\\n' ${SAME:-$(git rev-parse HEAD:crates/furb-agent/built.rs)} > target/release/new
chmod +x target/release/new; mv target/release/new target/release/furb
"""
BUILT = "crates/furb-agent/built.rs"  # the Rust of this copy, of which its program names the text

def git(*words, at): return subprocess.run(["git", *words], cwd=at, check=True, capture_output=True, text=True).stdout.strip()

def small(main):
  """A repository with the few files that a landing reads or puts in place, as they stand here, committed or not."""
  for name in git("ls-files", ":(glob)xtask/check/*.py", ":!xtask/check/names.py", "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets/window.py", "kits/web", "kits/rex", ".gitignore", ".furb/furb.toml", at=ROOT).split("\n"):
    if (ROOT / name).is_file(): (main / name).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / name, main / name)
  for one in (main / "xtask/check").glob("*.py"): one.write_text(one.read_text().replace("\n# lands = ", "\n# plays_not = "))  # they judge files that this copy lacks
  bound = main / "xtask/check/lines.py"; bound.write_text(bound.read_text().replace("(500_000,", "(10 ** 9,"))  # swells() alone plays it
  git("init", "-q", "-b", "main", at=main); git("add", "-A", at=main)

def laid(box, plant):
  """A small copy of this repository with a land.py, and what lands there: some files, by an author of that name."""
  main = box / "furb-v2"
  (box / "bin").mkdir(parents=True)
  for name, text in ("cargo", CARGO), ("rm", RM), *[("cp", CP)] * (sys.platform != "darwin"): (box / "bin" / name).write_text(text); (box / "bin" / name).chmod(0o755)
  small(main)
  (main / "xtask/check/lives.py").write_text(LIVES); (main / "xtask/check/judged.py").write_text(JUDGED); (main / "xtask/check/names.py").write_text(NAMES); (main / "xtask/check/tells.py").write_text(TELLS); (main / "xtask/check/kit.py").write_text("")
  (main / "Cargo.lock").write_text("one\n"); (main / BUILT).write_text("none\n")
  git("add", "xtask/check", "Cargo.lock", BUILT, at=main)
  git("-c", "core.hooksPath=/dev/null", "commit", "-qam", "test: The landing of this tree", at=main)
  git("clone", "-q", "--bare", "--shared", main, box / "origin", at=TMP)
  git("remote", "add", "origin", box / "origin", at=main)
  (main / "target/ready").mkdir(parents=True)
  (main / "target/ready/furb").write_text("a program from before\n")
  land = main / "xtask/check/land.py"
  land.write_text(re.sub(r"(?m)^EACH = 1800 ", "EACH = 0 ", land.read_text().replace(*plant[1:3]) if plant else land.read_text()))

  def landing(name, text="", file="crates/furb-agent/text/engine.py", **env):
    if not text: return alone(box, main, "main", **env)
    (main / file).write_text(text); (main / BUILT).write_text(f"// {name}\n")  # a text alone would take the program of before, and here each landing builds one
    git("config", "user.name", f"owner {name}", at=main)
    return alone(box, main, f"test: Landing {name}", file, BUILT, **env)
  return main, landing

def begins(box, main, *words, out=subprocess.PIPE, **env):
  """Begins one landing in this copy."""
  return subprocess.Popen([sys.executable, "-B", main / "xtask/check/land.py", *words], cwd=main, stdout=out, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}", "FURB_HOME": str(box / "home"), "PYTHONFAULTHANDLER": "1", **env})

def ended(main, run, most=90):
  """How a landing and the trial of its main ended and what both said, once the builds of before are gone too. A landing itself waits for no trial."""
  code, said = left(run, most)
  if "main is " in said:
    note = until(lambda: verdict(main), most)
    if not note: return 9, f"nobody hears of its trial: {said}"
    code, said = code or int(note["fresh"]), f"{said}\n{note['said']}"
  for name in "ready", "tidy":
    with open(main / f".git/{name}.lock", "a") as lock: fcntl.flock(lock, fcntl.LOCK_EX)
  return code, said

def left(run, most=90):
  """How a landing alone ended."""
  try: said = run.communicate(timeout=most)[0]
  except subprocess.TimeoutExpired: run.send_signal(signal.SIGABRT); return 9, f"it waits for ever: {run.communicate()[0]}"
  return run.returncode, said

def verdict(main):
  """What became of the main of now, once it was tried."""
  note = main / ".git/ready.json"
  return note.exists() and (said := json.loads(note.read_text()))["main"] == git("rev-parse", "main", at=main) and said

def alone(box, main, *words, **env): return ended(main, begins(box, main, *words, **env))

def until(holds, most=40):
  """Waits until that holds, and says whether it came to it."""
  late = time.monotonic() + most
  while not (came := holds()) and time.monotonic() < late: time.sleep(0.05)
  return came

def theirs(main, file, text):
  """A commit on main that came by no landing."""
  (main / file).write_text(text); git("-c", "core.hooksPath=/dev/null", "commit", "-qm", "test: Theirs", "--", file, at=main)
def kept(box, plant=None):
  """What is wrong with the size and the time of a program that is the same in four landings: by these an open window and a daemon know whether they must begin again."""
  main, landing = laid(box, plant)
  seen, lock = [], "crates/furb-agent/interpreter/interpreter.lock"
  for name, text, file in ("one", "# one\n", "crates/furb-agent/text/engine.py"), ("two", "# two\n", "crates/furb-agent/text/engine.py"), ("three", "# three\n", lock), ("four", "# four\n", "crates/furb-agent/text/engine.py"):
    code, said = landing(name, text, file, SAME="1")
    if code: return f"landing {name}: {said}"
    at = (main / "target/ready").resolve()
    if (at / file).read_text() != text: return f"landing {name} has other texts"
    stat = (at / "furb").stat(); seen.append((stat.st_size, stat.st_mtime_ns))
  if seen[0] != seen[1] or seen[2] != seen[3]: return "a landing of a text alone gives the program another time, so each open window begins again"
  if seen[1] == seen[2]: return "a landing of another interpreter gives the program no other time, so what is open goes on with the one before"

def together(box, plant=None):
  """What is wrong in the 30 minutes after a move of target/ready: each landing reaches main and ends at once, target/ready stands, one trial serves all of them, and one with --now waits for nothing. And a fault is one of those that came since the last main that held."""
  main, _ = laid(box, plant)
  engine, kernel, other, common, meets = "crates/furb-agent/text/engine.py", "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/interpreter.lock", "crates/furb-agent/text/instructions.md", box / "meets"
  rows = (main / common).read_text().split("\n")
  titles = lambda: git("log", "--format=%s", "-3", at=main).split("\n")
  trials = lambda: (main / "target/tries").read_text().count("one") if (main / "target/tries").exists() else 0
  for top, name, text in (box / "over", other, "# three\n"), (meets, common, "\n".join(["another", "more", *rows[2:]])): (top / name).parent.mkdir(parents=True); (top / name).write_text(text)
  (main / common).write_text("\n".join(["one", rows[1], "one", "one", *rows[4:]])); (main / kernel).write_text("# two\n")
  edits(main, ("EACH = 0 ", "EACH = 1800 "))  # target/ready is from this moment
  for words in ["test: One", common, BUILT], ["test: Two", kernel, BUILT], ["test: Three", "--over", box / "over"]:
    if BUILT in words: (main / BUILT).write_text(f"// {words[0]}\n")
    code, said = left(begins(box, main, *words), 40)
    if code or titles()[0] != words[0]: return f"a landing waits for the trial of another, or ended with {code}: {titles()}, {said}"
  code, said = left(begins(box, main, "test: Four", "--over", meets), 40)
  if code != 1 or "changed the same lines" not in said: return f"one that meets another ended with {code}: {said}"
  time.sleep(3)  # who moves it before its time needs no more
  if trials() or (main / "target/ready").is_symlink(): return "target/ready moves before its time"
  os.utime(main / "target/ready", (0, 0))  # 30 minutes later
  if not until(lambda: verdict(main)): return f"nobody tries what landed: {(main / '.git/followed').read_text()}"
  if trials() != 1 or (main / "target/ready").resolve().name != git("rev-parse", "--short=9", "main", at=main): return f"three landings took {trials()} trials, or are not with who uses furb"
  if (built := (box / "bin/cargo.count").read_text().count("--release")) != 1: return f"two landings of Rust took {built} builds of a whole furb"
  if titles() != ["test: Three", "test: Two", "test: One"] or git("status", "--porcelain", "--untracked-files=no", ":!xtask/check/land.py", at=main): return f"the main folder is not as main: {git('status', '--porcelain', at=main)}"
  (main / kernel).write_text("# waits\n"); code, said = left(begins(box, main, "test: Waits", kernel), 40)
  if code or "on. A fault there" not in said: return f"a landing does not say when it reaches who uses furb, {code}: {said}"
  (main / kernel).write_text("# mends\n"); code, said = left(begins(box, main, "test: Mends", "--now=no key of his is taken", kernel), 40)
  if code != 1 or "nothing moved" not in said: return f"a landing that mends nothing takes --now, {code}: {said}"
  code, said = left(begins(box, main, "fix: Mends", "--now", kernel), 40)
  if code != 1 or "what a person cannot do" not in said: return f"a landing takes --now and says nothing of whom it stops, {code}: {said}"
  code, said = left(begins(box, main, "fix: Mends", "--now=no key of his is taken", kernel), 40)
  if code or not until(lambda: verdict(main), 40) or (main / "target/ready" / kernel).read_text() != "# mends\n": return f"a build that mends what stops people does not come at once, {code}: {said}"
  moved, again = trials(), box / "again"
  with open(main / ".git/ready.lock", "a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX); run = begins(box, main, "main", "--now=no key of his is taken", out=open(again, "w"))
    if not until(lambda: "waits for the trial" in again.read_text()): return f"`main --now` does not wait for the trial of another: {again.read_text()}"
    theirs(main, kernel, "# later\n")
  run.wait(40)
  if trials() != moved: return f"one that waited while its commit came moves target/ready again: {again.read_text()}"
  edits(main, ("EACH = 1800 ", "EACH = 0 "))
  ready, stands = (main / "target/ready").resolve(), git("rev-parse", "main", at=main)
  (main / BUILT).write_text("// unbuilt\n"); code, said = alone(box, main, "test: Bad Rust", BUILT)
  if code != 1 or "nothing moved" not in said or "planted unbuilt" not in said or git("rev-parse", "main", at=main) != stands: return f"Rust that does not build ended with {code}, or moved main: {said}"
  theirs(main, BUILT, "// unbuilt\n")  # as two that build alone and not with each other
  for name, law in ("first", 1), ("second", 0):
    (main / engine).write_text(f"# {name}\n"); code, said = alone(box, main, f"test: The {name}", engine)
    if code != law or "planted unbuilt" not in said or "test: Theirs" not in said or (main / "target/ready").resolve() != ready: return f"the {name} on a main that does not build ended with {code}: {said}"
  (main / BUILT).write_text("// whole\n"); code, said = alone(box, main, "test: Whole again", BUILT)
  if code or (main / "target/ready" / engine).read_text() != "# second\n": return f"the repair of a main that did not build ended with {code}: {said}"
def broken(box, plant=None):
  """What is wrong when a trial breaks by itself: that is a fault, with its owner, and nothing tries that main again and again."""
  main, landing = laid(box, plant)
  edits(main, ("  builds = at.parent\n", "  sys.exit('planted break')\n"))
  run = begins(box, main, "test: Alone", *[(main / BUILT).write_text("// alone\n") and BUILT]); code, said = ended(main, run, 40)
  if code != 1 or "planted break" not in said or "test: Alone" not in said: return f"a trial that breaks ended with {code}: {said}"

def hears(box, plant=None):
  """What is wrong when main changes the lines of a landing that waits for the build of another: it ends at once and says so, and another that still fits waits on and lands."""
  main, _ = laid(box, plant)
  runs, outs, rust = [], [], (BUILT, "crates/furb-agent/interpreter/renew.py")
  for n, name in enumerate(rust): (at := box / f"over{n}" / name).parent.mkdir(parents=True); at.write_text("# mine\n")
  with open(main / ".git/check.lock", "a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
      for n in range(2): outs.append(box / f"out{n}"); runs.append(begins(box, main, f"test: Mine {n}", "--over", box / f"over{n}", out=open(outs[n], "w")))
      if not until(lambda: all("waits for the build" in out.read_text() for out in outs)): return f"two landings do not wait for a build: {[out.read_text() for out in outs]}"
      theirs(main, BUILT, "# theirs\n")
      if not until(lambda: runs[0].poll() is not None, 30): return "one that main put in conflict waits on"
      if runs[0].returncode != 1 or "changed the same lines" not in (said := outs[0].read_text()) or BUILT not in said: return f"one that main put in conflict ended with {runs[0].returncode}: {said}"
      if runs[1].poll() is not None: return f"one that still fits ended: {outs[1].read_text()}"
      fcntl.flock(lock, fcntl.LOCK_UN); runs[1].wait(60)
      if runs[1].returncode or "test: Mine 1" not in git("log", "-1", "--format=%s", at=main): return f"one that still fits did not land: {outs[1].read_text()}"
    finally: [run.kill() for run in runs if run.poll() is None]
def stands(box, plant=None):
  """What is wrong when a build takes for ever: that landing ends in its time and moves nothing, and the next one goes on."""
  main, _ = laid(box, plant)
  edits(main, ("HOLD, REST = 600,", "HOLD, REST = 8 if 'test: One' in sys.argv else 200,"))
  cargo, real, other = box / "bin/cargo", box / "bin/cargo.real", "crates/furb-agent/interpreter/renew.py"
  cargo.rename(real); cargo.write_text(f'#!/bin/sh\nif mkdir "{box}/hung" 2>/dev/null; then echo $$ > "{box}/hung/pid"; exec sleep 600; fi\nexec "{real}" "$@"\n'); cargo.chmod(0o755)
  (main / BUILT).write_text("// one\n"); (main / other).write_text("# two\n")
  one = begins(box, main, "test: One", BUILT)
  if not until(lambda: (box / "hung/pid").exists()): one.kill(); return f"no build began: {one.communicate()[0]}"
  two = begins(box, main, "test: Two", other); ends = [ended(main, one, 40), ended(main, two, 60)]
  if [code for code, _ in ends] != [1, 0] or "built for 8 s" not in ends[0][1] or "in compiled" not in ends[0][1]: return f"who stood behind one that hangs did not land: {ends}"
  if "test: One" in git("log", "--format=%s", at=main): return "one that never ended its build is on main"
  stat = lambda: subprocess.run(["ps", "-o", "stat=", "-p", (box / "hung/pid").read_text().strip()], capture_output=True, text=True).stdout.strip()
  if not until(lambda: stat()[:1] in ("", "Z"), 20): return "what that landing began still runs"  # the system takes seconds for one that was killed while it is busy, and one that ended and that nobody asked after is gone too
def misnamed(box, plant=None):
  """What is wrong when a landing brings a name that nothing binds: it is refused, and what main has already or a look that cannot run stops nobody."""
  main, landing = laid(box, plant)
  kit, taken = "kits/web/agent.py", "xtask/check/parts.py"; held = {name: (main / name).read_text() for name in (kit, taken)}
  code, said = landing("alone", "# unbound\n", kit)
  if code != 1 or f"{kit}:1:1: F821" not in said: return f"a kit alone is not looked at by itself: {said}"
  (main / kit).write_text(held[kit]); code, said = landing("taken", held[taken] + "# unbound\n", taken)
  if code != 1 or f"{taken}:1:1: F821" not in said: return f"a file from which others take names is not told: {said}"
  (main / taken).write_text(held[taken]); code, said = landing("unbound", "# unbound\n")
  if code != 1 or "F821 planted unbound" not in said or "planted old" in said: return f"a name that nothing binds ended with {code}: {said}"
  if (main / "target/ready").is_symlink() or "unbound" in git("show", "main:crates/furb-agent/text/engine.py", at=main): return "a name that nothing binds is on main"
  for name, text in ("bound", "# bound\n"), ("nolook", "# nolook\n"):
    code, said = landing(name, text)
    if code: return f"a landing with no new fault of a name, {name}, is refused: {said}"
  if "not looked at: planted nolook" not in said: return f"nobody hears that the names were not looked at: {said}"

def whole(main, at, texts):
  """What is wrong with one build: its program and its texts must be those of the commit whose name it has."""
  (rust, how), commit = (at / "furb").read_text().split()[2:4], at.name
  if how != "fast": return "a program that is not optimized"
  if rust != git("rev-parse", f"{commit}:{BUILT}", at=main): return "a program of other Rust than its texts"
  for name in ("crates/furb-agent/text/engine.py", "crates/furb-agent/text/instructions.md", "kits/web/agent.py", "crates/furb-client/widgets/window.py", "crates/furb-agent/interpreter/kernel.py"):
    if (commit, name) not in texts: texts[commit, name] = git("show", f"{commit}:{name}", at=main)
    if (at / name).read_text().strip() != texts[commit, name]: return f"{name} is not that of its program"

def read(part):
  """Play a part while another one has two texts open and a reader looks at target/ready, as each furb that starts does. What the reader met goes first."""
  @functools.wraps(part)
  def play(box, plant=None):
    main, landing = laid(box, plant)
    over, bad, texts = threading.Event(), [], {}
    for name in ("crates/furb-agent/text/instructions.md", "kits/web/agent.py"): (main / name).write_text("half wri")  # another agent is at work
    def look():
      while not over.is_set():
        try: at = pathlib.Path(os.path.realpath(main / "target/ready"))  # as furb finds its folder, once
        except OSError: continue  # Python reads a link in two steps, and the rename came between them
        try: wrong = at != main / "target/ready" and whole(main, at, texts)
        except (OSError, IndexError) as why: wrong = f"{why}"
        if wrong: return bad.append(f"a reader met {wrong}".replace(str(box), ""))
        time.sleep(0.005)
    def lands(*words, **env):
      if bad: raise InterruptedError  # what the reader met is told at once
      return landing(*words, **env)
    reader = threading.Thread(target=look); reader.start()
    try: wrong = part(box, main, lands)
    except InterruptedError: wrong = None
    finally: over.set(); reader.join()
    if bad or wrong: return (bad or [wrong])[0]
    if (main / "kits/web/agent.py").read_text() != "half wri": return "the open edit of another is gone"
  return play

@read
def turns(box, main, landing):
  """What is wrong after eight landings, while a furb of the first one runs, a session rests with the second and goes back to the fourth, and another one reads the texts of the third, with a program of its own."""
  runs = None
  try:
    for n in range(8):  # the fifth build is the one that nobody needs
      code, said = landing(n, f"# landing {n}\n")
      if code: return f"landing {n}: {said}"
      for one in (main / "target/builds").iterdir():  # each is from long ago, since one that a landing can still try stays
        if one.stat().st_mtime > 10 ** 6: os.utime(one, (n, n) if one.name == "before" else (1000 + n, 1000 + n))
      if not n: first = (main / "target/ready").resolve()
      if n == 1:  # that one, once nobody reads it as target/ready, runs as a real program does: the system runs a script as its shell. It has another name, as in xtask/check/eye.py. A program of its own copies it: a play beside this one that forks meanwhile would hold the copy open, and Linux then starts none of it
        (first / "furb").unlink(); subprocess.run(["cp", os.path.realpath(sys.executable), first / "furb"], check=True); os.link(first / "furb", box / "own")
        runs = subprocess.Popen(["furb", "-c", "import time; time.sleep(300)"], executable=box / "own", env={**os.environ, "PYTHONHOME": sys.base_prefix}, start_new_session=True)
      if n == 1: rests = (main / "target/ready").resolve(); note = box / "home/sessions/a/build.json"; note.parent.mkdir(parents=True); note.write_text(json.dumps({"root": str(rests)}))
      if n == 3: back = (main / "target/ready").resolve(); note.write_text(json.dumps({"root": str(rests), "before": {"root": str(back)}}))
      if n == 2: reads = (main / "target/ready").resolve(); link = box / "home/sessions/b/.build"; link.parent.mkdir(parents=True); link.symlink_to(reads)
    names = {one.name for one in (main / "target/builds").iterdir()}
    if (box / "bin/rm.seen").exists(): return "a build is deleted file by file where a session looks"
    if not (first / "crates/furb-agent/text/engine.py").exists(): return "the build of a furb that runs is gone"
    if not rests.exists(): return "the build with which a session begins again is gone"
    if not back.exists(): return "the build to which a session goes back is gone"
    if not reads.exists(): return "the build whose texts a session reads is gone"
    if "before" in names or len(names) != 7: return f"after eight landings these builds stand: {names}"
  finally:
    if runs: os.killpg(runs.pid, 9); runs.wait()

@read
def refuses(box, main, landing):
  """What is wrong when a build does not live, and when it is tried again, each after a good one."""
  code, said = landing("good", "# good\n")
  if code: return f"a good one: {said}"
  good = (main / "target/ready").resolve()
  code, said = landing("bad", "# broken\n")
  if (main / "target/ready").resolve() != good: return "one that does not live has the name"
  if code != 1 or "planted" not in said or "owner bad: test: Landing bad" not in said: return f"one that does not live does not name its owner, or ended with {code}: {said}"
  if git("log", "-1", "--format=%s", at=main) != "test: Landing bad": return "one that does not live is not on main"
  link = box / "home/sessions/c/.build"; link.parent.mkdir(parents=True); link.symlink_to(good.parent / git("rev-parse", "--short=9", "main", at=main))
  code, said = landing("again")
  if code != 1 or not link.exists(): return f"the build of a session is gone since it does not live, or trying it again ended with {code}: {said}"
  code, said = landing("after", "# after\n", "crates/furb-agent/interpreter/kernel.py")
  if code or "planted" not in said or "owner bad: test: Landing bad" not in said: return f"who came after the fault of another ended with {code}: {said}"
  code, said = landing("repair", "# whole\n")
  if code or (main / "target/ready").resolve() == good: return f"the repair ended with {code} and did not get the name: {said}"
  good = (main / "target/ready").resolve()
  code, said = landing("lock", "two\n", "Cargo.lock")
  if code or (main / "target/ready").resolve() == good: return f"a file that the build before wrote holds a landing of it back: {said}"
  before = git("rev-parse", "main", at=main)
  code, said = landing("shown", "# at /Us" + "ers/somebody/src\n")
  if code != 1 or "engine.py:1 holds the path of a home folder" not in said or git("rev-parse", "main", at=main) != before: return f"what strangers may not read landed, or ended with {code}: {said}"

@read
def judges(box, main, landing):
  """What is wrong when the window of a build is too slow and when its judge cannot run, each after a good one."""
  code, said = landing("good", "# good\n")
  if code: return f"a good one: {said}"
  good = (main / "target/ready").resolve()
  code, said = landing("slow", "# slow\n", "crates/furb-client/widgets/window.py")
  if (main / "target/ready").resolve() != good: return "one whose window is too slow has the name"
  if code != 1 or "planted slow" not in said or "owner slow: test: Landing slow" not in said: return f"one whose window is too slow does not name its owner, or ended with {code}: {said}"
  code, said = landing("quick", "# crash\n", "crates/furb-client/widgets/window.py")
  if code or (main / "target/ready").resolve() == good or "not judged: planted crash" not in said: return f"one whose judge cannot run ended with {code}, or did not get the name, or does not say so: {said}"

def swells(box, plant=None):
  """What is wrong when a landing makes a text longer than it may be: that one is refused, and one that gets shorter or stays below its bound is not."""
  main, landing = laid(box, plant)
  name = "xtask/check/AGENTS.md"
  (main / name).write_text("x\n" * 4200); git("add", name, at=main); git("-c", "core.hooksPath=/dev/null", "commit", "-qm", "test: A text that is too long", at=main)
  code, said = landing("grows", "x\n" * 4300, name)
  if code != 1 or f"{name} has 2,150 tokens and may hold 2,000" not in said or "test: Landing grows" in git("log", "--format=%s", "main", at=main): return f"a text over its bound that grows ended with {code}: {said}"
  for how, rows in ("gets shorter", 4100), ("goes below its bound", 3000), ("grows below its bound", 3900):
    code, said = landing("text", "x\n" * rows, name)
    if code: return f"a text that {how} is refused: {said}"
  second = "crates/furb-agent/interpreter/second.py"
  code, said = landing("second", "# more of the kernel\n" * 900, second); (main / second).unlink()
  if code != 1 or "kernel: " not in said: return f"a second file beside the kernel ended with {code}: {said}"
  full = "xtask/check/lines.py"
  code, said = landing("full", (main / full).read_text().replace("(10 ** 9,", "(1,"), full)
  if code != 1 or f"Land these apart: {BUILT}" not in said: return f"a bound that moves beside code ended with {code}: {said}"
  if (made := alone(box, main, "test: A bound", full))[0]: return f"a bound that moves alone is refused: {made[1]}"
  code, said = landing("text", "x\n" * 3950, name)
  if code != 1 or "all text files: " not in said: return f"a repository over its bound that grows ended with {code}: {said}"

def owes(box, plant=None):
  """What is wrong when somebody broke a check that is red at GitHub: he lands its repair and nothing else before it, and so do the copies of him. Everybody else, another copy of the same agent too, lands on, and so does he after his repair, until a run that holds it is red again."""
  main, landing = laid(box, plant); note = main / ".git/cloud/suite.json"; note.parent.mkdir(exist_ok=True); file = "crates/furb-agent/text/engine.py"
  def red(made=True, by="maker"): note.write_text(json.dumps({"owes": {"tells": {"who": [by], "made": made, "sha": git("rev-parse", "main", at=main), "fault": "planted: it fell"}}}))
  red(made=False); code, said = landing("guess", "# guess\n", FURB_BY="maker@1")
  if code: return f"one of whom it is only a guess that he broke it gets {code}: {said}"
  red(); stands = git("rev-parse", "main", at=main)
  for who in "maker", "maker-rest":
    code, said = landing("more", f"# more of {who}\n", FURB_BY=f"{who}@1")
    if code != 1 or "planted: it fell" not in said or git("rev-parse", "main", at=main) != stands: return f"{'a copy of ' * (who != 'maker')}who broke a check lands something else, with {code}: {said}"
  for who in "another", "make", "kits-b":
    red(by="kits-a" if who == "kits-b" else "maker"); code, said = landing("another", f"# {who}\n", FURB_BY=f"{who}@1")
    if code or not git("log", "-g", "-1", "--format=%gs", "main", at=main).endswith(f"land {who}"): return f"{who}, who broke nothing, gets {code}, and main names who landed so: {git('log', '-g', '-1', '--format=%gs', 'main', at=main)}: {said}"
  red()
  (main / file).write_text("# mended\n"); code, said = alone(box, main, "test: A repair\n\nMends: tells", file, FURB_BY="maker@1")
  if code: return f"a repair of who broke it gets {code}: {said}"
  code, said = landing("later", "# later\n", FURB_BY="maker@1")
  if code: return f"who broke it gets this after his repair: {code}: {said}"
  red(); code, said = landing("again", "# again\n", FURB_BY="maker@1")
  if code != 1: return f"a check that is red again with its repair stops nobody: {code}: {said}"

def told(box, plant=None):
  """What is wrong when a landing breaks a check of texts whose file it brings: it is refused with the words of that check, and one that main breaks already stops nobody."""
  main, landing = laid(box, plant); name = "kits/web/tells.md"
  (main / name).write_text("right\n"); git("add", name, at=main); git("-c", "core.hooksPath=/dev/null", "commit", "-qm", "test: A text", at=main)
  code, said = landing("breaks", "wrong\n", name)
  if code != 1 or "tells: planted: it is wrong" not in said or git("show", f"main:{name}", at=main) != "right": return f"a text that breaks its check ended with {code}: {said}"
  code, said = landing("holds", "right again\n", name)
  if code: return f"a text that holds is refused: {said}"
  theirs(main, name, "wrong\n"); code, said = landing("later", "wrong too\n", name)
  if code: return f"what main breaks already stops another: {said}"
  code, said = landing("worse", "wrong and worse\n", name)
  if code != 1 or "planted: it is worse" not in said: return f"a check that is red hides a new fault, and the landing ended with {code}: {said}"

def reuses(box, plant=None):
  """What is wrong when a try built the very Rust that lands, from files that were open then: its furb is taken and nothing is built. Other Rust is built, and so is one whose Cargo.lock cargo would write anew."""
  main, landing = laid(box, plant)
  rust, count = "crates/furb-agent/interpreter/renew.py", box / "bin/cargo.count"
  def tries(text):
    (main / rust).write_text(text); (main / BUILT).write_text(f"// {text.strip('# ' + chr(10))}\n"); one = box / ".tmp/furbs" / shared.shelved(main).name
    one.parent.mkdir(parents=True, exist_ok=True); one.write_text(f"#!/bin/sh\n# tried {text}exit 0\n"); one.chmod(0o755)
  def lands(text, **env):
    before = count.read_text() if count.exists() else ""
    code, said = landing(text.strip("# \n"), text, rust, **env)
    return f"{text.strip()} ended with {code}: {said}" if code else "", count.read_text() != before if count.exists() else False, (main / "target/ready/furb").read_text()
  wrong, builds, _ = lands("# one\n")
  if wrong or not builds: return wrong or "a Rust that nobody tried is not built"
  tries("# two\n"); wrong, builds, program = lands("# two\n")
  if wrong or builds or "tried # two" not in program: return wrong or "what a try built is built again"
  wrong, builds, program = lands("# 3rd\n")
  if wrong or not builds or "tried" in program: return wrong or "a Rust that nobody tried gets the program of another"
  rust = "Cargo.lock"; tries("# four\n"); wrong, builds, _ = lands("# four\n")
  if wrong or not builds: return wrong or "a lock that cargo would write anew lands with no build"
def edits(main, *pairs):
  """Changes land.py of this copy, so that a moment comes when the part needs it."""
  land = main / "xtask/check/land.py"; text = land.read_text()
  for old, new in pairs:
    if old not in text: raise SystemExit(f"land.py holds no {old!r}, which a part of placed.py changes")
    text = text.replace(old, new)
  land.write_text(text)

def saves(box, plant=None):
  """What is wrong when another one saves a file of a draft after the landing merged it and before it put it in place."""
  main, _ = laid(box, plant)
  edits(main, ("new.write_bytes(text)", "new.write_bytes(text); saved(name)"), ("def step(name)", """SAVED = set()
def saved(name):
  if name in SAVED: return
  SAVED.add(name)
  with open(ROOT / name, "a") as file: file.write("# saved meanwhile\\n")
def step(name)"""))
  names, over = ("kits/web/agent.py", "crates/furb-client/widgets/window.py"), box / "over"
  for name in names: (over / name).parent.mkdir(parents=True); (over / name).write_text("# lands\n" + (main / name).read_text())
  code, said = alone(box, main, "test: A draft", "--over", over)
  if code: return f"a draft ended with {code}: {said}"
  for name in names:
    text = (main / name).read_text()
    if not text.startswith("# lands\n") or not text.endswith("# saved meanwhile\n"): return f"what another saved meanwhile is lost in {name}, or what landed"
    if "saved meanwhile" in git("show", f"main:{name}", at=main): return "the open line of another landed"

def links(box, plant=None):
  """What is wrong when the link to origin is still, and when origin has a commit that main lacks: each build reaches all, and the second one says what brings that commit in."""
  main, landing = laid(box, plant)
  edits(main, ("PUSH = 30", "PUSH = 3"))
  def ready(): return (main / "target/ready").resolve().name == git("rev-parse", "--short=9", "main", at=main)
  git("config", "remote.origin.url", "ssh://git@nowhere/x.git", at=main); git("config", "core.sshCommand", "sleep 300 #", at=main)
  code, said = landing("still", "# still\n")
  if code or not ready() or "it took too long" not in said: return f"a link that is still holds a build back, or nobody hears of it, {code}: {said}"
  git("config", "remote.origin.url", box / "origin", at=main)
  git("clone", "-q", "-b", "main", box / "origin", box / "other", at=box); (box / "other/new").write_text("one\n"); git("add", "new", at=box / "other")
  git("commit", "-qm", "test: Merged there", at=box / "other"); git("push", "-q", "origin", "main", at=box / "other")
  code, said = landing("ahead", "# ahead\n")
  if code != 1 or not ready() or "test: Merged there" not in said or "cargo xtask land origin/main" not in said: return f"nobody hears what origin has and main lacks, {code}: {said}"
  code, said = alone(box, main, "origin/main")
  if code or git("rev-parse", "main", at=box / "origin") != git("rev-parse", "main", at=main): return f"what the landing named does not bring it in, {code}: {said}"

PLANTS = [  # what is broken in land.py, the law that sees it, and the part that holds this law
  ("the texts come from the folder in which others write", 'parts.cloned(READY / name', 'parts.cloned(ROOT / name', "is not that of its program", turns),
  ("the program is there before its texts", '    must("cp", "-cp", last', '    ready = builds.with_name("ready")\n    must("cp", "-cp", built, new / "furb")\n    if ready.is_symlink(): ready.unlink(); ready.symlink_to("builds/new")\n    must("cp", "-cp", last', "a reader met", turns),
  ("the build of a furb that runs is taken away", 'if file(old / "furb") not in runs:', "if True:", "that runs is gone", turns),
  ("the build of a session that rests is taken away", "[old for old in olds if str(old) not in needed]", "olds", "begins again is gone", turns),
  ("the build to which a session goes back is taken away", "*(note.read_text() for home", "*(json.loads(note.read_text())[\"root\"] for home", "goes back is gone", turns),
  ("the texts that a session reads are taken away", 'home.glob("sessions/*/.build")', "()", "a session reads is gone", turns),
  ("a build goes file by file", "old.rename(gone)", "gone = old", "file by file where", turns),
  ("each build stays for ever", "[:-2])", "[:0])", "these builds stand", turns),
  ("a build that does not live is given to all", 'if code: fault = f"xtask/check/lives', 'if code < 0: fault = f"xtask/check/lives', "one that does not live", refuses),
  ("the fault of one is that of all who come after", '"fresh": bool(fault) and not tried()["fault"]', '"fresh": bool(fault)', "who came after the fault of another", refuses),
  ("a window that is too slow is given to all", "if code == 3 and not fault", "if code == 9 and not fault", "one whose window is too slow has", judges),
  ("a judge that cannot run holds a landing back", "if code == 3 and not fault", "if code and not fault", "one whose judge cannot run", judges),
  ("what a build wrote stays in the tree of the landings", '  parts.detached(tree, commit, ROOT)', '  parts.detached(tree, commit, ROOT) if new else must("git", "checkout", "-q", "--detach", commit, at=tree)', "holds a landing of it back", refuses),
  ("what people use is a slow program", '["build", "--release"]', '["build"]', "that is not optimized", turns),
  ("what a try built is built again", "if one.exists() and not anew:", "if one.exists() and []:", "is built again", reuses),
  ("a stale lock lands with what a try built", "if one.exists() and not anew:", "if one.exists():", "lands with no build", reuses),
  ("nobody learns whose it is", '"--format=  %h %an: %s"', '"--format=  %h"', "does not name its owner", judges),
  ("a conflict is told at the end of the line", "if seen != (seen := main", "if seen is None and 1 != (seen := main", "in conflict waits on", hears),
  ("main waits for the trial of another", 'lock = grabs("main"', 'lock = grabs("ready"', "waits for the trial", together),
  ("each landing moves target/ready", "    while time.time() < again() and", "    while 0 and", "before its time", together),
  ("each landing may say --now", "  if urgent and not re.match(", "  if [] and not re.match(", "mends nothing takes --now", together),
  ("--now needs no reason", "  if now and len(urgent.split()) < 4:", "  if [] and len(urgent.split()) < 4:", "says nothing of whom it stops", together),
  ("one that waited moves it again", 'lacks(tried()["main"], NOW.read_text()) if urgent else ', "", "moves target/ready again", together),
  ("what mends waits as all others", "  if urgent: NOW.write_text(now)", "  if []: NOW.write_text(now)", "does not come at once", together),
  ("a trial that breaks is told to nobody", '  if code: noted(now', '  if []: noted(now', "a trial that breaks ended", broken),
  ("Rust that does not build lands", "    if fault: sys.exit", "    if []: sys.exit", "or moved main", together),
  ("each landing of Rust builds a whole furb", ", whole=False); step", "); step", "builds of a whole furb", together),
  ("one that hangs holds the line", 'holds(HOLD, "built")', 'holds(10 ** 6, "built")', "did not land", stands),
  ("what a landing began outlives it", "try: os.kill(pid, 15)", "try: pass", "still runs", stands),
  ("a wrong name lands", "if wrong := names.result():", "if wrong := []:", "is not looked at by itself", misnamed),
  ("what main has already stops all", "if left[bare(row)] < 0)", ")", "planted old", misnamed),
  ("each look goes over all files", '"--json", *changed)', '"--json")', "is not looked at by itself", misnamed),
  ("a text that is too long grows on", "if new > max(was, most)", "if new > 10 ** 9", "over its bound that grows ended", swells),
  ("nobody can shorten a text in steps", "if new > max(was, most)", "if new > most", "gets shorter is refused", swells),
  ("a text that breaks its check lands", "if wrong := texts.result():", "if wrong := []:", "breaks its check ended", told),
  ("what main breaks stops all texts", "if (name not in before or bare(said) - bare(before[name])) and", "if", "stops another", told),
  ("a check that is red already hides a new fault", " or bare(said) - bare(before[name])", "", "hides a new fault", told),
  ("no text may grow", "if new > max(was, most)", "if new > was", "grows below its bound is refused", swells),
  ("a bound moves with what needs it", "if more := more.result()", "if more := []", "a bound that moves beside code", swells),
  ("a second file is no part of the kernel", "yield from lines.swollen(", "yield from [] and lines.swollen(", "a second file beside the kernel", swells),
  ("each landing is a new program", "if same and (last / lock).read_bytes() != (new / lock).read_bytes()", "if True", "a text alone", kept),
  ("a program that is linked anew is a new one", 'last / "furb" if same else built', "built", "a text alone", kept),
  ("what others save while a landing writes is lost", "if open_(name) == stands:", "if True:", "saved meanwhile is lost", saves),
  ("a link that is still holds a build back", "pushed(push, until, now)", "pushed(push, until + 10 ** 6, now)", "a link that is still", links),
  ("nobody learns what origin has", '"main..origin/main"', '"main..main"', "what origin has", links),
  ("who broke a check lands on", "if owed := owed.result()", "if owed := []", "who broke a check lands something else", owes),
  ("a copy of who broke it lands on", ' or BY.startswith(f"{who}-")', "", "a copy of who broke a check", owes),
  ("one copy answers for another", "who == BY or", 'who.partition("-")[0] == BY.partition("-")[0] or', "kits-b, who broke nothing", owes),
  ("a repair frees for good", "f\"{row['sha']}..{before}\"", "before", "is red again with its repair", owes),
  ("a repair frees nobody", " or name in mends(ran(", " or [] == mends(ran(", "after his repair", owes),
  ("a guess holds who broke nothing", 'not row["made"] or', "[] or", "only a guess", owes),
  ("a new interpreter reaches nobody", ".read_bytes() != (new", ".read_bytes() != (last", "another interpreter", kept),
]

def main():
  base = goes(TMP / f"furb-placed/{os.getpid()}"); sweep(base.parent)
  try:
    parts = [part for part in (turns, refuses, judges, kept, together, broken, hears, stands, misnamed, swells, owes, told, reuses, saves, links) if part.__name__ in sys.argv[1:] or not sys.argv[1:]]
    plants = [plant for plant in PLANTS if plant[4] in parts]
    plays = [*((part, None) for part in parts), *((plant[4], plant) for plant in plants)]
    with ThreadPoolExecutor() as pool: said = [*pool.map(lambda n: plays[n][0](base / str(n), plays[n][1]), range(len(plays)))]
  finally: shutil.rmtree(base, ignore_errors=True)
  text, seen = (ROOT / "xtask/check/land.py").read_text(), said[len(parts):]
  faults = [f"FAULT {one}" for one in said[:len(parts)] if one] + [f"FAULT not seen: {name}: {saw if text.count(old) == 1 else 'what it changes does not stand once in land.py'}" for (name, old, _, law, _), saw in zip(plants, seen) if law not in (saw or "") or text.count(old) != 1]
  print(*faults, *(f"seen: {name}: {saw}"[:200] for (name, *_), saw in zip(plants, seen) if saw), f"{len(parts)} parts, {len(plants)} planted faults: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
