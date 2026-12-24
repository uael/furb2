"""cloud.py: commands on a commit, each in a machine of its own at GitHub, so they wait for no place here. `cargo xtask try .. --cloud -- 'COMMAND' 'COMMAND'..` calls it.

  python3 xtask/check/cloud.py    how many minutes of this month are used

.github/workflows/prove.yml is the other half. Each machine is Linux with a furb of this commit, its texts and the interpreter. What needs macOS or a session of somebody stays here."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: `cargo xtask try` calls it
# ///
import datetime, json, math, os, pathlib, re, subprocess, sys, tempfile, time

MOST = 1000  # minutes in a month: nobody pays for more than what the account has with no bill
EACH = 20  # minutes that one machine can take, as prove.yml bounds it
TAIL = 25  # lines of each command that are told, and its whole output lies in a file

def said(*words, at=".", ok=False):
  """What a program writes. A fault of the net is tried twice more."""
  for n in range(3):
    got = subprocess.run([*map(str, words)], cwd=at, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    if not got.returncode: return got.stdout
    time.sleep(3)
  if ok: return ""
  sys.exit(f"{' '.join(map(str, words[:4]))}: {got.stderr.strip()[-600:]}")

def minutes(job):
  """What GitHub counts for a job: each minute that began."""
  when = lambda name: datetime.datetime.fromisoformat(job[name].replace("Z", "+00:00"))
  return math.ceil(max(0, (when("completed_at") - when("started_at")).total_seconds()) / 60) if job.get("started_at") and job.get("completed_at") else EACH

def jobs(home, run): return json.loads(said("gh", "api", f"repos/{{owner}}/{{repo}}/actions/runs/{run}/jobs?per_page=100", at=home))["jobs"]

def used(home):
  """The minutes of this month, and those that what runs now can still take."""
  kept = home / ".git/cloud.json"
  known = json.loads(kept.read_text()) if kept.exists() else {}
  runs = json.loads(said("gh", "run", "list", "-w", "prove", "-L", "1000", "--created", f">={time.strftime('%Y-%m-01', time.gmtime())}", "--json", "databaseId,status", at=home))
  total = 0
  for run in runs:
    name = str(run["databaseId"])
    if name in known: total += known[name]; continue
    takes = sum(minutes(job) for job in jobs(home, name))
    if run["status"] == "completed": known[name] = takes
    total += takes
  new = kept.with_name(f"cloud.{os.getpid()}"); new.write_text(json.dumps(known)); new.replace(kept)
  return total

def plays(at, tree, home, commands):
  """Plays these commands on a commit of this tree, tells what each said, and gives the highest exit code. home is the main folder, whose origin is at GitHub."""
  had = used(home)
  if had + EACH * (len(commands) + 1) > MOST: sys.exit(f"{had} of {MOST} minutes of this month are used, and {len(commands)} commands can take {EACH * (len(commands) + 1)}: play them here")
  name, origin = f"prove-{at[:9]}-{os.getpid()}", said("git", "remote", "get-url", "origin", at=home).strip()
  lands = not subprocess.run(["git", "merge-base", "--is-ancestor", at, "origin/main"], cwd=home, capture_output=True).returncode
  if not lands: said("git", "push", "-q", origin, f"{at}:refs/heads/{name}", at=tree)
  try:
    said("gh", "workflow", "run", "prove", "--ref", "main", "-f", f"commit={at}", "-f", f"name={name}", "-f", f"commands={json.dumps(commands)}", at=home)
    run, until = None, time.monotonic() + 120
    while not run:
      if time.monotonic() > until: sys.exit(f"GitHub began no run {name} in two minutes: gh run list -w prove")
      time.sleep(3)
      run = next((one["databaseId"] for one in json.loads(said("gh", "run", "list", "-w", "prove", "-L", "30", "--json", "databaseId,displayTitle", at=home)) if one["displayTitle"] == name), None)
    print(f"[{len(commands)} commands on {at[:9]} at GitHub: gh run view {run}]", file=sys.stderr, flush=True)
    until = time.monotonic() + 60 * (2 * EACH + 10)
    while json.loads(said("gh", "run", "view", run, "--json", "status", at=home))["status"] != "completed":
      if time.monotonic() > until: said("gh", "run", "cancel", run, at=home, ok=True); sys.exit(f"{run} did not end in {2 * EACH + 10} minutes, so it was stopped")
      subprocess.run(["gh", "run", "watch", str(run), "--interval", "15"], cwd=home, stdin=subprocess.DEVNULL, capture_output=True)  # it ends with the run, and also when the net fails
  finally:
    if not lands: said("git", "push", "-q", origin, f":refs/heads/{name}", at=tree, ok=True)
  codes, folder, ended = [], pathlib.Path(tempfile.gettempdir()) / name, {job["name"]: job for job in jobs(home, run)}
  folder.mkdir()
  for n, command in enumerate(commands):
    job = ended.get(f"command {n}")
    text = said("gh", "api", f"repos/{{owner}}/{{repo}}/actions/jobs/{job['id']}/logs", at=home, ok=True) if job else ""
    lines = [re.sub(r"^\S+Z ", "", line) for line in text.splitlines()]
    ends = [i for i, line in enumerate(lines) if re.fullmatch(r"== END \d+", line)]
    if not ends:
      why = f"the machine ended as {job['conclusion']}" if job else "no furb was built for it"
      codes.append(69); print(f"== it did not play, for {why}: {command}\n" + "\n".join(lines[-TAIL:] or [said("gh", "run", "view", run, "--log-failed", at=home, ok=True)[-3000:]] * (n == 0)), flush=True); continue
    own = lines[next(i for i, line in enumerate(lines) if line == "== BEGIN") + 1:ends[-1]]
    (folder / f"{n}.txt").write_text("\n".join(own)); codes.append(int(lines[ends[-1]].split()[-1]))
    print(f"== exit {codes[-1]}, {minutes(job)} min, all {len(own)} lines in {folder}/{n}.txt: {command}\n" + "\n".join(line[:600] for line in own[-TAIL:]), flush=True)
  print(f"[{sum(map(minutes, ended.values()))} minutes, and {had} of {MOST} before it]", file=sys.stderr, flush=True)
  return max(codes)

if __name__ == "__main__": print(f"{used(pathlib.Path(said('git', 'rev-parse', '--path-format=absolute', '--git-common-dir').strip()).parent)} of {MOST} minutes of this month")
