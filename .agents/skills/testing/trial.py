"""trial.py [REV...] [--without FILE | --only FILE]... [--plant FILE OLD NEW]... [--build] -- COMMAND
trial.py --since 'TIME' [PATH...] -- COMMAND

Run a command on a copy of this repository, and leave the tree in which you and others work as it is.

  trial.py --without kits/ceiling/agent.py -- uv run -q --no-project check/orders.py an agent has a ceiling
        your tree with its open changes, but this file as the last commit has it: does the new scene fail without the repair?
  trial.py --plant kits/ceiling/agent.py 'usd and me.spent[0] >= usd' 'usd and me.spent[0] > usd' -- uv run -q --no-project check/orders.py an agent has a ceiling
        does a check see this fault? OLD must stand once in the file
  trial.py --only crates/furb-session/src/host.rs --plant crates/furb-session/src/host.rs OLD NEW --build -- python3 check/breaks.py newer
        the last commit with these open changes alone, as a landing of them would be. While others have half an edit open, the whole tree may not build
  trial.py main -- uv run -q --no-project check/orders.py --walk 150 7
        is this red mine or that of main? Several revisions are merged in their order first, so it also shows what two branches do together
  trial.py --since '3 hours ago' -- uv run -q --no-project check/orders.py --walk 766 7
        on which commits a walk breaks. A change of a kit, a program or the engine draws another walk for the same number, so a walk that holds
        now proves no repair. It plays each commit that changed one of the PATHs, by default all that a walk is drawn from

A command that starts furb gets the program of your tree, or the one that FURB names, with the texts of the copy. When Rust differs, say --build: it copies target and builds there.
It gives the exit code of the command, and the copy goes at the end."""
import argparse, concurrent.futures, os, pathlib, shutil, subprocess, sys

DRAWN = ["check/orders.py", "text", "interpreter", "kits"]

def git(*words, at=".", ok=(0,)):
  got = subprocess.run(["git", *words], cwd=at, capture_output=True, text=True)
  if got.returncode not in ok: sys.exit(f"git {' '.join(words[:3])}: {got.stderr.strip()}")
  return got.stdout

def place():
  """Beside the first working copy, with a short name: the path of a socket has room for 104 bytes."""
  return pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()).parents[1] / ".tmp"

def together(revs):
  """The commit that these revisions give when they are merged in this order. It stands on no branch."""
  at = git("rev-parse", "--verify", f"{revs[0]}^{{commit}}").strip()
  for rev in revs[1:]:
    tree, *torn = git("merge-tree", "--write-tree", "--name-only", "--no-messages", at, rev, ok=(0, 1)).splitlines()
    if torn: sys.exit(f"{rev} conflicts with what stands before it in {', '.join(torn)}")
    at = git("commit-tree", tree, "-p", at, "-p", rev, "-m", "to look at").strip()
  return at

def copy(revs=(), without=(), plants=(), name="trial", only=()):
  """A clone with these revisions, or with the last commit and each open change of this tree but those left out, or `only` these."""
  tree, to = pathlib.Path(git("rev-parse", "--show-toplevel").strip()), place() / f"{name}-{os.getpid()}"
  to.parent.mkdir(exist_ok=True)
  git("clone", "-q", "--shared", str(tree), str(to))
  if revs: git("checkout", "-q", "--detach", together(revs), at=to)
  else:
    open_ = {*git("diff", "--name-only", "--no-renames", "-z", "HEAD", at=tree).split("\0"), *git("ls-files", "-o", "--exclude-standard", "-z", at=tree).split("\0")} - {""}
    if same := {*without, *only} - open_: shutil.rmtree(to); sys.exit(f"nothing is changed in {', '.join(same)}. The open changes are {', '.join(sorted(open_)) or 'none'}")
    for file in {*only} or open_ - {*without}:
      (to / file).unlink(missing_ok=True)
      if (tree / file).exists(): (to / file).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(tree / file, to / file)
  for file, old, new in plants:
    text = (to / file).read_text()
    if text.count(old) != 1: shutil.rmtree(to); sys.exit(f"{file} holds {old[:80]!r} {text.count(old)} times, and a plant needs one")
    (to / file).write_text(text.replace(old, new))
  return tree, to

def runs(command, at, tree, **how):
  """Run it there. No name of git goes along, and the texts are always those of the copy."""
  env = {k: v for k, v in os.environ.items() if k[:4] != "GIT_" and k not in ("FURB", "FURB_ROOT", "FURB_BIN")}
  furb = os.environ.get("FURB") or str(tree / "target/debug/furb")
  if not (at / "target").exists() and pathlib.Path(furb).exists(): env |= {"FURB": furb, "FURB_BIN": furb, "FURB_ROOT": str(at)}
  return subprocess.run(command, cwd=at, env=env, **how)

def since(when, paths, command):
  commits = git("log", f"--since={when}", "--format=%h %cd %s", "--date=format:%H:%M", "--", *(paths or DRAWN)).splitlines()
  if not commits: sys.exit(f"no commit since {when} changed {' '.join(paths or DRAWN)}")
  def one(n):
    tree, to = copy([commits[n].split()[0]], name=f"trial{n}")
    try: got = runs(command, to, tree, capture_output=True, text=True); return got.returncode, ((got.stdout + got.stderr).strip().splitlines() or [""])[-1][:200]
    finally: shutil.rmtree(to, ignore_errors=True)
  with concurrent.futures.ThreadPoolExecutor(4) as pool: told = [*pool.map(one, range(len(commits)))]
  for line, (code, last) in zip(commits, told): print(f"{'breaks' if code else 'holds '} {line[:80]}{' | ' + last if code else ''}")
  return any(code for code, _ in told)

def main():
  if "--" not in sys.argv: sys.exit(__doc__)
  cut = sys.argv.index("--")
  ask = argparse.ArgumentParser(usage=__doc__)
  ask.add_argument("revs", nargs="*"); ask.add_argument("--without", action="append", default=[]); ask.add_argument("--only", action="append", default=[]); ask.add_argument("--plant", nargs=3, action="append", default=[]); ask.add_argument("--build", action="store_true"); ask.add_argument("--since")
  given, command = ask.parse_args(sys.argv[1:cut]), sys.argv[cut + 1:]
  if given.since: return since(given.since, given.revs, command)
  tree, to = copy(given.revs, given.without, given.plant, only=given.only)
  try:
    if given.build:
      if (tree / "target").exists(): subprocess.run(["cp", "-Rc" if sys.platform == "darwin" else "-R", str(tree / "target"), str(to / "target")], check=True)
      subprocess.run(["cargo", "build", "-q", "-j", "4", "-p", "furb"], cwd=to, check=True)
    return runs(command, to, tree).returncode
  finally: shutil.rmtree(to, ignore_errors=True)

if __name__ == "__main__": sys.exit(main())
