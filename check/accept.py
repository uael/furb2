"""accept.py [--paid] [ID...]: run the check of each criterion of AGENTS.md and say what holds. It exits 1 on a fault.

The column Check holds a command, which exits 0 when the criterion holds and carries a control of its own that it must see fail. `paid: <command>`
costs a model and runs only with --paid. `open: <why>` and `-` name what nobody can say yet. Such a row is told as open and never as holding,
so this list cannot claim more than a run has shown. A check that finds a fault says it in a line that begins with FAULT.

  python3 check/accept.py                    each criterion that costs nothing
  python3 check/accept.py --paid cached      one that asks a model
  python3 check/accept.py --broke b94e48c never-silent   the checks of now on the furb of that revision, where each must find a fault, or it
                                             does not see what was repaired since
  python3 check/accept.py --control          the judge itself: a check that fails, one that hangs and one that is missing are told as such"""
import os, pathlib, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOST = 3600  # seconds, after which a check stands still, and that is a fault

def table(text):
  rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in text.splitlines() if re.match(r"\| [a-z-]+ \|", line)]
  if len(rows) < 2 or any(len(row) != 4 for row in rows): sys.exit("AGENTS.md holds no table of four columns")
  return rows

def judged(check, paid, most=MOST, env=None):
  """The state of a criterion, and why."""
  if check == "-": return "open", "no check yet"
  if check.startswith("open:"): return "open", check[5:].strip()
  if check.startswith("paid:"):
    if not paid: return "open", "its check costs a model: --paid runs it"
    check = check[5:].strip()
  try: got = subprocess.run(check, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=most, env=env)
  except subprocess.TimeoutExpired: return "FAULT", f"no end after {most} s: {check}"
  lines = [line.strip() for line in (got.stdout + got.stderr).splitlines() if line.strip()] or ["it said nothing"]
  if not got.returncode: return "holds", lines[-1]
  return "FAULT", next((line.partition("FAULT")[2].strip(" :") for line in lines if "FAULT" in line), lines[-1])

def control():
  want = {"true": "holds", "echo FAULT one; echo two; exit 1": "FAULT", "sleep 9": "FAULT", "no-such-check": "FAULT", "-": "open", "open: why": "open", "paid: true": "open"}
  got = {check: judged(check, False, 1) for check in want}
  wrong = {check: said for check, said in got.items() if said[0] != want[check]} | ({} if got["echo FAULT one; echo two; exit 1"][1] == "one" else {"the first fault": got})
  print(f"FAULT the judge says {wrong}" if wrong else f"{len(want)} cases of the judge hold")
  return bool(wrong)

def main():
  words = sys.argv[1:]
  if "--control" in words: return control()
  at, env = "", None
  if words[:1] == ["--broke"]:
    from breaks import older
    at, old = older(words[1])
    words, env = words[2:], {**os.environ, "FURB": str(old / "target/debug/furb"), "FURB_BIN": str(old / "target/debug/furb"), "FURB_ROOT": str(old)}
  paid, wanted = "--paid" in words, [word for word in words if word != "--paid"]
  rows, count = table((ROOT / "AGENTS.md").read_text()), dict.fromkeys(("holds", "FAULT", "open"), 0)
  if unknown := set(wanted) - {row[0] for row in rows}: sys.exit(f"no criterion is named {sorted(unknown)}")
  for name, _, _, check in rows:
    if wanted and name not in wanted: continue
    began = time.monotonic()
    state, why = judged(check, paid, env=env)
    count[state] += 1
    print(f"{state:5} {name:17} {time.monotonic() - began:6.1f} s  {why[:300]}", flush=True)
  print(", ".join(f"{n} {state}" for state, n in count.items()), "of", sum(count.values()))
  if at:
    print(f"{count['holds']} hold on {at} too, so they do not see what was repaired since" if count["holds"] else f"each check that ran finds a fault on {at}")
    return count["holds"] > 0 or not count["FAULT"]
  return count["FAULT"] > 0

if __name__ == "__main__": sys.exit(main())
