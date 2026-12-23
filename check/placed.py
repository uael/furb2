"""placed: does a landing put a program and its texts in place together, whole at each moment, and leave alone what runs?

  python3 check/placed.py

It lands six times in a copy of this repository, whose build is a program that names its commit. Another one has two texts half written in the main folder meanwhile, a furb
goes on from the first landing on, and a reader looks at target/ready all the time. Each planted fault is one in land.py, which the same run must see."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.placed]
# when = "change"
# reads = ["check/land.py", "check/kills.py"]
# ///
import json, os, pathlib, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from kills import ROOT, TMP

PLANTS = [
  ("the texts come from the folder in which others write", 'must("cp", "-Rc", TREE / name', 'must("cp", "-Rc", ROOT / name', "is not that of its program"),
  ("the program is there before its texts", '    must("cp", "-c", built, new / "furb")\n', '    must("cp", "-c", built, new / "furb")\n    if ready.is_symlink(): ready.unlink(); ready.symlink_to("builds/new")\n', "a reader met"),
  ("the build of a furb that runs is taken away", 'and not ran("lsof", "-t", old / "furb", at=ROOT)[1].strip()', "", "that runs is gone"),
  ("the build of a session that rests is taken away", "if str(old) not in needed and", "if", "begins again is gone"),
  ("each build stays for ever", "[:-2]:", "[:0]:", "these builds stand"),
]
CARGO = """#!/bin/sh
mkdir -p target/debug
printf '#!/bin/sh\\n# %s\\n[ "$1" = serve ] && sleep 300\\nexit 0\\n' $(git rev-parse HEAD) > target/debug/new
chmod +x target/debug/new; mv target/debug/new target/debug/furb
"""

def git(*words, at): return subprocess.run(["git", *words], cwd=at, check=True, capture_output=True, text=True).stdout.strip()

def played(box, plant=None):
  """What is wrong with six landings, or nothing."""
  main, work, over, bad, runs = box / "furb-v2", box / "work", threading.Event(), [], None
  (box / "bin").mkdir(parents=True)
  (box / "bin/cargo").write_text(CARGO)
  (box / "bin/cargo").chmod(0o755)
  git("clone", "-q", "--shared", ROOT, main, at=TMP)
  git("checkout", "-q", "-B", "main", at=main)
  for name in ("check/land.py", "check/kills.py"): shutil.copy2(ROOT / name, main / name)  # as they stand here, committed or not
  git("-c", "core.hooksPath=/dev/null", "commit", "-qam", "test: The landing of this tree", "--allow-empty", at=main)
  git("clone", "-q", "--bare", "--shared", main, box / "origin", at=TMP)
  git("remote", "set-url", "origin", box / "origin", at=main)
  git("worktree", "add", "-q", "-b", "work", work, at=main)
  (main / "target/ready").mkdir(parents=True)
  (main / "target/ready/furb").write_text("a program from before\n")
  land, texts = main / "check/land.py", {}
  if plant: land.write_text(land.read_text().replace(plant[1], plant[2]))
  for name in ("text/instructions.md", "kits/web/agent.py"): (main / name).write_text("half wri")  # another agent is at work

  def whole(at):
    """What is wrong with one build: its texts must be those of the commit that its program names."""
    commit = (at / "furb").read_text().split()[2]
    for name in ("text/engine.py", "text/instructions.md", "kits/web/agent.py", "window/window.py", "interpreter/kernel.py"):
      if (commit, name) not in texts: texts[commit, name] = git("show", f"{commit}:{name}", at=main)
      if (at / name).read_text().strip() != texts[commit, name]: return f"{name} is not that of its program"

  def look():
    while not over.is_set():
      at = pathlib.Path(os.path.realpath(main / "target/ready"))  # as furb finds its folder, once
      try: wrong = at != main / "target/ready" and whole(at)
      except (OSError, IndexError) as why: wrong = f"{why}"
      if wrong: return bad.append(f"a reader met {wrong}".replace(str(box), ""))
      time.sleep(0.001)
  reader = threading.Thread(target=look)
  reader.start()
  try:
    for n in range(6):
      with open(work / "text/engine.py", "a") as file: file.write(f"# landing {n}\n")
      git("-c", "core.hooksPath=/dev/null", "commit", "-qam", f"test: Landing {n}", at=work)
      got = subprocess.run([sys.executable, "-B", land, "work"], cwd=main, capture_output=True, text=True, env={**os.environ, "PATH": f"{box / 'bin'}:{os.environ['PATH']}", "FURB_HOME": str(box / "home")})
      if got.returncode: return f"landing {n}: {got.stdout}{got.stderr}"
      if not n: first = (main / "target/ready").resolve(); runs = subprocess.Popen([main / "target/ready/furb", "serve"], start_new_session=True)
      if n == 1: rests = (main / "target/ready").resolve(); note = box / "home/sessions/a/build.json"; note.parent.mkdir(parents=True); note.write_text(json.dumps({"root": str(rests)}))
    over.set()
    reader.join()
    names = {one.name for one in (main / "target/builds").iterdir()}
    if bad: return bad[0]
    if not first.exists() or whole(first): return "the build of a furb that runs is gone"
    if not rests.exists(): return "the build with which a session begins again is gone"
    if "before" in names or len(names) != 5: return f"after six landings these builds stand: {names}"
    if (main / "kits/web/agent.py").read_text() != "half wri": return "the open edit of another is gone"
  finally:
    over.set()
    if runs: os.killpg(runs.pid, 9); runs.wait()

def main():
  base = TMP / f"furb-placed/{os.getpid()}"
  try:
    with ThreadPoolExecutor() as pool: right, *seen = pool.map(lambda n: played(base / str(n), PLANTS[n - 1] if n else None), range(len(PLANTS) + 1))
  finally: shutil.rmtree(base, ignore_errors=True)
  text = (ROOT / "check/land.py").read_text()
  faults = [f"FAULT {right}"] * bool(right) + [f"FAULT not seen: {name}" for (name, old, _, law), saw in zip(PLANTS, seen) if law not in (saw or "") or text.count(old) != 1]
  print(*faults, *(f"seen: {name}: {saw}"[:200] for (name, *_), saw in zip(PLANTS, seen) if saw), f"6 landings with a reader beside them, {len(PLANTS)} planted faults: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
