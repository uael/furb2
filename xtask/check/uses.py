"""uses: does each thing that a person and his agents do with a harness in a week of real work have a check that passes here?

  python3 xtask/check/uses.py          each use that has no case, the most used first, with who owns it
  python3 xtask/check/uses.py --run    also what the rounds on main said of each case on these files, for the criterion takes-over. It plays none

xtask/check/uses.toml is the table: a use, how often a week held it, and its case. xtask/check/orders.py plays each scene and each planted fault
of a kit too. A case holds while its whole check holds. To play all of them here took hours, and the rounds play each one anyway. The control is planted at each run: a use with
a case that does not exist, and with --run a check that nobody played. That he works a day here with no need of the old one is for him to say, so this
tells it and judges the rest."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.uses]
# when = "asked"
# builds = true
# ///
import os, sys
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])
import re, subprocess, tomllib
from kills import ROOT
from lessons import missing

PLANT = {"use": "planted", "n": 1, "case": "xtask/check/breaks.py no_such_case"}

def lacks(row):
  """Why a use has no check, or nothing."""
  if "case" not in row: return row["see"] if row.get("lane") else "it names no case and no lane"
  told = missing({"case": row["case"]})
  return "; ".join(told) + (f": {row['see']}" if "see" in row else "") if told else ""

def said(paths):
  """What the rounds said of the check in each file, by its path."""
  got = subprocess.run([sys.executable, "-B", "xtask/check/all.py", "--known", *paths], cwd=ROOT, capture_output=True, text=True)
  return {path: why for path, _, why in (line.partition(": ") for line in got.stdout.splitlines()) if path in paths} or sys.exit(f"FAULT xtask/check/all.py --known says nothing: {got.stderr[-300:]}")

def main():
  rows = [{"who": who, **row} for who, some in tomllib.loads((ROOT / "xtask/check/uses.toml").read_text()).items() for row in some]
  faults = {row["use"]: why for row in rows if (why := lacks(row))}
  if not lacks(PLANT) or len({row["use"] for row in rows}) < len(rows): sys.exit("FAULT the judge takes a case that does not exist, or a use stands twice")
  if "--run" in sys.argv:
    file = {row["use"]: re.sub(r"^kits/\w+/check\.py$", "xtask/check/orders.py", row["case"].partition(" ")[0]) for row in rows if row["use"] not in faults}  # that one plays the scenes of each kit
    told = said({*file.values(), "no/such.py"})
    if told["no/such.py"] == "holds": sys.exit("FAULT a check that nobody played counts as one that holds")
    faults |= {use: f"{path}: {told[path]}" for use, path in file.items() if told[path] != "holds"}
  for row in sorted(rows, key=lambda row: -row["n"]):
    if why := faults.get(row["use"]): print(f"FAULT {row['n']:,} times, {row['who']}: {row['use']}. Lane {row.get('lane', 'of that check')}: {why}")
  print(f"{len(rows) - len(faults)} of {len(rows)} uses of a week {'pass' if '--run' in sys.argv else 'have a case'} here, {len(faults)} do not. The control is seen: a use with no case is a fault")
  print("waits for the owner: that he works a day here with no need of the old one")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
