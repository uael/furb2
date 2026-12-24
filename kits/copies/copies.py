#!/usr/bin/env python3
"""copies.py TO [--say]: copies what the agent of this $TMPDIR needs to open elsewhere into the folder TO, which may be host:folder.

It prints what people must read, if anything, and ends with 3 when the copy failed. --say tells how the copies stand and copies nothing.
A copy holds the log of each agent, what people said, the small files of the session and the kits that were made in it. It holds no output of commands and
no scratch folder. Each log stands there as a spare of one that is gone: so furb goes on from it as after a loss, begins no command again that was under way,
and tells the agent up to which minute it knows."""
import fcntl, json, os, pathlib, re, shlex, shutil, sqlite3, subprocess, sys, tempfile, time

AGENT = pathlib.Path(os.environ["TMPDIR"]).resolve().parent
SESSION = AGENT.parent
began = time.time()
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]
OWN = "build.json", "copies.json"  # of this machine alone
NAMED = "folder", "archived", "named.person", "named.model"  # beside each .json and .toml
NEW = f".furb/.kits-{AGENT.name}"  # until they take the place of those before
AWAY = "that folder is not there. Is the disk connected?"
LIVES = "a session of furb works in that folder, so a copy there would write over it. Take another one."  # its lock tells it, which no copy holds

def placed(source, target):
  """A whole file or the one from before, whatever cuts this."""
  new = target.with_name(f".{target.name}.{os.getpid()}")
  try:
    if source.name == "log": logged(source, new)
    else: shutil.copyfile(source, new)
    with open(new, "rb+") as f: os.fsync(f.fileno())
    os.replace(new, target)
  finally:
    for end in "", "-wal", "-shm": pathlib.Path(f"{new}{end}").unlink(missing_ok=True)  # the SQLite of macOS leaves the last two

def logged(source, new):
  """A copy of the file alone lacks what stands in its -wal, and one beside a writer can be torn."""
  old, to = sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True, timeout=60), sqlite3.connect(str(new))
  old.backup(to); to.execute("pragma journal_mode = delete"); to.close(); old.close()

def ended(all):
  """The agents that were copied and ended since. An end is no event of the kit in them, and a copy from before it would go on with what they did."""
  for name, (at, *_) in all.items():
    log = SESSION / name / "log"
    try:
      if name == AGENT.name or max(one.stat().st_mtime for one in log.parent.glob("log*")) < at: continue
      db = sqlite3.connect(f"{log.as_uri()}?mode=ro", uri=True, timeout=60)
      try: over = db.execute("select ended from life").fetchone()[0]
      finally: db.close()
      if over: yield log.parent
    except (FileNotFoundError, ValueError, sqlite3.OperationalError): pass  # it is being deleted

def put(folder, agents):
  """The session below this folder, with these agents. What takes the place of something there, or ends it, waits for tidies()."""
  session = folder / SESSION.name
  session.mkdir(mode=0o700, exist_ok=True)
  for one in agents: (session / one.name / "spares").mkdir(parents=True, exist_ok=True); placed(one / "log", session / one.name / "spares/0")
  if (kits := SESSION / ".furb/kits").is_dir(): shutil.rmtree(session / NEW, ignore_errors=True); shutil.copytree(kits, session / NEW, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".venv", "node_modules"))
  few = [one for one in SESSION.iterdir() if one.is_file() and (one.name in NAMED or one.suffix in (".json", ".toml")) and one.name not in OWN and one.name[0] != "."]
  for one in [*(agent / "words.jsonl" for agent in agents), *few]:
    try: placed(one, session / one.relative_to(SESSION))
    except FileNotFoundError: pass  # it went since, or nobody said a word yet

