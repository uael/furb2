"""accept.py [ID...]: run the check of each criterion of AGENTS.md and say what holds. It exits 1 when one fails.

A criterion with no check is told as open and never as holding, so this list cannot claim more than a run has shown."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: a person or a program calls it
# ///
import pathlib, re, subprocess, sys, time

root = pathlib.Path(__file__).resolve().parent.parent
rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in (root / "AGENTS.md").read_text().splitlines() if re.match(r"\| [a-z-]+ \|", line)]
if len(rows) < 2 or any(len(row) != 4 for row in rows): sys.exit("AGENTS.md holds no table of four columns")
wanted, count = sys.argv[1:], {"holds": 0, "FAILS": 0, "open": 0}
if unknown := set(wanted) - {row[0] for row in rows}: sys.exit(f"no criterion is named {sorted(unknown)}")
for name, what, _, check in rows:
  if wanted and name not in wanted: continue
  start, state, last = time.monotonic(), "open", "no check yet"
  if check != "-":
    got = subprocess.run(check, shell=True, cwd=root, capture_output=True, text=True)
    state, last = "FAILS" if got.returncode else "holds", " / ".join((got.stdout + got.stderr).strip().splitlines()[-2:])[:200]
  count[state] += 1
  print(f"{state:5} {name:16} {time.monotonic() - start:5.1f} s  {last}")
print(", ".join(f"{n} {state}" for state, n in count.items()), "of", sum(count.values()))
sys.exit(count["FAILS"] > 0)
