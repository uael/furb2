"""loop: how long who changes one file waits for the verdict of `cargo xtask check`, for each kind of file.

  cargo xtask bench loop            each kind
  uv run xtask/check/loop.py deep text    these kinds

It plays in a copy of this repository, where all held before, so a run plays what that one edit calls for. The first run there builds and is not counted. Beside the time it tells the
processor that was used, the load that others made and the check that all waited for. A time past its bound is a fault only when the machine was free. The control is an edit that
breaks a text, which must be told."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.loop]
# when = "bench"
# ///
import os, re, resource, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
from kills import ROOT, TMP

KINDS = {  # the file that is edited, how a comment begins there, and the seconds that its verdict may take
  "nothing": ("", "", 1), "docs": ("AGENTS.md", "\n", 2), "text": ("crates/furb-agent/text/engine.py", "#", 10), "kit": ("kits/web/agent.py", "#", 10),
  "leaf": ("crates/furb/src/sessions.rs", "//", 10), "deep": ("crates/furb-protocol/src/lib.rs", "//", 15)}

def check(at):
  """What a run says, its seconds, and those of the processor."""
  used = lambda: sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2])
  began, before = time.monotonic(), used()
  got = subprocess.run(["cargo", "xtask", "check"], cwd=at, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  return got.returncode, got.stdout, time.monotonic() - began, used() - before

def main():
  kinds, folder, late = sys.argv[1:] or [*KINDS], TMP / f"furb-loop-{os.getpid()}", []
  if wrong := {*kinds} - KINDS.keys(): sys.exit(f"no kind is named {' '.join(wrong)}: take {' '.join(KINDS)}")
  try:
    subprocess.run(["git", "clone", "-q", "--shared", ROOT, folder], check=True)
    subprocess.run(["cp", "-Rc" if sys.platform == "darwin" else "-R", ROOT / "target", folder / "target"], check=True)
    code, told, took, _ = check(folder)
    print(f"the first run took {took:.0f} s" + (f", and what fails there fails in each run below:\n{told}" if code else ""), flush=True)
    for kind in kinds:
      name, begins, most = KINDS[kind]
      path, load = folder / name, os.getloadavg()[0]
      if name: path.write_text(path.read_text() + f"{begins} {time.time_ns()}\n")
      _, told, took, used = check(folder)
      slowest = max(re.findall(r"(?m)^(\S+): .*\(([\d.]+) s, ", told), key=lambda one: float(one[1]), default=("nothing", "0"))
      if took > most and load < os.cpu_count() / 2: late.append(kind)
      print(f"{kind:<8}{took:5.1f} s, at most {most}, {used:4.0f} of processor at a load of {load:.0f}. It waited for {slowest[0]}, {slowest[1]} s", flush=True)
    (folder / "crates/furb-agent/text/engine.py").write_text("def torn(:\n")
    seen = check(folder)[0]
    print("the control is seen: a text that is torn is told" if seen else "FAULT the control is not seen: a torn text holds")
    return bool(late) or not seen
  finally: shutil.rmtree(folder, ignore_errors=True)

if __name__ == "__main__": sys.exit(main())