def tidies(run):
  """What this session has no more goes from the copy, in its folder there: a mark, as `archived` once he opened it again, a kit, and the past of an agent that a person deleted, whose name an empty file holds."""
  gone = [name for name in (*NAMED, "furb.toml") if not (SESSION / name).exists()]
  dead = [shlex.quote(one.name) for one in SESSION.iterdir() if one.is_file() and not one.stat().st_size and one.name not in NAMED]
  with open(SESSION / "copies.json", "a") as f:
    fcntl.flock(f, fcntl.LOCK_EX)  # two agents would lay the kits of one into those of the other
    run(f"rm -rf {' '.join(gone)} .furb/kits && if [ -d {NEW} ]; then mv {NEW} .furb/kits; fi && for one in {' '.join(dead)}; do if [ -d \"$one\" ]; then rm -rf \"$one\" && : > \"$one\"; fi; done")

def copy(to, agents):
  far = re.fullmatch(r"([^/:]+):(.+)", to)
  if not far:
    folder = pathlib.Path(to).expanduser()
    if not folder.is_dir(): raise OSError(AWAY)
    if (folder / SESSION.name / "lock").exists(): raise OSError(LIVES)
    try: put(folder, agents); return tidies(lambda words: runs(["sh", "-c", f"cd {shlex.quote(str(folder / SESSION.name))} && {words}"]))
    except (OSError, sqlite3.Error) as x: raise x if folder.is_dir() else OSError(AWAY)  # the disk went meanwhile, and people read one word for that
  host, path = far.groups()
  if re.search(r"[^\w.@%+~/-]", path): raise OSError("a folder of another machine takes letters, digits and . _ - + ~ / alone")
  stage = pathlib.Path(tempfile.mkdtemp(dir=os.environ["TMPDIR"]))
  try:
    put(stage, agents)
    runs([*SSH, host, f"cd {path} && if [ -e {SESSION.name}/lock ]; then echo '{LIVES}'; exit 1; fi && mkdir -p -m 700 {SESSION.name}"])
    runs(["rsync", "-aI", "-e", " ".join(SSH), f"{stage}/{SESSION.name}/", f"{host}:{path}/{SESSION.name}/"])
    tidies(lambda words: runs([*SSH, host, f"cd {path}/{SESSION.name} && {words}"]))
  finally: shutil.rmtree(stage, ignore_errors=True)

def runs(command):
  got = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=3000)
  if got.returncode: raise OSError((got.stdout.decode(errors="replace").strip().splitlines() or [f"{command[0]} ended with {got.returncode}"])[-1])

def noted(to, why, also=()):
  """Keep how the copy of this agent to that place ended, and of those that went with it, for the faults before and after. All agents of a session meet the same fault, and people read it once. What was copied to another place says nothing of this one."""
  with open(SESSION / "copies.json", "a+") as f:
    fcntl.flock(f, fcntl.LOCK_EX); f.seek(0)
    all = {name: one for name, one in json.loads(f.read() or "{}").items() if one[2:] == [to] and (SESSION / name).is_dir()}
    was = {why for _, why, _ in all.values() if why}
    if why is not None: all[AGENT.name] = [all.get(AGENT.name, [0])[0] if why else began, why, to]
    if why == "": all.update({one.name: [began, "", to] for one in also})
    if why is not None: f.seek(0); f.truncate(); f.write(json.dumps(all))
  return all, was, {why for _, why, _ in all.values() if why}

def main():
  to, says = sys.argv[1], sys.argv[2:] == ["--say"]
  if says:
    all, _, faults = noted(to, None)
    age = lambda at: f"{max(0, time.time() - at) / 60:.0f} minutes old" if at else "not made yet"
    print(f"Copied to {to}: " + (", ".join(f"{name} {age(at)}" for name, (at, *_) in all.items()) or "nothing yet") + "".join(f"\nThe last try failed: {why}" for why in faults))
    print(f"To bring it back, put the folder {SESSION.name} from there into {SESSION.parent}, and open it by `furb --in {SESSION.name}`.")
    return 0
  also = [*ended(noted(to, None)[0])]
  try: copy(to, [AGENT, *also]); why = ""
  except (OSError, sqlite3.Error, subprocess.SubprocessError) as x: why = str(x)
  _, was, now = noted(to, why, also)
  if why and why not in was: print(f"This session is not copied to {to}: {why} It is tried again every few minutes.")
  if was and not now: print(f"This session is copied to {to} again.")
  return 3 if why else 0

if __name__ == "__main__": sys.exit(main())
