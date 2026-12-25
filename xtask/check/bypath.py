"""bypath: can eight owners land from one folder at once, each with his own paths and nothing of the others?

  xtask/check/bypath.py [PART]..  race, killed, words, laws, drafted, overs, beside or walls

It plays in a copy of this repository whose build is a program that fails on the word BROKEN. The others hold a file half written, one staged and a new one, and another git takes
the index of the folder again and again. Each planted fault is one in land.py or in the hook, and a law of the same run must see it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.bypath]
# when = "after"
# reads = ["xtask/check/land.py", "xtask/check/parts.py", "xtask/check/lines.py", "xtask/check/kills.py", "xtask/check/all.py"]
# ///
import ast, itertools, os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
import lines
from kills import ROOT, TMP, goes, sweep
from placed import CP, begins, edits, ended, small

OWNERS, TIMES = 8, 3
JUDGED = 'import pathlib, sys\nview = pathlib.Path(sys.argv[1]).parent / "crates/furb-client/widgets/seen.py"\nsys.exit(3 if view.exists() and "slow" in view.read_text() else 0)\n'
CARGO = """#!/bin/sh
echo "$*" >> "$0.count"
grep -q SLOW crates/furb-agent/interpreter/renew.py && touch "$(dirname "$0")/../slow" && while [ ! -e "$(dirname "$0")/../go" ]; do sleep 0.1; done
grep -q BROKEN crates/furb-agent/interpreter/renew.py && { echo "it is BROKEN"; exit 1; }
mkdir -p target/release; printf '#!/bin/sh\\nexit 0\\n' > target/release/furb; chmod +x target/release/furb
"""

def git(*words, at, ok=True, **env):
  for _ in range(300):
    got = subprocess.run(["git", *words], cwd=at, capture_output=True, text=True, env={**os.environ, **env})
    if "index.lock': File exists" not in got.stderr: break
    time.sleep(0.05)
  if got.returncode and ok: raise RuntimeError(f"git {' '.join(map(str, words))}: {got.stderr}")
  return (got.stdout if ok else got.stdout + got.stderr).rstrip("\n")

def laid(box, plant):
  """A copy of this repository in which others are at work: one file is half written, one is staged, one is new. It gives the copy, a clone of its origin, what is open, and how one lands there."""
  main, work = box / "furb-v2", box / "work"
  (box / "bin").mkdir(parents=True)
  (box / "bin/cargo").write_text(CARGO); (box / "bin/cargo").chmod(0o755)
  if sys.platform != "darwin": (box / "bin/cp").write_text(CP); (box / "bin/cp").chmod(0o755)
  small(main)
  for name in ("land", "all", "parts"):
    if plant: (main / f"xtask/check/{name}.py").write_text((main / f"xtask/check/{name}.py").read_text().replace(plant[1], plant[2]))
  for n in range(OWNERS): (main / f"kits/owner{n}").mkdir(); (main / f"kits/owner{n}/agent.py").write_text("# 0\n")
  (main / "xtask/check/lives.py").write_text(""); (main / "xtask/check/kit.py").write_text(""); (main / "xtask/check/judged.py").write_text(JUDGED)  # its programs open no window
  git("add", "-A", at=main); git("commit", "-qm", "test: The landing of this tree", at=main)
  git("clone", "-q", "--bare", "--shared", main, box / "origin", at=TMP); git("remote", "add", "origin", f"file://{box / 'origin'}", at=main)
  git("clone", "-q", "-b", "main", box / "origin", work, at=TMP); (main / "target").mkdir()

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
  rows = [part.split("\n", 1) for part in git("log", "--format=%x00%s", "--name-only", f"{start}..main", at=main).split("\0")[1:]]
  for title, names in rows:
    if names.split() != [f"kits/owner{title.split()[1].split('.')[0]}/agent.py"]: return f"{title} holds more than its path: {names.split()}"
  if bad: return bad[0]
  if len(rows) != owners * times: return f"{len(rows)} commits of {owners * times} stand"
  if (now := git("status", "--porcelain", at=main)) != open_: return f"open were {open_}, and are {now}"
  if git("rev-parse", "main", at=box / "origin") != git("rev-parse", "main", at=main): return "origin has another main"
  if (main / "crates/furb-agent/text/engine.py").read_text() != "def half(\n": return "the open edit of another is gone"

def killed(box, plant=None):
  """What is wrong when a git was killed while it held the index: its lock goes, and that of one that lives stays."""
  main, _, _, land = laid(box, plant); lock = main / ".git/index.lock"
  lives = open(lock, "w"); os.utime(lock, (time.time() - 999,) * 2)
  said = subprocess.run([sys.executable, "-B", "-c", "import land; land.freed()"], cwd=main / "xtask/check", env={**os.environ, "PYTHONPATH": str(main / "xtask/check")}, capture_output=True, text=True).stderr
  if said or not lock.exists(): return f"the lock of a git that lives was taken away. {said}"
  lives.close(); (main / "kits/web/agent.py").write_text("# killed\n")
  code, said = land("fix: One line", "kits/web")
  if code or lock.exists() or "took away" not in said: return f"behind the lock of a killed git a landing gave {code}: {said[-600:]}"
  hook = box / "origin/hooks/pre-receive"; hook.parent.mkdir(exist_ok=True); hook.write_text("#!/bin/sh\n[ -e refused ] || { : > refused; exit 1; }\n"); hook.chmod(0o755)
  (main / "kits/web/agent.py").write_text("# refused once\n"); code, said = land("fix: Another line", "kits/web")
  if code or not (box / "origin/refused").exists() or git("rev-parse", "main", at=box / "origin") != git("rev-parse", "main", at=main): return f"a push that origin refused for a moment is given up: {code}: {said[-600:]}"

def words(box, plant=None):
  """What is wrong with what is refused: a commit by hand, but for one in a copy, a build that fails, a path outside, and what origin has that meets an open edit."""
  main, work, _, land = laid(box, plant)
  hooks = {name: ast.literal_eval(f'"""{text}"""') for name, text in re.findall(r'(?s)\n(GUARD|HOOK|REFS) = """(.*?)"""', (main / "xtask/check/all.py").read_text())}
  def hooked(at, name, text):
    (at / ".git/hooks").mkdir(exist_ok=True); (at / f".git/hooks/{name}").write_text(text); (at / f".git/hooks/{name}").chmod(0o755)
  hooked(main, "pre-commit", hooks["GUARD"]); hooked(main, "reference-transaction", hooks["REFS"])
  if "no branch begins here" not in (said := git("branch", "side", at=main, ok=False)) or git("branch", "--format=%(refname:short)", at=main) != "main": return f"a branch began beside main: {said}"
  stands = git("rev-parse", "main", at=main)
  if "by hand" not in git("commit", "-m", "a word", "--", "kits/rex/agent.py", at=main, ok=False) or git("rev-parse", "main", at=main) != stands: return "a commit by hand moved main"
  copy = box / "copy"
  git("clone", "-q", "--shared", main, copy, at=TMP); hooked(copy, "pre-commit", hooks["GUARD"]); hooked(copy, "post-commit", hooks["HOOK"])
  (copy / "xtask/check/commit.py").write_text("open('called', 'w')\n")
  said = git("commit", "-qam", "wip", at=copy, ok=False)
  if git("log", "-1", "--format=%s", at=copy) != "wip": return f"a copy for a try refuses a commit: {said}"
  if (copy / "called").exists(): return "a commit in a copy for a try waits for the checks"

  built = "crates/furb-agent/interpreter/renew.py"; (main / built).write_text("BROKEN\n")
  code, said = land("feat: One that does not build", built)
  if not code or git("rev-parse", "main", at=main) != stands or f" M {built}" not in git("status", "--porcelain", at=main): return f"one that does not build ended with {code} and moved something: {said}"
  git("checkout", "--", built, at=main)
  for title in "')[1]\nprint(await lands(title, paths))", "feat: One word" + " and one more" * 24:
    code, said = land(title, "kits/web")
    if not code or "this is no title" not in said: return f"a piece of a program as a title gives {code}: {said}"
  (main / "kits/web/agent.py").write_text("<<<<<<< HEAD\none = 1\n=======\none = 2\n>>>>>>> other\n")
  code, said = land("feat: One that was merged in haste", "kits/web")
  if not code or "kits/web/agent.py (>>>>>>> other)" not in said or git("rev-parse", "main", at=main) != stands: return f"the marks of a conflict give {code}: {said}"
  code, said = land("feat: From another folder", "kits/web", at=work)
  if not code or "is no path below" not in said: return f"a path outside gives {code}: {said}"
  (work / "crates/furb-agent/text/engine.py").write_text("# whole\n"); git("commit", "-qam", "feat: Of origin", at=work); git("push", "-q", "origin", "main", at=work)
  code, said = land("origin/main")
  if not code or "hold edits that did not land yet" not in said or "crates/furb-agent/text/engine.py" not in said: return f"that what origin has meets an open edit is not told: {said}"
  if (main / "crates/furb-agent/text/engine.py").read_text() != "def half(\n": return "the open edit of another is gone"

def laws(box, plant=None):
  """What is wrong with a landing that takes a line away on which a law of lessons.toml rests."""
  main, _, _, land = laid(box, plant)
  list_ = main / "xtask/check/lessons.toml"; law = '[[mistake]]\nheld = [{ law = "It counts to one.", at = "kits/web", line = "%s" }]\n'
  (main / "kits/web/agent.py").write_text("one = 1\ntwo = 2\n"); list_.write_text(law % "one = 1")
  if (got := land("feat: A law on a line", "kits/web", "xtask/check/lessons.toml"))[0]: return f"a law and its line give {got}"
  stands = git("rev-parse", "main", at=main); (main / "kits/web/agent.py").write_text("first = 1\ntwo = 2\n")
  code, said = land("feat: The line has another name", "kits/web")
  if not code or "'one = 1' in kits/web (It counts to one.)" not in said or git("rev-parse", "main", at=main) != stands: return f"the line of a law goes away and gives {code}: {said}"
  list_.write_text(law % "first = 1")
  if (got := land("feat: The line and its law", "kits/web", "xtask/check/lessons.toml"))[0]: return f"a line that goes away with its law gives {got}"
  stands = git("rev-parse", "main", at=main); list_.write_text(law % "first = 1" + law % "first <= 1")
  code, said = land("feat: A law on no line", "xtask/check/lessons.toml")
  if not code or "'first <= 1' in kits/web" not in said or git("rev-parse", "main", at=main) != stands: return f"a law that quotes no line of main gives {code}: {said}"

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
  main = laid(box, plant)[0]; edits(main, ("EACH = 1800 ", "EACH = 0 "))
  land = lambda *words: ended(main, begins(box, main, *words))  # with the trial that follows it
  view, kit, built, ready = "crates/furb-client/widgets/seen.py", "kits/owner2/agent.py", "crates/furb-agent/interpreter/renew.py", main / "target/ready"
  (main / built).write_text("# first\n")  # no text here grows, or the bound of the kernel refuses it
  if (got := land("feat: The first build", built))[0]: return f"the first build did not land: {got[1]}"
  shutil.rmtree(box / ".tmp/furbs")  # an hour later nobody has the program of before any more
  (main / built).write_text("# SLOW\n")
  with ThreadPoolExecutor(1) as pool:
    builds = pool.submit(land, "feat: A slow build", built)
    try:
      late = time.monotonic() + 20
      while not (box / "slow").exists():
        if time.monotonic() > late: return "the slow build did not begin"
        time.sleep(0.05)
      for one in (view, kit): (main / one).write_text(text := "# seen\n")
      count = box / "bin/cargo.count"; asked = count.read_text()
      code, said = ended(main, begins(box, main, "fix: A view", view, kit), 70)
      if code: return f"a change of the window waits for the build of another, or ended with {code}: {said}"
      if count.read_text() != asked: return "a change of the window waits for the build of a program that stands"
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
  whole, fresh = count.read_text(), itertools.count(); rust.parent.mkdir(parents=True)
  def wall(n, kind="Rust"): count.write_text(re.sub(rf'(?m)^(ALLOWED = .*"{kind}": )[\d_]+', rf"\g<1>{n}", whole))
  def holds(n): rust.write_text("".join(f"fn a{next(fresh)}() {{}}\n" for _ in range(n)))  # new ones each time, since a line that comes back as it was is one that a landing took out by mistake
  holds(4); git("add", rust, at=main); git("commit", "-qm", "feat: Four lines", "--", rust, at=main)
  high = lines.held("main", main)["Rust"]
  wall(high); holds(8); stands = git("rev-parse", "main", at=main); code, said = land("feat: Eight lines", "crates/furb-wall")
  if not code or "adds 4 lines of Rust" not in said or "0 stood free" not in said or git("rev-parse", "main", at=main) != stands: return f"four lines above the wall gave {code}: {said}"
  holds(1); code, said = land("chore: A cut", "crates/furb-wall")
  if code: return f"a cut gave {code}: {said}"
  holds(3); code, said = land("feat: Two lines", "crates/furb-wall")
  if code: return f"two lines where a cut had made room gave {code}: {said}"
  holds(6); code, said = land("feat: Three lines", "crates/furb-wall")
  if not code or "1 stood free" not in said: return f"three lines where one stood free gave {code}: {said}"
  wall(1); holds(4); code, said = land("feat: What stood a moment ago", "crates/furb-wall")
  if not code or "adds 1 lines of Rust" not in said: return f"a line that a cut had just taken out, above the wall, gave {code}: {said}"
  rust.write_text("//! What it is.\n" * 9 + "fn b() {}\n" * 3 + "#[cfg(test)]\nmod tests {\n  fn c() {}\n}\n")
  code, said = land("fix: As many lines as go", "crates/furb-wall")
  if code: return f"as many lines as go, with a test and words, gave {code}: {said}"
  wall(1, "Python"); text = main / "crates/furb-wall/a.py"; text.write_text("# one\n"); rust.unlink()
  code, said = land("refactor: From Rust to Python", "crates/furb-wall")
  if not code or "adds 1 lines of Python" not in said: return f"what goes from one language into the other gave {code}: {said}"

PLANTS = [  # what stands there, what takes its place, the law that must see it, and the part that holds this law
  ("a landing takes what others have open", "parts.put(names, ROOT", 'parts.put(["."], ROOT', "holds more than its path", race),
  ("another git stops a landing", "began > 60: break", "began > 0: break", "did not land", race),
  ("a push that met another one is not tried again", "for again in range(3):  # two landings", "for again in range(1):  # two landings", "refused for a moment", killed),
  ("the lock of a killed git holds up all", "freed(); time.sleep(0.1)", "time.sleep(0.1)", "behind the lock of a killed git", killed),
  ("the lock of a git that lives is taken away", 'and not subprocess.run(["lsof"', 'and "" != subprocess.run(["lsof"', "of a git that lives", killed),
  ("the folder keeps the index of before", 'must("git", "reset", "-q", "--no-refresh", now', 'must("git", "rev-parse", now', "open were", race),
  ("an open edit is met with no word", 'if code: sys.exit(f"nothing moved: these files', 'if []: sys.exit(f"nothing moved: these files', "is not told", words),
  ("a branch begins", '"refs/heads/main "*|', '"refs/heads/"*|', "a branch began", words),
  ("a commit by hand moves main", '!= main ] ||', '!= none ] ||', "by hand", words),
  ("a copy for a try is held as main is", 'in *:*) [', 'in *) [', "refuses a commit", words),
  ("a copy for a try plays the checks at each commit", 'in *:*) ;; *) exit 0', 'in *) ;; no) exit 0', "waits for the checks", words),
  ("a draft is older than main", "base = min(reversed(bases)", "base = now or min(reversed(bases)", "takes back what landed", drafted),
  ("a draft lies over open lines", 'parts.merged(stands, old or b"", lands)', "lands", "takes the open line", drafted),
  ("a text from before takes back what landed", "and went and went <= new", "and not went and went <= new", "over an older text", overs),
  ("an older copy takes one line of another out", "if large and all(", "if False and all(", "undoes one line of another", overs),
  ("nobody may take a commit back", "if old not in said.result()]", "]", "names what he takes back", overs),
  ("a piece of a program is a title", 'if not re.match(r"[', 'if [] and not re.match(r"[', "as a title gives", words),
  ("the marks of a conflict land", 'elif re.match(r"\\+(<{7}|>{7}) ", row)', "elif False", "marks of a conflict", words),
  ("a law loses its line", 'if (law["line"] in gone or', "if (False or", "the line of a law goes away", laws),
  ("a law begins with a line that stands nowhere", ' or (law["at"], law["line"]) not in known)', ")", "a law that quotes no line", laws),
  ("Rust grows above the wall", "if free < 0", "if free < -10 ** 9", "above the wall gave", walls),
  ("Rust below the wall is refused", "if free < 0", "if free < 10 ** 6", "had made room gave", walls),
  ("Python has no wall", '"crates/*.rs", "crates/*.py")', '"crates/*.rs")', "from one language into the other", walls),
  ("a change of the window waits for each build", 'program, fault = (last / "furb", "") if same', 'program, fault = (last / "furb", "") if []', "waits for the build of a program", beside),
  ("a window is given to all before it was looked at", 'fault = looked(at, last, said.append)', 'stand(at, ready); fault = looked(at, last, said.append)', "a window that is slower", beside),
  ("a build lands on the main from which it began", 'if not brings and on == made(', 'if not brings or on == made(', "that text had moved", beside),
  ("a path of another folder is taken", '[0] in ("..", ".")', '[0] in ("none",)', "outside", words),
]

def main():
  base = goes(TMP / f"furb-bypath/{os.getpid()}"); sweep(base.parent)
  try:
    parts = [part for part in (race, killed, words, laws, drafted, overs, beside, walls) if part.__name__ in sys.argv[1:] or not sys.argv[1:]]
    plants = [plant for plant in PLANTS if plant[4] in parts]
    plays = [*((part, None) for part in parts), *((plant[4], plant) for plant in plants)]
    with ThreadPoolExecutor() as pool: said = [*pool.map(lambda n: plays[n][0](base / str(n), plays[n][1]), range(len(plays)))]
  finally: shutil.rmtree(base, ignore_errors=True)
  text, seen = "".join((ROOT / f"xtask/check/{name}.py").read_text() for name in ("land", "all", "parts")), said[len(parts):]
  faults = [f"FAULT {one}" for one in said[:len(parts)] if one] + [f"FAULT not seen: {name}: {saw}" for (name, old, _, law, _), saw in zip(plants, seen) if law not in (saw or "") or text.count(old) != 1]
  print(*faults, *(f"seen: {name}: {saw}".replace("\n", " ")[:200] for (name, *_), saw in zip(plants, seen) if saw), f"{OWNERS} owners landed {OWNERS * TIMES} times from one folder, {len(plants)} planted faults: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
