"""landed: how long does a change take from its last word to main?

  python3 xtask/check/landed.py [N]    the last N landings of each kind, 10 when none is given

Each move of main stands in its reflog with its time, and the last word of a change is the newest commit that the move brought and that is no
merge. A move that brings no Rust has 10 seconds, and one with Rust has 60. The median of each kind is judged, and the slowest one is named.
The control is planted at each run: a landing past its bound must be seen, and one within it must hold."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.landed]
# when = "asked"
# ///
import pathlib, statistics, subprocess, sys

ROOT, BOUND = pathlib.Path(__file__).resolve().parents[2], {"a kit or a text": 10, "Rust": 60}
RUST = ".rs", "Cargo.toml", "Cargo.lock"

def git(*words): return subprocess.run(["git", *words], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()

def moves(most):
  """The newest moves of main, as many of each kind: its kind, its seconds and its commit. Each costs a call of git, and main has moved a thousand times."""
  left = dict.fromkeys(BOUND, most)
  rows = [(line.split()[0], int(line.partition("@{")[2].partition("}")[0])) for line in git("reflog", "show", "main", "--date=unix", "--format=%H %gd")]
  for (new, at), (old, _) in zip(rows, rows[1:]):
    if not any(left.values()): return
    said = git("log", "--no-merges", "--name-only", "--format=@%ct", f"{old}..{new}")
    kind = "Rust" if any(line.endswith(RUST) for line in said) else "a kit or a text"
    if said and left[kind]: left[kind] -= 1; yield kind, at - max(int(line[1:]) for line in said if line[:1] == "@"), new[:8]

def judged(rows, most):
  """What to say of the landings, and which kinds are too slow."""
  told, slow = [], []
  for kind, bound in BOUND.items():
    took = [(seconds, commit) for one, seconds, commit in rows if one == kind][:most]
    if not took: slow.append(f"FAULT no landing of {kind} stands in the reflog of main"); continue
    middle, worst = statistics.median(seconds for seconds, _ in took), max(took)
    told.append(f"{kind}: {middle:.0f} s in the median of {len(took)} landings, and {worst[0]} s for the slowest, {worst[1]}")
    if middle > bound: slow.append(f"FAULT {kind} takes {middle:.0f} s from its last word to main, and has {bound} s")
  return told, slow

def main():
  fine = [(kind, bound - 1, "fine") for kind, bound in BOUND.items()]
  if judged(fine, 9)[1] or len(judged([(kind, seconds + 2, "slow") for kind, seconds, _ in fine], 9)[1]) != 2 or not judged([], 9)[1]: sys.exit("FAULT the judge does not tell a slow landing from a fast one")
  most = int(sys.argv[1]) if sys.argv[1:] else 10
  told, slow = judged(list(moves(most)), most)
  print(*told, *slow, "the control is seen: a landing past its bound, and a kind with none", sep="\n")
  return bool(slow)

if __name__ == "__main__": sys.exit(main())
