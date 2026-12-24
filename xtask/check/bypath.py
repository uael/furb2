"""bypath: can eight owners land from one folder at once, each with his own paths and nothing of the others?

  xtask/check/bypath.py [PART]..  race, words, drafted, overs, beside or walls

It plays in a copy of this repository whose build is a program that fails on the word BROKEN. The others hold a file half written, one staged and a new one, and another git takes
the index of the folder again and again. Each planted fault is one in land.py or in the hook, and a law of the same run must see it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.bypath]
# when = "after"
# reads = ["xtask/check/land.py", "xtask/check/parts.py", "xtask/check/lines.py", "xtask/check/kills.py", "xtask/check/all.py"]
# ///
import os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from kills import ROOT, TMP, goes, sweep
from placed import CP, small

OWNERS, TIMES = 8, 3
JUDGED = 'import pathlib, sys\nview = pathlib.Path(sys.argv[1]).parent / "crates/furb-window/widgets/seen.py"\nsys.exit(3 if view.exists() and "slow" in view.read_text() else 0)\n'
CARGO = """#!/bin/sh
grep -q SLOW crates/furb-agent/interpreter/kernel.py && while [ ! -e "$(dirname "$0")/../go" ]; do sleep 0.1; done
grep -q BROKEN crates/furb-agent/interpreter/kernel.py && { echo "it is BROKEN"; exit 1; }
mkdir -p target/release; printf '#!/bin/sh\\nexit 0\\n' > target/release/furb; chmod +x target/release/furb
"""

def git(*words, at, ok=True):
  for _ in range(300):
    got = subprocess.run(["git", *words], cwd=at, capture_output=True, text=True)
    if "index.lock': File exists" not in got.stderr: break
    time.sleep(0.05)
  if got.returncode and ok: raise RuntimeError(f"git {' '.join(map(str, words))}: {got.stderr}")
  return (got.stdout if ok else got.stdout + got.stderr).rstrip("\n")

def laid(box, plant):
  """A copy of this repository in which others are at work: one file is half written, one is staged, one is new. It gives the copy, a tree of a branch, what is open, and how one lands there."""
  main, work = box / "furb-v2", box / "work"
  (box / "bin").mkdir(parents=True)
  (box / "bin/cargo").write_text(CARGO); (box / "bin/cargo").chmod(0o755)
  if sys.platform != "darwin": (box / "bin/cp").write_text(CP); (box / "bin/cp").chmod(0o755)
  small(main)
  for name in ("land", "all", "parts"):
    if plant: (main / f"xtask/check/{name}.py").write_text((main / f"xtask/check/{name}.py").read_text().replace(plant[1], plant[2]))
  for n in range(OWNERS): (main / f"kits/owner{n}").mkdir(); (main / f"kits/owner{n}/agent.py").write_text("# 0\n")
  (main / "xtask/check/lives.py").write_text(""); (main / "xtask/check/judged.py").write_text(JUDGED)  # its programs open no window
  git("add", "-A", at=main); git("commit", "-qm", "test: The landing of this tree", at=main)
  git("clone", "-q", "--bare", "--shared", main, box / "origin", at=TMP); git("remote", "add", "origin", f"file://{box / 'origin'}", at=main)
  git("worktree", "add", "-q", "-b", "work", work, at=main); (main / "target").mkdir()

  def land(*words, at=main):
    got = subprocess.run([sys.executable, "-B", main / "xtask/check/land.py", *words], cwd=at, capture_output=True, text=True, env={**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}"})
    return got.returncode, got.stdout + got.stderr

  (main / "crates/furb-agent/text/engine.py").write_text("def half(\n"); (main / "kits/rex/agent.py").write_text("# staged\n"); (main / "kits/rex/new.py").write_text("# new\n"); git("add", "kits/rex/agent.py", at=main)
  return main, work, git("status", "--porcelain", at=main), land

def race(box, plant=None):
  """What is wrong when all owners land at once while another git takes the index. A planted fault meets it in four landings, since that git holds the index nearly all the time then."""
  main, _, open_, land = laid(box, plant)
  over, start = threading.Event(), git("rev-parse", "main", at=main)
  owners, times, held, free = (2, 2, 0.5, 0.05) if plant else (OWNERS, TIMES, 0.15, 0.15)

  def holds():
    lock = main / ".git/index.lock"
    while not over.is_set():
      try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
      except FileExistsError: time.sleep(0.01); continue
      time.sleep(held); lock.unlink(); time.sleep(free)

  def owner(n):
    for time_ in range(1, times + 1):
      (main / f"kits/owner{n}/agent.py").write_text(f"# {time_}\n")
      code, said = land(f"feat: {n}.{time_}", f"owner{n}", at=main / "kits")
      if code: return f"{n}.{time_} did not land: {said[-400:]}"
  other = threading.Thread(target=holds); other.start()
  try:
    with ThreadPoolExecutor(owners) as pool: bad = [*filter(None, pool.map(owner, range(owners)))]
  finally: over.set(); other.join()
  if bad: return bad[0]
  rows = [part.split("\n", 1) for part in git("log", "--format=%x00%s", "--name-only", f"{start}..main", at=main).split("\0")[1:]]
  for title, names in rows:
    if names.split() != [f"kits/owner{title.split()[1].split('.')[0]}/agent.py"]: return f"{title} holds more than its path: {names.split()}"
  if len(rows) != owners * times: return f"{len(rows)} commits of {owners * times} stand"
  if (now := git("status", "--porcelain", at=main)) != open_: return f"open were {open_}, and are {now}"
  if git("rev-parse", "main", at=box / "origin") != git("rev-parse", "main", at=main): return "origin has another main"
  if (main / "crates/furb-agent/text/engine.py").read_text() != "def half(\n": return "the open edit of another is gone"

def words(box, plant=None):
  """What is wrong with what is refused: a commit by hand, but for one in a copy, a build that fails, a path outside, and a branch that meets an open edit."""
  main, work, _, land = laid(box, plant)
  hooks = dict(re.findall(r'(?s)\n(GUARD|HOOK) = """(.*?)"""', (main / "xtask/check/all.py").read_text()))
  def hooked(at, name, text):
    (at / ".git/hooks").mkdir(exist_ok=True); (at / f".git/hooks/{name}").write_text(text); (at / f".git/hooks/{name}").chmod(0o755)
  hooked(main, "pre-commit", hooks["GUARD"])
  stands = git("rev-parse", "main", at=main)
  if "by hand" not in git("commit", "-m", "a word", "--", "kits/rex/agent.py", at=main, ok=False) or git("rev-parse", "main", at=main) != stands: return "a commit by hand moved main"
  copy = box / "copy"
  git("clone", "-q", "--shared", main, copy, at=TMP); hooked(copy, "pre-commit", hooks["GUARD"]); hooked(copy, "post-commit", hooks["HOOK"])
  (copy / "xtask/check/commit.py").write_text("open('called', 'w')\n")
  said = git("commit", "-qam", "wip", at=copy, ok=False)
  if git("log", "-1", "--format=%s", at=copy) != "wip": return f"a copy for a try refuses a commit: {said}"
  if (copy / "called").exists(): return "a commit in a copy for a try waits for the checks"

  built = "crates/furb-agent/interpreter/kernel.py"; (main / built).write_text("BROKEN\n")
  code, said = land("feat: One that does not build", built)
  if not code or git("rev-parse", "main", at=main) != stands or f" M {built}" not in git("status", "--porcelain", at=main): return f"one that does not build ended with {code} and moved something: {said}"
  git("checkout", "--", built, at=main)
  (main / "kits/web/agent.py").write_text("<<<<<<< HEAD\none = 1\n=======\none = 2\n>>>>>>> other\n")
  code, said = land("feat: One that was merged in haste", "kits/web")
  if not code or "kits/web/agent.py (>>>>>>> other)" not in said or git("rev-parse", "main", at=main) != stands: return f"the marks of a conflict give {code}: {said}"
  code, said = land("feat: From another folder", "kits/web", at=work)
  if not code or "is no path below" not in said: return f"a path outside gives {code}: {said}"
  (work / "crates/furb-agent/text/engine.py").write_text("# whole\n"); git("commit", "-qam", "feat: Of a branch", at=work)
  code, said = land("work")
  if not code or "hold edits that did not land yet" not in said or "crates/furb-agent/text/engine.py" not in said: return f"that a branch meets an open edit is not told: {said}"
  if (main / "crates/furb-agent/text/engine.py").read_text() != "def half(\n": return "the open edit of another is gone"

def drafted(box, plant=None):
  """What is wrong with a landing from a folder of drafts, once main went on in the same file and another has a line open there."""
  main, _, _, land = laid(box, plant)
  file, own = main / "kits/owner0/agent.py", box / "draft/kits/owner0/agent.py"
  rows = lambda **new: "".join(f"{new.get(f'n{n}', n)}\n" for n in range(1, 13))
  lands = lambda title: land(title, "--over", str(box / "draft"))
  def moves(text): file.write_text(text); return land("feat: Some lines", "kits/owner0")
  if (got := moves(rows()))[0]: return f"the lines did not land: {got[1]}"
  own.parent.mkdir(parents=True); own.write_text(rows(n2="draft"))
  if (got := moves(rows(n5="landed")))[0]: return f"the lines did not land: {got[1]}"
  file.write_text(rows(n5="landed", n11="open"))
  code, said = lands("feat: A draft")
  if code: return f"a draft did not land: {said[-400:]}"
  if (got := git("show", "main:kits/owner0/agent.py", at=main).split()) != rows(n2="draft", n5="landed").split(): return f"a draft takes back what landed: {got}"
  if (got := file.read_text()) != rows(n2="draft", n5="landed", n11="open"): return f"a draft takes the open line of another: {got.split()}"
  stands = git("rev-parse", "main", at=main)
  for text, law in (rows(n2="draft", n5="landed", n11="mine"), "open edits at the same lines"), (rows(n5="other"), "main changed the same lines"):
    own.write_text(text); code, said = lands("feat: The same lines")
    if not code or law not in said or git("rev-parse", "main", at=main) != stands or "open" not in file.read_text(): return f"a draft at the same lines gives {code}: {said}"

def overs(box, plant=None):
  """What is wrong when a text is written over an older one: it takes out what landed, so it is refused until its title names that commit."""
  main, _, _, land = laid(box, plant)
  file = main / "kits/owner1/agent.py"
  older, newer = "def one(): return 'the first'\n", "def one(): return 'the second'\ndef two(): return 'one more'\n"
  for text in older, newer:
    file.write_text(text)
    if (got := land("feat: Two texts", "kits/owner1"))[0]: return f"the texts did not land: {got[1]}"
  brought = git("rev-parse", "--short", "main", at=main); file.write_text(older + "def mine(): return 'my own'\n")
  code, said = land("fix: Something else", "kits/owner1")
  if not code or brought not in said or git("rev-parse", "--short", "main", at=main) != brought: return f"a landing over an older text gives {code}: {said}"
  code, said = land(f"revert: {brought} was wrong", "kits/owner1")
  if code: return f"who names what he takes back is refused: {said}"
  other, (head, line, tail) = main / "kits/owner2/agent.py", ("# the head\n", "# one line of another, which replaced nothing\n", "# the tail\n")
  for text in head + tail, head + line + tail:
    other.write_text(text)
    if (got := land("feat: A line more", "kits/owner2"))[0]: return f"the line did not land: {got[1]}"
  for title, text in ("fix: A copy from before that line", head + tail + "# mine\n"), ("fix: A copy from before it went", head + line + tail + "# mine\n"):
    brought = git("rev-parse", "--short", "main", at=main); other.write_text(text)
    code, said = land(title, "kits/owner2")
    if not code or brought not in said or git("rev-parse", "--short", "main", at=main) != brought: return f"a copy that undoes one line of another gives {code}: {said}"
    if (got := land(f"revert: {brought} was wrong", "kits/owner2"))[0]: return f"who names what he takes back is refused: {got[1]}"

def beside(box, plant=None):
  """What is wrong when a change of the window and of a kit lands while another landing still builds: it is with who uses furb before that build ends, and that one then brings both."""
  main, _, _, land = laid(box, plant)
  view, kit, built, ready = "crates/furb-window/widgets/seen.py", "kits/owner2/agent.py", "crates/furb-agent/interpreter/kernel.py", main / "target/ready"
  (main / built).write_text("# 1\n")
  if (got := land("feat: The first build", built))[0]: return f"the first build did not land: {got[1]}"
  (main / built).write_text("# SLOW\n")
  with ThreadPoolExecutor(1) as pool:
    builds = pool.submit(land, "feat: A slow build", built)
    try:
      late = time.monotonic() + 20
      while not (main / ".git/land.lock").exists() or not [*(main / ".git/line").glob("*.json")]:
        if time.monotonic() > late: return "the slow build did not begin"
        time.sleep(0.05)
      for one in (view, kit): (main / one).write_text(text := "# seen\n")
      quick = subprocess.Popen([sys.executable, "-B", main / "xtask/check/land.py", "fix: A view", view, kit], cwd=main, env={**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}"}, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
      try: said = quick.communicate(timeout=70)[0]
      except subprocess.TimeoutExpired: quick.kill(); return "a change of the window waits for the build of another"
      if quick.returncode: return f"a change of the window did not land beside a build: {said}"
      if any((ready / one).read_text() != text for one in (view, kit)): return f"who uses furb has not the change of the window: {said}"
      if builds.done(): return f"the slow build did not wait: {builds.result()}"
    finally: (box / "go").write_text("")
    code, said = builds.result()
  if code: return f"the build did not land on a main that text had moved: {said}"
  if (ready / view).read_text() != text or (ready / built).read_text() != "# SLOW\n": return "the build that ended later took the change of the window away"
  if git("log", "-2", "--format=%s", at=main).splitlines() != ["feat: A slow build", "fix: A view"]: return f"main holds {git('log', '-3', '--format=%s', at=main)}"
  (main / view).write_text("# slow\n"); last = ready.resolve(); code, said = land("fix: A slow view", view)
  if ready.resolve() != last or code != 1: return f"who uses furb gets a window that is slower: {code}: {said}"

def walls(box, plant=None):
  """What is wrong when a landing brings Rust: above the wall it is refused unless it takes out as many lines as it adds, and documentation and tests count for none."""
  main, _, _, land = laid(box, plant)
  count, rust = main / "xtask/check/lines.py", main / "crates/furb-wall/src/lib.rs"
  whole = count.read_text(); rust.parent.mkdir(parents=True)
  def wall(n, held=1, kind="Rust"): count.write_text(re.sub(rf'(?m)^(HELD = .*"{kind}": )[\d_]+', rf"\g<1>{held}", re.sub(rf'(?m)^(ALLOWED = .*"{kind}": )[\d_]+', rf"\g<1>{n}", whole)))
  wall(1); rust.write_text("fn a() {}\n" * 4); stands = git("rev-parse", "main", at=main)
  code, said = land("feat: Four lines", "crates/furb-wall")
  if not code or "adds 4 lines of Rust" not in said or git("rev-parse", "main", at=main) != stands: return f"four lines above the wall gave {code}: {said}"
  full = int(re.search(r"then main holds ([\d,]+)", said)[1].replace(",", ""))
  wall(1, full - 1); code, said = land("feat: Four lines", "crates/furb-wall")
  if not code or "3 stood free" not in said: return f"four lines where three stood free gave {code}: {said}"
  wall(1, full); code, said = land("feat: Four lines", "crates/furb-wall")
  if code: return f"four lines where a cut had made room gave {code}: {said}"
  rust.write_text("fn a() {}\n" * 8)
  wall(12_000); code, said = land("feat: Four more", "crates/furb-wall")
  if code: return f"four lines below the wall gave {code}: {said}"
  wall(1); rust.write_text("//! What it is.\n" * 9 + "fn b() {}\n" * 4 + "#[cfg(test)]\nmod tests {\n  fn c() {}\n}\n")
  code, said = land("fix: As many lines as go", "crates/furb-wall")
  if code: return f"as many lines as go, with a test and words, gave {code}: {said}"
  wall(1, 1); code, said = land("chore: Set too low", "xtask/check/lines.py")
  if code: return f"a landing that lowers what main may hold gave {code}: {said}"
  stands = int(re.search(r'"Rust": ([\d_]+)', subprocess.run([sys.executable, count], capture_output=True, text=True).stdout)[1].replace("_", ""))
  wall(1, stands); code, said = land("fix: What main holds", "xtask/check/lines.py")
  if code: return f"a wall that was set below what main holds stays there, {code}: {said}"
  wall(1, kind="Python"); text = main / "crates/furb-wall/a.py"; text.write_text("# one\n"); rust.unlink()
  code, said = land("refactor: From Rust to Python", "crates/furb-wall")
  if not code or "adds 1 lines of Python" not in said: return f"what goes from one language into the other gave {code}: {said}"
  wall(1, 10 ** 6); code, said = land("feat: More room", "xtask/check/lines.py")
  if not code or "only falls" not in said: return f"a landing that raises what main may hold gave {code}: {said}"

def rounds(box, plant=None):
  """What is wrong with a round on main: a fault is told once a play of it alone shows it again, with what changed since it held, and one that was stopped is none."""
  main, _, _, land = laid(box, plant)
  said = box / "said"; said.mkdir()
  (box / "bin/cargo").write_text(f'#!/bin/sh\ncat "{said}/$3"\n! grep -q ": fails" "{said}/$3"\n')
  def says(name, text): (said / name).write_text(text)
  says("--next", "one: holds (1 s)\ntwo-1: holds (1 s)\n")
  code, text = land("--after")
  if code: return f"a round that holds gave {code}: {text}"
  (main / "kits/web/agent.py").write_text("# 1\n"); git("commit", "-qm", "feat: One more", "--", "kits/web/agent.py", at=main)
  says("--next", "one: fails (1 s)\n  FAULT it\ntwo-1: fails (1 s)\nthree: fails, stopped (60 s)\n")
  code, text = land("--after")
  if code or "once more" in text: return f"a fault is told before a second play: {code}: {text}"
  says("one", "one: fails (1 s)\n  FAULT it\n"); says("two-1", "two-1: holds (1 s)\n"); says("three", "three: fails, stopped (60 s)\n")
  plays = [land("--after") for _ in range(3)]
  text = "\n".join(text for _, text in plays)
  if "three, once more" in text: return f"one that was stopped is played again at once: {text}"
  if not re.search(r"one, once more by itself: fails again\. Since \w+, where it held, these changed: .*kits/web", text) or sum(bool(code) for code, _ in plays) != 1: return f"a fault that stays is not told with what changed: {text}"
  if "two-1, once more by itself: holds, so chance" not in text: return f"what chance broke is not told as such: {text}"
  for one in (main / ".git/xtask").glob("*.doubt"): one.unlink()
  says("--next", "failed before on the same files: one four\n"); says("four", "four: holds (1 s)\n")
  code, text = land("--after")
  if code or "still red since" not in text: return f"a fault that stands goes without a word: {code}: {text}"
  (main / "kits/web/agent.py").write_text("# 2\n"); git("commit", "-qm", "fix: Four", "--", "kits/web/agent.py", at=main)
  text = land("--after")[1]
  if "four, once more by itself: holds, so what landed since" not in text: return f"a fault that another tree found is not played again, or its repair is called chance: {text}"

PLANTS = [  # what stands there, what takes its place, the law that must see it, and the part that holds this law
  ("a landing takes what others have open", "parts.put(names, ROOT", 'parts.put(["."], ROOT', "holds more than its path", race),
  ("another git stops a landing", "range(600)", "range(1)", "did not land", race),
  ("the folder keeps the index of before", "if mine: must(", "if False: must(", "did not land", race),
  ("an open edit is found after the build alone", "& open_:", "& set():", "is not told", words),
  ("a commit by hand moves main", '!= main ] ||', '!= none ] ||', "by hand", words),
  ("a copy for a try is held as main is", 'in *:*) [', 'in *) [', "refuses a commit", words),
  ("a copy for a try plays the checks at each commit", 'in *:*) ;; *) exit 0', 'in *) ;; no) exit 0', "waits for the checks", words),
  ("a fault is told at its first play", "elif not doubts:", "elif False:", "before a second play", rounds),
  ("a check that was stopped is a doubt", "if not stopped: (state", "if True: (state", "was stopped is played again", rounds),
  ("a fault does not say since when it stands", "last.write_text(now)", "pass", "with what changed", rounds),
  ("a fault that another tree found is passed over", 'if not (state / f"{name}.red").exists()]', "if False]", "another tree found", rounds),
  ("a fault that stands goes unsaid", 'for red in sorted(state.glob("*.red"))', "for red in []", "without a word", rounds),
  ("what a landing mended is called chance", "if first == now else", "if True else", "called chance", rounds),
  ("a draft is older than main", "base = min(reversed(bases)", "base = now or min(reversed(bases)", "takes back what landed", drafted),
  ("a draft lies over open lines", 'parts.merged(stands, olds[name] or b"", lands[name])', "lands[name]", "takes the open line", drafted),
  ("a text from before takes back what landed", "and went and went <= new", "and not went and went <= new", "over an older text", overs),
  ("an older copy takes one line of another out", "if large and all(", "if False and all(", "undoes one line of another", overs),
  ("nobody may take a commit back", "if old not in said.result()]", "]", "names what he takes back", overs),
  ("the marks of a conflict land", 'elif re.match(r"\\+(<{7}|>{7}) ", row)', "elif False", "marks of a conflict", words),
  ("Rust grows above the wall", "if free < 0", "if free < -10 ** 9", "above the wall gave", walls),
  ("a wall that was set too low stays", "for kind in rises if new[kind] > stands[kind]]", "for kind in rises]", "stays there", walls),
  ("Rust below the wall is refused", "if free < 0", "if free < 10 ** 6", "had made room gave", walls),
  ("a cut gives no room to others", "if free < 0", "if whole[kind] > lines.ALLOWED[kind]", "had made room gave", walls),
  ("Python has no wall", '"crates/*.rs", "crates/*.py")', '"crates/*.rs")', "from one language into the other", walls),
  ("what main may hold rises", "if new[kind] > stands[kind]", "if new[kind] < 0", "that raises what main", walls),
  ("who takes out as many lines is refused", "if sum(files.values()) > 0}", "if files}", "as go, with a test", walls),
  ("a change of the window stands in the line of the builds", 'lane = "text" if all(', 'lane = "land" if all(', "waits for the build", beside),
  ("a window is given to all before it was looked at", 'fault = looks(tell) if looks else ""', 'stand(at, ready); fault = looks(tell) if looks else ""', "a window that is slower", beside),
  ("a build lands on the main from which it began", 'if must("git", "rev-parse", "main") != base:', "if False:", "that text had moved", beside),
  ("a path of another folder is taken", '[0] in ("..", ".")', '[0] in ("none",)', "outside", words),
]

def main():
  base = goes(TMP / f"furb-bypath/{os.getpid()}"); sweep(base.parent)
  try:
    parts = [part for part in (race, words, drafted, overs, beside, walls, rounds) if part.__name__ in sys.argv[1:] or not sys.argv[1:]]
    plants = [plant for plant in PLANTS if plant[4] in parts]
    plays = [*((part, None) for part in parts), *((plant[4], plant) for plant in plants)]
    with ThreadPoolExecutor() as pool: said = [*pool.map(lambda n: plays[n][0](base / str(n), plays[n][1]), range(len(plays)))]
  finally: shutil.rmtree(base, ignore_errors=True)
  text, seen = "".join((ROOT / f"xtask/check/{name}.py").read_text() for name in ("land", "all", "parts")), said[len(parts):]
  faults = [f"FAULT {one}" for one in said[:len(parts)] if one] + [f"FAULT not seen: {name}: {saw}" for (name, old, _, law, _), saw in zip(plants, seen) if law not in (saw or "") or text.count(old) != 1]
  print(*faults, *(f"seen: {name}: {saw}".replace("\n", " ")[:200] for (name, *_), saw in zip(plants, seen) if saw), f"{OWNERS} owners landed {OWNERS * TIMES} times from one folder, {len(plants)} planted faults: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
