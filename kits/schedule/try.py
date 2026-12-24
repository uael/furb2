#!/usr/bin/env python3
"""try.py: does when.py give the right moment on the clock on the wall? Each case has a zone, a moment and what is asked, and a planted fault that it must see."""
# /// script
# [tool.furb.schedule]
# when = "change"
# reads = ["kits/schedule"]
# ///
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = open(os.path.join(HERE, "when.py")).read()
PARIS, WEEK = "CET-1CEST,M3.5.0,M10.5.0/3", [0, 1, 2, 3, 4]  # as a rule and not as a name, so no machine lacks it
CASES = [  # what a person means, the zone, the moment in seconds, the day, the time, the days, and the moment that comes
  ("nine o'clock is still to come today", PARIS, 1798095600, None, [9, 0, 0], WEEK, 1798099200),  # Thu 24 December 2026, 08:00
  ("nine o'clock is over today", PARIS, 1798099200, None, [9, 0, 0], WEEK, 1798185600),
  ("after Friday comes Monday", PARIS, 1798185600, None, [9, 0, 0], WEEK, 1798444800),
  ("a day of the week that is today and over is in a week", PARIS, 1798099200, None, [9, 0, 0], [3], 1798704000),
  ("nine stays nine on the day after the clocks went forward", PARIS, 1806135000, None, [9, 0, 0], None, 1806217200),  # Sat 27 March 2027, 10:30
  ("nine stays nine on the day after the clocks went back", PARIS, 1824885000, None, [9, 0, 0], None, 1824969600),  # Sat 30 October 2027, 10:30
  ("a day with its time", PARIS, 1798095600, [2026, 12, 28], [9, 0, 0], None, 1798444800),
  ("the new year", "UTC0", 1798704000, None, [0, 0, 5], None, 1798761605),  # Thu 31 December 2026, 08:00
]
PLANTS = [
  ("a day has always 24 hours", "day[2] + more, *asked[\"clock\"], 0, 0, -1))", "day[2], *asked[\"clock\"], 0, 0, -1)) + 86400 * more"),
  ("a time that is over is taken", "at > asked[\"after\"]", "True"),
  ("the days of the week are passed over", "in asked[\"days\"])", "is not None)"),
  ("a week has seven days to look at", "else 9)", "else 7)"),
]

def asks(source, zone, after, date, clock, days):
  with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, "when.py")
    with open(path, "w") as f: f.write(source)
    return subprocess.run([sys.executable, "-B", path], input=json.dumps({"after": after, "date": date, "clock": clock, "days": days}), env={**os.environ, "TZ": zone}, capture_output=True, text=True, timeout=60)

def wrong(source):
  for what, zone, after, date, clock, days, due in CASES:
    got = asks(source, zone, after, date, clock, days)
    if got.returncode or json.loads(got.stdout)[0] != due: yield f"{what}: wants {due}, and it says {got.stdout or got.stderr}"
  over = asks(source, PARIS, 1798095600, [2026, 12, 23], [9, 0, 0], None)
  if over.returncode != 1 or "over: 2026-12-23" not in over.stderr: yield f"a day that is over: {over.stdout or over.stderr}"

faults = [*wrong(SOURCE)]
for fault, old, new in PLANTS:
  if SOURCE.count(old) != 1: faults.append(f"the place of the planted fault {fault!r} stands {SOURCE.count(old)} times")
  elif not any(wrong(SOURCE.replace(old, new))): faults.append(f"no case sees that {fault}")
print("\n".join(faults) or f"{len(CASES) + 1} cases hold, and {len(PLANTS)} planted faults are seen")
sys.exit(bool(faults))
