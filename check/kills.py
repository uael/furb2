"""kills: does a session lose work, or do it twice, when its daemon is killed at any moment?

A script stands in place of the model. Its program appends lines with commands, changes files and sleeps, again and again. The daemon gets
SIGKILL at random moments and starts again, and the task is said again after each start under its one key. At the end each line stands
once, each file holds its last text, and the log holds the task once and leaves no call open.

  python3 check/kills.py [kills] [seed] [sessions at once]
  python3 check/kills.py --plant    the control: one command that ended is made to run again, and the check must see it"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.kills]
# when = "after"
# builds = true
# reads = ["check/scripted"]
# args = ["80", "now", "4"]
# [tool.furb.control]
# when = "after"
# builds = true
# reads = ["check/scripted"]
# args = ["--plant"]
# ///
import collections, functools, concurrent.futures, contextlib, getpass, hashlib, json, os, pathlib, random, re, shutil, socket, sqlite3, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
# The door of each check that makes a repository: with a GIT_DIR from outside, as of a hook, it would commit into the branch that is judged.
for name in [name for name in os.environ if name[:4] == "GIT_"]: del os.environ[name]
# One folder for all working copies of this repository, beside the first of them, with a short name: the path of a socket has 104 bytes at most.
TMP = pathlib.Path(subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()).parents[1] / "tmp"
FURB = os.environ.get("FURB") or str(next((furb for name in ("debug", "ready") if (furb := ROOT / "target" / name / "furb").exists()), ROOT / "target/debug/furb"))  # a tree that built nothing plays on the newest that landed
if not any((up / "text/engine.py").exists() for up in pathlib.Path(FURB).resolve().parents): os.environ.setdefault("FURB_ROOT", str(ROOT))  # a copy elsewhere

@functools.cache
def fresh(furb):
  """Refuse a program that is older than a file of which cargo made it: a check on it judges what stood there before."""
  made = pathlib.Path(f"{furb}.d")
  if not made.exists(): return  # a copy, which somebody named on purpose
  for name in made.read_text().partition(": ")[2].replace("\\ ", "\0").split():
    path = pathlib.Path(name.replace("\0", " "))
    if not path.exists() or path.stat().st_mtime > pathlib.Path(furb).stat().st_mtime: sys.exit(f"{furb} is older than {path}: cargo build {'--release ' * ('/release/' in str(furb))}-p furb")

WORDS = '''n = globals().get("n", 0) + 1
await asyncio.gather(bash(f"echo a{n} >> out.txt; sleep 0.0{n % 7}"), bash(f"sleep 0.0{n % 3}; echo b{n} >> out.txt"))
await write(f"f{n % 5}.txt", f"{n}\\n")
await write((await read(f"f{n % 5}.txt")).replace(f"{n}\\n", f"{n}!\\n"))
if n % 3 == 0:
  kid = await fork("kid", keep=lambda history: history[-9:])
  if await ask(str, "who are you", kid, first_programs=["answer(me.name)"]) != kid: await bash("echo another >> out.txt")
  await retire(kid)
await asyncio.sleep(0.03)
if (await bash("test -f stop", ok=(0, 1))).code == 0: answer(n)
'''
TASK = [{"key": "task", "to": "", "ask": "work", "answer_type": "int"}]

@functools.cache
def sweep(base):
  """Take away what each run of a check left here: its folder is the pid of a process that is gone. An hour is enough to read what broke."""
  for old in base.glob("[0-9]*"):
    try: os.kill(int(old.name), 0)
    except ProcessLookupError:
      with contextlib.suppress(OSError):
        if time.time() - old.stat().st_mtime > 3600: shutil.rmtree(old, ignore_errors=True)
    except (ValueError, OSError): pass  # no folder of a run, or a process of another person

def accounts(home, model):
  """Give a home the settings of a session with a real model. FURB_ACCOUNTS names the furb.toml that says whose accounts it may use, so no
  check ever takes the login that happens to stand on the machine."""
  if not (mine := os.environ.get("FURB_ACCOUNTS")): sys.exit("this asks a real model: let FURB_ACCOUNTS name a furb.toml with the accounts that it may use")
  text = pathlib.Path(mine).expanduser().read_text()
  import tomllib  # Python 3.9 has none, and only a check with a real model needs it
  its = tomllib.loads(text).get("kits", {}).get("claude", {}).get("accounts", [])
  if not its or not all(one.get("token") for one in its): sys.exit(f"{mine} must name accounts of Claude, each with its token: with none, or with one that has no token, furb takes the login of the machine")
  rest = re.sub(r"(?m)^model\s*=.*\n", "", text)
  (home / "furb.toml").write_text(f"model = {json.dumps(model)}\n{rest}")

class Session:
  def __init__(self, folder, seed):
    fresh(FURB)
    sweep(next(one for one in folder.parents if one.parent == TMP))
    shutil.rmtree(folder, ignore_errors=True)
    self.folder, self.chance, self.wrong, self.during, self.planted = folder, random.Random(seed), [], collections.Counter(), ""
    self.work, kit, home = folder / "w", folder / "h/kits/scripted", folder / "home"
    self.work.mkdir(parents=True)
    (folder / "h").mkdir()
    (folder / "h/furb.toml").write_text('model = "scripted"\nkits.scripted.on = true\n')
    shutil.copytree(ROOT / "check/scripted", kit)
    script = (kit / "script.py").read_text().split("\n", 1)[1]
    (kit / "script.py").write_text(f"#!{sys.executable}\n{script}")
    (kit / "script.py").chmod(0o755)
    (kit / "words").write_text(WORDS)
    (home / ".cache").mkdir(parents=True)
    (home / ".cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")
    self.env = {**os.environ, "HOME": str(home), "FURB_HOME": str(folder / "h"), "GIT_CEILING_DIRECTORIES": str(TMP)}
    self.place = folder / "h/sessions" / hashlib.sha256(os.fsencode(self.work.resolve())).hexdigest()[:12]

  def start(self):
    with open(self.folder / "daemon.log", "ab") as log:
      self.daemon = subprocess.Popen([FURB, "serve", str(self.work)], env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log)

  def told(self): return (self.folder / "daemon.log").read_text(errors="replace")[-600:]

  def rows(self, ask, agent="main"):
    """What the log of an agent says. One that its daemon closed has no file beside it, and only as one that never changes can it be read then."""
    log = self.place / agent / "log"
    db = sqlite3.connect(f"file:{log}?{'mode=ro' if log.with_name('log-wal').exists() else 'immutable=1'}", uri=True, timeout=10)
    try: return db.execute(ask).fetchall()
    finally: db.close()

  def say(self):
    """Say the task, and give the connection, or nothing while the socket is shut."""
    link = socket.socket(socket.AF_UNIX)
    try:
      link.connect(str(self.place / "socket"))
      link.sendall("".join(json.dumps(line) + "\n" for line in TASK).encode())
      return link
    except OSError: link.close()

  def until(self, what, most, check):
    end, fault = time.monotonic() + most, ""
    while time.monotonic() < end:
      try:
        if got := check(): return got
        fault = ""
      except sqlite3.OperationalError as why:
        if "no such table" not in str(why) and "unable to open" not in str(why): raise
        fault = f". Its last look failed: {why}"  # right while a log begins, and else a fault of the check itself
      if self.daemon.poll() is not None: break
      time.sleep(0.01)
    try: left = self.rows("select name from call")
    except sqlite3.OperationalError as why: left = why  # a daemon that ended before it made its log: what it wrote is the reason
    raise TimeoutError(f"no {what} in {most} s, with the daemon {'gone' if self.daemon.poll() is not None else 'alive'}{fault}. It wrote: {self.told()}. Open: {left}")

  def end(self):
    if self.daemon.poll() is not None: self.wrong.append(f"the daemon ended by itself: {self.told()}")
    self.daemon.kill()
    self.daemon.wait()

  def begin(self):
    self.start()
    self.until("socket", 120, self.say).close()
    self.until("task in the log", 60, lambda: self.rows(f"select 1 from log where key = '@{getpass.getuser()} task'"))
    self.end()
    self.start()
    began = time.monotonic()
    self.until("socket", 60, self.say).close()
    self.most = 0.6 + 2 * (time.monotonic() - began)

  def kill(self):
    until, link = time.monotonic() + self.chance.uniform(0, self.most), None
    while (left := until - time.monotonic()) > 0:
      link = link or self.say()
      time.sleep(min(left, 0.005))
    self.end()
    if link: link.close()
    self.during.update({name.rstrip("0123456789") for name, in self.rows("select name from call")} or {"no call"})
    self.during["a shut socket"] += not link

  def plant(self):
    """Take away what says that a command of the task ran, once it ended and before the daemon heard of it. A kit runs commands of its own, and
    one that runs twice changes no line of out.txt."""
    time.sleep(0.15)
    for name, said in self.rows("select call.name, entry.said from call join entry on entry.row = call.row where entry.kind = 'bash'"):
      job = self.place / f"main/jobs/{name}"
      if not self.planted and ">> out.txt" in said and (job / "end").exists():
        (job / "end").unlink()
        (job / "claim").unlink()
        self.planted = name

  def fate(self):
    """Which command the plant took, and what furb did with it after that."""
    if not self.planted: return "no command, since none of the task had ended unheard at a kill"
    job = self.place / f"main/jobs/{self.planted}"
    [(said,)] = self.rows(f"select said from entry where row = {self.planted.removeprefix('bash')}")
    return f"{self.planted}, {json.loads(said)[2]!r:.80}, which {'began again' if (job / 'claim').exists() else 'never began again'} and has {'an' if (job / 'end').exists() else 'no'} end"

  def finish(self):
    (self.work / "stop").touch()
    [(said,)] = self.until("answered", 60, lambda: self.rows("select said from entry where kind = 'answer' and cause > 0"))
    self.until("end of each call", 20, lambda: self.rows("select 1 where not exists (select 1 from call)"))
    self.end()
    self.judge(json.loads(said)[3])

  def judge(self, n):
    self.n, see = n, self.wrong.append
    lines = collections.Counter((self.work / "out.txt").read_text().split())
    want = {f"{x}{i}" for i in range(1, n + 1) for x in "ab"}
    if twice := [x for x, count in lines.items() if count > 1]: see(f"done twice: {twice[:5]}")
    if lost := sorted(want - lines.keys()): see(f"lost: {lost[:5]}")
    if more := sorted(lines.keys() - want): see(f"from nowhere: {more[:5]}")
    for k in range(5):
      last = max((i for i in range(1, n + 1) if i % 5 == k), default=None)
      if last and (got := (self.work / f"f{k}.txt").read_text()) != f"{last}!\n": see(f"f{k}.txt holds {got!r} and not {last}!")
    log = self.rows("select row, cause, at, kind, undone from entry order by row")
    if [r[0] for r in log] != list(range(1, len(log) + 1)): see("the rows of the log have a gap")
    if any(a[2] > b[2] for a, b in zip(log, log[1:])): see("the time of the log goes back")
    if cut := [r for r in log if r[4]]: see(f"{len(cut)} steps were cut, such as {cut[0]}")
    if (asked := sum(r[3] == "ask" and not r[1] for r in log)) != 1: see(f"the task stands {asked} times")
    jobs = {p.name: (p / "end").exists() for p in (self.place / "main/jobs").iterdir()}
    calls = {f"{r[3]}{r[0]}" for r in log if r[1] and r[3] in ("bash", "reply")}
    last = {f"{kind}{row}" for kind, most in (("bash", 64), ("reply", 4)) for row in sorted(r[0] for r in log if r[1] and r[3] == kind)[-most:]}
    if not last <= jobs.keys() <= calls or not all(jobs.values()): see(f"jobs without a call or an end: {sorted(jobs.keys() - calls | last - jobs.keys())[:5]} {[k for k, v in jobs.items() if not v][:5]}")

def run(folder, kills, seed, plant):
  s = Session(folder, seed)
  try:
    s.begin()
    for _ in range(kills):
      s.kill()
      if plant and not s.planted: s.plant()
      s.start()
    s.finish()
  except Exception as why: s.wrong.append(f"{type(why).__name__}: {why}")
  finally:
    s.daemon.kill()
    s.daemon.wait()
  if plant: s.planted = s.fate()  # before its folder goes
  if not s.wrong: shutil.rmtree(folder)
  return s

def swept():
  """Whether the folder of a run that is long over goes, and those of a run that lives and of one that just ended stay."""
  gone, base = subprocess.Popen(["true"]), TMP / f"furb-swept-{os.getpid()}"
  gone.wait()
  late = subprocess.Popen(["true"]); late.wait()
  for pid, age in (gone.pid, 4000), (late.pid, 0), (os.getpid(), 4000):
    (base / str(pid)).mkdir(parents=True); os.utime(base / str(pid), (time.time() - age,) * 2)
  sweep(base)
  left = {one.name for one in base.iterdir()}
  shutil.rmtree(base)
  return left == {str(late.pid), str(os.getpid())}

def main():
  plant, words = "--plant" in sys.argv, [int(time.time()) if x == "now" else int(x) for x in sys.argv[1:] if x != "--plant"]
  kills, seed, many = (words + [60 if plant else 1000, 1, 1 if plant else 4][len(words):])[:3]
  base = TMP / f"furb-kills/{os.getpid()}"
  with concurrent.futures.ThreadPoolExecutor(many) as pool:
    all_ = list(pool.map(lambda i: run(base / str(i), kills // many, f"{seed}-{i}", plant), range(many)))
  with contextlib.suppress(OSError): base.rmdir()  # it stays when a session with a fault does
  during, wrong = sum((s.during for s in all_), collections.Counter()), [f"{s.folder}: {w}" for s in all_ for w in s.wrong]
  print(f"{kills // many * many} kills in {many} sessions, {sum(getattr(s, 'n', 0) for s in all_)} rounds of work. Under way at the kill: {dict(during.most_common())}")
  unseen = {"bash", "reply", "write", "read", "talk", "no call", "a shut socket"} - during.keys()
  if kills >= 500 and unseen: wrong.append(f"no kill met {sorted(unseen)}")
  again = f"Its moments again: python3 check/kills.py {'--plant ' * plant}{kills} {seed} {many}"
  if plant:
    seen = any("done twice" in w for w in wrong)
    took = f"the plant took {'; '.join(s.planted for s in all_)}"
    print(f"the control is seen: {took}" if seen else f"THE CONTROL IS NOT SEEN: {took}. {wrong[:3]}\n{again}")
    if not (clean := swept()): print("WHAT AN OLD RUN LEFT STAYS, or what a run needs goes")
    return not (seen and clean)
  print("\n".join([f"{len(wrong)} faults", *wrong[:8]]) if wrong else "no fault")
  print(again)  # the last line, since a caller keeps the end
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
