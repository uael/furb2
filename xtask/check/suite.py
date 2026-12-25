"""suite.py: the whole suite on each push to main, played at GitHub, and its verdict to who can repair it. .github/workflows/suite.yml is the other half, and macs.yml plays there what needs macOS.

  plan          there: the checks that no run proved yet on these files, in groups that end together, for the matrix of the workflow
  play NAME..   there: plays them, and each one that is red for the first time and met no bound once more by itself, since a busy machine breaks some. Each verdict goes to origin as soon as its group ends
  end           there: how each job of the run ended
  watch         here: what became red since the last look, as [name of an agent, text] in JSON. A run that goes on is read too, group by group
  held NAME..   here: ends with 0 when these checks held there on the files that they read now, and else says which did not

A check that held is not played again before a file that it reads changes: its proof goes from run to run in a cache. `on = "mac"` in the head of a check plays it on macOS, `on = "cargo"` beside the tests, whose machine keeps what cargo compiled for the next run, and `on = "here"` never there,
since it needs a login or a session of this machine. While a run goes on GitHub holds the newest push alone back, and that one proves those before it too."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: the workflow and the expert of the tools call it
# ///
import importlib, json, math, os, pathlib, re, subprocess, sys, time
sys.dont_write_bytecode = True
import cloud
door = importlib.import_module("all")  # all.py, whose name is also a function of Python

GROUPS, RARE, MACS = 14, 9, 3  # machines at once, for a push, for what plays four times a day, whose 14 held back the run of a push, and with macOS. GitHub gives 20 to an account that pays nothing, 5 of them with macOS, and a play of somebody needs some
GOAL = 45  # seconds that a group shall take
AGAIN = 60  # seconds after which no red check of a group begins its second play, so many that are red hold back no verdict
CORES = {"ubuntu-latest": 4, "macos-15": 3}
STEADY = 8  # runs on end in which a check that broke must hold, before a commit is named as what broke it
READS = 30  # seconds after which a look keeps what it read and leaves the rest to the next one
SHELF = "refs/verdicts/"  # RUN-ATTEMPT-GROUP at origin: `verdicts`, and `out` with all that the checks said

def due():
  files = door.tree("plan")
  checks = door.found(files)
  wanted = ["commit", "change", "after"] if os.environ.get("GITHUB_EVENT_NAME") == "push" else ["rare"]
  named = os.environ.get("NAMED", "").split()  # by hand: `gh workflow run suite.yml -f checks='uses-1 uses-2'`
  part = {"push": ("", "cargo")}.get(os.environ.get("GITHUB_EVENT_NAME")) if os.environ.get("PART") != "mac" else ("mac",)  # those on macOS took 18 minutes where all others had their verdict after 8, so a push has two runs, and none waits for the other
  if unknown := [name for name in named if name not in checks]: sys.exit(f"no check has the name {' or '.join(unknown)}")
  return [(name, check) for name, check in checks.items() if (name in named if named else check["when"] in wanted) and check.get("on") != "here" and (not part or (check.get("on") or "") in part) and not door.proof(name, door.number(files, check["places"])).exists()]

def spread(work, many):
  """The names of work in groups of like length: the longest first, each to the group that has the least."""
  groups = [[0, []] for _ in range(many)]
  for name in sorted(work, key=lambda name: -work[name]): (least := min(groups, key=lambda group: group[0]))[0] += work[name]; least[1].append(name)
  return [names for _, names in groups]

def grouped(rows, machine, most):
  work = {name: max(1, door.cost(name)[0] * door.weight((name, check), CORES[machine]) / CORES[machine]) for name, check in rows}  # by the clock, since most wait more than they compute
  return [{"machine": machine, "cargo": "", "checks": " ".join(names)} for names in spread(work, min(most, len(rows), math.ceil(sum(work.values()) / GOAL)))]

def plan():
  rows = due()
  rust = lambda name, check: name in door.OWN or check["builds"] == "tests" or check.get("on") == "cargo"
  slow = [name for name, check in rows if rust(name, check)]
  groups = [{"machine": "ubuntu-latest", "cargo": kind, "checks": " ".join(names)} for kind, names in (("lint", [n for n in slow if n in ("lint", "docs")]), ("tests", [n for n in slow if n not in ("lint", "docs")])) if names]
  rest = [row for row in rows if row[0] not in slow]
  groups += grouped([row for row in rest if row[1].get("on") != "mac"], "ubuntu-latest", GROUPS if os.environ.get("GITHUB_EVENT_NAME") == "push" else RARE) + (macs := grouped([row for row in rest if row[1].get("on") == "mac"], "macos-15", MACS))
  print(f"{len(rows)} checks to play in {len(groups)} groups", *(f"  {group['machine']} {group['checks']}" for group in groups), sep="\n", file=sys.stderr)
  print(f"groups={json.dumps(groups)}\nmac={str(bool(macs)).lower()}\nkey={cloud.key('HEAD')}\nkey-mac={cloud.key('HEAD', mac=True)}")

def verdicts(text):
  """What each check said, by its name: whether it held, and its lines."""
  found = {}
  for part in re.split(r"(?m)^(?=[\w-]+: (?:holds|fails)\b)", text)[1:]:
    head, *lines = part.rstrip().split("\n")
    name, _, said = head.partition(": ")
    lines = [line.strip()[:400] for line in lines if line.startswith("  ")]
    faults = [line for line in lines if door.NAMED.search(line)][:6]
    found[name] = {"held": said.startswith("holds"), "head": said, "said": faults + [line for line in lines[-6:] if line not in faults]}  # what broke is named first or last, and what held stands between
  return found

def git(*words, **more): return subprocess.run(["git", *words], cwd=door.ROOT, capture_output=True, text=True, **more).stdout.strip()

def words():
  """git in the repository that holds the verdicts alone, as they stand at origin now. In that of the work each look took the lock of its packed refs, for which a commit of a landing then waited in vain."""
  home = above()
  while (origin := subprocess.run(["git", "remote", "get-url", "origin"], cwd=home, capture_output=True, text=True).stdout.strip()) and (pathlib.Path(origin) / ".git").is_dir(): home = pathlib.Path(origin)  # the copy of a try
  if not (at := cloud.shelf(home) / "verdicts.git").exists(): subprocess.run(["git", "init", "-q", "--bare", at], check=True)
  subprocess.run(["git", "--git-dir", at, "fetch", "-q", "--no-tags", "--prune", origin, f"+{SHELF}*:{SHELF}*"], check=True, timeout=50)
  return at, lambda *asked, **more: subprocess.run(["git", "--git-dir", at, *asked], stdout=subprocess.PIPE, **{"text": True, "check": True} | more).stdout

def tells(kind, **files):
  """Puts files under a name of this run at origin, where the watch finds them by one `git fetch`. It is no branch, and it asks nothing of the API, whose 5,000 calls an hour all programs of a person share."""
  rows = "".join(f"100644 blob {git('hash-object', '-w', '--stdin', input=text)}\t{name}\n" for name, text in files.items())
  made = git("-c", "user.name=suite", "-c", "user.email=suite@localhost", "commit-tree", git("mktree", input=rows), "-m", f"The suite on {os.environ['GITHUB_SHA'][:9]}")
  subprocess.run(["git", "push", "-q", "origin", f"{made}:{SHELF}{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}-{kind}"], cwd=door.ROOT, check=True)

def last(names):
  """What the newest run that played each of these checks said of it."""
  look = words()[1]
  found, refs = {}, [ref for ref in look("for-each-ref", "--format=%(refname)", SHELF).split("\n") if ref and not ref.endswith("-end")]
  refs.sort(key=lambda ref: -int(ref[len(SHELF):].split("-")[0]))
  text = look("cat-file", "--batch=%(objectsize)", input="".join(f"{ref}:verdicts\n" for ref in refs).encode(), text=False)  # one git for all: with one for each a look took two minutes on a busy machine
  while text:
    size, _, text = text.partition(b"\n")
    for name, one in json.loads(text[:int(size)])["found"].items(): found.setdefault(name, one)
    text = text[int(size) + 1:]
  return {name: found[name] for name in names if name in found}

def play(names):
  texts = []
  def runs(*names):
    got = subprocess.run(["uv", "run", "-q", "--no-project", "xtask/check/all.py", *names], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
    texts.append(got); print(got, flush=True)
    return verdicts(got) or {name: {"held": False, "head": "said nothing", "said": got.strip().split("\n")[-14:]} for name in names}
  files = door.tree("play"); checks = door.found(files)
  found = runs(*names)
  found |= {name: {"held": False, "head": "gave no verdict", "said": []} for name in names if name not in found}
  until, before = time.monotonic() + AGAIN, {name for name, one in last(reds).items() if not one["held"]} if (reds := {name for name, one in found.items() if not one["held"]}) else {}  # a second play of one that was red before says nothing new, and it took a third of the time of all machines
  for name in sorted((name for name, one in found.items() if not one["held"]), key=door.cost):
    if name in before or time.monotonic() > until or "stopped" in found[name]["head"]: found[name]["once more"] = False; continue  # one that met its bound would hold the machine for four minutes more
    again = runs(name).get(name, found[name])
    found[name] = again | {"once": found[name]["said"][:3] or [found[name]["head"]]} if again["held"] else again
  for name, one in found.items(): one |= {"places": checks[name]["places"], "file": checks[name].get("file", "crates"), "on": checks[name].get("on") or ""}
  tells(os.environ["GROUP"], verdicts=json.dumps({"sha": os.environ["GITHUB_SHA"], "found": found}), out="\n".join(texts))
  return any(not one["held"] for one in found.values())

def end():
  """The last word of a run: how each of its jobs ended, for a machine that gave no verdict. The words of runs that are long over go."""
  needs = json.loads(os.environ["NEEDS"])
  tells("end", verdicts=json.dumps({"sha": os.environ["GITHUB_SHA"], "groups": json.loads(needs["plan"]["outputs"].get("groups") or "[]"), "jobs": {name: one["result"] for name, one in needs.items()}}))
  refs = [row.split("\t")[1] for row in git("ls-remote", "origin", SHELF + "*").split("\n") if row]
  runs = sorted({int(ref[len(SHELF):].split("-")[0]) for ref in refs})[:-40]
  if olds := [f":{ref}" for ref in refs if int(ref[len(SHELF):].split("-")[0]) in runs]: subprocess.run(["git", "push", "-q", "origin", *olds], cwd=door.ROOT)

def kept(home): return cloud.shelf(home) / "suite.json"

def known(home): return {"seen": [], "green": {}, "red": {}, "shaky": {}, "once": {}} | json.loads(kept(home).read_text() if kept(home).exists() else "{}")

def above(): return pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")).parent

def watch():
  home, told, state = above(), {}, known(above())
  cloud.going(home); at, look = words()
  landed = {row["title"]: row["who"] for row in map(json.loads, (home / ".git/team/lines.jsonl").read_text().splitlines()[-6000:]) if row.get("kind") == "landed" and row.get("ok")}
  address = re.sub(r"^git@([^:]+):|\.git$", lambda m: f"https://{m[1]}/" if m[1] else "", git("remote", "get-url", "origin"))
  def red(name, one, sha, ref):
    """Who made it red: of the commits since it held those that changed a file that its fault names, else what it reads. The owner of the check alone hears of one that never held there, that was stopped at its bound, or that more than two could have broken: one stopped check had once told eight agents."""
    if name in state["red"]: return
    state["red"][name] = sha
    held = state["green"].get(name + one.get("on", ""))  # one that moved to another machine never held there
    since = lambda places: [row.split("\t") for row in git("log", "--no-merges", "--format=%h\t%s", f"{held}..{sha}", "--", *places).split("\n") if row] if held and places else []
    named = sorted({path for line in one["said"] for path in re.findall(r"[\w.-]+(?:/[\w.-]+)+\.\w+", line)} - {one["file"]})
    makers, shaky = {}, state["shaky"].get(name, 0) or "stopped" in one["head"]
    for commit, title in since(named) or since([*filter(None, one["places"])]): makers.setdefault(landed.get(title, door.owner((named or [one["file"]])[0])), []).append(f"{commit} {title}")
    if shaky or len(makers) > 2: makers = {door.owner(one["file"]): [row for rows in makers.values() for row in rows]}
    first = "\n".join(f"  {line}" for line in one["said"][:8])
    why = f"It held on {held[:9]}{', but chance or its bound breaks it too' * bool(shaky)}" if held else "It never held there, so the check itself can be wrong on that machine, and .github/AGENTS.md says what it lacks"
    for who, own in (makers or {door.owner(one["file"]): []}).items():
      since = f" Of what it reads, {'these changed' if len(makers) == 1 and who == door.owner(one['file']) else 'you changed'} since: {'; '.join(own[-4:])}." + f" So did {', '.join(sorted(makers.keys() - {who}))}." * (len(makers) > 1) if own else ""
      told.setdefault(who, []).append(f"`{name}` is red on main at {sha[:9]}, {'twice in a row' if one.get('once more', True) else 'at its one play'} at GitHub: {one['head']}. {why}.{since}\n{first}\n  See it here: `cargo xtask try main -- cargo xtask check {name}`. All that it said there: `git --git-dir {os.path.relpath(at, home)} show {ref}:out`")
  order = lambda ref: (int(ref[len(SHELF):].split("-")[0]), ref.endswith("-end"))
  refs = sorted(filter(None, look("for-each-ref", "--format=%(refname)", SHELF).split("\n")), key=order)
  began, seen = time.monotonic(), {*state["seen"]}
  for ref in refs:
    if ref in seen: continue
    if time.monotonic() - began > READS: break  # the next look goes on from here. With no such bound each look at a load of 300 was cut, kept nothing of what it had read, and nobody heard of any fault for an hour
    seen.add(ref)
    one = json.loads(look("show", f"{ref}:verdicts")); run = ref[:-4]
    if not ref.endswith("-end"):
      for name, row in one["found"].items():
        if not row["held"]: red(name, row, one["sha"], ref); state["shaky"][name] = STEADY; continue
        state["green"][name + row.get("on", "")] = one["sha"]; state["red"].pop(name, None)
        state["shaky"][name] = STEADY if row.get("once") else max(0, state["shaky"].get(name, 0) - 1)
        if row.get("once"): state["once"][name] = state["once"].get(name, 0) + 1
        if row.get("once") and state["once"][name] % 3 == 0: told.setdefault("dx", []).append(f"`{name}` failed once at GitHub in {state['once'][name]} runs, the last on {one['sha'][:9]}, and held each time when it played alone: {' | '.join(row['once'])[:600]}")
    else:
      silent = [group["checks"] for n, group in enumerate(one["groups"]) if f"{run}-{n}" not in refs]
      if silent or "failure" in [one["jobs"][name] for name in ("plan", "furb-mac")]: told.setdefault("dx", []).append(f"The suite on {one['sha'][:9]} gave no verdict on {'; '.join(silent) or 'any check'}: {one['jobs']}. {address}/actions/runs/{run[len(SHELF):].split('-')[0]}")
  state["seen"] = [ref for ref in refs if ref in seen]
  new = kept(home).with_suffix(".new"); new.write_text(json.dumps(state)); new.replace(kept(home))
  print(json.dumps([[who, "\n\n".join(texts)] for who, texts in told.items()]))

def held(names):
  """Whether these checks, with all their shares, held at GitHub on files that did not change since."""
  state, checks, wrong = known(above()), door.found(door.tree("held")), []
  for name in [part for name in names for part in checks[name].get("shares", [name])]:
    sha = state["green"].get(name)
    if name in state["red"]: wrong.append(f"{name} is red there since {state['red'][name][:9]}")
    elif not sha: wrong.append(f"{name} never held there")
    elif subprocess.run(["git", "diff", "--quiet", sha, "HEAD", "--", *filter(None, checks[name]["places"])], cwd=door.ROOT).returncode: wrong.append(f"{name} held on {sha[:9]}, and what it reads changed since")
  print(*(wrong or [f"{' '.join(names)} held at GitHub on these files, where a check fails unless its control is seen"]), sep="\n")
  return bool(wrong)

if __name__ == "__main__":
  door.PROOFS = pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "xtask"; door.PROOFS.mkdir(exist_ok=True)
  match sys.argv[1:]:
    case ["plan"]: plan()
    case ["play", *names]: sys.exit(play(names))
    case ["end"]: end()
    case ["watch"]: watch()
    case ["held", *names] if names: sys.exit(held(names))
    case _: sys.exit(__doc__)
