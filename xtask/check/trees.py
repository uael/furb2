"""trees: does all work stand in one folder, on main?

A branch or a worktree beside it hides what is in it from all others and wants a merge. The hook of xtask/check/all.py refuses a branch, and this names what came by another way. What `cargo xtask try` and a landing write has its git folder in .git/tries: nobody works there, and no list of git names it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.trees]
# when = "change"
# on = "here"
# ///
import os, shutil, subprocess, sys
sys.dont_write_bytecode = True
from kills import ROOT, TMP, goes

def git(at, *words): return subprocess.run(["git", "-C", str(at), *words], check=True, capture_output=True, text=True).stdout

def beside(at):
  """What stands beside main in this repository, each with what to do about it."""
  main, *trees = [line[9:] for line in git(at, "worktree", "list", "--porcelain").splitlines() if line.startswith("worktree ")]
  names = [name for name in git(at, "for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads").split() if name != "main"]
  return [f"the worktree {tree}: land what it holds, then git worktree remove {tree}" for tree in trees] + [f"the branch {name}: land what git diff main...{name} shows, then git branch -D {name}" for name in names]

def main():
  box = goes(TMP / f"furb-trees/{os.getpid()}"); box.mkdir(parents=True)
  try:
    git(box, "init", "-q", "-b", "main"); git(box, "-c", "user.name=a", "-c", "user.email=a", "commit", "-q", "--allow-empty", "-m", "a")
    alone = beside(box); git(box, "worktree", "add", "-q", "--detach", str(box / "tree")); git(box, "branch", "side")
    seen = [not alone, *(any(row.startswith(kind) for row in beside(box)) for kind in ("the worktree", "the branch side"))]
  finally: shutil.rmtree(box, ignore_errors=True)
  faults = [f"FAULT beside main stands {row}" for row in beside(ROOT)] + ["FAULT NOT SEEN: a worktree and a branch that were planted"] * (not all(seen))
  print(*faults, f"{len(faults)} faults. The control is seen: a planted worktree and a planted branch" if all(seen) else "", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
