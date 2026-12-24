"""open: does a session as large as the largest of furb-land open in 15 s, and with 500 MB at most?

That one had 315 agents, 9,079 replies, 56,246 reads, 9,441 commands and 1 GB of results on 22 December 2026. One agent does real work of
that type here, through the door and with a script in place of a model. Then the store gets so many agents like it, each with its own bytes
in its log and with the saved memory of the first. The daemon starts on that, and a person asks the main agent: the time runs until he has the answer.

  python3 xtask/check/open.py [agents]      the control is one agent that must compute again and that holds 150 MB: both must show"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.open]
# when = "asked"
# builds = true
# ///
import hashlib, os, pathlib, shutil, sqlite3, subprocess, sys, threading, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
os.environ.setdefault("FURB", str(ROOT / "target/release/furb"))  # what a person runs
from breaks import Play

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
      *hours, minutes, seconds = subprocess.run(["ps", "-o", "time=", "-p", str(self.daemon.pid)], capture_output=True, text=True).stdout.strip().split(":")
      self.spent = 3600 * int(*hours or [0]) + 60 * int(minutes) + float(seconds)
      time.sleep(3)
    except (TimeoutError, OSError):
      if self.most <= STOP: raise
      took, self.spent = float("inf"), 0.0
    self.daemon.kill(); self.daemon.wait()
    return took, self.most

  def grow(self, agents):
    """Give the session so many agents like the main one, each with a file of its own. What stands before the saved memory is not played again, so there each gets bytes of its own."""
    rows, size, pages = 0, 0, self.place / "main/pages"
    with pages.open("rb") as file: saved = int(file.read(200).split(b"\n")[1].split()[0])
    for n in range(1, agents):
      log = self.place / f"agent{n}/log"; log.parent.mkdir(); shutil.copy(self.place / "main/log", log); os.link(pages, log.with_name("pages"))
      db = sqlite3.connect(log); db.execute("pragma synchronous = off")
      for row, digest, said in db.execute("select row, long, long.said from log join long on digest = long where kind = 'done' and row <= ?", [saved]).fetchall():
        said = said[:-1] + f',"agent{n} {row}"]'
        new = hashlib.sha256(said.encode()).hexdigest()
        db.execute("insert or ignore into long values(?, ?)", [new, said]); db.execute("update log set long = ? where row = ?", [new, row]); db.execute("delete from long where digest = ?", [digest])
      db.execute("update life set first = replace(first, '\"main\"', ?)", [f'"agent{n}"'])
      db.commit(); rows += db.execute("select count(*) from log").fetchone()[0]
      db.execute("pragma wal_checkpoint(truncate)"); db.close(); size += log.stat().st_size
    return rows, size >> 20

def main():
  agents = int(sys.argv[1]) if len(sys.argv) > 1 else AGENTS
  s = Large("large")
  try:
    s.works()
    rows, size = s.grow(agents)
    took, most = s.opens("first")
    print(f"{agents} agents, {rows} rows and {size} MB in the store: open after {took:.1f} s, with {most} MB")
    spent = f"its threads had the processor for {s.spent:.1f} s in all, with a load of {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores"
    if took > SECONDS > s.spent: spent += ". So it waited for a place or the disk, and this says nothing of furb: play it on a machine at rest"
    alone = Large("alone")
    try:
      alone.works()
      plain, small = alone.opens("a")
      alone.start(); alone.until("socket", 60, alone.open)
      alone.answer(alone.ask("c", "kept = b'x' * 150_000_000\nanswer(1)"), most=60)
      for part in range(4): alone.answer(alone.ask(f"e{part}", "total = 0\nfor i in range(1_000_000): total += i\nanswer(1)"), most=60)  # one step of 4,000,000 is cut, since it computes too long
      alone.end()
      slow, heavy = alone.opens("d")
    finally: alone.daemon.kill(); alone.daemon.wait()
    seen = slow > plain + 0.3 and heavy > small + 100
    print(f"the control: one agent opens in {plain:.2f} s, and in {slow:.2f} s when it must compute again. It takes {small} MB, and {heavy} MB with 150 MB more in its sandbox")
    faults = [f"FAULT it opens after {took:.1f} s, and {SECONDS} s are allowed: {spent}"] * (took > SECONDS) + [f"FAULT it takes {most} MB, and {MEGABYTES} MB are allowed"] * (most > MEGABYTES) + ["FAULT the control is not seen"] * (not seen)
    shutil.rmtree(alone.folder, ignore_errors=True)
  finally:
    s.daemon.kill(); s.daemon.wait()
    shutil.rmtree(s.folder, ignore_errors=True)
  print(*faults or [f"{agents} agents with {rows} rows open in {took:.1f} s and with {most} MB, {spent}, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
