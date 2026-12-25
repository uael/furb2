"""again: does the same log give the same session, call by call?

It takes each session that furb v2 made of itself and plays the log of each agent in a copy, in a daemon that can start no program but `id`, reach no
network and write only into the copy. The daemon compares each call with the log, and an agent whose call differs stands still and says so.

First comes what a start of the session meets: the memory that it saved last, and the events since. Then the whole past, from the first event on,
and each past that it had before it went back. What played whole is kept, so a later run plays only what grew or is new, or all for another interpreter.

  python3 xtask/check/again.py [--whole] [folder...]     more folders of furb, each with sessions and snapshots. --whole forgets what was played before

It exits 1 on a fault, and when it finds no session. A play that stood still for too long is no fault and no proof: then it exits 3 and names what is left.
The control changes one call of a log by one word, and the daemon must name its row."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.again]
# when = "asked"
# builds = true
# ///
import concurrent.futures, hashlib, json, os, pathlib, shutil, socket, sqlite3, subprocess, sys, time
from kills import FURB, ROOT, TMP, clone

SIDE, MOST = 4, 300  # the daemons at once, and the seconds in which a play must come on
KEPT = pathlib.Path.home() / ".cache/furb-v2/again"
DIED, SOCKET = "the daemon ended: ", 103  # the bytes that a path of a socket can have on macOS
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
  """The past of one agent in a copy, whose log ends where the past ends that is played."""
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
    [self.last, self.calls] = db.execute("select coalesce(max(row), 0), count(nullif(cause, 0)) from log").fetchone()
    self.events = db.execute("select count(*) from log where cause = 0").fetchone()[0]
    db.close()

  def ends(self, upto):
    """Let the log end at this row, with nothing under way, and give the name of this past. Rows are only ever added, or undone."""
    db = sqlite3.connect(self.log)
    with db:
      db.execute("delete from log where row > ?", (upto,)); db.execute("delete from call"); db.execute("delete from rest")
      db.execute("update life set waits = '{}', clock = null, ended = 0")
    past = db.execute("select base, chance, made, first, (select max(at) from log), (select count(undone) from log) from life").fetchone()
    db.close()
    return f"{upto}.{hashlib.sha256(json.dumps(past).encode()).hexdigest()[:16]}"

  def plays(self, pages, upto):
    """Open the agent with this memory. It gives why the agent stands still, or nothing once it takes an event behind this row, since by then its past has played."""
    for old in self.log.parent.iterdir():
      if old.name.startswith("pages"): old.unlink()
    if pages: shutil.copy(pages, self.pages)
    # Of its own, since a landing or a build takes the one in `target` away meanwhile, and each agent after that failed for it.
    furb, texts = self.base.parent / "furb", os.environ.get("FURB_ROOT") or str(pathlib.Path(FURB).resolve().parent)
    env = {**os.environ, "FURB_ROOT": texts, "HOME": str(self.base / "home"), "FURB_HOME": str(self.base / "h"), "TMPDIR": str(self.base / "tmp")}  # SQLite writes there what it sorts, and the wall is around the base
    with open(self.base / "daemon.log", "wb") as log:
      daemon = subprocess.Popen(["sandbox-exec", "-p", WALL.format(self.base.resolve(), furb.resolve()), furb, "serve", str(self.base / "w")], env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    end, link, rest, far, log = time.monotonic() + MOST, None, b"", 0, sqlite3.connect(f"file:{self.log}?mode=ro", uri=True, timeout=10)
    try:
      while time.monotonic() < end:
        if daemon.poll() is not None: return f"{DIED}{(self.base / 'daemon.log').read_text()[-400:]}"
        if not link:
          link = socket.socket(socket.AF_UNIX)
          try: link.connect(str(self.place / "socket"))
          except OSError: link.close(); link = None; time.sleep(0.05); continue
          link.settimeout(0.2)
          link.sendall("".join(json.dumps(line) + "\n" for line in [{"who": "check", "entries": {}, "last": 0}, {"key": "again", "to": self.name, "stop": "none"}]).encode())
        try: got = link.recv(1 << 20)
        except socket.timeout: got = b""
        *lines, rest = (rest + got).split(b"\n")
        for line in map(json.loads, lines):
          halted = [why for _, why in line.get("halted") or []]  # by no name: furb tells the one of now, and the folder bears the first
          # The copy lost its open calls, so an ask that waited for one can only say so, and its past has played again by then.
          if differ := [why for why in halted if "would wait for ever" not in why]: return "; ".join(differ)
          for _, percent in line.get("plays") or []:
            if percent > far: far, end = percent, time.monotonic() + MOST
        if log.execute("select max(row) from log").fetchone()[0] > upto: return None
      raise Met(f"it stood still for {MOST} s at {far} of 100 of its past to row {upto}")
    finally:
      daemon.kill(); daemon.wait(); log.close()
      if link: link.close()

  def proves(self):
    """Play what a start meets, then each past that the agent has or had, from the first event on. It gives the first fault."""
    self.ends(self.last)
    if 0 < (row := saved(self.live)) < self.last and not any(to <= row < back for back, to in self.backs.items()) and (why := self.plays(self.live, self.last)): return f"a start from its saved memory at row {row}: {why}"
    for upto in [self.last, *(back - 1 for back in sorted(self.backs, reverse=True))]:
      held = self.kept / self.ends(upto)
      if held.exists(): continue
      if why := self.plays(None, upto): return why
      self.kept.mkdir(parents=True, exist_ok=True); held.touch()

def seen(past):
  """The control: the first command or read of this past gets one other word, and the daemon must name its row."""
  db = sqlite3.connect(past.log)
  found = db.execute("select row, cause, said from log where cause > 0 and kind in ('bash', 'read') and said is not null and long is null order by row limit 1").fetchone()
  if not found: return None
  row, cause, said = found
  with db: db.execute("update log set said = ? where row = ?", [json.dumps([*json.loads(said)[:2], "another", *json.loads(said)[3:]]), row])
  upto = db.execute("select max(row) from log where row < coalesce((select min(row) from log where cause = 0 and row > ?), 1 << 60)", (cause,)).fetchone()[0]
  db.close(); past.ends(upto)
  return past.plays(None, upto) or "nothing"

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
  for old in (TMP / "furb-again").glob("[0-9]*"):  # a run that was killed took nothing away, and five of them held 14 GB
    try: os.kill(int(old.name), 0)
    except ProcessLookupError: shutil.rmtree(old, ignore_errors=True)
  base, faults, left, calls, control = TMP / f"furb-again/{os.getpid()}", [], [], 0, None
  logs = sorted(((home, log) for home, place in found for log in place.glob("*/log")), key=lambda one: -one[1].stat().st_size)
  if (long := len(os.fsencode(base / f"{len(logs)}/h/sessions/{'0' * 12}/socket"))) > SOCKET: print(f"FAULT no socket can stand below {base}: its path has {long} bytes, and {SOCKET} are allowed. Play it in a clone at a shorter path"); return 1
  base.mkdir(parents=True); clone(base / "furb", 1)
  def goes(n, home, log):
    past = Past(base / str(n), home, log, own / hashlib.sha256(os.fsencode(log)).hexdigest()[:12])
    try: return past, past.proves(), None
    except Met as why: return past, None, why
  died = []
  try:
    with concurrent.futures.ThreadPoolExecutor(SIDE) as pool:
      for one in concurrent.futures.as_completed([pool.submit(goes, n, *one) for n, one in enumerate(logs)]):
        past, why, met = one.result()
        print(f"{'FAULT' if why else 'no verdict' if met else 'same'} {past.whose}: {past.events} events, {past.calls} calls{f'. {why or met}'[:600] if why or met else ''}", flush=True)
        died.append(why.replace(str(past.base), "") if why and DIED in why else None)
        if len(died) == 3 and died[0] and len({*died}) == 1: pool.shutdown(cancel_futures=True); print("FAULT the daemon of the first three ended with the same words, so it is no fault of a past, and the others are not played"); return 1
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
