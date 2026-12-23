"""lands: how long a change takes from its last word until it stands in main, for a kit and for Rust.

  cargo xtask bench lands

It plays in a copy of this repository with a remote of its own, so nobody's main moves. There a change is committed and landed by `cargo xtask
land`, as anywhere. The first landing of each kind is not counted: it builds what the tree of the landings has built long before. The control is a
change that does not build, which must not land."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.lands]
# when = "bench"
# ///
import os, pathlib, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
from kills import ROOT, TMP

# What a change of this kind edits, the place in it where a word comes in, and the seconds that a landing may take. The Rust is a crate that others stand on.
KINDS = {"kit": ("kits/lands/agent.py", '  """', 10), "Rust": ("crates/furb-machine/src/lib.rs", "//! ", 60)}
TIMES = 3

def ran(*command, at):
  got = subprocess.run(command, cwd=at, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
  return got.returncode, got.stdout.strip()

def must(*command, at):
  code, out = ran(*command, at=at)
  if code: sys.exit(f"{' '.join(command)}: {out}")
  return out

class Box:
  def __init__(self, folder):
    self.main, self.work = folder / "furb-v2", folder / "work"
    must("git", "clone", "-q", "--shared", str(ROOT), str(self.main), at=TMP)
    must("git", "checkout", "-q", "-B", "main", at=self.main)
    must("git", "clone", "-q", "--bare", "--shared", str(self.main), str(folder / "origin"), at=TMP)
    must("git", "remote", "set-url", "origin", str(folder / "origin"), at=self.main)
    must("cp", "-Rc", str(ROOT / "target"), str(self.main / "target"), at=TMP)
    must("git", "worktree", "add", "-q", "-b", "work", str(self.work), at=self.main)
    must("cargo", "xtask", "new", "kit", "lands", at=self.main)
    shutil.move(self.main / "kits/lands", self.work / "kits/lands")

  def head(self): return must("git", "rev-parse", "main", at=self.main)

  def land(self, path, old, new):
    """The seconds from the last word of a change to its landing, whether it stands in main, and what the landing said."""
    file, before = self.work / path, self.head()
    text = file.read_text()
    if old not in text: sys.exit(f"{path} has no {old!r}, so this measures nothing")
    file.write_text(text.replace(old, new, 1))
    began = time.monotonic()
    must("git", "add", "-A", at=self.work)
    must("git", "commit", "-q", "-m", "test: Change a word", at=self.work)
    code, out = ran("cargo", "xtask", "land", "work", at=self.main)
    took = time.monotonic() - began
    mine = must("git", "rev-parse", "work", at=self.work)
    if (code == 0) != (self.head() == mine != before): sys.exit(f"the landing ended with {code}, and main stands at {self.head()}:\n{out}")
    return took, code == 0, out

def main():
  folder, late = TMP / f"furb-lands/{os.getpid()}", []
  folder.mkdir(parents=True)
  try:
    box = Box(folder)
    for kind, (path, place, most) in KINDS.items():
      took = []
      for n in range(TIMES + 1):
        one, landed, out = box.land(path, place, f"{place}Change {n}. ")
        if not landed: sys.exit(f"a change of a {kind} did not land:\n{out}")
        took.append((one, out))
      first, *told = took
      slow, out = max(told)
      if slow > most: late.append(kind)
      print(f"{kind}: {' '.join(f'{one:.1f}' for one, _ in told)} s, at most {most}: {'too slow' if slow > most else 'holds'}. The first took {first[0]:.1f} s. The load is {os.getloadavg()[0]:.0f}", *("  " + line for line in out.splitlines()), sep="\n", flush=True)
    _, landed, out = box.land(KINDS["Rust"][0], KINDS["Rust"][1], "a word that is no Rust\n//! ")
    print("control: Rust that does not build", "landed, so these landings prove nothing" if landed else "did not land")
    return bool(late) or landed
  finally: shutil.rmtree(folder)

if __name__ == "__main__": sys.exit(main())
