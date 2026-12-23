"""placed: does a landing put a program and its texts in place together, whole at each moment, and leave alone what runs?

  python3 check/placed.py

It lands ten times in a copy of this repository, whose build is a program that names its commit. The seventh does not live, by a stand-in for check/lives.py, the ninth has a slow window, by one for check/judged.py, and that one fails at the tenth. Another one has two texts half written in the main folder meanwhile, a furb
goes on from the first landing on, and a reader looks at target/ready all the time. In a second copy the program stays the same over four landings. Each planted fault is one in land.py, which the same run must see."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.placed]
# when = "after"
# reads = ["check/land.py", "check/parts.py", "check/kills.py"]
# ///
import json, os, pathlib, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from kills import ROOT, TMP, goes, sweep

PLANTS = [
  ("the texts come from the folder in which others write", 'must("cp", "-Rc", TREE / name', 'must("cp", "-Rc", ROOT / name', "is not that of its program"),
  ("the program is there before its texts", '    must("cp", "-cp", last', '    ready = builds.with_name("ready")\n    must("cp", "-cp", built, new / "furb")\n    if ready.is_symlink(): ready.unlink(); ready.symlink_to("builds/new")\n    must("cp", "-cp", last', "a reader met"),
  ("the build of a furb that runs is taken away", 'and not ran("lsof", "-t", old / "furb", at=ROOT)[1].strip()', "", "that runs is gone"),
  ("the build of a session that rests is taken away", "if str(old) not in needed and", "if", "begins again is gone"),
  ("each build stays for ever", "[:-2]:", "[:0]:", "these builds stand"),
  ("a build that does not live is given to all", 'and life.returncode else ""', 'and life.returncode < 0 else ""', "one that does not live"),
  ("a window that is too slow is given to all", "judge.returncode == 3 and", "judge.returncode == 9 and", "one whose window is too slow has"),
  ("a judge that cannot run holds a landing back", "judge.returncode == 3 and", "judge.returncode and", "one whose judge cannot run"),
  ("what people use is a slow program", '"--workspace", "--release"', '"--workspace"', "that is not optimized"),
  ("nobody learns whose it is", '"--format=  %h %an: %s"', '"--format=  %h"', "does not name its owner"),
]
KEPT = [  # those that kept() must see
  ("each landing is a new program", "if same and (last / lock).read_bytes() != (new / lock).read_bytes()", "if True", "a text alone"),
  ("a program that is linked anew is a new one", 'last / "furb" if same else built', "built", "a text alone"),
  ("a new interpreter reaches nobody", ".read_bytes() != (new", ".read_bytes() != (last", "another interpreter"),
]
LIVES = """import pathlib, sys
sys.exit("planted" if "broken" in (pathlib.Path(sys.argv[1]).parent / "text/engine.py").read_text() else 0)
"""
JUDGED = """import pathlib, sys
window = (pathlib.Path(sys.argv[1]).parent / "window/window.py").read_text()
if "crash" in window: sys.exit("planted crash")
print("planted slow" if "slow" in window else "")
sys.exit(3 if "slow" in window else 0)
"""
CARGO = """#!/bin/sh
mkdir -p target/release
case "$*" in *--release*) how=fast ;; *) how=slow ;; esac
printf '#!/bin/sh\\n# %s '$how'\\n[ "$1" = serve ] && sleep 300\\nexit 0\\n' ${SAME:-$(git rev-parse HEAD)} > target/release/new
chmod +x target/release/new; mv target/release/new target/release/furb
"""

def git(*words, at): return subprocess.run(["git", *words], cwd=at, check=True, capture_output=True, text=True).stdout.strip()

def laid(box, plant):
  """A copy of this repository with a land.py, and what lands there: some files, by an author of that name."""
  main, work = box / "furb-v2", box / "work"
  (box / "bin").mkdir(parents=True)
  (box / "bin/cargo").write_text(CARGO)
  (box / "bin/cargo").chmod(0o755)
  git("clone", "-q", "--shared", ROOT, main, at=TMP)
  git("checkout", "-q", "-B", "main", at=main)
  for name in ("check/land.py", "check/parts.py", "check/kills.py"): shutil.copy2(ROOT / name, main / name)  # as they stand here, committed or not
  (main / "check/lives.py").write_text(LIVES); (main / "check/judged.py").write_text(JUDGED)
  git("add", "check", at=main)
  git("-c", "core.hooksPath=/dev/null", "commit", "-qam", "test: The landing of this tree", "--allow-empty", at=main)
  git("clone", "-q", "--bare", "--shared", main, box / "origin", at=TMP)
  git("remote", "set-url", "origin", box / "origin", at=main)
  git("worktree", "add", "-q", "-b", "work", work, at=main)
  (main / "target/ready").mkdir(parents=True)
  (main / "target/ready/furb").write_text("a program from before\n")
  land = main / "check/land.py"
  if plant: land.write_text(land.read_text().replace(plant[1], plant[2]))

  def landing(name, text, file="text/engine.py", **env):
    (work / file).write_text(text)
    git("-c", "core.hooksPath=/dev/null", "-c", f"user.name=owner {name}", "commit", "-qam", f"test: Landing {name}", at=work)
    got = subprocess.run([sys.executable, "-B", land, "work"], cwd=main, capture_output=True, text=True, env={**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}", "FURB_HOME": str(box / "home"), **env})
    return got.returncode, got.stdout + got.stderr
  return main, work, landing

def kept(box, plant=None):
  """What is wrong with the size and the time of a program that is the same in four landings: by these an open window and a daemon know whether they must begin again."""
  main, _, landing = laid(box, plant)
  seen, lock = [], "interpreter/interpreter.lock"
  for name, text, file in ("one", "# one\n", "text/engine.py"), ("two", "# two\n", "text/engine.py"), ("three", "# three\n", lock), ("four", "# four\n", "text/engine.py"):
    code, said = landing(name, text, file, SAME="1")
    if code: return f"landing {name}: {said}"
    at = (main / "target/ready").resolve()
    if (at / file).read_text() != text: return f"landing {name} has other texts"
    stat = (at / "furb").stat(); seen.append((stat.st_size, stat.st_mtime_ns))
  if seen[0] != seen[1] or seen[2] != seen[3]: return "a landing of a text alone gives the program another time, so each open window begins again"
  if seen[1] == seen[2]: return "a landing of another interpreter gives the program no other time, so what is open goes on with the one before"

def played(box, plant=None):
  """What is wrong with ten landings, or nothing."""
  over, bad, runs, texts = threading.Event(), [], None, {}
  main, work, landing = laid(box, plant)
  for name in ("text/instructions.md", "kits/web/agent.py"): (main / name).write_text("half wri")  # another agent is at work

  def whole(at):
    """What is wrong with one build: its texts must be those of the commit that its program names."""
    commit, how = (at / "furb").read_text().split()[2:4]
    if how != "fast": return "a program that is not optimized"
    for name in ("text/engine.py", "text/instructions.md", "kits/web/agent.py", "window/window.py", "interpreter/kernel.py"):
      if (commit, name) not in texts: texts[commit, name] = git("show", f"{commit}:{name}", at=main)
      if (at / name).read_text().strip() != texts[commit, name]: return f"{name} is not that of its program"

  def look():
    while not over.is_set():
      try: at = pathlib.Path(os.path.realpath(main / "target/ready"))  # as furb finds its folder, once
      except OSError: continue  # Python reads a link in two steps, and the rename came between them
      try: wrong = at != main / "target/ready" and whole(at)
      except (OSError, IndexError) as why: wrong = f"{why}"
      if wrong: return bad.append(f"a reader met {wrong}".replace(str(box), ""))
      time.sleep(0.001)

  reader = threading.Thread(target=look)
  reader.start()
  try:
    for n in range(6):
      code, said = landing(n, f"# landing {n}\n")
      if code: return f"landing {n}: {said}"
      if not n: first = (main / "target/ready").resolve(); runs = subprocess.Popen([first / "furb", "serve"], start_new_session=True)
      if n == 1: rests = (main / "target/ready").resolve(); note = box / "home/sessions/a/build.json"; note.parent.mkdir(parents=True); note.write_text(json.dumps({"root": str(rests)}))
    if bad: return bad[0]
    good = (main / "target/ready").resolve()
    code, said = landing("bad", "# broken\n")
    if (main / "target/ready").resolve() != good: return "one that does not live has the name"
    if code != 1 or "planted" not in said or "owner bad: test: Landing bad" not in said: return f"one that does not live does not name its owner, or ended with {code}: {said}"
    if git("rev-parse", "main", at=main) != git("rev-parse", "work", at=main) or (good.parent / git("rev-parse", "--short=9", "main", at=main)).exists(): return "one that does not live left its build, or did not land"
    code, said = landing("repair", "# whole\n")
    if code or (main / "target/ready").resolve() == good: return f"the repair ended with {code} and did not get the name: {said}"
    good = (main / "target/ready").resolve()
    code, said = landing("slow", "# slow\n", "window/window.py")
    if (main / "target/ready").resolve() != good: return "one whose window is too slow has the name"
    if code != 1 or "planted slow" not in said or "owner slow: test: Landing slow" not in said: return f"one whose window is too slow does not name its owner, or ended with {code}: {said}"
    code, said = landing("quick", "# crash\n", "window/window.py")
    if code or (main / "target/ready").resolve() == good or "not judged: planted crash" not in said: return f"one whose judge cannot run ended with {code}, or did not get the name, or does not say so: {said}"
    over.set()
    reader.join()
    names = {one.name for one in (main / "target/builds").iterdir()}
    if bad: return bad[0]
    if not first.exists() or (wrong := whole(first)): return f"the build of a furb that runs is gone{first.exists() and f': {wrong}' or ''}"
    if not rests.exists(): return "the build with which a session begins again is gone"
    if "before" in names or len(names) != 5: return f"after ten landings these builds stand: {names}"
    if (main / "kits/web/agent.py").read_text() != "half wri": return "the open edit of another is gone"
  finally:
    over.set()
    if runs: os.killpg(runs.pid, 9); runs.wait()

def main():
  base = goes(TMP / f"furb-placed/{os.getpid()}"); sweep(base.parent)
  try:
    plays = [(played, None), (kept, None), *((played, one) for one in PLANTS), *((kept, one) for one in KEPT)]
    with ThreadPoolExecutor() as pool: right, also, *seen = pool.map(lambda n: plays[n][0](base / str(n), plays[n][1]), range(len(plays)))
  finally: shutil.rmtree(base, ignore_errors=True)
  text = (ROOT / "check/land.py").read_text()
  faults = [f"FAULT {one}" for one in (right, also) if one] + [f"FAULT not seen: {name}" for (name, old, _, law), saw in zip(PLANTS + KEPT, seen) if law not in (saw or "") or text.count(old) != 1]
  print(*faults, *(f"seen: {name}: {saw}"[:200] for (name, *_), saw in zip(PLANTS + KEPT, seen) if saw), f"14 landings, ten with a reader beside them, {len(plays) - 2} planted faults: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
