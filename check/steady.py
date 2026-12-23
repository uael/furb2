"""steady: is the one command that checks all fast, and does it say the same each time?

It runs check/all.py on one tree again and again, half of the runs at rest and half while other processes keep each core busy, and wants one
verdict and at most 30 seconds for each run. The machine is part of the measure, so it tells the load that it found.

  python3 -B check/steady.py [runs] [seconds]    40 runs and 30 seconds, which the owner set
  python3 -B check/steady.py --control           two verdicts, a slow run and good runs: only the good ones may hold"""
import collections, os, pathlib, re, statistics, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent

def once():
  """One run: its seconds, and the checks that failed."""
  began = time.monotonic()
  got = subprocess.run([sys.executable, "-B", "check/all.py"], cwd=ROOT, capture_output=True, text=True)
  parts = {name: float(took) for name, took in re.findall(r"(?m)^(\w+): .*\((\d+\.\d) s\)$", got.stdout)}
  failed = tuple(re.findall(r"(?m)^(\w+): \d+ faults", got.stdout)) or (("all.py itself",) if got.returncode or not parts else ())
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
    bad = [name for name, (runs, want) in cases.items() if len(judged(runs, 30)) != want]
    print(f"FAULT the judge is wrong on {bad}" if bad else f"the control is seen: {len(cases)} cases of the judge hold")
    return bool(bad)
  words = [float(word) for word in sys.argv[1:]]
  many, most = int((words + [40])[0]), (words + [40, 30][len(words):])[1]
  runs, loads = [], []
  for n in range(many):
    busy = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range((os.cpu_count() or 4) if n >= many // 2 else 0)]
    loads.append(os.getloadavg()[0])
    try: runs.append(once())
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
