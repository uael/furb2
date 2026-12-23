"""land.py [BRANCH...] [--free]: the one way into main. It merges the branches in a tree of its own, proves the whole there, and only then moves main and the tag `ready` to it.

The proof is check/all.py, then check/ready.py, which does a real task on Sonnet and costs real use of it: --free leaves that out, and then the
tag stays where it was. A conflict or a fault moves nothing, and says which files or which check. With no branch it proves main itself."""
import pathlib, subprocess, sys
sys.dont_write_bytecode = True
from kills import TMP

ROOT, TREE = pathlib.Path(__file__).resolve().parent.parent, TMP / "furb-v2-land"

def ran(*command, at=TREE, told=False):
  """The exit code and the output of a command. told prints it as it comes."""
  got = subprocess.run(command, cwd=at, text=True, stdout=None if told else subprocess.PIPE, stderr=subprocess.STDOUT)
  return got.returncode, got.stdout or ""

def must(*command, at=TREE):
  code, out = ran(*command, at=at)
  if code: sys.exit(f"{' '.join(command)}: {out.strip()}")
  return out.strip()

def main():
  words = sys.argv[1:]
  branches, free = [word for word in words if word != "--free"], "--free" in words
  if must("git", "branch", "--show-current", at=ROOT) != "main": sys.exit(f"{ROOT} is not on main: run land.py of the folder that holds main")
  if not TREE.exists():
    must("git", "worktree", "add", "-q", "-B", "land", str(TREE), "main", at=ROOT)
    must("cp", "-Rc", str(ROOT / "target"), str(TREE / "target"), at=ROOT)
  ran("git", "merge", "--abort")
  must("git", "checkout", "-q", "-B", "land", "main")
  for branch in branches:
    if ran("git", "merge", "-q", "--no-edit", f"refs/heads/{branch}")[0]:
      files = must("git", "diff", "--name-only", "--diff-filter=U")
      ran("git", "merge", "--abort")
      sys.exit(f"{branch} does not merge into main. Merge main into it first. In conflict:\n{files}")
  if ran(sys.executable, "-B", "check/all.py", told=True)[0]: sys.exit("nothing moved: a check does not hold")
  if not free and ran("uv", "run", "-q", "--no-project", "--with", "pyte", "python", "-B", "check/ready.py", told=True)[0]: sys.exit("nothing moved: the real task does not hold")
  must("git", "merge", "-q", "--ff-only", "land", at=ROOT)
  if not free: must("git", "tag", "-f", "ready", at=ROOT)
  must("git", "push", "-q", "origin", "main", at=ROOT)
  if not free: must("git", "push", "-q", "-f", "origin", "refs/tags/ready", at=ROOT)
  print("main is", must("git", "log", "-1", "--format=%h %s", at=ROOT), "" if free else "and the tag ready names it")

if __name__ == "__main__": main()
