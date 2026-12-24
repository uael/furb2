#!/usr/bin/env python3
"""copies.py TO [--say]: copies what the agent of this $TMPDIR needs to open elsewhere into the folder TO, which may be host:folder.

It prints what people must read, if anything, and ends with 3 when the copy failed. --say tells how the copies stand and copies nothing.
A copy holds the log of each agent, what people said, and the small files of the session. It holds no output of commands and no scratch folder."""
import fcntl, json, os, pathlib, re, shutil, sqlite3, subprocess, sys, tempfile, time

AGENT = pathlib.Path(os.environ["TMPDIR"]).resolve().parent
SESSION = AGENT.parent
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]
OWN = "build.json", "copies.json"  # of this machine alone
NAMED = "folder", "archived", "named.person", "named.model"  # beside each .json and .toml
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

def put(folder):
  """The session below this folder, with this agent."""
  session, agent = folder / SESSION.name, folder / SESSION.name / AGENT.name
  session.mkdir(mode=0o700, exist_ok=True); agent.mkdir(exist_ok=True)
  placed(AGENT / "log", agent / "log")
  few = [one for one in SESSION.iterdir() if one.is_file() and (one.name in NAMED or one.suffix in (".json", ".toml")) and one.name not in OWN and one.name[0] != "."]
  for one in [AGENT / "words.jsonl", *few]:
    try: placed(one, (agent if one.parent == AGENT else session) / one.name)
    except FileNotFoundError: pass  # it went since, or nobody said a word yet
  for one in gone(): (session / one).unlink(missing_ok=True)

def gone():
  """The marks that this session has no more, as `archived` once he opened it again: a copy that kept one would come back with it."""
  return [name for name in (*NAMED, "furb.toml") if not (SESSION / name).exists()]

def copy(to):
  far = re.fullmatch(r"([^/:]+):(.+)", to)
  if not far:
    folder = pathlib.Path(to).expanduser()
    if not folder.is_dir(): raise OSError("that folder is not there. Is the disk connected?")
    if (folder / SESSION.name / "lock").exists(): raise OSError(LIVES)
    return put(folder)
  host, path = far.groups()
  if re.search(r"[^\w.@%+~/-]", path): raise OSError("a folder of another machine takes letters, digits and . _ - + ~ / alone")
  stage = pathlib.Path(tempfile.mkdtemp(dir=os.environ["TMPDIR"]))
  try:
    put(stage)
    runs([*SSH, host, f"cd {path} && if [ -e {SESSION.name}/lock ]; then echo '{LIVES}'; exit 1; fi && mkdir -p -m 700 {SESSION.name}"])
    runs(["rsync", "-aI", "-e", " ".join(SSH), f"{stage}/{SESSION.name}/", f"{host}:{path}/{SESSION.name}/"])
    if gone(): runs([*SSH, host, f"cd {path}/{SESSION.name} && rm -f {' '.join(gone())}"])
  finally: shutil.rmtree(stage, ignore_errors=True)

def runs(command):
  got = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=3000)
  if got.returncode: raise OSError((got.stdout.decode(errors="replace").strip().splitlines() or [f"{command[0]} ended with {got.returncode}"])[-1])

def noted(to, why):
  """Keep how the copy of this agent to that place ended, for the faults before and after. All agents of a session meet the same fault, and people read it once. What was copied to another place says nothing of this one."""
  with open(SESSION / "copies.json", "a+") as f:
    fcntl.flock(f, fcntl.LOCK_EX); f.seek(0)
    all = {name: one for name, one in json.loads(f.read() or "{}").items() if one[2:] == [to] and (SESSION / name).is_dir()}
    was = {why for _, why, _ in all.values() if why}
    if why is not None: all[AGENT.name] = [all.get(AGENT.name, [0])[0] if why else time.time(), why, to]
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
  try: copy(to); why = ""
  except (OSError, sqlite3.Error, subprocess.SubprocessError) as x: why = str(x)
  _, was, now = noted(to, why)
  if why and why not in was: print(f"This session is not copied to {to}: {why} It is tried again every few minutes.")
  if was and not now: print(f"This session is copied to {to} again.")
  return 3 if why else 0

if __name__ == "__main__": sys.exit(main())
