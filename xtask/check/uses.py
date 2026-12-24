"""uses: does each thing that a person and his agents do with a harness in a week of real work have a check that passes here?

  python3 xtask/check/uses.py          each use that has no case, the most used first, with who owns it
  python3 xtask/check/uses.py --run    also play each case that xtask/check/uses.toml names, for the criterion takes-over. It takes minutes

xtask/check/uses.toml is the table: a use, how often a week held it, and its case. xtask/check/orders.py plays each scene and each planted fault
of a kit too. A check that takes no name of a case plays all of its cases. The control is planted at each run: a use with a case that
does not exist, and with --run a check that fails. That he works a day here with no need of the old one is for him to say, so this
tells it and judges the rest."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.uses]
# when = "asked"
# builds = true
# ///
import os, sys
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])
import contextlib, os, re, signal, subprocess, sys, time, tomllib
from kills import ROOT
from lessons import missing

ORDERS, BY_NAME = "xtask/check/orders.py", ("xtask/check/breaks.py", "xtask/check/window.py")  # the first plays one case by its name, these play many, and any other plays all
LIMIT = 1200  # seconds for one check, so one that hangs is a fault and the others still run
PLANT = {"use": "planted", "n": 1, "case": "xtask/check/breaks.py no_such_case"}

def lacks(row):
  """Why a use has no check, or nothing."""
  if "case" not in row: return row["see"] if row.get("lane") else "it names no case and no lane"
  told = missing({"case": row["case"]})
  return "; ".join(told) + (f": {row['see']}" if "see" in row else "") if told else ""

def played(path, names):
  """Why a check does not pass, or nothing. It gets the words that its own head gives it."""
  head = re.search(r"(?ms)^# /// script\n(.*?)^# ///$", (ROOT / path).read_text())
  own = next((one for one in tomllib.loads(re.sub(r"(?m)^# ?", "", head[1])).get("tool", {}).get("furb", {}).values() if isinstance(one, dict)), {})
  def run(*words):
    with subprocess.Popen(["uv", "run", "-q", "--no-project", path, *words], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True) as check:
      try: return check.communicate(timeout=LIMIT)[0], check.returncode
      except subprocess.TimeoutExpired:
        for end in signal.SIGINT, signal.SIGKILL:  # the first lets it end what it started
          with contextlib.suppress(OSError): os.killpg(check.pid, end)
          time.sleep(5)
        return f"it did not end in {LIMIT} s", 1
  told, code = run(*(names or own.get("args", [])))
  if path == ORDERS and names and code and not told: told, code = run(*own["args"], *names)  # it names no scene, so it is a planted fault, and some show only in a walk
  return f"{path} does not pass: {' '.join(told.split())[-300:]}" if code else ""

def main():
  rows = [{"who": who, **row} for who, some in tomllib.loads((ROOT / "xtask/check/uses.toml").read_text()).items() for row in some]
  faults = {row["use"]: why for row in rows if (why := lacks(row))}
  if not lacks(PLANT) or len({row["use"] for row in rows}) < len(rows): sys.exit("FAULT the judge takes a case that does not exist, or a use stands twice")
  if "--run" in sys.argv:
    if not played("xtask/check/breaks.py", ["no_such_case"]): sys.exit("FAULT a check that fails counts as one that passes")
    turns = {}  # what one process plays: the check and the one case of ORDERS, or None, with the uses of each case
    for row in rows:
      if row["use"] in faults: continue
      path, _, name = row["case"].partition(" ")
      if re.fullmatch(r"kits/\w+/check\.py", path): path = ORDERS
      turns.setdefault((path, name if path == ORDERS else None), {}).setdefault(name if path == ORDERS or path in BY_NAME else "", []).append(row["use"])
    for (path, one), names in turns.items():
      why = played(path, [name for name in names if name])
      if why and len(names) > 1:  # which of them it is
        whys = {name: played(path, [name]) for name in names}
      else: whys = dict.fromkeys(names, why)
      for name, uses in names.items():
        print(f"{'fails ' if whys[name] else 'passes'} {path} {name}", flush=True)
        if whys[name]: faults |= dict.fromkeys(uses, whys[name])
  for row in sorted(rows, key=lambda row: -row["n"]):
    if why := faults.get(row["use"]): print(f"FAULT {row['n']:,} times, {row['who']}: {row['use']}. Lane {row.get('lane', 'of that check')}: {why}")
  print(f"{len(rows) - len(faults)} of {len(rows)} uses of a week {'pass' if '--run' in sys.argv else 'have a case'} here, {len(faults)} do not. The control is seen: a use with no case is a fault")
  print("waits for the owner: that he works a day here with no need of the old one")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
