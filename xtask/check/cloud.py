"""cloud.py: commands on a commit, each in a machine of its own at GitHub, so they wait for no place here. `cargo xtask try .. --cloud -- 'COMMAND' 'COMMAND'..` calls it,
and the kit team by `elsewhere` in .furb/furb.toml: a `cargo xtask try` that would wait longer here than it takes there goes by itself.

  python3 xtask/check/cloud.py                      what runs there now, and how long a command would wait here
  python3 xtask/check/cloud.py key                  the name under which a furb of this commit is kept there
  python3 xtask/check/cloud.py elsewhere COMMAND    plays the tries of a shell command there. Its exit code is 69 when nothing ran there

.github/workflows/prove.yml is the other half. Each machine has a furb of this commit, its texts and the interpreter, and is Linux, or macOS with --mac. What needs a session of somebody stays here.
A draft goes there as a commit below refs/drafts/, which is no branch, and goes when its run ends. Whoever reads the repository reads each draft, each command and all that it writes, so a draft or a command that names something private is not sent."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: `cargo xtask try` calls it
# ///
import contextlib, datetime, fcntl, hashlib, json, math, os, pathlib, re, signal, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True
import public

MOST = 1000  # minutes in a month while the repository is private: nobody pays for more than what the account has with no bill. A public one has no bound
EACH = 20  # minutes that one machine can take, as prove.yml bounds it
SLOTS = 20  # machines at once for an account that pays nothing. What is more waits there
TAKES = 75  # seconds from the call to the verdict there, beside those of the command itself: 60 to 90 with a furb that is kept
LOOK = 15  # seconds between two looks. All who wait share one, since a person has 5,000 calls in an hour: at one look a second for each play that the list lacked they were gone in ten minutes, and every play broke
TAIL = 25  # lines of each command that are told, and its whole output lies in a file
SIDE = 3  # commands side by side on one machine: most of ours wait more than they compute, and a play of nine had taken nine of the 20 machines. One with `# alone` at its end has its own
DRAFTS = "refs/drafts/"
SOURCES = ["crates/*.rs", "crates/*.sql", "crates/*/Cargo.toml", "crates/furb-agent/interpreter/renew.py", "crates/furb-agent/interpreter/interpreter.lock", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".cargo"]

class Nothing(Exception):
  """Nothing ran there, and why."""

def said(*words, at=".", ok=False, **env):
  """What a program writes. A fault of the net is tried twice more. Once our calls of this hour are used up GitHub answers none, and who needs one waits until it does."""
  tries = 0
  while tries < 3:
    got = subprocess.run([*map(str, words)], cwd=at, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", env={**os.environ, **env})
    if not got.returncode: return got.stdout
    if not ok and "API rate limit" in got.stderr: time.sleep(60); continue
    if (tries := tries + 1) < 3: time.sleep(3)
  if ok: return ""
  raise Nothing(f"{' '.join(map(str, words[:4]))}: {got.stderr.strip()[-600:]}")

def api(path, home, ok=False): return said("gh", "api", f"repos/{{owner}}/{{repo}}/actions/{path}", at=home, ok=ok)
def shelf(home): (at := home / ".git/cloud").mkdir(exist_ok=True); return at

def runs(home):
  """The last plays there, the newest first."""
  kept = shelf(home) / "runs.json"
  with open(shelf(home) / "runs.lock", "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    if not kept.exists() or time.time() - kept.stat().st_mtime > LOOK:
      got = json.loads(api("workflows/prove.yml/runs?per_page=100", home))["workflow_runs"]
      new = kept.with_suffix(".new"); new.write_text(json.dumps([{"id": one["id"], "name": one["display_title"], "status": one["status"], "private": one["repository"]["private"]} for one in got])); new.replace(kept)
    return json.loads(kept.read_text())

def minutes(job):
  """What GitHub counts for a job: each minute that began."""
  when = lambda name: datetime.datetime.fromisoformat(job[name].replace("Z", "+00:00"))
  return math.ceil(max(0, (when("completed_at") - when("started_at")).total_seconds()) / 60) if job.get("started_at") and job.get("completed_at") else EACH

def jobs(home, run): return json.loads(api(f"runs/{run}/jobs?per_page=100", home))["jobs"]

def used(home):
  """The minutes of this month, and those that what runs now can still take."""
  kept = shelf(home) / "minutes.json"
  known = json.loads(kept.read_text()) if kept.exists() else {}
  total = 0
  for run in json.loads(said("gh", "run", "list", "-w", "prove", "-L", "1000", "--created", f">={time.strftime('%Y-%m-01', time.gmtime())}", "--json", "databaseId,status", at=home)):
    name = str(run["databaseId"])
    if name in known: total += known[name]; continue
    takes = sum(minutes(job) for job in jobs(home, name))
    if run["status"] == "completed": known[name] = takes
    total += takes
  new = kept.with_name(f"minutes.{os.getpid()}"); new.write_text(json.dumps(known)); new.replace(kept)
  return total

def going(home):
  """How many machines our plays have now. The draft and the run of a play that was killed go, and suite.py watch asks each minute, so they go also when nobody plays again."""
  count, left = 0, []
  for path in shelf(home).glob("*.jobs"):
    with contextlib.suppress(FileNotFoundError):
      n, branch, *run = json.loads(path.read_text() or "[0, null]")
      try: os.kill(int(path.stem), 0); count += n
      except ProcessLookupError:
        path.unlink(); left += [branch] * bool(branch)
        for one in run: said("gh", "run", "cancel", one, at=home, ok=True)  # else it takes a machine there, and nobody reads it
  if left: said("git", "push", "-q", "origin", *(f":{DRAFTS}{branch}" for branch in left), at=home, ok=True)
  return count

def key(at, tree=".", mac=False):
  """The name of the furb of a commit: its sources, and the system."""
  with tempfile.TemporaryDirectory() as own:
    env = {"GIT_INDEX_FILE": f"{own}/index"}
    said("git", "read-tree", at, at=tree, **env)
    return f"furb-{'mac' if mac else 'linux'}-{hashlib.sha256(said('git', 'ls-files', '-s', '--', *SOURCES, at=tree, **env).encode()).hexdigest()[:16]}"

def waits(home):
  """The seconds that a command would wait for a place here, by the lines of the kit team."""
  team = home / ".git/team"
  try: rows = [json.loads(line) for line in (team / "lines.jsonl").read_text().splitlines()[-400:]]
  except (OSError, ValueError): return 0
  held = [row["held"] for row in rows if row["kind"] == "heavy" and "held" in row][-40:]
  return len([*team.glob("*.waits")]) * sum(held) / max(1, len(held)) / max(1, len([*team.glob("place*")]))

def machines(commands):
  """Which commands each machine plays, by their numbers."""
  own = [n for n, command in enumerate(commands) if re.search(r"#[^\n]*\balone\s*$", command)]
  rest = [n for n in range(len(commands)) if n not in own]
  return [[n] for n in own] + [rest[at:at + SIDE] for at in range(0, len(rest), SIDE)]

def plays(at, tree, home, commands, mac=False, raw=False):
  """Plays these commands on a commit of this tree, tells what each said, and gives the highest exit code. home is the main folder, whose origin is at GitHub. With raw it writes what they wrote and nothing else."""
  signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
  told = lambda text: print(f"[{text}]", file=sys.stderr, flush=True)
  groups = machines(commands)
  if any(run["private"] for run in runs(home)[:1]) and (had := used(home)) + EACH * (len(groups) + 1) > MOST:
    raise Nothing(f"{had} of {MOST} minutes of this month are used, and {len(commands)} commands can take {EACH * (len(groups) + 1)}")
  origin = said("git", "remote", "get-url", "origin", at=home).strip()
  lands = not subprocess.run(["git", "merge-base", "--is-ancestor", at, "origin/main"], cwd=home, capture_output=True).returncode
  known = said("git", "rev-parse", "origin/main", at=home).strip()
  if not lands: said("git", "fetch", "-q", "--no-tags", home, "refs/remotes/origin/main", at=tree)  # a clone lacks what others landed since it was made
  found = [] if lands else public.faults(tree, at, "--not", known)
  if found := found + [f"a command holds {kind}" for kind, form in public.kinds(home).items() if form.search("\n".join(commands))]: raise Nothing(public.refusal(found))
  name, many = f"prove-{at[:9]}-{os.getpid()}", going(home)
  mine, run, over = shelf(home) / f"{os.getpid()}.jobs", None, False
  mine.write_text(json.dumps([len(groups), None if lands else name]))
  if many + len(groups) > SLOTS: told(f"{many} machines there are ours already, of {SLOTS}, so some of these wait there")
  try:
    if not lands: said("git", "push", "-q", origin, f"{at}:{DRAFTS}{name}", at=tree)
    furb = key(at, tree, mac)
    built = json.loads(api(f"caches?key={furb}&ref=refs/heads/main", home))["total_count"] > 0
    given = {"commit": at, "name": name, "commands": json.dumps([[commands[n] for n in group] for group in groups]), "key": furb, "built": str(built).lower(), "machine": "macos-15" if mac else "ubuntu-latest"}
    said("gh", "workflow", "run", "prove", "--ref", "main", *[word for one in given.items() for word in ("-f", "=".join(one))], at=home)
    until = time.monotonic() + 120
    while not run:
      if time.monotonic() > until: raise Nothing(f"GitHub began no run {name} in two minutes: gh run list -w prove")
      time.sleep(1); run = next((one["id"] for one in runs(home) if one["name"] == name), None)
    mine.write_text(json.dumps([len(groups), None if lands else name, run]))
    told(f"{len(commands)} command{'s' * (len(commands) > 1)} on {at[:9]} at GitHub{'' if built else ', with a build of furb first'}: gh run view {run}")
    while not over:  # with no bound: each machine ends after EACH minutes, and who is stopped while he waits begins anew at the end of the line
      time.sleep(LOOK); over = (next((one["status"] for one in runs(home) if one["id"] == run), "") or json.loads(api(f"runs/{run}", home))["status"]) == "completed"  # the list lacks one at times that still waits
  finally:
    if run and not over: said("gh", "run", "cancel", run, at=home, ok=True)
    if not lands: said("git", "push", "-q", origin, f":{DRAFTS}{name}", at=tree, ok=True)
    mine.unlink()
  codes, folder, ended, texts = [], pathlib.Path(tempfile.gettempdir()) / name, {job["name"]: job for job in jobs(home, run)}, {}
  folder.mkdir()
  for n, group in enumerate(groups):
    job = ended.get(f"machine {n}")
    text = api(f"jobs/{job['id']}/logs", home, ok=True) if job else ""
    lines = [re.sub(r"^\S+Z ", "", line) for line in text.lstrip("\ufeff").splitlines()]
    for k, one in enumerate(group): texts[one] = job, lines, [i for i, line in enumerate(lines) if re.fullmatch(rf"== (BEGIN {k}|END {k} \d+)", line)]
  for n, command in enumerate(commands):
    job, lines, ends = texts[n]
    if len(ends) < 2:
      why = f"the machine ended as {job['conclusion']}" if job else "no furb was built for it"
      if raw: raise Nothing(f"{why}: gh run view {run} --log-failed")
      codes.append(69); print(f"== it did not play, for {why}: {command}\n" + "\n".join(lines[:next((i + 1 for i, line in enumerate(lines) if line.startswith("##[error]")), len(lines))][-TAIL:] or [said("gh", "run", "view", run, "--log-failed", at=home, ok=True)[-3000:]] * (n == 0)), flush=True); continue
    own = lines[ends[0] + 1:ends[-1]]
    (folder / f"{n}.txt").write_text("\n".join(own)); codes.append(int(lines[ends[-1]].split()[-1]))
    if raw: print("\n".join(own).rstrip(), flush=True)
    else: print(f"== exit {codes[-1]}, {minutes(job)} min, all {len(own)} lines in {folder}/{n}.txt: {command}\n" + "\n".join(line[:600] for line in own[-TAIL:]), flush=True)
  return max(codes)

def elsewhere(command, home):
  """The exit code of a shell command whose tries play there, while all else of it runs here. 69 when nothing ran there: then it takes its place here."""
  rest = re.sub(r"\bcargo xtask try\b[^\n;|&]*", ":", command)
  if rest == command or re.search(r"\b(cargo|uv|python[\d.]*|git)\b", rest): return 69  # what else computes needs a place here
  here, many = waits(home), going(home)
  if not re.search(r"# there\s*$", command) and (here <= TAKES or many >= SLOTS): return 69
  print(f"[it plays at GitHub, since it would wait some {here:.0f} s for a place. `# here` at its end keeps it here]", flush=True)
  with tempfile.NamedTemporaryFile("r") as why:
    code = subprocess.run(["bash", "-o", "pipefail", "-c", command], env={**os.environ, "TRY_CLOUD": why.name}).returncode
    if not (nothing := why.read()): return code
  print(f"[nothing ran at GitHub, so it plays here: {nothing.strip()}]", flush=True)
  return 69

def main(words):
  if words[:1] == ["key"]: print(key("HEAD", mac=sys.platform == "darwin")); return 0
  home = pathlib.Path(said("git", "rev-parse", "--path-format=absolute", "--git-common-dir").strip()).parent
  if words[:1] == ["elsewhere"]:
    try: return elsewhere(words[-1], home)
    except Exception as why: print(f"[nothing ran at GitHub, so it plays here: {type(why).__name__} {why}]", flush=True); return 69
  print(f"{going(home)} of {SLOTS} machines are ours now, and a command waits some {waits(home):.0f} s for a place here")
  return 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
