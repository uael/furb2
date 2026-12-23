"""open: does a session as large as the largest of furb-land open in 15 s, and with 500 MB at most?

That one had 315 agents, 9,079 replies, 56,246 reads, 9,441 commands and 1 GB of results on 22 December 2026. One agent does real work of
that type here, through the door and with a script in place of a model. Then the store gets so many agents like it, each with its own bytes
in its log and with the pages of the first. The daemon starts on that, and a person asks the main agent: the time runs until he has the answer.

  python3 check/open.py [agents]      the control is one agent that must compute again and that holds 150 MB: both must show"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.open]
# when = "asked"
# builds = true
# ///
import hashlib, json, os, pathlib, shutil, sqlite3, subprocess, sys, threading, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.environ.setdefault("FURB", str(ROOT / "target/release/furb"))  # what a person runs
from breaks import Play
from kills import TMP

AGENTS, REPLIES, SECONDS, MEGABYTES = 315, 29, 15, 500
STOP = 6000  # megabytes, past which the daemon is ended, since the machine has other work
WORK = f"""n = globals().get("n", 0) + 1
got = await asyncio.gather(*(read(f"text{{n % 7}}-{{k}}.txt") for k in range(6)))
out = await bash(f"head -c 18000 /dev/urandom | base64; echo {{n}}")
print(got[0][:4000], out[-4000:])
if n % 2: await write(f"made{{n}}.txt", out)
if n == {REPLIES}: answer(n)"""

class Large(Play):
  words = WORK
  def __init__(self, name):
    super().__init__(name)
    for n in range(7):
      for k in range(6): (self.work / f"text{n}-{k}.txt").write_text("".join(f"line {i} of {n} {k}: {hashlib.sha256(f'{n} {k} {i}'.encode()).hexdigest()}\n" for i in range(150)))

  def works(self):
    """Give the main agent its task with no first program, so the script answers each of its asks."""
    self.answer(self.ask("work"), most=300); self.rest(); self.end()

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

  def opens(self, key):
    """The seconds from the start of the daemon to the answer of the main agent, and its most memory until 3 s after that."""
    began = time.monotonic()
    self.start(); self.peak()
    try:
      self.until("socket", 300, self.open)
      self.answer(self.ask(key, "answer(n)"), most=300)
      took = time.monotonic() - began
      time.sleep(3)
    except (TimeoutError, OSError) as why:
      if self.most <= STOP: raise
      took = float("inf")
    self.daemon.kill(); self.daemon.wait()
    return took, self.most

  def grow(self, agents):
    """Give the store so many agents like the main one. What stands before its saved pages is not played again, so there each gets bytes of its own."""
    db = sqlite3.connect(self.place / "log")
    db.execute("pragma synchronous = off")
    [(saved,)] = db.execute("select saved from agent where name = 'main'").fetchall()
    rows = db.execute("select log.row, log.cause, log.at, log.kind, log.key, entry.said from log join entry on entry.n = log.n where log.agent = 'main' order by log.row").fetchall()
    for n in range(1, agents):
      name, lines, longs = f"agent{n}", [], []
      for row, cause, at, kind, key, said in rows:
        if row <= saved and len(said) > 4096: said = said[:-1] + f',"{name} {row}"]' if kind == "done" else said
        long = hashlib.sha256(said.encode()).hexdigest() if len(said) > 4096 else None
        if long: longs.append((long, said))
        lines.append((name, row, cause, at, kind, key, None if long else said, long))
      db.executemany("insert or ignore into long values(?, ?)", longs)
      db.executemany("insert into log(agent, row, cause, at, kind, key, said, long) values(?, ?, ?, ?, ?, ?, ?, ?)", lines)
      db.execute("insert into agent(name, base, saved, size) select ?, base, saved, size from agent where name = 'main'", [name])
      db.execute("insert into page(agent, k, data) select ?, k, data from page where agent = 'main'", [name])
      db.execute("insert into waits values(?, '{}')", [name])
      db.commit()
    count = db.execute("select count(*) from log").fetchall()[0][0]
    db.execute("pragma wal_checkpoint(truncate)"); db.close()
    return count, (self.place / "log").stat().st_size >> 20

def main():
  agents = int(sys.argv[1]) if len(sys.argv) > 1 else AGENTS
  s = Large("large")
  try:
    s.works()
    rows, size = s.grow(agents)
    took, most = s.opens("first")
    print(f"{agents} agents, {rows} rows and {size} MB in the store: open after {took:.1f} s, with {most} MB")
    alone = Large("alone")
    try:
      alone.works()
      plain, small = alone.opens("a")
      alone.start(); alone.until("socket", 60, alone.open)
      alone.answer(alone.ask("c", "kept = b'x' * 150_000_000\nanswer(1)"), most=60)
      alone.answer(alone.ask("e", "total = 0\nfor i in range(4_000_000): total += i\nanswer(1)"), most=60); alone.end()
      slow, heavy = alone.opens("d")
    finally: alone.daemon.kill(); alone.daemon.wait()
    seen = slow > plain + 0.3 and heavy > small + 100
    print(f"the control: one agent opens in {plain:.2f} s, and in {slow:.2f} s when it must compute again. It takes {small} MB, and {heavy} MB with 150 MB more in its sandbox")
    faults = [f"FAULT it opens after {took:.1f} s, and {SECONDS} s are allowed"] * (took > SECONDS) + [f"FAULT it takes {most} MB, and {MEGABYTES} MB are allowed"] * (most > MEGABYTES) + ["FAULT the control is not seen"] * (not seen)
    shutil.rmtree(alone.folder, ignore_errors=True)
  finally:
    s.daemon.kill(); s.daemon.wait()
    shutil.rmtree(s.folder, ignore_errors=True)
  print(*faults or [f"{agents} agents with {rows} rows open in {took:.1f} s and with {most} MB, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
