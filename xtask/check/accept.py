"""accept.py [ID...] [--paid]: run the check of each criterion of AGENTS.md, say what holds, and keep it as a proof of this tree. It exits 1 on a fault.
accept.py --ready: is each criterion proved on this very tree? It runs nothing, and exits 1 while one has no proof. No landing waits for it: a criterion that
breaks is work for the owner of the part. cargo xtask check is the quick one of each change, and says nothing of the criteria.

xtask/check/criteria.toml holds the bound and the command of each. A command exits 0 when the criterion holds, and says in a line that its control is seen, since a check that never
failed shows nothing. It says a fault in a line with FAULT. `paid: <command>` costs a model and runs only with --paid. `asked: <command>`
takes the machine from all others and runs only when its ID is given. `owner: <what>` waits for
his word. `open: <why>` and `-` name what nobody can say yet. What does not run is told as open and never as holding.

A proof is a file in tmp/furb-accept/<tree>/, made only when all is committed and furb is built from it. <tree> is the name that git gives to
the content, so a merge that changes nothing keeps it and any other change ends it. With no ID, what this tree has proved is not run again,
so a run that was cut goes on. A fault stays for its tree, also when a later run holds: what holds only at times is not proved.

  python3 xtask/check/accept.py                    each criterion that costs nothing and has no proof yet
  python3 xtask/check/accept.py --paid cached      one that asks a model
  python3 xtask/check/accept.py --owner amazes "<his words>"   what the owner said of it
  python3 xtask/check/accept.py --broke f5303fb never-silent   the checks of now on the furb of that revision, where each must find a fault, or it
                                             does not see what was repaired since. It keeps no proof
  python3 xtask/check/accept.py --control          the judge itself: a check that fails, hangs, is missing or shows no control, and a proof of another tree"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.accept]
# when = "commit"
# reads = []
# args = ["--control"]
# ///
import json, os, pathlib, re, subprocess, sys, tempfile, time, tomllib
from kills import ROOT, TMP

PROOFS = TMP / "furb-accept"
MOST = 7200  # seconds, after which a check stands still, and that is a fault
SEEN = re.compile(r"(?i)\bcontrol\b.*\b(?:is|are) seen\b")
COSTS = {"paid": "its check costs a model: --paid runs it", "asked": "its check takes the whole machine: it runs only when it is named"}
OTHER = "FURB", "FURB_BIN", "FURB_ROOT"  # each names another furb than the one of this tree

def table(text):
  rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in text.splitlines() if re.match(r"\| [a-z-]+ \|", line)]
  if len(rows) < 2 or any(len(row) not in (2, 4) for row in rows): sys.exit("AGENTS.md holds no table of the criteria")
  if len(rows[0]) == 4: return rows  # a planted one, or that of an older revision
  checks = tomllib.loads((ROOT / "xtask/check/criteria.toml").read_text())
  if other := {row[0] for row in rows} ^ {*checks}: sys.exit(f"AGENTS.md and xtask/check/criteria.toml do not name the same criteria: {', '.join(sorted(other))}")
  return [[*row, checks[row[0]]["bound"], checks[row[0]]["check"]] for row in rows]

def git(*words): return subprocess.run(["git", *words], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()

def tree():
  """The name of the content of this folder, or nothing while something in it is not committed."""
  return "" if git("status", "--porcelain") else git("rev-parse", "HEAD^{tree}")

def proof(at, name):
  """What was seen of a criterion on that tree, or None."""
  try: return json.loads((PROOFS / at / f"{name}.json").read_text()) if at else None
  except FileNotFoundError: return None

def keep(at, name, state, why, **more):
  """Keep what a run or the owner said. A fault stays."""
  if state not in ("holds", "FAULT") or (old := proof(at, name)) and old["state"] == "FAULT": return
  path = PROOFS / at / f"{name}.json"
  path.parent.mkdir(parents=True, exist_ok=True)
  new = path.with_suffix(f".{os.getpid()}")
  new.write_text(json.dumps({"state": state, "why": why, "commit": git("rev-parse", "HEAD"), "at": time.strftime("%F %T"), **more}, indent=1))
  new.replace(path)

def lacks(at, name, check):
  """Why a criterion is not proved on a tree, or nothing."""
  if got := proof(at, name): return "" if got["state"] == "holds" else f"FAULT {got['why']} (at {got['at']})"
  if others := sorted(PROOFS.glob(f"*/{name}.json"), key=lambda path: path.stat().st_mtime):
    last = json.loads(others[-1].read_text())
    return f"{last['state']} on another tree alone, that of {last['commit'][:9]} at {last['at']}"
  return "no check yet" if check == "-" else check if check.startswith(("open:", "owner:")) else "its check never ran to its end here"

def judged(check, may=(), most=MOST, env=None):
  """The state of a criterion, and why. may holds the costs that who called takes."""
  if check == "-": return "open", "no check yet"
  if check.startswith(("open:", "owner:")): return "open", check
  cost, _, command = check.partition(":")
  if cost in COSTS:
    if cost not in may: return "open", COSTS[cost]
    check = command.strip()
  try: got = subprocess.run(check, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=most, env=env)
  except subprocess.TimeoutExpired: return "FAULT", f"no end after {most} s: {check}"
  lines = [line.strip() for line in (got.stdout + got.stderr).splitlines() if line.strip()] or ["it said nothing"]
  if got.returncode: return "FAULT", next((line.partition("FAULT")[2].strip(" :") for line in lines if "FAULT" in line), lines[-1])
  return ("holds", lines[-1]) if any(map(SEEN.search, lines)) else ("open", f"it ends well and shows no control that it saw: {lines[-1]}")

def control():
  global PROOFS
  fine = "echo the control is seen"
  want = {fine: "holds", "true": "open", f"{fine}; echo FAULT one; echo two; exit 1": "FAULT", "sleep 9": "FAULT", "no-such-check": "FAULT", "-": "open", "open: why": "open", "owner: why": "open", f"paid: {fine}": "open", f"asked: {fine}": "holds"}
  got = {check: judged(check, ["asked"], 1) for check in want}
  wrong = [f"{check} is {said}" for check, said in got.items() if said[0] != want[check]]
  if judged(f"asked: {fine}")[0] != "open": wrong.append("a check that takes the machine runs unasked")
  if [said[1] for said in got.values() if said[1] == "one"] != ["one"]: wrong.append("the first fault is not told")
  with tempfile.TemporaryDirectory() as folder:
    PROOFS = pathlib.Path(folder)
    keep("a", "x", "holds", "fine"); keep("a", "y", "open", "skipped"); keep("a", "z", "FAULT", "bad"); keep("a", "z", "holds", "fine")
    told = {(at, name): lacks(at, name, fine) for at, name in (("a", "x"), ("a", "y"), ("a", "z"), ("b", "x"), ("", "x"))}
  if told.pop(("a", "x")): wrong.append("a proof of this tree does not count")
  wrong += [f"{name} counts as proved on the tree {at!r}" for (at, name), why in told.items() if not why]
  print(*[f"FAULT the judge is wrong: {one}" for one in wrong] or [f"{len(want)} checks and {len(told) + 1} proofs are judged right, and each control is seen"], sep="\n")
  return bool(wrong)

def built():
  """Build this tree, as the checks run it."""
  for more in [], ["--release"]:
    got = subprocess.run(["lockf", "-k", str(TMP / "furb-v2-build.lock"), "nice", "-n", "10", "cargo", "build", "-j", "4", "-p", "furb", *more], cwd=ROOT, capture_output=True, text=True)
    if got.returncode: sys.exit(f"furb does not build:\n{got.stderr[-1500:]}")

def main():
  words = sys.argv[1:]
  if "--control" in words: return control()
  rows, at, old, env = table((ROOT / "AGENTS.md").read_text()), tree(), "", None
  names = [row[0] for row in rows]
  if words[:1] == ["--owner"]:
    if len(words) != 3 or words[1] not in names or not rows[names.index(words[1])][3].startswith("owner:"): sys.exit("say --owner, a criterion that waits for him, and his words")
    if not at: sys.exit("commit first: his word is about one tree")
    return keep(at, words[1], "holds", words[2], by="owner")
  if "--ready" in words:
    left = [(name, why) for name, _, _, check in rows if (why := lacks(at, name, check))]
    for name, why in left: print(f"{name:17} {why[:300]}")
    print(f"{len(rows) - len(left)} of {len(rows)} criteria are proved on", f"the tree of {git('rev-parse', '--short', 'HEAD')}" if at else "no tree: something here is not committed")
    return bool(left)
  if words[:1] == ["--broke"]:
    from breaks import old_build
    old, folder = old_build(words[1])
    words, env = words[2:], {**os.environ, "FURB": str(folder / "target/debug/furb"), "FURB_BIN": str(folder / "target/debug/furb"), "FURB_ROOT": str(folder)}
  paid, wanted, count = "--paid" in words, [word for word in words if word != "--paid"], dict.fromkeys(("holds", "FAULT", "open"), 0)
  if unknown := set(wanted) - {*names}: sys.exit(f"no criterion is named {sorted(unknown)}")
  if old or any(name in os.environ for name in OTHER): at = ""
  else: built()
  for name, _, _, check in rows:
    if wanted and name not in wanted: continue
    began, kept = time.monotonic(), None if wanted else proof(at, name)
    state, why = (kept["state"], f"{kept['why']} (seen at {kept['at']})") if kept else judged(check, ["paid"] * paid + ["asked"] * (name in wanted), env=env)
    took = time.monotonic() - began
    if not kept and at and at == tree(): keep(at, name, state, why, check=check, took=round(took, 1), load=round(os.getloadavg()[0], 1))
    count[state] += 1
    print(f"{state:5} {name:17} {took:6.1f} s  {why[:300]}", flush=True)
  print(", ".join(f"{n} {state}" for state, n in count.items()), "of", sum(count.values()), "" if at or old else "and no proof is kept, since something here is not committed or another furb is named")
  if old:
    print(f"{count['holds']} hold on {old} too, so they do not see what was repaired since" if count["holds"] else f"each check that ran finds a fault on {old}")
    return count["holds"] > 0 or not count["FAULT"]
  return count["FAULT"] > 0

if __name__ == "__main__": sys.exit(main())
