"""placed: does a landing put a program and its texts in place together, whole at each moment, and leave alone what runs?

  xtask/check/placed.py [PART]..

Each part plays in a small copy of this repository, whose build is a program that names its commit. Another one has two texts half written in the main folder meanwhile, and a reader looks at target/ready all the time.
`turns` lands seven times beside a furb that runs, a session that rests and one that reads its texts there, `refuses` one that does not live, by a stand-in for xtask/check/lives.py, `judges` one with a slow window or a broken judge, by one for xtask/check/judged.py,
`kept` the same program four times, `together` some that wait in a line, `stands` one that hangs, `frees` one whose look takes long, `misnamed` one with a name that nothing binds, `reuses` one whose Rust a try has built, `saves` one beside which another saves, behind some that are gone, and `links` one whose push does not go. Each planted fault is one in land.py, and the part that holds its law must see it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.placed]
# when = "after"
# reads = ["xtask/check/land.py", "xtask/check/parts.py", "xtask/check/kills.py"]
# ///
import fcntl, functools, json, os, pathlib, shutil, signal, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
import parts as shared
from kills import ROOT, TMP, goes, sweep

LIVES = """import pathlib, sys, time
at = pathlib.Path(sys.argv[1]).parent
while (at / "crates/furb-agent/text/engine.py").read_text()[:7] == "# waits" and not (at.parents[3] / "go").exists(): time.sleep(0.05)
sys.exit("planted" if "broken" in (pathlib.Path(sys.argv[1]).parent / "crates/furb-agent/text/engine.py").read_text() else 0)
"""
JUDGED = """import pathlib, sys
window = (pathlib.Path(sys.argv[1]).parent / "crates/furb-window/widgets/window.py").read_text()
if "crash" in window: sys.exit("planted crash")
print("planted slow" if "slow" in window else "")
sys.exit(3 if "slow" in window else 0)
"""
NAMES = """import json, pathlib, sys, time
few, engine, kit, taken = sys.argv[2:], "crates/furb-agent/text/engine.py", "kits/web/agent.py", "xtask/check/parts.py"
text = {name: pathlib.Path(name).read_text() for name in (engine, kit, taken)}
if "nolook" in text[engine]: raise SystemExit("planted nolook")
sees = {engine: engine in few, kit: few == [kit], taken: taken in few}
print(json.dumps([*[f"kits/old.py:{time.time_ns()}:1: F401 planted old"] * ("bound" in text[engine]), *(f"{name}:1:1: F821 planted unbound" for name in sees if sees[name] and "unbound" in text[name])]))
"""
RM = """#!/bin/sh
case "$*" in */builds/[0-9a-f]????????) echo "$*" >> "$0.seen" ;; esac
exec /bin/rm "$@"
"""
CP = """#!/bin/sh
# A landing runs on macOS alone. Here `-c` goes, which only that one knows, so its laws are proved on Linux too.
case "$1" in -cp) shift; exec /bin/cp -p "$@" ;; -Rc) shift; exec /bin/cp -R "$@" ;; esac
exec /bin/cp "$@"
"""
CARGO = """#!/bin/sh
[ "$1" = metadata ] && exit ${STALE:-0}
mkdir -p target/release
echo >> "$0.count"
grep -q unbuilt crates/furb-agent/interpreter/kernel.py && { echo planted unbuilt in crates/furb-agent/interpreter/kernel.py:1; exit 1; }
echo written by a build > Cargo.lock
case "$*" in *--release*) how=fast ;; *) how=slow ;; esac
printf '#!/bin/sh\\n# %s '$how'\\n[ "$1" = serve ] && sleep 300\\nexit 0\\n' ${SAME:-$(git rev-parse HEAD)} > target/release/new
chmod +x target/release/new; mv target/release/new target/release/furb
"""

def git(*words, at): return subprocess.run(["git", *words], cwd=at, check=True, capture_output=True, text=True).stdout.strip()

def small(main):
  """A repository with the few files that a landing reads or puts in place, as they stand here, committed or not. One with all files cost each landing some seconds of copies that prove nothing more."""
  for name in git("ls-files", ":(glob)xtask/check/*.py", ":!xtask/check/names.py", "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-window/widgets/window.py", "kits/web", "kits/rex", ".gitignore", ".furb/furb.toml", at=ROOT).split("\n"):
    if (ROOT / name).is_file(): (main / name).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / name, main / name)
  git("init", "-q", "-b", "main", at=main); git("add", "-A", at=main)

def laid(box, plant):
  """A small copy of this repository with a land.py, and what lands there: some files, by an author of that name."""
  main = box / "furb-v2"
  (box / "bin").mkdir(parents=True)
  for name, text in ("cargo", CARGO), ("rm", RM), *[("cp", CP)] * (sys.platform != "darwin"): (box / "bin" / name).write_text(text); (box / "bin" / name).chmod(0o755)
  small(main)
  (main / "xtask/check/lives.py").write_text(LIVES); (main / "xtask/check/judged.py").write_text(JUDGED); (main / "xtask/check/names.py").write_text(NAMES)
  (main / "Cargo.lock").write_text("one\n")
  git("add", "xtask/check", "Cargo.lock", at=main)
  git("-c", "core.hooksPath=/dev/null", "commit", "-qam", "test: The landing of this tree", at=main)
  git("clone", "-q", "--bare", "--shared", main, box / "origin", at=TMP)
  git("remote", "add", "origin", box / "origin", at=main)
  (main / "target/ready").mkdir(parents=True)
  (main / "target/ready/furb").write_text("a program from before\n")
  land = main / "xtask/check/land.py"
  if plant: land.write_text(land.read_text().replace(plant[1], plant[2]))

  def landing(name, text="", file="crates/furb-agent/text/engine.py", **env):
    if not text: return alone(box, main, "main", **env)
    (main / file).write_text(text); (main / "built").write_text(f"{name}\n")  # a text alone would take the program of before, and here each landing builds one
    git("config", "user.name", f"owner {name}", at=main)
    return alone(box, main, f"test: Landing {name}", file, "built", **env)
  return main, landing

def alone(box, main, *words, **env):
  """One landing in this copy: how it ended and what it said."""
  run = subprocess.Popen([sys.executable, "-B", main / "xtask/check/land.py", *words], cwd=main, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}", "FURB_HOME": str(box / "home"), "PYTHONFAULTHANDLER": "1", **env})
  try: said = run.communicate(timeout=90)[0]
  except subprocess.TimeoutExpired: run.send_signal(signal.SIGABRT); return 9, f"it waits for ever: {run.communicate()[0]}"
  return run.returncode, said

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

def lined(box, main, most=50):
  """How several landings stand in a line in this copy."""
  env = {**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}", "FURB_HOME": str(box / "home")}
  count, line = box / "bin/cargo.count", main / ".git/line"
  def lands(*all_):
    """Starts them one after the other while another landing holds the lock, and gives how each ended, with the number of builds."""
    count.unlink(missing_ok=True); runs = []
    with open(main / ".git/land.lock", "w") as lock:
      fcntl.flock(lock, fcntl.LOCK_EX)
      for n, words in enumerate(all_):
        runs.append(subprocess.Popen([sys.executable, "-B", main / "xtask/check/land.py", *words], cwd=main, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT))
        while len([*line.glob("*.json")]) <= n:
          if runs[-1].poll() is not None: return [(9, runs[-1].stdout.read())] * len(all_), 0
          time.sleep(0.02)
    try: said = [run.communicate(timeout=most)[0] for run in runs]
    except subprocess.TimeoutExpired: [run.kill() for run in runs]; return [(9, "it waits for ever")] * len(all_), 0
    return [(run.returncode, text) for run, text in zip(runs, said)], count.read_text().count("\n") if count.exists() else 0
  return lands

def together(box, plant=None):
  """What is wrong when landings stand in a line: the first takes along all that fit, by one build, and one that does not build or meets the lines of another holds back itself alone."""
  main, _ = laid(box, plant)
  engine, renew, held, line, lands = "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/renew.py", "crates/furb-agent/interpreter/interpreter.lock", main / ".git/line", lined(box, main)
  (main / engine).write_text("# one\n"); (main / renew).write_text("# two\n")
  over, meets = box / "over", box / "meets"
  for top, name, text in (over, held, "# three\n"), (meets, engine, "# another\n"): (top / name).parent.mkdir(parents=True); (top / name).write_text(text)
  ends, builds = lands(["test: One", engine], ["test: Two", renew], ["test: Three", "--over", over], ["test: Four", "--over", meets])
  if [code for code, _ in ends] != [0, 0, 0, 1] or "changed the same lines" not in ends[3][1]: return f"of three that fit and one that meets another these came: {ends}"
  if builds != 1: return f"three landings in a line took {builds} builds"
  if not all("test: One" in said and "test: Three" in said for _, said in ends[:3]): return f"one that went along does not hear how it ended: {ends}"
  if git("log", "--format=%s", "-3", at=main).split("\n") != ["test: Three", "test: Two", "test: One"] or git("status", "--porcelain", "--untracked-files=no", ":!xtask/check/land.py", at=main): return f"the main folder is not as main: {git('status', '--porcelain', at=main)}"
  (main / renew).write_text("# good\n"); (main / engine).write_text("# unbuilt\n")
  (over / held).write_text("# behind\n")
  ends, builds = lands(["test: Good one", renew], ["test: Bad one", engine], ["test: Behind it", "--over", over])
  if [code for code, _ in ends] != [0, 1, 0] or "planted unbuilt" not in ends[1][1]: return f"one that does not build holds another back, or nobody hears of it: {ends}"
  if builds != 3 or "test: Behind it" not in ends[0][1]: return f"who stands behind one that does not build waits for a build of its own: {builds} builds, {ends}"
  if [*line.iterdir()]: return f"a landing that ended stays in the line: {[*line.iterdir()]}"

def hears(box, plant=None):
  """What is wrong when main changes the lines of a landing that waits: it ends at once and says so, and another that still fits waits on and lands."""
  main, _ = laid(box, plant)
  runs, env = [], {**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}", "FURB_HOME": str(box / "home")}
  for n, name in enumerate(("kernel.py", "renew.py")):
    over = box / f"over{n}"; (at := over / "crates/furb-agent/interpreter" / name).parent.mkdir(parents=True); at.write_text("# mine\n")
    runs.append([sys.executable, "-B", main / "xtask/check/land.py", f"test: Mine {n}", "--over", over])
  with open(main / ".git/land.lock", "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    runs = [subprocess.Popen(words, cwd=main, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for words in runs]
    try:
      until = time.monotonic() + 40
      while len([*(main / ".git/line").glob("*.json")]) < 2:
        if time.monotonic() > until or any(run.poll() is not None for run in runs): return f"two landings do not stand in the line: {[run.poll() for run in runs]}"
        time.sleep(0.05)
      (main / "crates/furb-agent/interpreter/kernel.py").write_text("# theirs\n"); git("-c", "core.hooksPath=/dev/null", "commit", "-qam", "test: Theirs", at=main)
      try: said = runs[0].communicate(timeout=30)[0]
      except subprocess.TimeoutExpired: return "one that main put in conflict waits on"
      if runs[0].returncode != 1 or "changed the same lines" not in said or "kernel.py" not in said: return f"one that main put in conflict ended with {runs[0].returncode}: {said}"
      if runs[1].poll() is not None: return f"one that still fits left the line: {runs[1].communicate()[0]}"
      fcntl.flock(lock, fcntl.LOCK_UN); said = runs[1].communicate(timeout=60)[0]
      if runs[1].returncode or "test: Mine 1" not in git("log", "-1", "--format=%s", at=main): return f"one that still fits did not land: {said}"
    finally: [run.kill() for run in runs if run.poll() is None]

def stands(box, plant=None):
  """What is wrong when one step of a landing takes for ever, or a look at each that waits takes long: the next one goes on in its time, and the first lands with those that it had time for."""
  main, _ = laid(box, plant)
  land, web, rex = main / "xtask/check/land.py", "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/renew.py"
  land.write_text(land.read_text().replace('HOLD, ALONG, REST = 300 if LANE == "text" else 600, 30, 240', "HOLD, ALONG, REST = 20 if 'test: One' in sys.argv else 200, 2, 200"))
  cargo, real, lands = box / "bin/cargo", box / "bin/cargo.real", lined(box, main, 100)
  whole = cargo.read_text(); cargo.rename(real)
  cargo.write_text(f'#!/bin/sh\nif mkdir "{box}/hung" 2>/dev/null; then echo $$ > "{box}/hung/pid"; exec sleep 600; fi\nexec "{real}" "$@"\n'); cargo.chmod(0o755)
  (main / web).write_text("# one\n"); (main / rex).write_text("# two\n")
  ends, _ = lands(["test: One", web], ["test: Two", rex])
  if [code for code, _ in ends] != [1, 0] or "held the line for 20 s" not in ends[0][1] or "in built" not in ends[0][1]: return f"who stood behind one that hangs did not land: {ends}"
  stat, until = lambda: subprocess.run(["ps", "-o", "stat=", "-p", (box / "hung/pid").read_text().strip()], capture_output=True, text=True).stdout.strip(), time.monotonic() + 20
  while (left := stat()) and left[0] != "Z" and time.monotonic() < until: time.sleep(0.2)  # the system takes seconds for one that was killed while it is busy
  if left and left[0] != "Z": return "what that landing began still runs"  # one that ended and that nobody asked after is gone too
  cargo.write_text(whole); names = [f"crates/slow{n}/a.rs" for n in range(6)]
  for name in names: (main / name).parent.mkdir(parents=True); (main / name).write_text("// new\n")
  land.write_text(land.read_text().replace("  now = must(\"git\", \"rev-parse\", \"HEAD\")\n  with", "  time.sleep(1); now = must(\"git\", \"rev-parse\", \"HEAD\")\n  with"))
  ends, builds = lands(*([f"test: Slow {n}", name] for n, name in enumerate(names)))
  if any(code for code, _ in ends) or not 2 <= builds <= 5: return f"six that each take a second to look at landed by {builds} builds: {ends}"

def frees(box, plant=None):
  """What is wrong when the trial of a build takes long: the next landing goes on meanwhile, and what that one gave to all stays."""
  main, landing = laid(box, plant)
  code, said = landing("good", "# good\n")
  if code: return f"a good one: {said}"
  engine, env = "crates/furb-agent/text/engine.py", {**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}", "FURB_HOME": str(box / "home")}
  def begins(title, text): (main / engine).write_text(text); return subprocess.Popen([sys.executable, "-B", main / "xtask/check/land.py", title, engine], cwd=main, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
  def ready(): return (main / "target/ready" / engine).read_text()
  slow, late = begins("test: Slow trial", "# waits\n"), time.monotonic() + 60
  try:
    while git("log", "-1", "--format=%s", "main", at=main) != "test: Slow trial":
      if slow.poll() is not None or time.monotonic() > late: return f"one whose trial takes long did not reach main: {slow.poll()}"
      time.sleep(0.05)
    quick = begins("test: Quick", "# quick\n")
    try: said = quick.communicate(timeout=40)[0]
    except subprocess.TimeoutExpired: quick.kill(); return "a landing waits for the trial of another"
    if quick.returncode or ready() != "# quick\n": return f"one that landed beside the trial of another ended with {quick.returncode}: {said}"
  finally: (box / "go").write_text(""); said = slow.communicate()[0]
  if slow.returncode or ready() != "# quick\n": return f"target/ready went back to an older build: {said}"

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
  good, beside = "crates/furb-agent/interpreter/renew.py", "crates/furb-agent/interpreter/kernel.py"
  (main / good).write_text("# good\n"); (main / beside).write_text("# beside\n"); (main / taken).write_text(held[taken] + "# unbound\n")
  ends, _ = lined(box, main)(["test: Good", good], ["test: Bad", beside, taken])
  if [code for code, _ in ends] != [0, 1] or f"{taken}:1:1: F821" not in ends[1][1]: return f"the names of one that goes along are not looked at: {ends}"
  git("checkout", "-q", "--", beside, taken, at=main)
  for name, text in ("bound", "# bound\n"), ("nolook", "# nolook\n"):
    code, said = landing(name, text)
    if code: return f"a landing with no new fault of a name, {name}, is refused: {said}"
  if "not looked at: planted nolook" not in said: return f"nobody hears that the names were not looked at: {said}"

def whole(main, at, texts):
  """What is wrong with one build: its texts must be those of the commit that its program names."""
  commit, how = (at / "furb").read_text().split()[2:4]
  if how != "fast": return "a program that is not optimized"
  for name in ("crates/furb-agent/text/engine.py", "crates/furb-agent/text/instructions.md", "kits/web/agent.py", "crates/furb-window/widgets/window.py", "crates/furb-agent/interpreter/kernel.py"):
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
  if git("log", "-1", "--format=%s", at=main) != "test: Landing bad" or (good.parent / git("rev-parse", "--short=9", "main", at=main)).exists(): return "one that does not live left its build, or did not land"
  tried = good.parent / git("rev-parse", "--short=9", "main", at=main)
  shutil.copytree(good, main / "target/made"); (main / "target/made/crates/furb-agent/text/engine.py").write_text("# broken\n"); (main / "target/made").rename(tried)
  link = box / "home/sessions/c/.build"; link.parent.mkdir(parents=True); link.symlink_to(tried)
  code, said = landing("again")
  if code != 1 or not tried.exists(): return f"the build of a session is gone since it does not live, or trying it again ended with {code}: {said}"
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
  code, said = landing("slow", "# slow\n", "crates/furb-window/widgets/window.py")
  if (main / "target/ready").resolve() != good: return "one whose window is too slow has the name"
  if code != 1 or "planted slow" not in said or "owner slow: test: Landing slow" not in said: return f"one whose window is too slow does not name its owner, or ended with {code}: {said}"
  code, said = landing("quick", "# crash\n", "crates/furb-window/widgets/window.py")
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

def reuses(box, plant=None):
  """What is wrong when a try built the very Rust that lands, from files that were open then: its furb is taken and nothing is built. Other Rust is built, and so is one whose Cargo.lock cargo would write anew."""
  main, landing = laid(box, plant)
  rust, count = "crates/furb-agent/interpreter/renew.py", box / "bin/cargo.count"
  def tries(text):
    (main / rust).write_text(text); one = box / ".tmp/furbs" / shared.shelved(main).name
    one.parent.mkdir(parents=True, exist_ok=True); one.write_text(f"#!/bin/sh\n# tried {text}exit 0\n"); one.chmod(0o755)
  def lands(text, **env):
    before = count.read_text() if count.exists() else ""
    code, said = landing(text.strip("# \n"), text, rust, **env)
    return f"{text.strip()} ended with {code}: {said}" if code else "", count.read_text() != before if count.exists() else False, (main / "target/ready/furb").read_text()
  wrong, builds, _ = lands("# one\n")
  if wrong or not builds: return wrong or "a Rust that nobody tried is not built"
  tries("# two\n"); wrong, builds, program = lands("# two\n")
  if wrong or builds or "tried # two" not in program: return wrong or "what a try built is built again"
  wrong, builds, program = lands("# three\n")
  if wrong or not builds or "tried" in program: return wrong or "a Rust that nobody tried gets the program of another"
  tries("# four\n"); wrong, builds, _ = lands("# four\n", STALE="1")
  if wrong or not builds: return wrong or "a lock that cargo would write anew lands with no build"

def edits(main, *pairs):
  """Changes land.py of this copy, so that a moment comes when the part needs it."""
  land = main / "xtask/check/land.py"; text = land.read_text()
  for old, new in pairs: text = text.replace(old, new)
  land.write_text(text)

def saves(box, plant=None):
  """What is wrong when another one saves a file of a draft after the landing merged it and before it put it in place, and when a landing that is gone left its file in the line: its number is that of another program by now."""
  main, _ = laid(box, plant)
  edits(main, ("new.write_bytes(text)", "new.write_bytes(text); saved(name)"), ("def step(name)", """SAVED = set()
