"""rest: what furb takes of the machine while nobody types and nothing runs: a window, the daemon of its session with twenty agents, and that of a session at which nobody looks.

  python3 xtask/check/rest.py        the work and the memory of each against its bound, and the control: with texts that stand beside no program each look of the daemon reads the mark of every file, a window that draws each second takes more than its bound, and while its agents begin the daemon holds more than its own

It counts instructions, in millions a second: a busy Mac does not change them. A core does some 3,000 to 14,000 in a second, so 2 are less than a thousandth of one. The memory is what `footprint` says, in MB."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte"]
# [tool.furb.rest]
# when = "after"
# on = "here"  # a machine at GitHub counts no instructions
# builds = true
# reads = ["crates/furb-window/widgets", "kits", "crates/furb-agent/text", "crates/furb-agent/interpreter", "xtask/check/window.py", "xtask/check/judged.py"]
# ///
import ctypes, pathlib, re, shutil, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.dont_write_bytecode = True
import window
from judged import LIB, work
from kills import FURB, ROOT

BOUNDS = {"window": 12, "daemon": 4, "alone": 1.0}  # millions of instructions a second. The window waits for the system at 0.1, and each look() of a kit, ten seconds after its last answer, draws one frame of some 30: 4 to 7, and 26 in the control. The daemon took 2.3 to 3.1 at loads of 160 to 360, and 5.1 to 5.6 in the control
HOLDS = {"window": 75, "daemon": 150, "alone": 110}  # MB
AGENTS, SPAN = 20, 4  # seven looks of the daemon take 3.5 s. The lowest three spans on end count, so what comes each ten seconds counts too

def holds(pid):
  """The MB that a process holds, with those that the system pressed together."""
  if sys.platform != "darwin": return int(re.search(r"(?m)^Pss: +(\d+)", pathlib.Path(f"/proc/{pid}/smaps_rollup").read_text())[1]) / 1024
  got = (ctypes.c_uint64 * 64)()
  if LIB.proc_pid_rusage(pid, 4, ctypes.byref(got)): raise ProcessLookupError(pid)
  return got[9] / 2 ** 20

def beside(base, built):
  """The texts of this tree, beside a program as a landing lays them, or beside none as in a work tree."""
  root = base / "texts"
  for part in "crates/furb-agent/text", "kits", "crates/furb-window/widgets", "crates/furb-agent/interpreter": shutil.copytree(ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__"))
  if built: shutil.copy2(FURB, root / "furb")
  else:
    with (root / "crates/furb-window/widgets/widgets.py").open("a") as page: page.write('\n@wrap("top")\ndef ticks(it):\n  again(1)\n  return it\n')
  return root

def cost(built):
  """What each of the three takes, in millions of instructions a second, and the MB that it holds."""
  base = window.stage("rest")
  try:
    root, one = beside(base, built), None
    (base / "other").mkdir()
    subprocess.run([FURB, "say", "hello"], cwd=base / "other", env={**window.around(base), "FURB_ROOT": str(root)}, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    one = window.Window(base, env={"FURB_ROOT": str(root)})
    one.until("to main"); one.type("hello\r"); one.until("heard")
    one.type(f"/run [start_agent(f'more{{n}}') for n in range({AGENTS})] and None\r")
    rows = [row.split(None, 1) for row in subprocess.run(["ps", "-axo", "pid=,args="], capture_output=True, text=True).stdout.splitlines()]
    pids = {"window": one.pid, **{name: next(int(pid) for pid, args in rows if args.rstrip().endswith(f"serve {base / at}")) for name, at in (("daemon", "room"), ("alone", "other"))}}
    looks, got, mb, most = [], {}, {}, {}
    while len(looks) <= 26 and not (got and all(got[name] <= BOUNDS[name] and mb[name] <= HOLDS[name] for name in pids)):  # what they began with ends first, on a busy machine late, and an agent keeps its place for ten seconds
      looks.append((time.monotonic(), {name: work(pid) for name, pid in pids.items()}))
      one.rest(SPAN)
      if len(looks) > 3:
        (began, was), (ended, now) = looks[-4], looks[-1]
        got = {name: min(got.get(name, 1e9), (now[name] - was[name]) / (ended - began)) for name in pids}
      mb = {name: holds(pid) for name, pid in pids.items()}
      most = {name: max(most.get(name, 0), had) for name, had in mb.items()}
    return got, mb if built else most
  finally:
    subprocess.run(["pkill", "-KILL", "-f", f"serve {base / 'other'}"])
    one.over() if one else shutil.rmtree(base, ignore_errors=True)

def main():
  bad = []
  with ProcessPoolExecutor(2) as pool: (got, mb), (plain, much) = pool.map(cost, (True, False))
  for name, most in BOUNDS.items():
    print(f"{name:<8}{got[name]:6.2f} million instructions a second at rest, {most} at most, and {plain[name]:.2f} in the control. It holds {mb[name]:.0f} MB, {HOLDS[name]} at most, and {much[name]:.0f} in the control")
    if got[name] > most: bad.append(f"{name} takes {got[name]:.2f} million instructions a second at rest, over {most}")
    if mb[name] > HOLDS[name]: bad.append(f"{name} holds {mb[name]:.0f} MB at rest, over {HOLDS[name]}")
  if min(plain["window"] / BOUNDS["window"], plain["daemon"] / BOUNDS["daemon"], much["daemon"] / HOLDS["daemon"]) <= 1: bad.append("the control is not seen: with a frame each second, a look at every file, and twenty agents that begin, all stays under its bound")
  print(*(f"FAULT {one}" for one in bad), sep="\n", end="\n" * bool(bad))
  return bool(bad)

if __name__ == "__main__": sys.exit(main())
