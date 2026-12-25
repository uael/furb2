"""cloud.py: commands on a commit, each in a machine of its own at GitHub, so they wait for no place here. `cargo xtask try .. --cloud -- 'COMMAND' 'COMMAND'..` calls it,
and the kit team by `elsewhere` in .furb/furb.toml: a `cargo xtask try` that would wait longer here than it takes there goes by itself.

  python3 xtask/check/cloud.py                      what runs there now, and how long a command would wait here
  python3 xtask/check/cloud.py key                  the name under which a furb of this commit is kept there
  python3 xtask/check/cloud.py elsewhere COMMAND    plays the tries of a shell command there, or a proof in a clone. Its exit code is 69 when nothing ran there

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
SLOTS = 20  # machines at once for an account that pays nothing
OURS = {False: 14, True: 2}  # how many of them our plays take at once, of Linux and of macOS, which has 5 in all. The rest is for the suite after a push, for which nobody waits: with no bound 38 plays stood there before it, and a run waited 5 to 8 minutes for its first machine
WIDE = {False: 4, True: 2}  # how many of ours one play has at once, as prove.yml holds back the others. One of eight had let 13 plays wait for a quarter of an hour
TAKES = 45  # seconds from the call to the verdict there, beside those of the command itself: 53 at the median with that command, since a furb is kept
RUST = r"\bcargo (test|nextest|clippy|build)\b|\bcrates/"  # what compiles goes there also with no wait here: of 8 such tries in an hour on a busy Mac each one met its bound
HERE = r"""(?:^|[\s"'=(])(?:/|~)|\$\{?(?:HOME|TMPDIR)\b|\btarget/(?!ready\b)|macos|[<>`]|\$\("""  # another place of this machine, its system, or a file that somebody reads afterwards
STEP = r"""(?x) \s* (?: (?: export | time | nice (?: (?:\ -n)?\ -?\d+ )? | timeout\ \d+ | \w+=[^\s$]* ) (?: \s+ | $ ) )*
  (?: (?: cargo\ (?: test | nextest | clippy | xtask\ check )\b (?! .* --fix ) | (?: uv\ run | python[\d.]* )\ .* \b (?: xtask/check | kits/\w+ )/\w+\.py | git\ (?: grep | log | show | diff )\b | (?: tail | head | grep | cut | sort | uniq | wc | echo | uptime )\b | sed\ (?! -i ) ) .* )? \s*"""  # proves or reads, and changes nothing where it runs
CARGO, FURB = r"\bcargo (test|nextest|clippy)\b", r"\bxtask\b|\.(py|sh)\b|\bFURB|\btarget/|\bcargo (build|run)\b"  # a play that only compiles gets no furb: that build took 46 s of a machine for nothing
NEXT = 5  # seconds until a play asks git again which of its commands ended
LOOK = 15  # seconds between two looks at the list of runs. All who wait share one, since a person has 5,000 calls in an hour: at one look a second for each play that the list lacked they were gone in ten minutes, and every play broke
TAIL = 25  # lines of each command that are told, and its whole output lies in a file
SIDE = 3  # commands side by side on one machine: most of ours wait more than they compute, and a play of nine had taken nine of the 20 machines. One with `# alone` at its end has its own
DRAFTS, PLAYS = "refs/drafts/", "refs/plays/"  # a draft that plays, and what each command said: a commit with `out`, and `code` with its exit code and its seconds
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

def ended(home, name):
  """Which commands of a play ended, by their numbers, with the commit that holds what each said. It asks git and never the API."""
  rows = [row.split("\t") for row in said("git", "ls-remote", "origin", f"{PLAYS}{name}-*", at=home, ok=True).splitlines()]
  return {int(ref.rpartition("-")[2]): commit for commit, ref in rows}

def forgets(home, names):
  """Takes away what these plays left at origin: a draft, and what the commands said."""
  rows = said("git", "ls-remote", "origin", *(ref for name in names for ref in (DRAFTS + name, f"{PLAYS}{name}-*")), at=home, ok=True).splitlines()
  if rows: said("git", "push", "-q", "origin", *(":" + row.split("\t")[1] for row in rows), at=home, ok=True)

def going(home):
  """How many machines our plays have now. The draft and the run of a play that was killed go, and suite.py watch asks each minute, so they go also when nobody plays again."""
  count, left = 0, []
  for path in shelf(home).glob("*.jobs"):
    with contextlib.suppress(FileNotFoundError):
      n, name, *run = json.loads(path.read_text() or "[0, null]"); run = [one for one in run if not isinstance(one, dict)]
      try: os.kill(int(path.stem), 0); count += n
      except ProcessLookupError:
        path.unlink(); left += [name] * bool(name)
        for one in run: said("gh", "run", "cancel", one, at=home, ok=True)  # else it takes a machine there, and nobody reads it
  if left: forgets(home, left)
  return count

def holds(groups, codes, mac):
  """How many machines a play has or wants yet: none for a group whose commands all ended."""
  return min(WIDE[mac], sum(any(n not in codes for n in group) for group in groups))

def ahead(home, began, mac):
  """How many machines of this system the plays have or want that began before this one. Who began first goes first."""
  rows = []
  for path in shelf(home).glob("*.jobs"):
    with contextlib.suppress(FileNotFoundError, ValueError): rows.append(json.loads(path.read_text()))
  mine = lambda how: how.get("mac", False) == mac and how.get("began", 0) < began
  return sum(n for n, _, *more in rows if mine(next((one for one in more if isinstance(one, dict)), {})))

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

def compiles(commands):
  """Whether a play only compiles and tests crates, so nothing there runs a furb that is built first."""
  return all(re.search(CARGO, command) and not re.search(FURB, command) for command in commands)

def plays(at, tree, home, commands, mac=False, raw=False):
  """Plays these commands on a commit of this tree, tells what each said, and gives the highest exit code. home is the main folder, whose origin is at GitHub. With raw it writes what they wrote and nothing else."""
  told = lambda text: print(f"[{text}]", file=sys.stderr, flush=True)
  def stopped(*_): told(f"stopped after {time.time() - how['began']:.0f} s, and its run is cancelled. A play has no bound but that of its machines, so call it with a timeout of 1800 and go on beside it"); sys.exit(143)
  groups = machines(commands)
  if any(run["private"] for run in runs(home)[:1]) and (had := used(home)) + EACH * (len(groups) + 1) > MOST:
    raise Nothing(f"{had} of {MOST} minutes of this month are used, and {len(commands)} commands can take {EACH * (len(groups) + 1)}")
  origin = said("git", "remote", "get-url", "origin", at=home).strip()
  lands = not subprocess.run(["git", "merge-base", "--is-ancestor", at, "origin/main"], cwd=home, capture_output=True).returncode
  known = said("git", "rev-parse", "origin/main", at=home).strip()
  if not lands: said("git", "fetch", "-q", "--no-tags", home, "refs/remotes/origin/main", at=tree)  # a clone lacks what others landed since it was made
  found = [] if lands else public.faults(tree, at, "--not", known)
  if found := found + [f"a command holds {kind}" for kind, form in public.kinds(home).items() if form.search("\n".join(commands))]: raise Nothing(public.refusal(found))
  name = f"prove-{at[:9]}-{os.getpid()}"; going(home)
  mine, run, over, look = shelf(home) / f"{os.getpid()}.jobs", None, False, 0
  codes, texts, folder = {}, {}, pathlib.Path(tempfile.gettempdir()) / name
  how = {"began": time.time(), "mac": mac}; signal.signal(signal.SIGTERM, stopped)
  keeps = lambda *run: mine.write_text(json.dumps([holds(groups, codes, mac), name, how, *run])); keeps(); folder.mkdir()
  try:
    late = 0
    while (before := ahead(home, how["began"], mac)) and before + holds(groups, codes, mac) > OURS[mac]:
      if not late: told(f"{before} machines are ahead of this, and plays take {OURS[mac]} at once, so that the suite after a push finds one")
      time.sleep(NEXT); late += NEXT
      if late % 60 < NEXT: going(home)  # the file of a play that was killed goes
    if not lands: said("git", "push", "-q", origin, f"{at}:{DRAFTS}{name}", at=tree)
    furb = "none" if compiles(commands) else key(at, tree, mac)
    built = furb == "none" or json.loads(api(f"caches?key={furb}&ref=refs/heads/main", home))["total_count"] > 0
    given = {"commit": at, "name": name, "commands": json.dumps([[f"{n} {commands[n]}" for n in group] for group in groups]), "key": furb, "machine": "macos-15" if mac else "ubuntu-latest"}
    said("gh", "workflow", "run", "prove", "--ref", "main", *[word for one in given.items() for word in ("-f", "=".join(one))], at=home)
    until = time.monotonic() + 120
    while not run:
      if time.monotonic() > until: raise Nothing(f"GitHub began no run {name} in two minutes: gh run list -w prove")
      time.sleep(1); run = next((one["id"] for one in runs(home) if one["name"] == name), None)
    keeps(run)
    told(f"{len(commands)} command{'s' * (len(commands) > 1)} on {at[:9]} at GitHub{'' if built else ', with a build of furb first'}: gh run view {run}")
    while len(codes) < len(commands) and not over:  # with no bound: each machine ends after EACH minutes, and who is stopped while he waits begins anew at the end of the line
      time.sleep(NEXT); look += NEXT
      if look >= 60: look = 0; over = (next((one["status"] for one in runs(home) if one["id"] == run), "") or json.loads(api(f"runs/{run}", home))["status"]) == "completed"  # the list lacks one at times that still waits
      there = ended(home, name)
      for n, commit in sorted(there.items()):
        if n in codes: continue
        said("git", "fetch", "-q", "--no-tags", "--no-write-fetch-head", "origin", commit, at=home)
        code, took = map(int, said("git", "show", f"{commit}:code", at=home).split())
        texts[n], codes[n] = said("git", "show", f"{commit}:out", at=home).rstrip(), code; keeps(run)
        (folder / f"{n}.txt").write_text(texts[n]); own = texts[n].splitlines()
        if not raw: print(f"== exit {code}, {took} s, all {len(own)} lines in {folder}/{n}.txt: {commands[n]}\n" + "\n".join(line[:600] for line in own[-TAIL:]), flush=True)
  finally:
    if run and not over and len(codes) < len(commands): said("gh", "run", "cancel", run, at=home, ok=True)
    forgets(home, [name]); mine.unlink()
  if silent := [n for n in range(len(commands)) if n not in codes]:  # their machine broke before they ended, or no furb was built
    log = [re.sub(r"^[^\t]*\t[^\t]*\t\S+Z ", "", line) for line in said("gh", "run", "view", run, "--log-failed", at=home, ok=True).splitlines()]
    first = next((i + 1 for i, line in enumerate(log) if line.startswith("##[error]")), len(log))
    why = "\n".join(f"== it did not play to its end: {commands[n]}" for n in silent) + "\n" + "\n".join(line[:600] for line in log[:first][-TAIL:]) + f"\nAll of it: gh run view {run} --log-failed"
    if raw: raise Nothing(why)
    print(why, flush=True)
  if raw: print(*(texts[n] for n in range(len(commands))), sep="\n", flush=True)
  return max(codes.get(n, 69) for n in range(len(commands)))

def cloned(command):
  """The folder and the rest of a command that only proves something in a clone, as `cd CLONE && cargo test ..`. None for any other. Each clone compiled all that others wrote, 10 to 19 minutes on a busy Mac, and at GitHub that lies in its target folder."""
  found = re.fullmatch(r"""\s*cd\s+("[^"\n]+"|[^\s;&|"']+)\s*&&\s*(.+?)\s*""", command, re.S)
  if not found: return None
  rest = re.sub(r"""\bCARGO_TARGET_DIR=("[^"]*"|[^\s;&]+)""", "CARGO_TARGET_DIR=target", re.sub(r"\blockf\s+(-\w+\s+)*\S+\s+", "", found[2]))
  bare = re.sub(r"'[^'\n]*'", "x", re.sub(r"2>&1|2?>\s*/dev/null", "", rest))
  if re.search(HERE, bare) or not re.search(r"\b(cargo|uv|python[\d.]*) ", bare) or not all(re.fullmatch(STEP, step) for step in re.split(r"&&|\|\||[;|&\n]", bare)): return None
  return pathlib.Path(os.path.expandvars(os.path.expanduser(found[1].strip('"')))).resolve(), rest

def drafted(folder, home):
  """The commit of a clone with all that is open in it. A folder of another project never goes, since strangers read what is sent."""
  first = lambda at: said("git", "rev-list", "--max-parents=0", "HEAD", at=at)
  if folder == home.resolve() or said("git", "rev-parse", "--show-toplevel", at=folder).strip() != str(folder) or first(folder) != first(home): raise Nothing(f"{folder} is no clone of this repository")
  sys.path.insert(0, str(home / ".agents/skills/testing")); import trial
  try: return trial.stands(folder)
  except SystemExit as why: raise Nothing(str(why))

def elsewhere(command, home):
  """The exit code of a shell command whose tries play there, while all else of it runs here, or that proves something in a clone and plays there whole. 69 when nothing ran there: then it takes its place here."""
  clone = cloned(command)
  rest = re.sub(r"\bcargo xtask try\b[^\n;|&]*", ":", command)
  if not clone and (rest == command or re.search(r"\b(cargo|uv|python[\d.]*|git)\b", rest)): return 69  # what else computes needs a place here
  going(home); here, many = waits(home), ahead(home, math.inf, False)
  if not re.search(r"# there\s*$", command) and (many >= OURS[False] or here <= TAKES and not re.search(RUST, command)): return 69
  print(f"[it plays at GitHub on Linux, since {f'it would wait some {here:.0f} s for a place' if here > TAKES else 'Rust compiles there on a quiet machine'}. `# here` at its end keeps it here]", flush=True)
  if clone: return plays(drafted(clone[0], home), clone[0], home, [clone[1]], raw=True)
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
