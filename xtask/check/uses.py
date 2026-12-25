"""uses: does each thing that a person and his agents do with a harness in a week of real work have a check that passes here?

  python3 xtask/check/uses.py                 each use that has no case, the most used first, with who owns it
  python3 xtask/check/uses.py --run           what the last play at GitHub said of each use, for the criterion takes-over. It plays none, and `gh workflow run suite.yml` begins the next play
  python3 xtask/check/uses.py --play [FILE..] play the cases of the uses, or those of these files alone, each use with its own verdict

xtask/check/uses.toml is the table: a use, how often a week held it, and its case. xtask/check/orders.py plays each scene and each planted fault of a kit too. A use is judged by its own case, on one commit: by its
whole file it was red for the case of somebody else, or since that file was stopped at its bound, and 44 of 55 told nothing. The control is planted at each run: a use with a case that does not exist, a
word that no fault holds, and with --run a share that nobody played. That he works a day here with no need of the old one is for him to say, so this tells it and judges the rest."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.uses]
# when = "rare"
# builds = true
# split = 2
# reads = ["kits", "xtask/check"]
# args = ["--play"]
# [tool.furb.uses-mac]
# when = "rare"
# on = "mac"
# builds = true
# reads = ["kits", "xtask/check"]
# args = ["--play", "mac"]
# ///
import os, sys
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])
import functools, importlib, json, re, subprocess, time, tomllib
from concurrent.futures import ThreadPoolExecutor
from kills import ROOT, share
from lessons import missing
sys.dont_write_bytecode = True

PLANT = {"use": "planted", "n": 1, "case": "xtask/check/breaks.py no_such_case"}
SHELF = "refs/verdicts/"  # as xtask/check/suite.py names what each machine said: RUN-ATTEMPT-GROUP
FIRST = {"xtask/check/orders.py": ["1", "uses", "--plants"]}  # the words of a file before the names of its cases

def lacks(row):
  """Why a use has no check, or nothing."""
  if "case" not in row: return row["see"] if row.get("lane") else "it names no case and no lane"
  told = missing({"case": row["case"]})
  return "; ".join(told) + (f": {row['see']}" if "see" in row else "") if told else ""

def played(row):
  """The file that plays the case of a use, and the name of that case there."""
  path, _, name = row["case"].partition(" ")
  return re.sub(r"^kits/\w+/check\.py$", "xtask/check/orders.py", path), name

@functools.cache
def head(path):
  """The first table in the head of a check: one for a Mac plays there, and one that names no case plays with its own words."""
  return next(iter(tomllib.loads(re.sub(r"(?m)^#", "", re.search(r"(?ms)^# /// script$(.*?)^# ///$", (ROOT / path).read_text())[1])).get("tool", {}).get("furb", {}).values()), {})

def files(rows, mac=False):
  """The files that play the cases of the uses, on Linux or on a Mac."""
  return sorted({path for row in rows for path, _ in [played(row)] if (head(path).get("on") == "mac") == mac})

def broken(names, text):
  """Which of these cases broke in what their file said. A fault that names none of them breaks each."""
  red = {name: found[-1].strip() for name in names if name and (found := re.findall(rf"(?m)^\s*(?:planted(?: in [\w.]+)?: )?({re.escape(name)}: (?!holds\b|exit \d+ in [\d.]+ s$).*)$", text))}
  return red or dict.fromkeys(names, next((line.strip() for line in reversed(text.splitlines()) if line.strip()), "it said nothing"))

def play(rows, paths):
  """Plays the cases of these files, two files at once, and says each use that is red."""
  def one(path):
    names, began = sorted({played(row)[1] for row in rows if played(row)[0] == path}), time.monotonic()
    got = subprocess.run(["uv", "run", "-q", "--no-project", path, *FIRST.get(path, []), *(filter(None, names) if any(names) else head(path).get("args", []))], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    print(f"{path}: {len(names)} cases, {'red' if got.returncode else 'no fault'}, {time.monotonic() - began:.0f} s", flush=True)
    return path, broken(names, got.stdout) if got.returncode else {}
  with ThreadPoolExecutor(2) as pool: told = dict(pool.map(one, paths))
  mine = [row for row in rows if played(row)[0] in paths]
  red = [(row, told[path][name]) for row in mine for path, name in [played(row)] if name in told[path]]
  for row, why in red: print(f"FAULT {row['use']} | {row['case']} | {why[:300]}")
  print(f"{len(mine) - len(red)} of {len(mine)} uses hold here")
  return bool(red)

def said(name, runs, show):
  """The newest word on a share: its commit, and why each use of it is red. None when nobody played it."""
  for ref, one in runs:
    if name not in one.get("found", {}): continue
    row = one["found"][name]
    red = dict(line.split(" | ", 1) for line in re.findall(r"(?m)^\s*FAULT (.+? \| .+)$", show(f"{ref}:out")))
    return one["sha"], {} if row["held"] else red or {"": row["head"]}

def told(rows):
  """What the last play at GitHub said of each use that does not hold, and on which commits."""
  git = lambda *words: subprocess.run(["git", *words], cwd=ROOT, capture_output=True, text=True).stdout
  subprocess.run(["git", "fetch", "-q", "--no-tags", "origin", f"+{SHELF}*:{SHELF}*"], cwd=ROOT, timeout=50)
  asked = "".join(f"{ref}:verdicts {ref}\n" for ref in git("for-each-ref", "--format=%(refname)", SHELF).split())
  all_said = subprocess.run(["git", "cat-file", "--batch=%(rest)"], input=asked, cwd=ROOT, capture_output=True, text=True).stdout  # one process: with one for each of 71 verdicts this did not end in 100 s at a load of 400
  runs = sorted(((ref, json.loads(one)) for ref, one in re.findall(r"(?m)^(refs/\S+)\n(\{.*\})$", all_said)), key=lambda run: run[0][len(SHELF):].split("-")[:2], reverse=True)
  door, faults, on = importlib.import_module("all"), {}, set()  # all.py, whose name is also a function of Python
  checks = door.found(door.tree("uses"))
  if not runs: sys.exit("FAULT no verdict came from GitHub")
  if said("uses-planted", runs, None) or said("a", [("r", {"sha": "s", "found": {"a": {"held": False}}})], lambda what: "  FAULT u | f c | why") != ("s", {"u": "f c | why"}): sys.exit("FAULT a share that nobody played has a verdict, or a red use none")
  for part, paths in (("1", files(rows)[::2]), ("2", files(rows)[1::2]), ("mac", files(rows, mac=True))):
    mine, word = [row["use"] for row in rows if played(row)[0] in paths], said(f"uses-{part}", runs, lambda what: git("show", what))
    if not word: faults |= dict.fromkeys(mine, "nobody played it at GitHub yet"); continue
    sha, red = word; on.add(sha[:9])
    if subprocess.run(["git", "diff", "--quiet", sha, "HEAD", "--", *filter(None, checks[f"uses-{part}"]["places"])], cwd=ROOT).returncode: on.add(f"{sha[:9]}, and what it reads changed since")
    faults |= {use: red.get(use, red.get("")) for use in mine if use in red or "" in red}
  return faults, sorted(on)

def main():
  rows = [{"who": who, **row} for who, some in tomllib.loads((ROOT / "xtask/check/uses.toml").read_text()).items() for row in some]
  faults, on = {row["use"]: why for row in rows if (why := lacks(row))}, []
  if not lacks(PLANT) or len({row["use"] for row in rows}) < len(rows): sys.exit("FAULT the judge takes a case that does not exist, or a use stands twice")
  if [*broken(["a", "b"], "a: holds (1 s)\n  planted in x: b: NOT SEEN")] != ["b"] or [*broken(["a", "b"], "a: holds\nTraceback")] != ["a", "b"]: sys.exit("FAULT the judge takes a red case for one that holds")
  whole = [row for row in rows if row["use"] not in faults]
  if "--play" in sys.argv:
    words = sys.argv[sys.argv.index("--play") + 1:]
    return play(whole, files(whole, mac=True) if words == ["mac"] else words or share(files(whole)))
  if "--run" in sys.argv: more, on = told(whole); faults |= more
  for row in sorted(rows, key=lambda row: -row["n"]):
    if why := faults.get(row["use"]): print(f"FAULT {row['n']:,} times, {row['who']}: {row['use']}. Lane {row.get('lane', 'of that check')}: {why}")
  print(f"{len(rows) - len(faults)} of {len(rows)} uses of a week {'pass at GitHub on ' + ' and '.join(on or ['no commit']) if '--run' in sys.argv else 'have a case here'}, {len(faults)} do not. The control is seen: a use with no case is a fault")
  print("waits for the owner: that he works a day here with no need of the old one")
  return bool(faults) or any("changed since" in one for one in on)

if __name__ == "__main__": sys.exit(main())
