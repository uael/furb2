"""kills: does a session lose work, or do it twice, when its daemon is killed at any moment?

A script stands in place of the model. Its program appends lines with commands, changes files, sleeps, and changes furb itself, with a text
that stays, one that fails later and a trial, again and again. The daemon gets
SIGKILL at random moments and starts again, and the task is said again after each start under its one key. At the end each line stands
once, each file holds its last text, each agent and the disk hold the text of furb that texts.json names, and the log holds the task once and
leaves no call open.

  python3 check/kills.py [kills] [seed] [sessions at once]
  python3 check/kills.py --plant    the control: one command that ended is made to run again, then each fault of a text is planted, and the check must see all"""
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
import collections, concurrent.futures, contextlib, hashlib, json, os, pathlib, random, shutil, socket, sqlite3, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
# The door of each check that makes a repository: with a GIT_DIR from outside, as of a hook, it would commit into the branch that is judged.
for name in [name for name in os.environ if name[:4] == "GIT_"]: del os.environ[name]
# One folder for all working copies of this repository, beside the first of them, with a short name: the path of a socket has 104 bytes at most.
TMP = pathlib.Path(subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()).parents[1] / "tmp"
FURB = os.environ.get("FURB", str(ROOT / "target/debug/furb"))
WORDS = '''if asking.get().id != "room":
  n = globals().get("n", 0) + 1
  if n == 1: await kit("improve"); reader = await start_agent("reader")
  work = [bash(f"echo a{n} >> out.txt; sleep 0.0{n % 7}"), bash(f"sleep 0.0{n % 3}; echo b{n} >> out.txt")]
  plain = furb.source.split("\\n# round ")[0]
  if n % 6 == 1: await change(plain + f"\\n# round {n}\\n")
  if n % 6 == 2 and (seen := await test_on_past(plain))["broke"]: raise ValueError(seen)
  if n % 6 == 4:
    held = furb.source
    await change(held.replace("  match [kind, *words]:", f"  if 'late{n}' + 'fault' in str(words): raise ValueError('late')\\n  match [kind, *words]:"))
    await bash(f"echo late{n}fault")
    if furb.source != held: raise ValueError("a text that failed is still here")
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
TASK = [{"who": "check"}, {"key": "task", "to": "", "ask": "work", "answer_type": "int"}]

def build(path):
  """The name of a build, as furb gives it."""
  stat = os.stat(path)
  return f"{stat.st_mtime_ns:x}-{stat.st_size:x}"

def clone(path, n):
  """Another build stands at a path: the same program with a time of its own, old enough to be whole."""
  new = path.with_name(path.name + ".new")
  subprocess.run(["cp", *(["-c"] if sys.platform == "darwin" else []), FURB, new], check=True)
  os.utime(new, (1e9 + n, 1e9 + n)); new.replace(path)

class Session:
  def __init__(self, folder, seed):
    shutil.rmtree(folder, ignore_errors=True)
    self.folder, self.chance, self.wrong, self.during, self.planted = folder, random.Random(seed), [], collections.Counter(), False
    self.work, kit, home = folder / "w", folder / "h/kits/scripted", folder / "home"
    self.work.mkdir(parents=True)
    (folder / "h").mkdir()
    (folder / "h/furb.toml").write_text('model = "scripted"\nkits.scripted.on = true\n')
    shutil.copytree(ROOT / "check/scripted", kit)
    script = (kit / "script.py").read_text().split("\n", 1)[1]
    (kit / "script.py").write_text(f"#!{sys.executable}\n{script}")
    (kit / "script.py").chmod(0o755)
    (kit / "words").write_text(WORDS)
    for part in "text", "interpreter", "kits": shutil.copytree(ROOT / part, folder / "root" / part)  # a change writes there
    (home / ".cache").mkdir(parents=True)
    (home / ".cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")
    self.first = (folder / "root/text/engine.py").read_text()  # as it stood when this session began, since an edit of the tree can come meanwhile
    self.builds, self.program = 0, str(folder / "furb"); self.rebuild()
    self.env = {**os.environ, "HOME": str(home), "FURB_HOME": str(folder / "h"), "FURB_ROOT": str(folder / "root"), "GIT_CEILING_DIRECTORIES": str(TMP)}
    self.place = folder / "h/sessions" / hashlib.sha256(os.fsencode(self.work.resolve())).hexdigest()[:12]

  def start(self, first=()):
    with open(self.folder / "daemon.log", "ab") as log:
      self.daemon = subprocess.Popen([str(self.place / "furb.build") if first else self.program, *first, "serve", str(self.work)], env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log)

  def rebuild(self):
    self.builds += 1
    clone(self.folder / "furb", self.builds)

  def note(self):
    """What the session keeps of its builds."""
    path = self.place / "build.json"
    return json.loads(path.read_text()) if path.exists() else {"good": None, "bad": "", "why": "", "starts": 0}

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
    raise TimeoutError(f"no {what} in {most} s, with the daemon {'gone' if self.daemon.poll() is not None else 'alive'}{fault}. It wrote: {self.told()}. Open: {self.rows('select name from call')}")

  def end(self):
    if self.daemon.poll() is not None: self.wrong.append(f"the daemon ended by itself: {self.told()}")
    self.daemon.kill()
    self.daemon.wait()

  def begin(self):
    self.start()
    self.until("socket", 120, self.say).close()
    self.until("task in the log", 60, lambda: self.rows("select 1 from log where key = '@check task'"))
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
    self.during["a build that is tried"] += (self.place / ".take").exists()

  def plant(self):
    """Take away what says that a command ran, once it ended and before the daemon heard of it."""
    time.sleep(0.15)
    for name, said in self.rows("select call.name, entry.said from call join entry on entry.row = call.row where entry.kind = 'bash'"):
      job = self.place / f"main/jobs/{name}"
      if not self.planted and ">> out.txt" in said and (job / "end").exists():
        (job / "end").unlink()
        (job / "claim").unlink()
        self.planted = True

  def finish(self):
    self.until("round of each kind", 120, lambda: (out := self.work / "out.txt").exists() and "b6" in out.read_text().split())
    self.rebuild()
    self.until("newest build at work", 60, lambda: self.note()["good"] == build(self.folder / "furb") and not (self.place / ".take").exists())
    (self.work / "stop").touch()
    [(said,)] = self.until("answered", 60, lambda: self.rows("select said from entry where kind = 'answer' and cause > 0"))
    self.until("end of each call", 20, lambda: self.rows("select 1 where not exists (select 1 from call)"))
    TASK[1:], task = [{"key": "wake", "to": "reader", "say": "a message"}], TASK[1:]  # an agent that sleeps hears of a text when it wakes
    try: self.until("door", 20, self.say).close()
    finally: TASK[1:] = task
    self.until("text of now in the reader", 20, lambda: not any("reader" in told for told in self.texts(json.loads(said)[3])))
    self.end()
    self.judge(json.loads(said)[3])

  def held(self): return json.loads((self.place / "texts.json").read_text())

  def texts(self, n):
    """Each agent runs the text that texts.json names, and so does the disk: the last change that did not fail. No trial leaves a folder."""
    named, last, told = self.held()[""]["now"], n - (n - 1) % 6, []
    if named != self.first + f"\n# round {last}\n": told.append(f"texts.json names a text that ends with {named[-40:]!r}, and the last change was round {last}")
    if (self.folder / "root/text/engine.py").read_text() != named: told.append("the disk holds another text than texts.json names")
    for agent in "main", "reader":
      ran = self.rows("select said from entry where kind = 'furb' and undone is null order by row desc limit 1", agent)
      if (json.loads(ran[0][0])[1] if ran else self.first) != named: told.append(f"the agent {agent} runs another text than texts.json names")
    if left := [p.name for p in (self.place / "main/jobs").iterdir() if p.name.startswith("try")]: told.append(f"trials left {left}")
    return told

  def seen(self):
    """The control of the texts: each planted fault must be told, in the session that was found right."""
    disk, names, missed = self.folder / "root/text/engine.py", self.place / "texts.json", []
    def look(name):
      if not any(name in told for told in self.texts(self.n)): missed.append(name)
    if not self.rows("select 1 from log where kind = 'furb'", "reader"): return ["no change came to the second agent"]
    old = disk.read_text(); disk.write_text(old + "#"); look("the disk holds"); disk.write_text(old)
    (self.place / "main/jobs/try0").mkdir(); look("trials left"); (self.place / "main/jobs/try0").rmdir()
    with contextlib.closing(sqlite3.connect(self.place / "reader/log", isolation_level=None)) as db: db.execute("delete from log where row = (select max(row) from log where kind = 'furb')")
    look("the agent reader runs")
    held = self.held(); held[""]["now"] += "#"; names.write_text(json.dumps(held)); look("texts.json names a text")
    return missed

  def judge(self, n):
    self.n, see = n, self.wrong.append
    for told in self.texts(n): see(told)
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
    if cut := [r for r in log if r[4] and "ValueError: late" not in r[4]]: see(f"{len(cut)} steps were cut, such as {cut[0]}")
    if (asked := sum(r[3] == "ask" and not r[1] for r in log)) != 1: see(f"the task stands {asked} times")
    jobs = {p.name: (p / "end").exists() for p in (self.place / "main/jobs").iterdir()}
    calls = {f"{r[3]}{r[0]}" for r in log if r[1] and r[3] in ("bash", "reply")}
    if jobs.keys() != calls or not all(jobs.values()): see(f"jobs without a call or an end: {sorted(jobs.keys() ^ calls)[:5]} {[k for k, v in jobs.items() if not v][:5]}")

def run(folder, kills, seed, plant):
  s = Session(folder, seed)
  try:
    s.begin()
    for _ in range(kills):
      s.kill()
      if plant and not s.planted: s.plant()
      s.start()
    s.finish()
    if plant: s.missed = s.seen()
  except Exception as why: s.wrong.append(f"{type(why).__name__}: {why}")
  finally:
    s.daemon.kill()
    s.daemon.wait()
  if not s.wrong: shutil.rmtree(folder)
  return s

def main():
  plant, words = "--plant" in sys.argv, [int(time.time()) if x == "now" else int(x) for x in sys.argv[1:] if x != "--plant"]
  kills, seed, many = (words + [60 if plant else 1000, 1, 1 if plant else 4][len(words):])[:3]
  base = TMP / f"furb-kills/{os.getpid()}"
  with concurrent.futures.ThreadPoolExecutor(many) as pool:
    all_ = list(pool.map(lambda i: run(base / str(i), kills // many, f"{seed}-{i}", plant), range(many)))
  with contextlib.suppress(OSError): base.rmdir()  # it stays when a session with a fault does
  during, wrong = sum((s.during for s in all_), collections.Counter()), [f"{s.folder}: {w}" for s in all_ for w in s.wrong]
  print(f"{kills // many * many} kills in {many} sessions, {sum(getattr(s, 'n', 0) for s in all_)} rounds of work. Under way at the kill: {dict(during.most_common())}")
  again = f"Its moments again: python3 check/kills.py {'--plant ' * plant}{kills} {seed} {many}"
  unseen = {"bash", "reply", "write", "read", "text", "try", "agent", "no call", "a shut socket", "a build that is tried"} - {what for what, n in during.items() if n}
  if kills < 500: unseen &= {"text"}  # a trial is short: 2 of 100 kills meet one
  if not plant and unseen: wrong.append(f"no kill met {sorted(unseen)}")
  if plant:
    missed = [m for s in all_ for m in getattr(s, "missed", ["the texts: no session came to its end"])]
    seen = any("done twice" in w for w in wrong) and not missed
    print("the control is seen" if seen else f"THE CONTROL IS NOT SEEN, planted: {[s.planted for s in all_]} missed: {missed} {wrong[:3]}\n{again}")
    return not seen
  print("\n".join([f"{len(wrong)} faults", *wrong[:8]]) if wrong else "no fault")
  print(again)  # the last line, since a caller keeps the end
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
