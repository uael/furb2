"""open: does a session as large as the largest of furb-land open in 15 s, and with 500 MB at most?

That one had 315 agents, 9,079 replies, 56,246 reads, 9,441 commands and 1 GB of results on 22 December 2026. One agent does real work of
that type here, through the door and with a script in place of a model. Then the store gets so many agents like it, each with its own bytes
in its log and with the saved memory of the first. The daemon starts on that, and a person asks the main agent: the time runs until he has the answer.
It plays that twice. At rest nobody has open work. At work the machine went down while each agent waited for a command, so all of them go on at once,
and the main agent looks at something for a second before it answers: the end of that look comes before the work of all others.

  python3 xtask/check/open.py [agents] [rest|work]      the control is one agent that must compute again and that holds 150 MB: both must show"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.open]
# when = "asked"
# builds = true
# ///
import hashlib, os, pathlib, shutil, sqlite3, subprocess, sys, threading, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
os.environ.setdefault("FURB", str(ROOT / "target/ready/furb"))  # what a person runs
from breaks import Broken, Play

AGENTS, REPLIES, SECONDS, MEGABYTES = 315, 29, 15, 500
STOP = 6000  # megabytes, past which the daemon is ended, since the machine has other work
WORK = f"""n = globals().get("n", 0) + 1
if n > {REPLIES}: await bash("sleep 600")
else:
  got = await asyncio.gather(*(read(f"text{{n % 7}}-{{k}}.txt") for k in range(6)))
  out = await bash(f"head -c 18000 /dev/urandom | base64; echo {{n}}")
  if n == {REPLIES}: answer(n)  # and prints nothing, or its model is asked once more
  else: print(got[0][:4000], out[-4000:])
  if n % 2 and n < {REPLIES}: await write(f"made{{n}}.txt", out)"""

class Large(Play):
  words = WORK
  cut = None  # the folder of the job that a machine that went down has cut
  def __init__(self, name):
    super().__init__(name)
    for n in range(7):
      for k in range(6): (self.work / f"text{n}-{k}.txt").write_text("".join(f"line {i} of {n} {k}: {hashlib.sha256(f'{n} {k} {i}'.encode()).hexdigest()}\n" for i in range(150)))

  def works(self):
    """Give the main agent its task with no first program, so the script answers each of its asks."""
    self.answer(self.ask("work"), most=300); self.rest(); self.end(); self.folds()

  def folds(self):
    """Bring the last commits into the file of the log. grow() copies that file alone, and without them each copy stood in the middle of a command, so nobody was at rest."""
    db = sqlite3.connect(self.place / "main/log"); db.execute("pragma wal_checkpoint(truncate)"); db.close()

  def busy(self):
    """Leave the main agent in the middle of a command, as a machine that goes down does: the folder of the job stays, so the command is told as cut and nothing runs it again. Its model is asked again."""
    self.start(); self.until("socket", 60, self.open)
    sleep = f"sleep 600.{os.getpid()}"  # a number of its own, since others sleep on this machine too
    self.ask("more", f"print(await bash('echo > begun; {sleep}'))")
    self.until("the command", 60, lambda: self.file("begun")); self.daemon.kill(); self.daemon.wait()
    for words in f"{self.place}[/]", f"^{sleep}$": subprocess.run(["pkill", "-9", "-f", words])
    self.cut = max((self.place / "main/jobs").glob("bash*"), key=lambda one: int(one.name[4:]))
    os.utime(self.cut / "job.json", (1e9, 1e9))  # long before this machine started
    self.folds()

  def peak(self):
    """The most memory of the daemon, sampled until it ends."""
    self.most, daemon = 0, self.daemon
    def look():
      while daemon.poll() is None:
        got = subprocess.run(["ps", "-o", "rss=", "-p", str(daemon.pid)], capture_output=True, text=True).stdout.strip()
        self.most = max(self.most, int(got or 0) // 1024)
        if self.most > STOP: daemon.kill()
        time.sleep(0.05)
    threading.Thread(target=look, daemon=True).start()

  def went_on(self):
    """Whether the model of each agent was asked again since the start."""
    self.behind = [name for name in self.behind if not self.rows(f"select 1 from log where kind = 'reply' and row > {self.kept}", name)]
    return not self.behind

  def opens(self, key, work=False, said="answer(n)"):
    """The seconds from the start of the daemon to the answer of the main agent, and its most memory until each agent went on and 3 s after that."""
    self.behind, [(self.kept,)] = self.agents(), self.rows("select max(row) from log")
    began = time.monotonic()
    self.start(); self.peak()
    try:
      self.until("socket", 300, self.open)
      asked = self.ask(key, said)
      self.answer(asked, most=300)
      took = time.monotonic() - began
      *hours, minutes, seconds = subprocess.run(["ps", "-o", "time=", "-p", str(self.daemon.pid)], capture_output=True, text=True).stdout.strip().split(":")
      self.spent = 3600 * int(*hours or [0]) + 60 * int(minutes) + float(seconds)
      print(f"the answer after {took:.1f} s", flush=True)
      if work:
        try: self.until("work of each agent", 240, self.went_on)
        except TimeoutError:
          name = self.behind[0]
          raise SystemExit(f"FAULT {len(self.behind)} of {len(self.agents())} agents never went on, such as {name}: {self.send({'look': 'h', 'agents': True})[0]['agents'][:3]}, its last rows {self.rows('select row, cause, kind, substr(said, 1, 200) from entry order by row desc limit 6', name)}")
        print(f"each agent went on after {time.monotonic() - began:.1f} s", flush=True)
      time.sleep(3)
    except (TimeoutError, OSError, Broken) as why:
      after = time.monotonic() - began
      # A process that is ended closes its links before it is gone, so the daemon that this play ended for its memory was told as one that lives and says nothing.
      try: end = f"gone with {self.daemon.wait(5)}"
      except subprocess.TimeoutExpired: end = "alive"
      if self.most <= STOP: raise Broken(f"{why}, {after:.1f} s after the start, with the daemon {end} and {self.most} MB at most. It wrote: {self.told()}")
      print(f"it held {self.most} MB after {after:.1f} s, so this play ended it", flush=True)
      took = self.spent = float("inf")
    self.daemon.kill(); self.daemon.wait()
    return took, self.most

  def grow(self, agents):
    """Give the session so many agents like the main one, each with a file of its own. What stands before the saved memory is not played again, so there each gets bytes of its own."""
    rows, size, pages = 0, 0, self.place / "main/pages"
    with pages.open("rb") as file: saved = int(file.read(200).split(b"\n")[1].split()[0])
    for n in range(1, agents):
      log = self.place / f"agent{n}/log"; log.parent.mkdir(); shutil.copy(self.place / "main/log", log); os.link(pages, log.with_name("pages"))
      if self.cut: shutil.copytree(self.cut, log.parent / "jobs" / self.cut.name)
      db = sqlite3.connect(log); db.execute("pragma synchronous = off")
      for row, digest, said in db.execute("select row, long, long.said from log join long on digest = long where kind = 'done' and row <= ?", [saved]).fetchall():
        said = said[:-1] + f',"agent{n} {row}"]'
        new = hashlib.sha256(said.encode()).hexdigest()
        db.execute("insert or ignore into long values(?, ?)", [new, said]); db.execute("update log set long = ? where row = ?", [new, row])
      db.execute("delete from long where digest not in (select long from log where long is not null union select base from life)")  # one text can stand for several rows, and the texts of furb stand there too
      db.execute("update life set first = replace(first, '\"main\"', ?)", [f'"agent{n}"'])
      db.commit(); rows += db.execute("select count(*) from log").fetchone()[0]
      db.execute("pragma wal_checkpoint(truncate)"); db.close(); size += log.stat().st_size
    return rows, size >> 20

def main():
  agents = next((int(one) for one in sys.argv[1:] if one.isdigit()), AGENTS)
  faults = []
  for how in [how for how in ("at rest", "at work") if how[3:] in sys.argv or not {"rest", "work"} & {*sys.argv}]:
    s = Large(how[3:])
    try:
      s.works()
      if how == "at work": s.busy()
      rows, size = s.grow(agents)
      took, most = s.opens("first", how == "at work", "answer(n)" if how == "at rest" else "await bash('sleep 1')\nanswer(n)")  # what it waits for ends once its sandbox went to another agent
      print(f"{agents} agents {how}, {rows} rows and {size} MB in the store: open after {took:.1f} s, with {most} MB", flush=True)
      spent = f"its threads had the processor for {s.spent:.1f} s in all, with a load of {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores"
      if took > SECONDS > s.spent: spent += ". So it waited for a place or the disk, and this says nothing of furb: play it on a machine at rest"
      faults += [f"FAULT {how} it opens after {took:.1f} s, and {SECONDS} s are allowed: {spent}"] * (took > SECONDS) + [f"FAULT {how} it takes {most} MB, and {MEGABYTES} MB are allowed"] * (most > MEGABYTES)
    finally:
      s.daemon.kill(); s.daemon.wait(); subprocess.run(["pkill", "-9", "-f", f"{s.place}[/]"])
      shutil.rmtree(s.folder, ignore_errors=True)
  alone = Large("alone")
  try:
    alone.works()
    plain, small = alone.opens("a")
    alone.start(); alone.until("socket", 60, alone.open)
    alone.answer(alone.ask("c", "kept = b'x' * 150_000_000\nanswer(1)"), most=60)
    for part in range(4): alone.answer(alone.ask(f"e{part}", "total = 0\nfor i in range(1_000_000): total += i\nanswer(1)"), most=60)  # one step of 4,000,000 is cut, since it computes too long
    alone.end()
    slow, heavy = alone.opens("d", said="answer(len(kept.swapcase()))")  # a wake reads no page that nobody asks for
    seen = slow > plain + 0.3 and heavy > small + 100
    print(f"the control: one agent opens in {plain:.2f} s, and in {slow:.2f} s when it must compute again. It takes {small} MB, and {heavy} MB with 150 MB more in its sandbox")
  finally:
    alone.daemon.kill(); alone.daemon.wait(); shutil.rmtree(alone.folder, ignore_errors=True)
  faults += ["FAULT the control is not seen"] * (not seen)
  print(*faults or [f"{agents} agents open in time and with the memory that is allowed, at rest and at work, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
