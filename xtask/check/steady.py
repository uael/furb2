"""steady: is the one command that checks all fast, and does it say the same each time?

It runs each check of `cargo xtask check` on one tree again and again, by name, since one that held is else not run twice, half of the runs at rest and half while other processes keep each core busy, and wants one
verdict and at most 30 seconds for each run. The machine is part of the measure, so it tells the load that it found. It takes the machine from
all others: so it begins only while nobody else checks, builds or waits for a place, and it loads the cores for a minute at most in all.

  python3 -B xtask/check/steady.py [runs] [seconds]    40 runs and 30 seconds, which the owner set
  python3 -B xtask/check/steady.py --control           two verdicts, a slow run and good runs: only the good ones may hold. A load must end by its time and
                                                 with who began it, and a check of somebody else must be seen. It loads nothing"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.steady]
# when = "asked"
# ///
import collections, os, pathlib, re, statistics, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
BUSY = 60  # seconds of load at most in one call
# It ends by its time, and at once when who began it is gone, however that ended.
LOAD = """import os, sys, time
rank = os.getpriority(os.PRIO_PROCESS, 0)
if rank < 10: os.nice(10 - rank)  # macOS lets nobody go further down who stands at its end already
end, parent = time.monotonic() + float(sys.argv[1]), int(sys.argv[2])
while time.monotonic() < end and os.getppid() == parent: pass"""
WORK = re.compile(r"\S*[Pp]ython\S* (-\S+ )*\S*team\.py heavy (?!--queue)|\S*xtask check\b|\S*cargo\S* .*\b(build|test|clippy|doc|xtask)\b")

def others(rows, me):
  """The commands of others that check, build or wait for a place, among rows of (pid, parent, command)."""
  parents, mine = {pid: parent for pid, parent, _ in rows}, {me}
  while (me := parents.get(me, 0)) > 1: mine.add(me)
  return [command for pid, parent, command in rows if WORK.match(command) and not {pid, parent} & mine]

def rows():
  told = subprocess.run(["ps", "-axwwo", "pid=,ppid=,command="], capture_output=True, text=True, errors="replace").stdout
  return [(int(row[0]), int(row[1]), row[2]) for line in told.splitlines() if len(row := line.split(None, 2)) == 3]

def guarded():
  """Whether a load ends by its time and with who began it. It sleeps here in place of its work, so it takes nothing from anybody."""
  still = LOAD.replace(": pass", ": time.sleep(0.01)")
  began = time.monotonic()
  subprocess.run([sys.executable, "-c", still, "0.3", str(os.getpid())], timeout=20)
  wrong = [] if time.monotonic() - began >= 0.3 else ["a load does not last"]
  parent = subprocess.Popen([sys.executable, "-c", f"import os, subprocess, sys, time\nprint(subprocess.Popen([sys.executable, '-c', {still!r}, '60', str(os.getpid())], stdout=subprocess.DEVNULL).pid, flush=True)\ntime.sleep(60)"], stdout=subprocess.PIPE, text=True)
  child = int(parent.stdout.readline())
  if not any(pid == child for pid, *_ in rows()): wrong.append("the load ended before who began it")
  parent.kill(); parent.wait()
  end = time.monotonic() + 10
  while any(pid == child and "defunct" not in command for pid, _, command in rows()) and time.monotonic() < end: time.sleep(0.05)
  return wrong + ["a load outlives who began it"] * (time.monotonic() >= end)

def names():
  """The checks that each change must pass."""
  told = subprocess.run(["cargo", "xtask", "check", "--list"], cwd=ROOT, stdout=subprocess.PIPE, text=True, check=True).stdout
  return [line.split()[0] for line in told.splitlines() if line.split()[1] in ("commit", "change")]

def once(names):
  """One run: its seconds, and the checks that failed."""
  began = time.monotonic()
  got = subprocess.run(["cargo", "xtask", "check", *names], cwd=ROOT, capture_output=True, text=True)
  parts = {name: float(took) for name, took in re.findall(r"(?m)^(\w+): .*\((\d+\.\d) s, \d+ of processor\)$", got.stdout)}
  failed = tuple(re.findall(r"(?m)^(\w+): fails\b", got.stdout)) or (("the command itself",) if got.returncode or not parts else ())
  return time.monotonic() - began, failed, parts

def judged(runs, most):
  """What is wrong with runs of (seconds, the checks that failed)."""
  wrong, verdicts = [], collections.Counter(failed for _, failed, *_ in runs)
  if len(verdicts) > 1: wrong.append(f"{len(verdicts)} verdicts on one tree: {dict((' '.join(v) or 'holds', n) for v, n in verdicts.items())}")
  elif verdicts and [*verdicts][0]: wrong.append(f"each run fails: {[*verdicts][0]}")
  if late := [took for took, *_ in runs if took > most]: wrong.append(f"{len(late)} of {len(runs)} runs take longer than {most:.0f} s, the longest {max(late):.0f} s")
  return wrong

def main():
  if "--control" in sys.argv:
    cases = {"good": ([(9, ()), (8, ())], 0), "two verdicts": ([(9, ()), (8, ("kills",))], 1), "slow": ([(9, ()), (31, ())], 1), "always bad": ([(9, ("lint",))] * 2, 1)}
    bad = [name for name, (runs, want) in cases.items() if len(judged(runs, 30)) != want] + guarded()
    table = [(1, 0, "launchd"), (5, 1, "python team.py heavy steady"), (6, 5, "python steady.py"), (7, 5, "python team.py heavy steady"), (8, 1, "python team.py heavy cargo xtask check"), (9, 1, "vim")]
    if [*(told := once(["apart"]))[2]] != ["apart"] or told[1] not in ((), ("apart",)): bad.append(f"what a run of cargo xtask check says: {told}")
    if others(table, 6) != ["python team.py heavy cargo xtask check"]: bad.append("the work of others")
    print(f"FAULT the judge is wrong on {bad}" if bad else f"the control is seen: {len(cases)} cases of the judge hold, a load ends in time and with who began it, and the work of others is seen")
    return bool(bad)
  words = [float(word) for word in sys.argv[1:]]
  many, most = int((words + [40])[0]), (words + [40, 30][len(words):])[1]
  if busy := others(rows(), os.getpid()): sys.exit("FAULT it would take the machine from others, so it did not begin:\n  " + "\n  ".join(one[:160] for one in busy[:5]))
  runs, loads, checks = [], [], names()
  for n in range(many):
    busy = [subprocess.Popen([sys.executable, "-c", LOAD, str(BUSY / (many - many // 2)), str(os.getpid())]) for _ in range((os.cpu_count() or 4) if n >= many // 2 else 0)]
    loads.append(os.getloadavg()[0])
    try: runs.append(once(checks))
    finally:
      for one in busy: one.kill(); one.wait()
    print(f"{n + 1}: {runs[-1][0]:.1f} s, load {loads[-1]:.0f}, {' '.join(runs[-1][1]) or 'holds'}", flush=True)
  wrong, slow = judged(runs, most), collections.defaultdict(list)
  for *_, parts in runs:
    for name, took in parts.items(): slow[name].append(took)
  print("medians:", ", ".join(f"{name} {statistics.median(took):.0f} s" for name, took in sorted(slow.items(), key=lambda one: -statistics.median(one[1]))[:6]))
  for one in wrong: print("FAULT", one)
  if not wrong: print(f"{many} runs, half of them on busy cores, {statistics.median(r[0] for r in runs):.0f} s at the median, one verdict")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
