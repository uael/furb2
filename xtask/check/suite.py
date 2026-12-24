"""suite.py: the whole suite on each push to main, played at GitHub, and its verdict to who can repair it. .github/workflows/suite.yml is the other half.

  plan          there: the checks that no run proved yet on these files, in groups that end together, for the matrix of the workflow
  play NAME..   there: plays them, and each red one once more by itself, since a busy machine breaks some. Its last line holds each verdict
  watch         here: what became red since the last look, as [name of an agent, text] in JSON. A run that goes on is read too, group by group

A check that held is not played again before a file that it reads changes: its proof goes from run to run in a cache. `on = "mac"` in the head of a check plays it on macOS, and `on = "here"` never there,
since it needs a login or a session of this machine. While a run goes on GitHub holds the newest push alone back, and that one proves those before it too."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: the workflow and the expert of the tools call it
# ///
import importlib, json, math, pathlib, re, subprocess, sys
sys.dont_write_bytecode = True
import cloud
door = importlib.import_module("all")  # all.py, whose name is also a function of Python

GROUPS, MACS = 14, 2  # machines at once. GitHub gives 20 to an account that pays nothing, 5 of them with macOS, and a play of somebody needs some
GOAL = 45  # seconds that a group shall take
CORES = {"ubuntu-latest": 4, "macos-15": 3}
MARK = "== VERDICTS "

def due():
  files = door.tree("plan")
  checks = door.found(files)
  return [(name, check) for name, check in checks.items() if check["when"] in ("commit", "change", "after") and check.get("on") != "here" and not door.proof(name, door.number(files, check["places"])).exists()]

def grouped(rows, machine, most):
  """Checks in groups of like length: the longest first, each to the group that has the least."""
  work = lambda name: max(1, math.prod(door.cost(name))) / CORES[machine]
  many = min(most, len(rows), math.ceil(sum(work(name) for name, _ in rows) / GOAL))
  groups = [[0, []] for _ in range(many)]
  for name, _ in sorted(rows, key=lambda row: -work(row[0])): (least := min(groups, key=lambda group: group[0]))[0] += work(name); least[1].append(name)
  return [{"machine": machine, "cargo": "", "checks": " ".join(names)} for _, names in groups]

def plan():
  rows = due()
  rust = lambda name, check: name in door.OWN or check["builds"] == "tests"
  slow = [name for name, check in rows if rust(name, check)]
  groups = [{"machine": "ubuntu-latest", "cargo": kind, "checks": " ".join(names)} for kind, names in (("lint", [n for n in slow if n in ("lint", "docs")]), ("tests", [n for n in slow if n not in ("lint", "docs")])) if names]
  rest = [row for row in rows if row[0] not in slow]
  groups += grouped([row for row in rest if row[1].get("on") != "mac"], "ubuntu-latest", GROUPS) + (macs := grouped([row for row in rest if row[1].get("on") == "mac"], "macos-15", MACS))
  print(f"{len(rows)} checks to play in {len(groups)} groups", *(f"  {group['machine']} {group['checks']}" for group in groups), sep="\n", file=sys.stderr)
  print(f"groups={json.dumps(groups)}\nmac={str(bool(macs)).lower()}\nkey={cloud.key('HEAD')}\nkey-mac={cloud.key('HEAD', mac=True)}")

def verdicts(text):
  """What each check said, by its name: whether it held, and its lines."""
  found = {}
  for part in re.split(r"(?m)^(?=[\w-]+: (?:holds|fails)\b)", text)[1:]:
    head, *lines = part.rstrip().split("\n")
    name, _, said = head.partition(": ")
    found[name] = {"held": said.startswith("holds"), "head": said, "said": [line.strip()[:400] for line in lines if line.startswith("  ")][:14]}
  return found

def play(names):
  def runs(*names):
    got = subprocess.run(["uv", "run", "-q", "--no-project", "xtask/check/all.py", *names], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
    print(got, flush=True)
    return verdicts(got) or {name: {"held": False, "head": "said nothing", "said": got.strip().split("\n")[-14:]} for name in names}
  files = door.tree("play"); checks = door.found(files)
  found = runs(*names)
  found |= {name: {"held": False, "head": "gave no verdict", "said": []} for name in names if name not in found}
  for name in [name for name, one in found.items() if not one["held"]]:
    again = runs(name).get(name, found[name])
    found[name] = again | {"once": found[name]["said"][:3] or [found[name]["head"]]} if again["held"] else again
  for name, one in found.items(): one |= {"places": checks[name]["places"], "file": checks[name].get("file", "crates")}
  print(MARK + json.dumps(found))
  return any(not one["held"] for one in found.values())

def git(*words): return subprocess.run(["git", *words], cwd=door.ROOT, capture_output=True, text=True).stdout.strip()

def watch():
  home, tells = pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")).parent, {}
  kept = cloud.shelf(home) / "suite.json"
  state = json.loads(kept.read_text() if kept.exists() else '{"seen": [], "green": {}, "red": {}}')
  landed = {row["title"]: row["who"] for row in map(json.loads, (home / ".git/team/lines.jsonl").read_text().splitlines()[-6000:]) if row.get("kind") == "landed" and row.get("ok")}
  def red(name, one, sha, url):
    """Who made it red: each commit since it held that changed what it reads. One that never held there is a fault of the check until somebody shows another cause."""
    if name in state["red"]: return
    state["red"][name] = sha
    held = state["green"].get(name)
    rows = [row.split("\t") for row in git("log", "--format=%h\t%s", f"{held}..{sha}", "--", *filter(None, one["places"])).split("\n") if row] if held else []
    makers = {}
    for commit, title in rows: makers.setdefault(landed.get(title, door.owner(one["file"])), []).append(f"{commit} {title}")
    first = "\n".join(f"  {line}" for line in one["said"][:8])
    why = f"It held on {held[:9]}" if held else "It never held there, so the check itself can be wrong on that machine"
    for who, own in (makers or {"dx" if not held else door.owner(one["file"]): []}).items():
      since = f" Of what it reads, you changed since: {'; '.join(own[-4:])}." + f" So did {', '.join(sorted(makers.keys() - {who}))}." * (len(makers) > 1) if own else ""
      tells.setdefault(who, []).append(f"`{name}` is red on main at {sha[:9]}, twice in a row at GitHub: {one['head']}. {why}.{since}\n{first}\n  See it here: `cargo xtask try main -- cargo xtask check {name}`. All that it said: {url}")
  for run in reversed(json.loads(cloud.api("workflows/suite.yml/runs?per_page=6", home))["workflow_runs"]):
    if run["id"] in state["seen"]: continue
    for job in cloud.jobs(home, run["id"]):
      if job["status"] != "completed" or job["id"] in state["seen"] or job["conclusion"] in ("skipped", "cancelled"): continue
      state["seen"].append(job["id"])
      played = job["name"].startswith("play")
      if not played and job["conclusion"] == "success": continue
      lines = [re.sub(r"^\S+Z ", "", line) for line in cloud.api(f"jobs/{job['id']}/logs", home, ok=True).splitlines()]
      found = next((json.loads(line[len(MARK):]) for line in reversed(lines) if line.startswith(MARK)), None)
      if found is None: found = {job["name"]: {"held": False, "head": f"the machine ended as {job['conclusion']}", "said": [line for line in lines if re.search("error|FAULT", line)][:8] or lines[-8:], "places": [""], "file": "xtask/check/suite.py"}}
      for name, one in found.items():
        if one["held"]:
          state["green"][name] = run["head_sha"]; state["red"].pop(name, None)
          if one.get("once"): tells.setdefault("dx", []).append(f"`{name}` failed once at GitHub on {run['head_sha'][:9]} and held when it played alone: {' | '.join(one['once'])[:600]}")
        else: red(name, one, run["head_sha"], job["html_url"])
    if run["status"] == "completed": state["seen"].append(run["id"])
  state["seen"] = state["seen"][-600:]
  new = kept.with_suffix(".new"); new.write_text(json.dumps(state)); new.replace(kept)
  print(json.dumps([[who, "\n\n".join(texts)] for who, texts in tells.items()]))

if __name__ == "__main__":
  door.PROOFS = pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "xtask"; door.PROOFS.mkdir(exist_ok=True)
  match sys.argv[1:]:
    case ["plan"]: plan()
    case ["play", *names]: sys.exit(play(names))
    case ["watch"]: watch()
    case _: sys.exit(__doc__)
