"""bypath: can eight owners land from one folder at once, each with his own paths and nothing of the others?

  python3 check/bypath.py

It plays in a copy of this repository whose build is a program that fails on the word BROKEN. The others hold a file half written, one staged and a new one, and another git takes
the index of the folder again and again. Each planted fault is one in land.py or in the hook, and a law of the same run must see it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.bypath]
# when = "after"
# reads = ["check/land.py", "check/parts.py", "check/kills.py", "check/all.py"]
# ///
import os, pathlib, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from kills import ROOT, TMP, goes, sweep

OWNERS, TIMES = 8, 3
PLANTS = [  # what stands there, what takes its place, and the law that must see it
  ("a landing takes what others have open", "parts.put(names, ROOT", 'parts.put(["."], ROOT', "holds more than its path"),
  ("another git stops a landing", "range(600)", "range(1)", "did not land"),
  ("the folder keeps the index of before", "if mine: must(", "if False: must(", "did not land"),
  ("an open edit is found after the build alone", "- mine & open_:", "- mine & set():", "is not told"),
  ("a commit by hand moves main", '!= main ] ||', '!= none ] ||', "by hand"),
  ("a slow check joins those of before", 'if most > old.get(name, 0)', 'if most > old.get(name, most)', "joins the slow ones"),
  ("a path of another folder is taken", '[0] in ("..", ".")', '[0] in ("none",)', "outside"),
]
CARGO = """#!/bin/sh
grep -q BROKEN kits/web/agent.py && { echo "it is BROKEN"; exit 1; }
mkdir -p target/release; printf '#!/bin/sh\\nexit 0\\n' > target/release/furb; chmod +x target/release/furb
"""

def git(*words, at, ok=True):
  for _ in range(300):
    got = subprocess.run(["git", *words], cwd=at, capture_output=True, text=True)
    if "index.lock': File exists" not in got.stderr: break
    time.sleep(0.05)
  if got.returncode and ok: raise RuntimeError(f"git {' '.join(map(str, words))}: {got.stderr}")
  return (got.stdout if ok else got.stdout + got.stderr).rstrip("\n")

def played(box, plant=None):
  """What is wrong, or nothing."""
  main, work, over = box / "furb-v2", box / "work", threading.Event()
  (box / "bin").mkdir(parents=True)
  (box / "bin/cargo").write_text(CARGO); (box / "bin/cargo").chmod(0o755)
  git("clone", "-q", "--shared", ROOT, main, at=TMP); git("checkout", "-q", "-B", "main", at=main)
  for name in ("land", "parts", "kills", "all"): shutil.copy2(ROOT / f"check/{name}.py", main / f"check/{name}.py")
  for name in ("land", "all"):
    if plant: (main / f"check/{name}.py").write_text((main / f"check/{name}.py").read_text().replace(plant[1], plant[2]))
  for n in range(OWNERS): (main / f"kits/owner{n}").mkdir(); (main / f"kits/owner{n}/agent.py").write_text("# 0\n")
  (main / "check/lives.py").write_text(""); (main / "check/judged.py").write_text("")  # its programs open no window
  git("add", "-A", at=main); git("commit", "-qm", "test: The landing of this tree", at=main)
  git("clone", "-q", "--bare", "--shared", main, box / "origin", at=TMP); git("remote", "set-url", "origin", box / "origin", at=main)
  git("worktree", "add", "-q", "-b", "work", work, at=main); (main / "target").mkdir()
  hook = re.search(r'(?s)GUARD = """(.*?)"""', (main / "check/all.py").read_text())
  if not hook: return "no hook holds a commit by hand"
  (main / ".git/hooks").mkdir(exist_ok=True); (main / ".git/hooks/pre-commit").write_text(hook[1]); (main / ".git/hooks/pre-commit").chmod(0o755)
  start = git("rev-parse", "main", at=main)

  def land(*words, at=main):
    got = subprocess.run([sys.executable, "-B", main / "check/land.py", *words], cwd=at, capture_output=True, text=True, env={**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}"})
    return got.returncode, got.stdout + got.stderr

  # The others are at work: one file is half written, one is staged, one is new.
  (main / "text/engine.py").write_text("def half(\n"); (main / "kits/rex/agent.py").write_text("# staged\n"); (main / "kits/rex/new.py").write_text("# new\n"); git("add", "kits/rex/agent.py", at=main)
  open_ = git("status", "--porcelain", at=main)
  if "by hand" not in git("commit", "-m", "a word", "--", "kits/rex/agent.py", at=main, ok=False) or git("rev-parse", "main", at=main) != start: return "a commit by hand moved main"

  def holds():
    lock = main / ".git/index.lock"
    while not over.is_set():
      try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
      except FileExistsError: time.sleep(0.01); continue
      time.sleep(0.15); lock.unlink(); time.sleep(0.15)

  def owner(n):
    for time_ in range(1, TIMES + 1):
      (main / f"kits/owner{n}/agent.py").write_text(f"# {time_}\n")
      code, said = land(f"feat: {n}.{time_}", f"owner{n}", at=main / "kits")
      if code: return f"{n}.{time_} did not land: {said[-400:]}"
  other = threading.Thread(target=holds); other.start()
  try:
    with ThreadPoolExecutor(OWNERS) as pool: bad = [*filter(None, pool.map(owner, range(OWNERS)))]
  finally: over.set(); other.join()
  if bad: return bad[0]
  rows = [part.split("\n", 1) for part in git("log", "--format=%x00%s", "--name-only", f"{start}..main", at=main).split("\0")[1:]]
  if len(rows) != OWNERS * TIMES: return f"{len(rows)} commits of {OWNERS * TIMES} stand"
  for title, names in rows:
    if names.split() != [f"kits/owner{title.split()[1].split('.')[0]}/agent.py"]: return f"{title} holds more than its path: {names.split()}"
  if (now := git("status", "--porcelain", at=main)) != open_: return f"open were {open_}, and are {now}"
  if git("rev-parse", "main", at=box / "origin") != (stands := git("rev-parse", "main", at=main)): return "origin has another main"

  (main / "kits/web/agent.py").write_text("BROKEN\n")
  code, said = land("feat: One that does not build", "kits/web")
  if not code or git("rev-parse", "main", at=main) != stands or " M kits/web/agent.py" not in git("status", "--porcelain", at=main): return f"one that does not build ended with {code} and moved something: {said}"
  every = main / "check/all.py"; whole = every.read_text()
  every.write_text(whole.replace("SLOW = {", 'SLOW = {"one_more": 60,').replace("LONG = [", 'LONG = ["another",'))
  code, said = land("feat: A check that takes a minute", "check/all.py")
  if not code or "one_more 60 s" not in said or "another 7200 s" not in said or git("rev-parse", "main", at=main) != stands: return f"a new check joins the slow ones, ended with {code}: {said}"
  every.write_text(whole)
  code, said = land("feat: From another folder", "kits/web", at=work)
  if not code or "is no path below" not in said: return f"a path outside gives {code}: {said}"
  (work / "text/engine.py").write_text("# whole\n"); git("commit", "-qam", "feat: Of a branch", at=work)
  code, said = land("work")
  if not code or "hold edits that did not land yet" not in said or "text/engine.py" not in said: return f"that a branch meets an open edit is not told: {said}"
  if (main / "text/engine.py").read_text() != "def half(\n": return "the open edit of another is gone"

def main():
  base = goes(TMP / f"furb-bypath/{os.getpid()}"); sweep(base.parent)
  try:
    with ThreadPoolExecutor(4) as pool: right, *seen = pool.map(lambda n: played(base / str(n), PLANTS[n - 1] if n else None), range(len(PLANTS) + 1))
  finally: shutil.rmtree(base, ignore_errors=True)
  text = (ROOT / "check/land.py").read_text() + (ROOT / "check/all.py").read_text()
  faults = [f"FAULT {right}"] * bool(right) + [f"FAULT not seen: {name}: {saw}" for (name, old, _, law), saw in zip(PLANTS, seen) if law not in (saw or "") or text.count(old) != 1]
  print(*faults, *(f"seen: {name}: {saw}".replace("\n", " ")[:200] for (name, *_), saw in zip(PLANTS, seen) if saw), f"{OWNERS} owners landed {OWNERS * TIMES} times from one folder, {len(PLANTS)} planted faults: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
