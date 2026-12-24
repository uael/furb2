"""again: does the same log give the same session, call by call?

It takes each session that furb v2 made of itself and plays the log of each agent in a copy, in a daemon that can start no program but `id`, reach no
network and write only into the copy. The daemon compares each call with the log, and an agent whose call differs stands still and says so.

First comes what a start of the session meets: the memory that it saved last, and the events since. Then the whole past, in parts of a thousand
events, each from the memory with which the one before ended. That memory is kept, so a later run goes on where this one ended, also when this one was
stopped, and what was played once is played again only for another interpreter. A past that grows costs what is new in it.

  python3 xtask/check/again.py [--whole] [folder...]     more folders of furb, each with sessions and snapshots. --whole forgets what was played before

It exits 1 on a fault, and when it finds no session. A part that took too long is no fault and no proof: then it exits 3 and names what is left.
The control changes one call of a log by one word, and the daemon must name its row."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.again]
# when = "asked"
# builds = true
# ///
import concurrent.futures, hashlib, json, os, pathlib, shutil, socket, sqlite3, subprocess, sys, time
from kills import FURB, ROOT, TMP

PART, EVERY, SIDE = 1000, 32, 4  # the events of a part, those after which furb keeps the memory of an agent that it played, and the daemons at once
KEPT = pathlib.Path.home() / ".cache/furb-v2/again"
WALL = """(version 1)(allow default)(deny process-exec*)(allow process-exec* (literal "/usr/bin/id") (literal "{1}"))(deny network-outbound (remote ip))(deny file-write*)
(allow file-write* (subpath "{0}") (literal "/dev/null"))"""

class Met(Exception):
  """A bound was met, so this says neither yes nor no."""

def sessions(homes):
  """Each session under these folders of furb, and those of the usual one that belong to a working copy of this repository, with the folder of its snapshots."""
  trees = [line.split()[1] for line in subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines() if line.startswith("worktree ")]
  own = {hashlib.sha256(os.fsencode(tree)).hexdigest()[:12] for tree in trees}
  usual = pathlib.Path.home() / ".furb"
  for home in [usual, *homes]:
    for log in sorted([*home.glob("sessions/*/main/log"), *home.glob("sessions/*/log")]):
      place = log.parent.parent if log.parent.name == "main" else log.parent
      if log.is_file() and (home != usual or place.name[:12] in own) and log.stat().st_size: yield home, place

def speaks(place):
  """Whether each agent of a session has a log of its own. furb refuses a session from before that by name."""
  return (place / "main/log").is_file()

def player():
  """What decides how a past plays, beside the log: the interpreter and what runs it. The kernel, the engine and the kits stand in the log."""
  files = [*(ROOT / "crates/furb-agent/src").rglob("*.rs"), *(one for one in (ROOT / "crates/furb-agent/interpreter").rglob("*") if one.is_file() and one.name != "kernel.py" and one.suffix not in (".md", ".pyc"))]
  lock = [part for part in (ROOT / "Cargo.lock").read_text().split("[[package]]") if 'name = "wasmtime"' in part]
  return hashlib.sha256(b"".join(one.read_bytes() for one in sorted(files)) + "".join(lock).encode()).hexdigest()[:12]

def saved(pages):
  """The row after which a memory was saved, or 0."""
  try:
    with open(pages, "rb") as file: return int([file.readline(), file.readline().split()[0]][1])
  except (OSError, ValueError, IndexError): return 0

class Past:
  """The past of one agent in a copy, whose log ends where the part ends that is played."""
  def __init__(self, base, home, log, kept):
    self.name, self.base, self.whose, self.kept = log.parent.name, base, f"{log.parent.parent.name[:12]}/{log.parent.name}", kept
    shutil.rmtree(base, ignore_errors=True)
    for part in "w", "home/.cache", "tmp", "h/snapshots": (base / part).mkdir(parents=True)
    (base / "home/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")
    (base / "h/furb.toml").write_text("kits.claude.on = false\nkits.openrouter.on = false\n")
    self.place = base / "h/sessions" / hashlib.sha256(os.fsencode((base / "w").resolve())).hexdigest()[:12]
    (own := self.place / self.name).mkdir(parents=True)
    self.log, self.pages, self.live = own / "log", own / "pages", base / "live"
    if (pages := log.with_name("pages")).exists(): shutil.copy(pages, self.live)  # before the log, which then holds its row
    source, target = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10), sqlite3.connect(self.log)
    source.backup(target); source.close(); target.close()
    db = sqlite3.connect(self.log)
    [life] = db.execute("select base, chance, made, first from life")
    for snapshot in (home / "snapshots").glob(f"{life[0]}.*"): shutil.copy(snapshot, base / "h/snapshots")
    self.backs = {row: json.loads(said)[1] for row, said in db.execute("select row, said from entry where kind = 'back' and cause = 0 and undone is null")}
    self.events, self.marks, self.last, self.calls, mark = [], {}, 0, 0, hashlib.sha256(json.dumps(life).encode())
    for row, cause, at, kind, said, long, undone in db.execute("select row, cause, at, kind, said, long, undone from log order by row"):
      if not cause: self.ends(mark); self.events.append([row, row, undone is None])
      mark.update(json.dumps([row, cause, at, kind, said, long, undone]).encode()); self.last = row; self.calls += cause > 0
    self.ends(mark)
    with db: db.execute("create table later as select * from log")
    db.close()

  def ends(self, mark):
    """The step that was read last ends here, and the mark of all rows until now names it."""
    if self.events: self.events[-1][1] = self.last; self.marks[self.last] = mark.hexdigest()[:16]

  def line(self, upto):
    """The rows that the agent goes on from when its log ends at this one, as `line` in crates/furb-log/src/life.rs says it."""
    parts = []
    while back := max((row for row in self.backs if row <= upto), default=0): parts.append((back, upto)); upto = self.backs[back] - 1
    return [*parts, (0, upto)]

  def held(self, upto):
    """The rows on that line at which a memory of an earlier part is kept."""
    line = self.line(upto)
    return [row for row, mark in self.marks.items() if row <= upto and any(lo <= row <= hi for lo, hi in line) and (one := self.kept / f"{row}.{mark}").exists() and one.stat().st_size]

  def after(self, base, upto):
    """The steps on that line after a row, each by its first and its last one. One that was cut plays no more."""
    line = self.line(upto)
    return [(row, end) for row, end, stands in self.events if stands and base < row <= upto and any(lo <= row <= hi for lo, hi in line)]

  def plays(self, pages, upto, events, most=300):
    """Open the agent with this memory and a log that ends at a row. It gives why the agent stands still, or nothing once it stands there."""
    for old in self.log.parent.iterdir():
      if old.name.startswith("pages"): old.unlink()
    if pages: shutil.copy(pages, self.pages)
    db = sqlite3.connect(self.log)
    with db:
      db.execute("delete from log"); db.execute("insert into log select * from later where row <= ?", (upto,))
      db.execute("delete from call"); db.execute("delete from rest"); db.execute("update life set waits = '{}', clock = null, ended = 0")
    db.close()
    env = {**os.environ, "HOME": str(self.base / "home"), "FURB_HOME": str(self.base / "h"), "TMPDIR": str(self.base / "tmp")}  # SQLite writes there what it sorts, and the wall is around the base
    with open(self.base / "daemon.log", "wb") as log:
      daemon = subprocess.Popen(["sandbox-exec", "-p", WALL.format(self.base.resolve(), pathlib.Path(FURB).resolve()), FURB, "serve", str(self.base / "w")], env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    end, link, rest, stood = time.monotonic() + most, None, b"", False
    try:
      while time.monotonic() < end:
        if daemon.poll() is not None: return f"the daemon ended: {(self.base / 'daemon.log').read_text()[-400:]}"
        if saved(self.pages) == upto or stood and events < EVERY: return None
        if not link:
          link = socket.socket(socket.AF_UNIX)
          try: link.connect(str(self.place / "socket"))
          except OSError: link.close(); link = None; time.sleep(0.05); continue
          link.settimeout(0.2)
          link.sendall("".join(json.dumps(line) + "\n" for line in [{"who": "check", "entries": {}, "last": 0}, {"key": "again", "to": self.name, "stop": "none"}]).encode())
        try: got = link.recv(1 << 20)
        except socket.timeout: continue
        *lines, rest = (rest + got).split(b"\n")
        for line in map(json.loads, lines):
          halted = [why for agent, why in line.get("halted") or [] if agent == self.name]
          # The copy lost its open calls, so an ask that waited for one can only say so, and its past has played again by then.
          if differ := [why for why in halted if "would wait for ever" not in why]: return "; ".join(differ)
          if (halted or "kept" in line) and not stood: stood = True; end = min(end, time.monotonic() + 60)  # its memory needs a moment to reach the disk
      raise Met(f"{'it kept no memory' if stood else f'no end after {most} s'} at row {upto}, for {events} events")
    finally:
      daemon.kill(); daemon.wait()
      if link: link.close()

  def proves(self):
    """Play what a start meets, then each past that the agent has or had, from the first event on. It gives the first fault."""
    if (row := saved(self.live)) and any(lo <= row <= hi for lo, hi in self.line(self.last)) and (new := self.after(row, self.last)):
      if why := self.plays(self.live, self.last, len(new)): return f"a start from its saved memory at row {row}: {why}"
    for upto in [*(max(end for _, end, _ in self.events if end < back) for back in sorted(self.backs)), self.last]:
      while not (self.kept / f"{upto}.{self.marks[upto]}").exists():
        base = max(self.held(upto), default=0)
        steps = self.after(base, upto)
        goal = upto if len(steps) <= PART else steps[PART - 1][1]
        if steps and (why := self.plays(base and self.kept / f"{base}.{self.marks[base]}", goal, len(steps[:PART]))): return why
        self.keeps(goal)

  def keeps(self, row):
    """Keep that this row was reached, with the memory there. The older ones give their memory back, and say only that they were reached."""
    self.kept.mkdir(parents=True, exist_ok=True)
    new = self.kept / "new"
    if saved(self.pages) == row: shutil.copy(self.pages, new)
    else: new.write_bytes(b"")
    new.replace(self.kept / f"{row}.{self.marks[row]}")
    held = sorted((one for one in self.kept.iterdir() if one.stat().st_size), key=lambda one: int(one.name.split(".")[0]))
    for old in held[:-1]: old.write_bytes(b"")

def seen(past):
  """The control: the first command or read of this past gets one other word, and the daemon must name its row."""
  db = sqlite3.connect(past.log)
  found = db.execute("select row, cause, said from later where cause > 0 and kind in ('bash', 'read') and said is not null order by row limit 1").fetchone()
  if not found: return None
  row, cause, said = found
  with db: db.execute("update later set said = ? where row = ?", [json.dumps([*json.loads(said)[:2], "another", *json.loads(said)[3:]]), row])
  db.close()
  upto = next(end for first, end, _ in past.events if first == cause)
  return past.plays(None, upto, len(past.after(0, upto))) or "nothing"

def main():
  words = sys.argv[1:]
  whole = "--whole" in words
  homes = [pathlib.Path(word) for word in words if word != "--whole"] or sorted((TMP / "v2-self").glob("*"))
  all_logs = [*sessions(homes)]
  found = [(home, place) for home, place in all_logs if speaks(place)]
  if len(found) < len(all_logs): print(f"{len(all_logs) - len(found)} sessions are from before each agent had its own log, and furb refuses to play them")
  if not found: print("FAULT no session of furb v2 on itself is found, so nothing is shown"); return 1
  own = KEPT / player()
  for old in KEPT.glob("*"):
    if whole or old != own: shutil.rmtree(old)
  base, faults, left, calls, control = TMP / f"furb-again/{os.getpid()}", [], [], 0, None
  logs = sorted(((home, log) for home, place in found for log in place.glob("*/log")), key=lambda one: -one[1].stat().st_size)
  def goes(n, home, log):
    past = Past(base / str(n), home, log, own / hashlib.sha256(os.fsencode(log)).hexdigest()[:12])
    try: return past, past.proves(), None
    except Met as why: return past, None, why
  try:
    with concurrent.futures.ThreadPoolExecutor(SIDE) as pool:
      for one in concurrent.futures.as_completed([pool.submit(goes, n, *one) for n, one in enumerate(logs)]):
        past, why, met = one.result()
        print(f"{'FAULT' if why else 'no verdict' if met else 'same'} {past.whose}: {len(past.events)} events, {past.calls} calls{f'. {why or met}'[:600] if why or met else ''}", flush=True)
        calls += past.calls
        faults += [past.whose] * bool(why); left += [past.whose] * bool(met)
        if not control and not why: control = seen(past)
        shutil.rmtree(past.base, ignore_errors=True)
  finally: shutil.rmtree(base, ignore_errors=True)
  if "gives other calls now" not in str(control): print(f"FAULT the control is not seen: {str(control)[:300]}"); return 1
  if faults: print(f"{len(faults)} of {len(logs)} agents give other calls"); return 1
  if left: print(f"no verdict on {len(left)} of {len(logs)} agents, and none of the others gives another call. The next run goes on from there: {', '.join(left)}"); return 3
  print(f"{len(logs)} agents of {len(found)} sessions of v2 on itself play again with {calls} calls and 0 that differ, and the control is seen")
  return 0

if __name__ == "__main__": sys.exit(main())
