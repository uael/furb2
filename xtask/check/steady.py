"""steady: does the one command that checks a change say the same each time, and how long does it take?

  python3 -B xtask/check/steady.py [RUNS]       40 runs, which the owner set, on machines at GitHub: half of them with nothing beside it, and half while other processes keep each core busy
  python3 -B xtask/check/steady.py --share rest|load RUNS FIRST CHECK...       the part of one machine, which the first form starts there: FIRST is the number of its first run
  python3 -B xtask/check/steady.py --control    two verdicts, a slow run and good runs: only the good ones may hold. A load must end by its time and with who began it. It loads nothing

Each run plays each check of `cargo xtask check` on one tree by its name, since one that held is else not run twice, and it wants one verdict and at most 30 seconds. A machine there has 4 cores and that of a person 10 to 14, so three of them share
the checks of a run, and it ends with the last of the three. The two are told apart, since a verdict that changes is a fault on each machine. The first run of a machine compiles and does not count. A check that needs macOS does not play there, and is named."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.steady]
# when = "asked"
# ///
import collections, contextlib, importlib, io, json, os, pathlib, re, statistics, subprocess, sys, time
sys.dont_write_bytecode = True
import cloud, suite

ROOT = pathlib.Path(__file__).resolve().parents[2]
MOST = 30  # seconds for a run
PARTS = 3  # machines that share the checks of one run
SHARE = 5  # runs of one machine, since a command there ends after 18 minutes
# It ends by its time, and at once when who began it is gone, however that ended.
LOAD = """import os, sys, time
rank = os.getpriority(os.PRIO_PROCESS, 0)
if rank < 10: os.nice(10 - rank)  # macOS lets nobody go further down who stands at its end already
end, parent = time.monotonic() + float(sys.argv[1]), int(sys.argv[2])
while time.monotonic() < end and os.getppid() == parent: pass"""

def lives(pid): return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")

def guarded():
  """Whether a load ends by its time and with who began it. It sleeps here in place of its work, so it takes nothing from anybody."""
  still = LOAD.replace(": pass", ": time.sleep(0.01)")
  began = time.monotonic()
  subprocess.run([sys.executable, "-c", still, "0.3", str(os.getpid())], timeout=20)
  wrong = [] if time.monotonic() - began >= 0.3 else ["a load does not last"]
  parent = subprocess.Popen([sys.executable, "-c", f"import os, subprocess, sys, time\nprint(subprocess.Popen([sys.executable, '-c', {still!r}, '60', str(os.getpid())], stdout=subprocess.DEVNULL).pid, flush=True)\ntime.sleep(60)"], stdout=subprocess.PIPE, text=True)
  child = int(parent.stdout.readline())
  if not lives(child): wrong.append("the load ended before who began it")
  parent.kill(); parent.wait()
  end = time.monotonic() + 10
  while lives(child) and time.monotonic() < end: time.sleep(0.05)
  return wrong + ["a load outlives who began it"] * (time.monotonic() >= end)

def names():
  """The checks that each change must pass and that play on Linux, and those that need another machine."""
  door = importlib.import_module("all")  # all.py, whose name is also a function of Python
  rows = [(name, check.get("on")) for name, check in door.found(door.tree("steady")).items() if check["when"] in ("commit", "change")]
  return [name for name, on in rows if not on], [name for name, on in rows if on]

def once(names):
  """One run: its seconds, the checks that failed, and the seconds of each."""
  began = time.monotonic()
  got = subprocess.run(["cargo", "xtask", "check", *names], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
  parts = {name: float(took) for name, took in re.findall(r"(?m)^([\w-]+): .*\((\d+(?:\.\d+)?) s, \d+ of processor\)$", got.stdout)}
  failed = tuple(sorted(re.findall(r"(?m)^([\w-]+): fails\b", got.stdout))) or (("the command itself",) if got.returncode or not parts else ())
  return time.monotonic() - began, failed, parts, got.stdout + got.stderr

def share(kind, many, first, checks):
  """The runs of one machine, one line of JSON for each."""
  took, failed, _, said = once(checks)
  print(f"The first run took {took:.0f} s for {' '.join(checks)} and does not count: {' '.join(failed) or 'holds'}", *said.splitlines()[-40:] * bool(failed), sep="\n", flush=True)
  for number in range(first, first + many):
    busy = [subprocess.Popen([sys.executable, "-c", LOAD, "600", str(os.getpid())]) for _ in range((os.cpu_count() or 4) if kind == "load" else 0)]
    try: took, failed, parts, _ = once(checks)
    finally:
      for one in busy: one.kill(); one.wait()
    print("RUN " + json.dumps([number, kind, took, failed, parts]), flush=True)

def asked(words):
  """How many runs these words ask for, and 0 when they say what this program does not know."""
  words = words or ["40"]
  return int(words[0]) if len(words) == 1 and words[0].isdecimal() else 0

def shares(many):
  """What each machine plays: half of the runs at rest and half under load, and no machine more than its share."""
  for kind, half in ("rest", many - many // 2), ("load", many // 2):
    machines = -(-half // SHARE)
    for n in range(machines): yield kind, half // machines + (n < half % machines)

def joined(rows):
  """The whole runs, of what each machine said of its part: a run ends with its last part, and fails with each check that failed in one. A run that lacks a part is none."""
  runs = collections.defaultdict(list)
  for number, *row in rows: runs[number].append(row)
  return [(those[0][0], max(took for _, took, *_ in those), tuple(sorted(name for row in those for name in row[2])), {name: took for row in those for name, took in row[3].items()}) for those in runs.values() if len(those) == PARTS]

def judged(runs):
  """What is wrong with the verdicts of runs of (kind, seconds, the checks that failed), and with their seconds."""
  verdicts = collections.Counter(" ".join(failed) or "holds" for _, _, failed, *_ in runs)
  late = [took for _, took, *_ in runs if took > MOST]
  said = [f"{len(verdicts)} verdicts on one tree: {dict(verdicts.most_common())}"] if len(verdicts) > 1 else [f"each run fails: {verdict}" for verdict in verdicts if verdict != "holds"]
  return said, [f"{len(late)} of {len(runs)} runs take longer than {MOST} s, the longest {max(late):.0f} s"] if late else []

def control():
  good, slow, bad = ("rest", 9, ()), ("load", 31, ()), ("load", 8, ("kills",))
  cases = {"good": ([good, good], (0, 0)), "two verdicts": ([good, bad], (1, 0)), "slow": ([good, slow], (0, 1)), "always bad": ([bad, bad], (1, 0))}
  wrong = [name for name, (runs, want) in cases.items() if tuple(map(len, judged(runs))) != want] + guarded()
  for many in (1, 2, 7, 40):
    parts = [*shares(many)]
    if sum(n for _, n in parts) != many or any(not 0 < n <= SHARE for _, n in parts): wrong.append(f"{many} runs go to machines as {parts}")
  if (known := [asked(words) for words in ([], ["7"], ["0"], ["--help"], ["-3"], ["7", "8"])]) != [40, 7, 0, 0, 0, 0]: wrong.append(f"words that nobody knows begin a play: {known}")
  rows = [[0, "rest", 5, [], {"a": 5}], [0, "rest", 9, ["b"], {"b": 9}], [0, "rest", 7, [], {}], [1, "rest", 1, [], {}]]
  if (got := joined(rows)) != [("rest", 9, ("b",), {"a": 5, "b": 9})]: wrong.append(f"the parts of a run come together as {got}")
  _, failed, parts, _ = once(["apart"])
  if [*parts] != ["apart"] or failed not in ((), ("apart",)): wrong.append(f"what a run of cargo xtask check says: {failed} {parts}")
  print(f"FAULT the judge is wrong on {wrong}" if wrong else f"the control is seen: {len(cases)} cases of the judge hold, and a load ends in time and with who began it")
  return bool(wrong)

def main(words):
  if words == ["--control"]: return control()
  if words[:1] == ["--share"]: return share(words[1], int(words[2]), int(words[3]), words[4:])
  if not (many := asked(words)): print(__doc__); return 2
  said = io.StringIO()
  git = lambda *more: subprocess.run(["git", *more], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
  at, home = git("rev-parse", "HEAD"), pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")).parent
  checks, left = names()
  took = {name: float(said[1]) for name, one in suite.last({*checks}).items() if (said := re.search(r", ([\d.]+) of processor", one["head"]))}
  groups, commands, first = suite.spread({name: took.get(name, 10) for name in checks}, PARTS), [], 0
  print(f"{len(checks)} checks play. These need another machine: {' '.join(left) or 'none'}")
  for kind, n in shares(many):
    commands += [f"uv run -q --no-project -p 3.14 python -u -B xtask/check/steady.py --share {kind} {n} {first} {' '.join(group)}  # it calls cargo, alone" for group in groups]; first += n  # by the first word a machine there takes what cargo built before, and by the last one nothing plays beside it
  try:
    with contextlib.redirect_stdout(said): cloud.plays(at, ROOT, home, commands, raw=True)
  except cloud.Nothing as why: print(f"FAULT not all of it played: {why}")
  lines = said.getvalue().splitlines(); runs = joined(json.loads(line[4:]) for line in lines if line.startswith("RUN "))
  print(*dict.fromkeys(line for line in lines if not line.startswith("RUN ")), sep="\n")
  if len(runs) != many: print(f"FAULT {len(runs)} of {many} runs came"); return 1
  slow = collections.defaultdict(list)
  for *_, parts in runs:
    for name, took in parts.items(): slow[name].append(took)
  for kind in ("rest", "load"):
    if took := sorted(took for one, took, *_ in runs if one == kind): print(f"{kind}: {len(took)} runs, {statistics.median(took):.0f} s in the middle, {took[0]:.0f} to {took[-1]:.0f}")
  print("the longest, in the middle:", ", ".join(f"{name} {statistics.median(took):.0f} s" for name, took in sorted(slow.items(), key=lambda one: -statistics.median(one[1]))[:8]))
  said, late = judged(runs)
  print(f"the verdict on {at[:9]}: " + ("; ".join(f"FAULT {one}" for one in said) or f"{many} runs say the same, that it holds"))
  print(f"the time on {4 * PARTS} cores: " + ("; ".join(f"FAULT {one}" for one in late) or f"each run ends within {MOST} s"))
  return bool(said or late)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
