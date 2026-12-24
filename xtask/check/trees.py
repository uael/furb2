"""trees.py [--plant]: which trees of this repository stand beside the main folder, how old each is, and what it holds that main never had.

All work stands in one tree, and `cargo xtask try` makes a copy for a moment and holds no work. A tree beside it hides what is in it from all others, so it is an exception that its owner ends with the landing for which he made it.
This finds worktrees and clones beside the main folder, in `tmp` and `.tmp` there, and in the folders of the agents of furb. A file counts as held when main never had it with this content, in a commit there or open.
It breaks at a tree that holds nothing, since that one can go now, and at one that is older than a day. --plant builds such trees and looks whether each is told as it is."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.trees]
# when = "change"
# reads = ["xtask/check/trees.py"]
# args = ["--plant"]
# ///
import collections, os, pathlib, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from kills import ROOT, TMP

DAY = 24 * 3600
RUN = re.compile(r"\.tmp/furb-[\w-]+/\d+(-\w+)?/")  # what a run of a check made for itself: it goes with that run, or by sweep() of xtask/check/kills.py
TOOLS = re.compile(r"furb-v2-(land|after|short)$|try\d+$")  # those that xtask/check/land.py and `cargo xtask try` make anew at each call

def git(at, *words, stdin=None):
  """What git says there, or nothing when it cannot: a tree may go while this looks."""
  try: got = subprocess.run(["git", "-C", str(at), *words], input=stdin, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True, errors="surrogateescape")
  except OSError: return ""
  return "" if got.returncode else got.stdout

def main_folder(): return pathlib.Path(git(ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()).parent

def found(main, homes):
  """Each worktree or clone of this repository but the main folder, in no order."""
  first, near = git(main, "rev-list", "--max-parents=0", "main").split()[-1], []
  trees = {pathlib.Path(line[9:]) for line in git(main, "worktree", "list", "--porcelain").splitlines() if line.startswith("worktree ")}
  for home, depth in [(main.parent, 1), *((main.parent / name, 5) for name in ("tmp", ".tmp")), *((home, 5) for home in homes)]:
    for path, dirs, files in os.walk(home):
      at = pathlib.Path(path)
      if at != home and ".git" in dirs + files:
        dirs[:] = []
        near.append(at)
      if len(at.relative_to(home).parts) >= depth: dirs[:] = []
      dirs[:] = [name for name in dirs if name not in ("target", "node_modules", "jobs", ".git")]
  with ThreadPoolExecutor(8) as pool: trees |= {at for at, kind in zip(near, pool.map(lambda at: git(at, "cat-file", "-t", first).strip(), near)) if kind == "commit"}
  return {tree.resolve() for tree in trees if tree.exists()} - {main.resolve()}

def had(main):
  """Each content that each path of main ever had."""
  ever = collections.defaultdict(set)
  for line in git(main, "log", "-m", "--raw", "--no-abbrev", "--no-renames", "--format=", "main").splitlines():
    what, path = line.split("\t", 1)
    ever[path].add(what.split()[3])
  return ever

def holds(tree, ever):
  """The files there that main never had so."""
  rows = {path: row.split()[1] for row, path in (line.split("\t", 1) for line in git(tree, "ls-files", "-s").splitlines())}
  open_ = [path for path in {*git(tree, "ls-files", "-m", "-o", "--exclude-standard").splitlines()} if (tree / path).is_file()]
  rows.update(zip(open_, git(tree, "hash-object", "--stdin-paths", stdin="".join(f"{path}\n" for path in open_)).split()))
  return sorted(path for path, blob in rows.items() if blob not in ever.get(path, ()))

def told(main, homes):
  """Each tree that no tool made, with its age in seconds and what it holds, the oldest first."""
  ever, trees = had(main), [tree for tree in found(main, homes) if not TOOLS.search(tree.name) and not RUN.match(os.path.relpath(tree, main.resolve().parent))]
  made = lambda tree: getattr(at := (tree / ".git").stat(), "st_birthtime", at.st_ctime)
  with ThreadPoolExecutor(8) as pool: rows = [(tree, time.time() - made(tree), held) for tree, held in zip(trees, pool.map(lambda tree: holds(tree, ever), trees)) if (tree / ".git").exists()]
  return sorted(rows, key=lambda one: -one[1])

def played():
  """Trees of each kind beside a small main."""
  folder = TMP / f"furb-trees/{os.getpid()}"
  main = folder / "furb"
  main.mkdir(parents=True)
  def commit(at, **files):
    for name, text in files.items(): (at / name).write_text(text)
    git(at, "add", "-A"); git(at, "-c", "user.name=a", "-c", "user.email=a", "commit", "-q", "-m", "a")
  try:
    git(main, "init", "-q", "-b", "main"); commit(main, a="one"); commit(main, a="two", b="b")
    (folder / "tmp/deep").mkdir(parents=True); (folder / ".tmp/furb-placed/471/0").mkdir(parents=True)
    for name in "landed", "opened", "own", "tmp/deep/far", ".tmp/furb-placed/471/0/work": git(folder, "clone", "-q", str(main), name)
    git(main, "worktree", "add", "-q", "--detach", str(folder / "try7"), "main"); git(main, "worktree", "add", "-q", "-b", "side", str(folder / "side"), "main~1")
    git(folder, "init", "-q", "other"); commit(folder / "other", a="nine")
    (folder / "opened/new").write_text("new"); commit(folder / "own", a="three"); (folder / "side/b").write_text("c")
    looks = lambda: {str(tree.relative_to(folder.resolve())): held for tree, _, held in told(main, [])}
    right = {"landed": [], "opened": ["new"], "own": ["a"], "tmp/deep/far": [], "side": ["b"]}
    if (seen := looks()) != right: return f"it says {seen}, and what stands there is {right}"
    commit(main, a="three"); commit(main, a="four")
    if (seen := looks()) != {**right, "own": []}: return f"what landed since is told as open still: {seen}"
  finally: shutil.rmtree(folder)

def main():
  if sys.argv[1:] == ["--plant"]: sys.exit(played())
  at = main_folder()
  rows = told(at, [home / "sessions" for home in {pathlib.Path.home() / ".furb", pathlib.Path(os.environ.get("FURB_HOME") or pathlib.Path.home() / ".furb")}])
  print(f"{len(rows)} trees stand beside {at}, and {sum(bool(held) for *_, held in rows)} of them hold what main never had")
  for tree, age, held in rows: print(f"  {tree}: {age / 3600:.1f} h old, " + (f"{len(held)} files: {' '.join(held[:4])}{' ...' * (len(held) > 4)}" if held else "holds nothing, so it can go"))
  return any(not held or age > DAY for _, age, held in rows)

if __name__ == "__main__": sys.exit(main())
