"""again: does the same log give the same session, call by call?

It takes each session that furb v2 made of itself, copies its log without the saved memory beside it and opens it from its first event, in a daemon
that can start no program but `id`, reach no network and write only into the copy. The daemon compares each call with the log, and an agent whose call
differs stands still and says so.

  python3 check/again.py [folder...]     more folders of furb, each with sessions and snapshots. It exits 1 on a fault, and when it finds no session

The control changes one call of the longest log by one word, and the daemon must name its row."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.again]
# when = "asked"
# builds = true
# ///
import hashlib, json, os, pathlib, shutil, socket, sqlite3, subprocess, sys, time
from kills import FURB, ROOT, TMP

WALL = """(version 1)(allow default)(deny process-exec*)(allow process-exec* (literal "/usr/bin/id") (literal "{1}"))(deny network-outbound (remote ip))(deny file-write*)
(allow file-write* (subpath "{0}") (literal "/dev/null"))"""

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

def copied(home, was, base):
  """A copy of a session with no saved memory and no open call, at the place that a folder of its own has."""
  shutil.rmtree(base, ignore_errors=True)
  (base / "w").mkdir(parents=True); (base / "home/.cache").mkdir(parents=True); (base / "tmp").mkdir()
  (base / "home/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")
  place = base / "h/sessions" / hashlib.sha256(os.fsencode((base / "w").resolve())).hexdigest()[:12]
  (base / "h/snapshots").mkdir(parents=True)
  (base / "h/furb.toml").write_text("kits.claude.on = false\nkits.openrouter.on = false\n")
  agents, calls = [], 0
  for log in sorted(was.glob("*/log")):
    (own := place / log.parent.name).mkdir(parents=True)
    if not log.with_name("log-wal").exists(): shutil.copy(log, own / "log")
    else:
      source, target = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10), sqlite3.connect(own / "log")
      source.backup(target); source.close(); target.close()
    db = sqlite3.connect(own / "log")
    db.execute("delete from call"); db.commit()
    calls += db.execute("select count(*) from log where cause > 0").fetchone()[0]
    [(texts, ended)] = db.execute("select base, ended from life"); db.close()
    if not ended: agents.append(own.name)
    if (kept := home / f"snapshots/{texts}.json").exists(): shutil.copy(kept, base / "h/snapshots")
  return place, agents, calls

def opened(base, place, agents, most=300):
  """Open the copy, and give why an agent stands still, or nothing once each one took one more event."""
  env = {**os.environ, "HOME": str(base / "home"), "FURB_HOME": str(base / "h"), "TMPDIR": str(base / "tmp")}  # SQLite writes there what it sorts, and the wall is around the base
  with open(base / "daemon.log", "wb") as log:
    daemon = subprocess.Popen(["sandbox-exec", "-p", WALL.format(base.resolve(), pathlib.Path(FURB).resolve()), FURB, "serve", str(base / "w")], env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
  end, link, rest, took = time.monotonic() + most, None, b"", set()
  try:
    while time.monotonic() < end:
      if daemon.poll() is not None: return f"the daemon ended: {(base / 'daemon.log').read_text()[-400:]}"
      if not link:
        link = socket.socket(socket.AF_UNIX)
        try: link.connect(str(place / "socket"))
        except OSError: link.close(); link = None; time.sleep(0.05); continue
        link.settimeout(1)
        link.sendall("".join(json.dumps(line) + "\n" for line in [{"who": "check", "entries": {}, "last": 0}, *({"key": f"again {agent}", "to": agent, "stop": "none"} for agent in agents)]).encode())
      try: got = link.recv(1 << 20)
      except socket.timeout: continue
      *lines, rest = (rest + got).split(b"\n")
      for line in map(json.loads, lines):
        # The copy lost its open calls, so an ask that waited for one can only say so, and its past has played again by then.
        if differ := [f"{agent}: {why}" for agent, why in line.get("halted") or [] if "would wait for ever" not in why]: return "; ".join(differ)
        took |= {agent for agent, _ in line.get("halted") or []}
        if "kept" in line: took.add(line["kept"][6:])
      if took == set(agents): return
    return f"no end after {most} s: {sorted(set(agents) - took)} took no event"
  finally:
    daemon.kill(); daemon.wait()
    if link: link.close()

def main():
  homes = [pathlib.Path(word) for word in sys.argv[1:]] or sorted((TMP / "v2-self").glob("*"))
  all_logs = [*sessions(homes)]
  found = [(home, place) for home, place in all_logs if speaks(place)]
  if len(found) < len(all_logs): print(f"{len(all_logs) - len(found)} sessions are from before each agent had its own log, and furb refuses to play them")
  if not found: print("FAULT no session of furb v2 on itself is found, so nothing is shown"); return True
  base, faults, all_, longest = TMP / f"furb-again/{os.getpid()}", [], 0, (0, None)
  for home, was in found:
    place, agents, calls = copied(home, was, base)
    if why := opened(base, place, agents): faults.append(f"{was}: {why[:600]}")
    all_ += calls; longest = max(longest, (calls, (home, was)), key=lambda one: one[0])
  place, agents, _ = copied(*longest[1], base)
  db = sqlite3.connect(place / "main/log")
  [(row, said)] = db.execute("select row, said from log where cause > 0 and kind in ('bash', 'read') and said is not null order by row limit 1").fetchall()
  db.execute("update log set said = ? where row = ?", [json.dumps([*json.loads(said)[:2], "another", *json.loads(said)[3:]]), row]); db.commit(); db.close()
  why = opened(base, place, agents) or "nothing"
  if "gives other calls now" not in why: faults.append(f"the control is not seen: {why[:300]}")
  shutil.rmtree(base, ignore_errors=True)
  print(*[f"FAULT {one}" for one in faults] or [f"{len(found)} sessions of v2 on itself play again with {all_} calls and 0 that differ, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