def saved(name):
  if name in SAVED: return
  SAVED.add(name)
  with open(ROOT / name, "a") as file: file.write("# saved meanwhile\\n")
def step(name)"""))
  names, over, line = ("kits/web/agent.py", "kits/rex/agent.py"), box / "over", main / ".git/line-text"
  for name in names: (over / name).parent.mkdir(parents=True); (over / name).write_text("# lands\n" + (main / name).read_text())
  line.mkdir(); own = git("rev-parse", "main", at=main)
  for n, number in enumerate((os.getpid(), 1)): (line / f"{n}-{number}.json").write_text(json.dumps([own, False]))
  code, said = alone(box, main, "test: A draft", "--over", over)
  if code: return f"a landing behind two that are gone ended with {code}: {said}"
  for name in names:
    text = (main / name).read_text()
    if not text.startswith("# lands\n") or not text.endswith("# saved meanwhile\n"): return f"what another saved meanwhile is lost in {name}, or what landed"
    if "saved meanwhile" in git("show", f"main:{name}", at=main): return "the open line of another landed"
  if [*line.iterdir()]: return f"a file stays in the line: {[*line.iterdir()]}"

def links(box, plant=None):
  """What is wrong when the link to origin is still, and when origin has a commit that main lacks: each build reaches all, and the second one says what brings that commit in."""
  main, landing = laid(box, plant)
  edits(main, ("PUSH = 30", "PUSH = 3"), ("600, 30, 240", "600, 30, 25"))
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
  ("the texts come from the folder in which others write", 'parts.cloned(TREE / name', 'parts.cloned(ROOT / name', "is not that of its program", turns),
  ("the program is there before its texts", '    must("cp", "-cp", last', '    ready = builds.with_name("ready")\n    must("cp", "-cp", built, new / "furb")\n    if ready.is_symlink(): ready.unlink(); ready.symlink_to("builds/new")\n    must("cp", "-cp", last', "a reader met", turns),
  ("the build of a furb that runs is taken away", 'if file(old / "furb") not in runs:', "if True:", "that runs is gone", turns),
  ("the build of a session that rests is taken away", "[old for old in olds if str(old) not in needed]", "olds", "begins again is gone", turns),
  ("the build to which a session goes back is taken away", "*(note.read_text() for home", "*(json.loads(note.read_text())[\"root\"] for home", "goes back is gone", turns),
  ("the texts that a session reads are taken away", 'home.glob("sessions/*/.build")', "()", "a session reads is gone", turns),
  ("a build goes file by file", "old.rename(gone)", "gone = old", "file by file where", turns),
  ("a build that does not live is taken from a session", "clear([at])", 'at.rename(at.with_name(".gone")); must("rm", "-rf", at.with_name(".gone"))', "the build of a session is gone", refuses),
  ("each build stays for ever", "[:-2])", "[:0])", "these builds stand", turns),
  ("a build that does not live is given to all", 'if code: fault = f"xtask/check/lives', 'if code < 0: fault = f"xtask/check/lives', "one that does not live", refuses),
  ("a window that is too slow is given to all", "if code == 3 and not fault", "if code == 9 and not fault", "one whose window is too slow has", judges),
  ("a judge that cannot run holds a landing back", "if code == 3 and not fault", "if code and not fault", "one whose judge cannot run", judges),
  ("what a build wrote stays in the tree of the landings", '  parts.detached(path, must(', '  if new: parts.detached(path, must(', "holds a landing of it back", refuses),
  ("what people use is a slow program", '"--workspace", "--release"', '"--workspace"', "that is not optimized", turns),
  ("what a try built is built again", "  try: os.utime(one)", "  return None\n  try: os.utime(one)", "is built again", reuses),
  ("a stale lock lands with what a try built", '"--format-version", "1")[0]: return None', '"--format-version", "1")[0] > 9: return None', "lands with no build", reuses),
  ("nobody learns whose it is", '"--format=  %h %an: %s"', '"--format=  %h"', "does not name its owner", judges),
  ("each landing builds alone", "for one, commit, over in waiting():", "for one, commit, over in ():", "took 3 builds", together),
  ("the first that does not build stops all", "while wrong and len(went) > 1:", "while []:", "holds another back", together),
  ("one that does not build sends all behind it back", "for one, over, _, commit in stay:", "for one, over, _, commit in ():", "waits for a build of its own", together),
  ("who meets another goes along by force", "except SystemExit: pass  # it hears", "except InterruptedError: pass  # it hears", "of three that fit", together),
  ("a conflict is told at the end of the line", "      if (now := stood.read_text()", "      if [] and (now := stood.read_text()", "in conflict waits on", hears),
  ("one that hangs holds the line", "  holds(HOLD)", "  holds(10 ** 6)", "did not land", stands),
  ("what a landing began outlives it", "try: os.kill(pid, 15)", "try: pass", "still runs", stands),
  ("a line is looked at whole, however long", "if time.monotonic() - looks > ALONG: break", "if False: break", "by 1 builds", stands),
  ("the trial of a build holds the line", "; lock.close()  # the next", "  # the next", "waits for the trial", frees),
  ("an older build takes the place of a newer one", "at=ROOT)[0] != 1: stand", "at=ROOT)[0] != 9: stand", "went back to an older", frees),
  ("a wrong name lands", "if (wrong := names()) else", "if (wrong := []) else", "is not looked at by itself", misnamed),
  ("what main has already stops all", "if left[bare(row)] < 0)", ")", "planted old", misnamed),
  ("each look goes over all files", '"--json", *changed]', '"--json"]', "is not looked at by itself", misnamed),
  ("the look at the first one counts for all that go along", "      early.clear()", "      pass", "goes along are not looked at", misnamed),
  ("a text that is too long grows on", "if new > max(was, most)", "if new > 10 ** 9", "over its bound that grows ended", swells),
  ("nobody can shorten a text in steps", "if new > max(was, most)", "if new > most", "gets shorter is refused", swells),
  ("no text may grow", "if new > max(was, most)", "if new > was", "grows below its bound is refused", swells),
  ("each landing is a new program", "if same and (last / lock).read_bytes() != (new / lock).read_bytes()", "if True", "a text alone", kept),
  ("a program that is linked anew is a new one", 'last / "furb" if same else built', "built", "a text alone", kept),
  ("what others save while a landing writes is lost", "if now(name) == stands:", "if True:", "saved meanwhile is lost", saves),
  ("one that is gone holds the line by its number", "    with open(path) as file: fcntl.flock", "    os.kill(int(path.stem.split('-')[1]), 0); raise BlockingIOError\n    with open(path) as file: fcntl.flock", "behind two that are gone", saves),
  ("a link that is still holds a build back", "run, until)\n", "run, until + 10 ** 6)\n", "a link that is still", links),
  ("nobody learns what origin has", '"main..origin/main"', '"main..main"', "what origin has", links),
  ("a new interpreter reaches nobody", ".read_bytes() != (new", ".read_bytes() != (last", "another interpreter", kept),
]

def main():
  base = goes(TMP / f"furb-placed/{os.getpid()}"); sweep(base.parent)
  try:
    parts = [part for part in (turns, refuses, judges, kept, together, hears, stands, frees, misnamed, swells, reuses, saves, links) if part.__name__ in sys.argv[1:] or not sys.argv[1:]]
    plants = [plant for plant in PLANTS if plant[4] in parts]
    plays = [*((part, None) for part in parts), *((plant[4], plant) for plant in plants)]
    with ThreadPoolExecutor() as pool: said = [*pool.map(lambda n: plays[n][0](base / str(n), plays[n][1]), range(len(plays)))]
  finally: shutil.rmtree(base, ignore_errors=True)
  text, seen = (ROOT / "xtask/check/land.py").read_text(), said[len(parts):]
  faults = [f"FAULT {one}" for one in said[:len(parts)] if one] + [f"FAULT not seen: {name}: {saw if text.count(old) == 1 else 'what it changes does not stand once in land.py'}" for (name, old, _, law, _), saw in zip(plants, seen) if law not in (saw or "") or text.count(old) != 1]
  print(*faults, *(f"seen: {name}: {saw}"[:200] for (name, *_), saw in zip(plants, seen) if saw), f"{len(parts)} parts, {len(plants)} planted faults: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
