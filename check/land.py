"""land.py [BRANCH...] [--free] | --look [BRANCH...]: the one way into main. It merges the branches in a tree of its own, proves the whole there, and only then moves main to it.

The proof is check/all.py, then check/ready.py, which does a real task on Sonnet and costs real use of it: --free leaves that out and takes the
short checks alone. The long checks run on main after it, once for all that landed: land.py --free with no branch.
The tag `ready` follows only when the real task held too and check/accept.py --ready finds each criterion proved on this very tree.
A conflict or a fault moves nothing, and says which files or which check. With no branch it proves main itself.

--look moves nothing. It says how far each branch that waits stands from main, and in which files it conflicts with main and with the others."""
import pathlib, re, subprocess, sys
sys.dont_write_bytecode = True
from kills import TMP

ROOT, TREE = pathlib.Path(__file__).resolve().parent.parent, TMP / "furb-v2-land"
SHORT = ("lint", "walks", "commands", "size", "apart", "contracts", "shows", "replies")  # what a landing proves: under a minute, and no process is killed

def ran(*command, at=TREE, told=False):
  """The exit code and the output of a command. told prints it as it comes."""
  got = subprocess.run(command, cwd=at, text=True, stdout=None if told else subprocess.PIPE, stderr=subprocess.STDOUT)
  return got.returncode, got.stdout or ""

def must(*command, at=TREE):
  code, out = ran(*command, at=at)
  if code: sys.exit(f"{' '.join(command)}: {out.strip()}")
  return out.strip()

def clash(one, other):
  """The files in which two branches conflict."""
  code, out = ran("git", "merge-tree", "--write-tree", "--name-only", "--no-messages", one, other, at=ROOT)
  if code > 1: sys.exit(f"git merge-tree {one} {other}: {out.strip()}")
  return [*dict.fromkeys(out.split()[1:])] if code else []

def look(names):
  """What waits to land. It moves nothing."""
  heads = must("git", "for-each-ref", "--no-merged", "main", "--format=%(refname:short)", "refs/heads", at=ROOT).split()
  names = names or [name for name in heads if name != "land"]
  for n, name in enumerate(names):
    ahead, behind = must("git", "rev-list", "--left-right", "--count", f"refs/heads/{name}...main", at=ROOT).split()
    print(f"{name}: {ahead} commits, {behind} behind main, last {must('git', 'log', '-1', '--format=%h %ad %s', '--date=format:%H:%M', f'refs/heads/{name}', at=ROOT)[:120]}")
    for other in ["main", *names[n + 1:]]:
      if files := clash(name, other): print(f"  conflicts with {other}: {' '.join(files)}")

def prove(whole):
  """Prove the tree, by the short checks or whole. The checks that the branches change come first, since those fail most and a landing then ends at once. One that fails runs once more by itself, which tells a fault from a check that a busy machine breaks. Both move nothing."""
  names = must(sys.executable, "-B", "-c", "from all import LANES; print(*[name for lane in LANES for name, _ in lane])", at=TREE / "check").split()
  if not whole: names = [name for name in names if name in SHORT]
  changed = {pathlib.Path(path).stem for path in must("git", "diff", "--name-only", "main", "land", "--", "check").split()}
  first = [name for name in names if {name, {"walks": "orders", "control": "kills"}.get(name)} & changed]
  for some in filter(None, (first, [name for name in names if name not in first])):
    code, out = ran(sys.executable, "-B", "check/all.py", *some)
    print(out.rstrip(), flush=True)
    if not code: continue
    for name in re.findall(r"(?m)^(\w+): \d+ faults", out):
      again = ran(sys.executable, "-B", "check/all.py", name)[0]
      print(f"{name}, once more by itself: {'fails again' if again else 'holds, so chance or a busy machine broke it: a race of furb, or a bound of the check that is too close'}", flush=True)
    sys.exit("nothing moved: a check does not hold")

def main():
  words = sys.argv[1:]
  if "--look" in words: return look([word for word in words if word != "--look"])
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
  prove(whole=not branches or not free)
  if not free and ran("uv", "run", "-q", "--no-project", "--with", "pyte", "python", "-B", "check/ready.py", told=True)[0]: sys.exit("nothing moved: the real task does not hold")
  must("git", "merge", "-q", "--ff-only", "land", at=ROOT)
  must("git", "push", "-q", "origin", "main", at=ROOT)
  print("main is", must("git", "log", "-1", "--format=%h %s", at=ROOT))
  if free: return
  if ran(sys.executable, "-B", "check/accept.py", "--ready", told=True)[0]: sys.exit("the tag ready stays where it was")
  must("git", "tag", "-f", "ready", at=ROOT)
  must("git", "push", "-q", "-f", "origin", "refs/tags/ready", at=ROOT)
  print("the tag ready names it")

if __name__ == "__main__": main()
