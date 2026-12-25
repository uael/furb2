"""kills: does a session lose work, or do it twice, when its daemon is killed at any moment?

A script stands in place of the model. Its program appends lines with commands, changes files, sleeps, and changes the engine that runs it, again
and again. The daemon gets SIGKILL at random moments and starts again, and the task is said again after each start under its one key. At the end
each line stands once, each file holds its last text, each agent runs the last engine, and the log holds the task once and leaves no call open.

  python3 xtask/check/kills.py [kills] [seed] [sessions at once]
  python3 xtask/check/kills.py --plant    the control: one command that ended is made to run again, then each fault of a text is planted, and the check must see all"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.kills]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# args = ["80", "now", "4"]
# [tool.furb.control]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# args = ["--plant"]
# ///
import atexit, collections, functools, concurrent.futures, contextlib, getpass, hashlib, json, os, pathlib, random, re, shutil, socket, sqlite3, subprocess, sys, threading, time

import after

ROOT = pathlib.Path(__file__).resolve().parents[2]
TEXTS = pathlib.Path(os.environ.get("FURB_TEXTS") or ROOT)  # what each session of a play reads: alone.py gives a furb with other kits, or none
UNNAMED = "" if os.environ.get("NO_KITS") else "kits.projects.names = false\n"  # a session asks a model for no name. In a world with no kit, as `none` of alone.py, furb tells that nothing has this name
# The door of each check that makes a repository: with a GIT_DIR from outside, as of a hook, it would commit into the branch that is judged.
for name in [name for name in os.environ if name[:4] in ("GIT_", "REX_")]: del os.environ[name]  # with REX_BLOCK a window of a check would close the pane of who runs it
if os.getpriority(os.PRIO_PROCESS, 0) < 10 and "FURB_FIRST" not in os.environ: os.setpriority(os.PRIO_PROCESS, 0, 10)  # what a person uses goes first, whoever plays this
# One folder for all working copies of this repository, beside the first of them, with a short name: the path of a socket has 104 bytes at most.
BESIDE = pathlib.Path(subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()).parents[1]
TMP = BESIDE if BESIDE.name == ".tmp" else BESIDE / ".tmp"  # one in a clone that stands there takes the same, since a socket two folders deeper had a path too long for macOS and Linux. Hidden, so Spotlight reads none of what the checks write: it took 4 cores for hours
TMP.mkdir(exist_ok=True)  # a clone that nobody checked yet has none, and each check there broke
if sys.platform == "darwin" and shutil.which("git") == "/usr/bin/git":  # a stand-in that looks for the git of Xcode at each start: 50 ms in place of 22 at a load of 130, and a landing starts a hundred
  OWN = TMP / "xcode"  # it finds its programs and its templates from the place of its link: with that alone each clone had no info and no hooks
  if not OWN.exists() and (real := subprocess.run(["xcrun", "-f", "git"], capture_output=True, text=True).stdout.strip()):
    (new := TMP / f"xcode-{os.getpid()}").joinpath("bin").mkdir(parents=True)
    for one in "bin/git", "libexec", "share": (new / one).symlink_to(pathlib.Path(real).parents[1] / one)
    try: new.rename(OWN)
    except OSError: shutil.rmtree(new)  # another run was first
  os.environ["PATH"] = f"{OWN / 'bin'}:{os.environ['PATH']}"
FURB = os.environ.get("FURB") or str(next((furb for name in ("debug", "ready") if (furb := ROOT / "target" / name / "furb").exists()), ROOT / "target/debug/furb"))  # a tree that built nothing plays on the newest that landed
HOLDS = next((up for up in pathlib.Path(FURB).resolve().parents if (up / "crates/furb-agent/text/engine.py").exists()), None)
if HOLDS in (None, pathlib.Path(FURB).resolve().parent): os.environ.setdefault("FURB_ROOT", str(ROOT))  # a copy elsewhere, or a build that landed with its own texts: a check judges those of this tree

@functools.cache
def fresh(furb):
  """Refuse a program that is older than a file of which cargo made it: a check on it judges what stood there before."""
  made = pathlib.Path(f"{furb}.d")
  if not made.exists(): return  # a copy, which somebody named on purpose
  for name in made.read_text().partition(": ")[2].replace("\\ ", "\0").split():
    path = pathlib.Path(name.replace("\0", " "))
    if not path.exists() or path.stat().st_mtime > pathlib.Path(furb).stat().st_mtime: sys.exit(f"{furb} is older than {path}: cargo build {'--release ' * ('/release/' in str(furb))}-p furb")

WORDS = '''if asking.get().id != "room":
  n = globals().get("n", 0) + 1
  if n == 1:
    await kit("guard"); reader = await start_agent("reader")
    if "read_only" not in globals(): raise ValueError("a kit is there, and its verbs are not")
  work = [bash(f"echo a{n} >> out.txt; sleep 0.0{n % 7}"), bash(f"sleep 0.0{n % 3}; echo b{n} >> out.txt")]
  if n % 4 == 1:
    await bash("cat > engine.new && mv engine.new ../root/crates/furb-agent/text/engine.py", furb.source.split("\\n# round ")[0] + f"\\n# round {n}\\n")
    said = await reload()
    if not furb.source.endswith(f"# round {n}\\n"): raise ValueError(f"the engine is not the last one: {said}")
  await asyncio.gather(*work)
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

AFTER, ONE = [], threading.Lock()

def goes(folder):
  """Let what a session leaves in a folder end with this process, also when a stop, a bound or a SIGKILL ends it: xtask/check/after.py waits for that. It gives the folder back."""
  with ONE:
    if not AFTER:
      after.forgotten()
      AFTER.append(subprocess.Popen([sys.executable, "-S", "-B", str(ROOT / "xtask/check/after.py"), str(os.getpid())], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, text=True))
      atexit.register(lambda: (AFTER[0].stdin.write("well\n"), AFTER[0].stdin.close()))
    AFTER[0].stdin.write(f"{folder}\n"); AFTER[0].stdin.flush()
  if folder.parent == pathlib.Path("/tmp").resolve(): (folder / ".of").write_text(str(os.getpid())); aired()
  return folder

def share(cases, part=os.environ.pop("FURB_SHARE", "1/1")):
  """Those of these cases that this run plays, when the head of its check splits it: `split = 4`."""
  n, many = map(int, part.split("/"))
  return [*cases][n - 1::many]

@functools.cache
def aired(base=pathlib.Path("/tmp").resolve()):
  """Take away each folder in /tmp whose run ended an hour ago, which says its pid in `.of` or, for a test of a crate, in its name. Runs with a fault left theirs to be read, and in five hours 250 of them held 14 GB."""
  gone = []
  for old in base.glob("furb-*"):
    with contextlib.suppress(OSError, ValueError):
      if (mark := old / ".of").exists(): pid = int(mark.read_text())
      elif found := re.fullmatch(r"furb-count-\w+-(\d+)", old.name): pid, mark = int(found[1]), old
      else: continue
      try: os.kill(pid, 0)
      except ProcessLookupError:
        if time.time() - mark.stat().st_mtime > 3600: gone.append(str(old))
  after.over(gone, True)

@functools.cache
def sweep(base):
  """Take away what each run of a check left here: its folder begins with the pid of a process that is gone, as 4711, 4711-moves or, for a script of a judge, .p4711. An hour is enough to read what broke."""
  for old in [*base.glob("[0-9]*"), *base.glob(".p[0-9]*")]:
    try: os.kill(int(old.name.lstrip(".p").partition("-")[0]), 0)
    except ProcessLookupError:
      with contextlib.suppress(OSError):
        if time.time() - old.stat().st_mtime > 3600: shutil.rmtree(old, ignore_errors=True)
    except (ValueError, OSError): pass  # no folder of a run, or a process of another person

def accounts(home, model):
  """Give a home the settings of a session with a real model. FURB_ACCOUNTS names the furb.toml that says whose accounts it may use, so no
  check ever takes the login that happens to stand on the machine. alone() calls it, and a session is begun by that alone."""
  if not (mine := os.environ.get("FURB_ACCOUNTS")): sys.exit("this asks a real model: let FURB_ACCOUNTS name a furb.toml with the accounts that it may use")
  text = pathlib.Path(mine).expanduser().read_text()
  import tomllib  # Python 3.9 has none, and only a check with a real model needs it
  its = tomllib.loads(text).get("kits", {}).get("claude", {}).get("accounts", [])
  if not its or not all(one.get("token") for one in its): sys.exit(f"{mine} must name accounts of Claude, each with its token: with none, or with one that has no token, furb takes the login of the machine")
  rest = re.sub(r"(?m)^model\s*=.*\n", "", text)
  (home / "furb.toml").write_text(f"model = {json.dumps(model)}\n{rest}")

REACH = """(version 1)(allow default)(deny file-write* (subpath "{}"))(allow file-write* {})"""

def alone(place, model, text=None, furb="h", home="home", own=None):
  """The one door to a session with a real model: it writes what it thinks right wherever it can, and one wrote a kit into the folder of the person whose machine it ran on.
  Start the program that this leaves at place/furb, with the environment that it gives. HOME and FURB_HOME are folders of the place, and a wall refuses each write in the real home, own,
  but in the place, the state of the accounts, so that all know their limits, and what uv keeps. text is the folder of the texts of furb."""
  if not os.access("/usr/bin/sandbox-exec", os.X_OK): sys.exit("a session with a real model needs sandbox-exec, the wall that macOS has: without it nothing keeps the model out of the home of who runs this")
  own, place = pathlib.Path(own or pathlib.Path.home()).resolve(), pathlib.Path(place).resolve()
  (place / furb).mkdir(parents=True, exist_ok=True); (place / home / ".cache").mkdir(parents=True)
  (place / home / ".cache/furb-v2").symlink_to(own / ".cache/furb-v2"); (place / furb / "snapshots").symlink_to(shared())
  if model != "scripted":
    accounts(place / furb, model)
    (config := place / furb / "furb.toml").write_text(config.read_text().replace('"~/', f'"{own}/'))  # the tokens stand in the home that the session does not have
  keeps = {"XDG_STATE_HOME": ".local/state", "UV_CACHE_DIR": ".cache/uv", "UV_PYTHON_INSTALL_DIR": ".local/share/uv/python"}
  keeps = {name: os.environ.get(name) or str(own / path) for name, path in keeps.items()}
  open_ = [place, shared(), own / ".cache/furb-v2", keeps["XDG_STATE_HOME"] + "/furb", keeps["UV_CACHE_DIR"], keeps["UV_PYTHON_INSTALL_DIR"]]
  wall = REACH.format(own, " ".join(f'(subpath "{pathlib.Path(path).resolve()}")' for path in open_))
  (place / "furb").write_text(f"#!/bin/sh\nexec /usr/bin/sandbox-exec -p '{wall}' '{pathlib.Path(FURB).resolve()}' \"$@\"\n"); (place / "furb").chmod(0o755)
  return {**os.environ, **keeps, "HOME": str(place / home), "FURB_HOME": str(place / furb), "GIT_CEILING_DIRECTORIES": f"{TMP}:{place.parent}", **({"FURB_ROOT": str(text)} if text else {})}

def build(path):
  """The name of a build, as furb gives it."""
  stat = os.stat(path)
  return f"{stat.st_mtime_ns:x}-{stat.st_size:x}"

def clone(path, n):
  """Another build stands at a path: the same program with a time of its own, old enough to be whole."""
  new = path.with_name(path.name + ".new")
  subprocess.run(["cp", *(["-c"] if sys.platform == "darwin" else []), FURB, new], check=True)
  os.utime(new, (1e9 + n, 1e9 + n)); new.replace(path)

@functools.cache
def program():
  """The furb of this run as one file for all sessions of all checks: macOS examines each new file at its first start, 0.45 s. Nobody can write into it, and a session links it."""
  own = os.stat(FURB)
  one = TMP / f"programs/{own.st_size}-{own.st_mtime_ns}"
  if not one.exists():
    one.parent.mkdir(parents=True, exist_ok=True)
    new = one.with_name(f".{one.name}-{os.getpid()}-{threading.get_ident()}")
    clone(new, 1); new.chmod(0o555)
    # The first one stays. Several sessions begin side by side, and Linux finds no file when the one that is being linked gets replaced at that moment.
    with contextlib.suppress(FileExistsError): os.link(new, one)
    new.unlink()
  few(one.parent, 6)
  return one

@functools.cache
def shared():
  """The first snapshots of all sessions with the same texts, 1.1 s of a processor each: its name is the digest of what it holds."""
  (at := TMP / "snapshots").mkdir(parents=True, exist_ok=True)
  few(at, 60)
  return at

def few(folder, most):
  """Leave the newest of a folder. One that is used was made within the hour, or it is made again."""
  with contextlib.suppress(OSError):
    for old in sorted(folder.iterdir(), key=lambda one: -one.stat().st_ctime)[most:]:
      if time.time() - old.stat().st_ctime > 3600: old.unlink()


class Session:
  shares = False  # whether it begins from the first snapshot that another session made. The kills make their own, since one can come while it is written
  def __init__(self, folder, seed):
    fresh(FURB)
    sweep(next(one for one in folder.parents if one.parent == TMP)); sweep(TMP)
    shutil.rmtree(folder, ignore_errors=True)
    self.folder, self.chance, self.wrong, self.during, self.planted = folder, random.Random(seed), [], collections.Counter(), ""
    self.work, kit, home = folder / "w", folder / "h/kits/scripted", folder / "home"
    self.work.mkdir(parents=True); goes(folder)
    (folder / "h").mkdir()
    (folder / "h/furb.toml").write_text('model = "scripted"\nkits.scripted.on = true\n' + UNNAMED)
    shutil.copytree(ROOT / "xtask/check/scripted", kit)
    script = (kit / "script.py").read_text().split("\n", 1)[1]
    (kit / "script.py").write_text(f"#!{sys.executable}\n{script}")
    (kit / "script.py").chmod(0o755)
    (kit / "words").write_text(WORDS)
    for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "kits": shutil.copytree(TEXTS / part, folder / "root" / part)  # a change writes there
    if own := os.environ.get("KITS_AT_HOME"): shutil.copytree(own, folder / "h/kits", dirs_exist_ok=True)  # alone.py: the kits of a stranger
    (home / ".cache").mkdir(parents=True)
    (home / ".cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")
    self.first = (folder / "root/crates/furb-agent/text/engine.py").read_text()  # as it stood when this session began, since an edit of the tree can come meanwhile
    self.builds, self.program = 1, str(folder / "furb"); os.link(program(), folder / "furb")
    if self.shares: (folder / "h/snapshots").symlink_to(shared())
    self.env = {**os.environ, "HOME": str(home), "FURB_HOME": str(folder / "h"), "FURB_ROOT": str(folder / "root"), "GIT_CEILING_DIRECTORIES": str(TMP), "TERM": os.environ.get("TERM") or "dumb"}
    self.place = folder / "h/sessions" / hashlib.sha256(os.fsencode(self.work.resolve())).hexdigest()[:12]

  def start(self):
    with open(self.folder / "daemon.log", "ab") as log:
      self.daemon = subprocess.Popen([self.program, "serve", str(self.work)], env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log)

  def rebuild(self):
    self.builds += 1
    clone(self.folder / "furb", self.builds)

  def note(self):
    """What the session keeps of its builds."""
    path = self.place / "build.json"
    return json.loads(path.read_text()) if path.exists() else {"good": None}

  def told(self): return (self.folder / "daemon.log").read_text(errors="replace")[-600:]

  def rows(self, ask, agent="main"):
    """What the log of an agent says. One that its daemon closed has no file beside it, and only as one that never changes can it be read then."""
    log = self.place / agent / "log"
    db = sqlite3.connect(f"file:{log}?{'mode=ro' if log.with_name('log-wal').exists() else 'immutable=1'}", uri=True, timeout=10)
    try: return db.execute(ask).fetchall()
    finally: db.close()

  def given(self):
    """What the work was answered with. Each new session also answers the ask of its own setup, with nothing, and was taken for the work."""
    return self.rows("select said from entry where kind = 'answer' and cause > 0 and json_extract(said, '$[1]') <> 'setup'")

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
    try:
      left = [name for name, in self.rows("select name from call order by row")]
      left = ", ".join(left[:5]) + (f" and {len(left) - 5} more" if len(left) > 5 else "")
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
    self.most = 1.2 + 2 * (time.monotonic() - began)

  def kill(self):
    began, link = time.monotonic(), None
    until = began + self.chance.uniform(0, self.most)
    new = until - self.chance.uniform(0, 1) if self.chance.random() < 0.2 else None  # a newer build comes so long before the kill
    while (left := until - time.monotonic()) > 0:
      if new and time.monotonic() > new: new = self.rebuild()
      if not link and (link := self.say()): self.most = max(self.most, 1.2 + 2 * (time.monotonic() - began))
      time.sleep(min(left, 0.005))
    self.end()
    if link: link.close()
    else: self.most += 0.1  # a busy machine starts it later, and work that never gets its time proves nothing
    self.during.update({name.rstrip("0123456789") for name, in self.rows("select name from call")} or {"no call"})
    self.during["a shut socket"] += not link
    self.during["a build that begins"] += self.note().get("opened") is False

  def meets(self):
    """The kill of the control: while a command of the task runs, since 60 by chance took 240 s on a machine of 4 cores and met none that ended unheard."""
    of_task = "select call.name from call join entry on entry.row = call.row where entry.kind = 'bash' and entry.said like '%>> out.txt%'"
    self.until("command of the task", 60, lambda: any((self.place / f"main/jobs/{name}/claim").exists() for name, in self.rows(of_task)))  # a call with no claim runs nothing yet, and a kill there leaves nothing that ends
    self.end()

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
    self.until("round of each kind", 120, lambda: (out := self.work / "out.txt").exists() and "b6" in out.read_text().split())
    self.rebuild()
    self.until("newest build at work", 60, lambda: self.note()["good"] == build(self.folder / "furb") and self.note()["opened"])
    (self.work / "stop").touch()
    [(said,)] = self.until("answered", 60, self.given)
    self.until("end of each call", 20, lambda: self.rows("select 1 where not exists (select 1 from call)"))
    TASK[1:], task = [{"key": "wake", "to": "reader", "say": "a message"}], TASK[1:]  # an agent that sleeps hears of a text when it wakes
    try: self.until("door", 20, self.say).close()
    finally: TASK[1:] = task
    self.until("text of now in the reader", 20, lambda: not any("reader" in told for told in self.texts(json.loads(said)[3])))
    self.end()
    self.judge(json.loads(said)[3])

  def held(self, agent="main"):
    """What an agent runs, as its log says it: "/kernel", "" for the engine, and each kit by its name."""
    [(born,)] = self.rows("select said from long where digest = (select base from life)", agent)
    kernel, engine, kits = json.loads(born)
    has = {"/kernel": kernel, "": engine, **{name: text for name, text, _ in kits}}
    for said, in self.rows("select said from entry where kind in ('furb', 'kit') and undone is null order by row", agent):
      kind, *words = json.loads(said)
      if kind == "kit": has[words[0]] = words[1]
      elif words[0].startswith("# furb: another kernel\n"): has["/kernel"] = json.loads(words[0].rpartition("\n_renew(")[2].rstrip()[:-1])
      else: has[""] = words[0]
    return has

  def texts(self, n):
    """The disk holds the engine of the last change, and each agent runs it."""
    last = n - (n - 1) % 4
    texts = {"the disk holds": (self.folder / "root/crates/furb-agent/text/engine.py").read_text(), **{f"the agent {agent} runs": self.held(agent)[""] for agent in ("main", "reader")}}
    return [f"{who} an engine that ends with {text[-40:]!r}, and the last change was round {last}" for who, text in texts.items() if text != self.first + f"\n# round {last}\n"]

  def raised(self):
    """What the programs of the task raised, as the next reply read it. A round that ended so leaves its files and its text of furb as they were, which looks like lost work."""
    told = (part for said, in self.rows("select said from entry where kind = 'reply' order by row") for part in json.loads(said)[4])
    return [*dict.fromkeys(text for who, text in told if who.startswith("from ") and "Traceback (most recent call last)" in text)]

  def seen(self):
    """The control of the texts and of what a program raised: each planted fault must be told, in the session that was found right."""
    disk, missed = self.folder / "root/crates/furb-agent/text/engine.py", []
    def look(name):
      if not any(name in told for told in self.texts(self.n)): missed.append(name)
    if not self.rows("select 1 from log where kind = 'furb'", "reader"): return ["no change came to the second agent"]
    old = disk.read_text(); disk.write_text(old + "#"); look("the disk holds"); disk.write_text(old)
    with contextlib.closing(sqlite3.connect(self.place / "reader/log", isolation_level=None)) as db: db.execute("delete from log where row = (select max(row) from log where kind = 'furb')")
    look("the agent reader runs")
    row, said = self.rows("select row, said from entry where kind = 'reply' order by row desc limit 1")[0]
    said = json.loads(said); said[4].append(["from reply0", "Traceback (most recent call last): planted"])
    with contextlib.closing(sqlite3.connect(self.place / "main/log", isolation_level=None)) as db: db.execute("update log set said = ?, long = null where row = ?", (json.dumps(said), row))
    if not any("planted" in text for text in self.raised()): missed.append("what a program raised")
    return missed

  def judge(self, n):
    self.n, see = n, self.wrong.append
    for told in self.texts(n): see(told)
    if raised := self.raised(): see(f"{len(raised)} programs of the task raised, the first: {raised[0][-900:]}")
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
      if plant: s.meets(); s.plant()
      else: s.kill()
      s.start()
      if plant and s.planted: break  # the control has what it needs
    s.finish()
    if plant: s.missed = s.seen()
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
  for pid, age in (gone.pid, 4000), (f"{gone.pid}-moves", 4000), (f".p{gone.pid}", 4000), (late.pid, 0), (os.getpid(), 4000):
    (base / str(pid)).mkdir(parents=True); os.utime(base / str(pid), (time.time() - age,) * 2)
  sweep(base)
  left = {one.name for one in base.iterdir()}
  for name, pid, age in ("sent-a", gone.pid, 4000), ("sent-b", late.pid, 0), ("sent-c", os.getpid(), 4000), ("sent-d", "", 4000), (f"count-open-{gone.pid}", None, 4000):
    (one := base / f"furb-{name}").mkdir()
    if pid: (one / ".of").write_text(str(pid)); os.utime(one / ".of", (time.time() - age,) * 2)
    os.utime(one, (time.time() - age,) * 2)
  aired(base)
  aired_ = {one.name for one in base.glob("furb-*")}
  shutil.rmtree(base)
  return left == {str(late.pid), str(os.getpid())} and aired_ == {"furb-sent-b", "furb-sent-c", "furb-sent-d"}

def main():
  plant, words = "--plant" in sys.argv, [int(time.time()) if x == "now" else int(x) for x in sys.argv[1:] if x != "--plant"]
  kills, seed, many = (words + [60 if plant else 1000, 1, 1 if plant else 4][len(words):])[:3]
  base = TMP / f"furb-kills/{os.getpid()}"
  with concurrent.futures.ThreadPoolExecutor(many) as pool:
    all_ = list(pool.map(lambda i: run(base / str(i), kills // many, f"{seed}-{i}", plant), range(many)))
  with contextlib.suppress(OSError): base.rmdir()  # it stays when a session with a fault does
  during, wrong = sum((s.during for s in all_), collections.Counter()), [f"{s.folder}: {w}" for s in all_ for w in s.wrong]
  print(f"{'Up to ' * plant}{kills // many * many} kills in {many} sessions, {sum(getattr(s, 'n', 0) for s in all_)} rounds of work. Under way at the kill: {dict(during.most_common())}")
  again = f"Its moments again: python3 xtask/check/kills.py {'--plant ' * plant}{kills} {seed} {many}"
  # Each name is a kind of call of the engine. To begin an agent is a "talk" too, and the name that it had before could never be met.
  unseen = {"bash", "reply", "write", "read", "reload", "talk", "no call", "a shut socket", "a build that begins"} - {what for what, n in during.items() if n}
  if kills < 500 and unseen and not plant: print(f"none met {sorted(unseen)}, and only 500 kills or more are judged by that"); unseen = set()  # on a machine that is full most of 80 come at a start
  if not plant and unseen: wrong.append(f"no kill met {sorted(unseen)}")
  if plant:
    missed = [m for s in all_ for m in getattr(s, "missed", ["the texts: no session came to its end"])]
    seen = any("done twice" in w for w in wrong) and not missed
    took = f"the plant took {'; '.join(s.planted for s in all_)}"
    print(f"the control is seen: {took}" if seen else f"THE CONTROL IS NOT SEEN: {took}, missed: {missed}. {wrong[:3]}\n{again}")
    if not (clean := swept()): print("WHAT AN OLD RUN LEFT STAYS, or what a run needs goes")
    return not (seen and clean)
  print("\n".join([f"{len(wrong)} faults", *wrong[:8]]) if wrong else "no fault")
  print(again)  # the last line, since a caller keeps the end
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
