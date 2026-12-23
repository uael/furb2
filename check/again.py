"""again: does the same log give the same session, call by call?

It takes each session that furb v2 made of itself, copies its log, throws its saved pages away and opens it from its first event, in a daemon
that can start no process, reach no network and write only into the copy. The daemon compares each call with the log, and an agent whose call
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

WALL = """(version 1)(allow default)(deny process-fork)(deny network-outbound (remote ip))(deny file-write*)
(allow file-write* (subpath "{0}") (literal "/dev/null"))"""

def sessions(homes):
  """Each log under these folders of furb, and those of the usual one that belong to a working copy of this repository, with the folder of its snapshots."""
  trees = [line.split()[1] for line in subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines() if line.startswith("worktree ")]
  own = {hashlib.sha256(os.fsencode(tree)).hexdigest()[:12] for tree in trees}
  usual = pathlib.Path.home() / ".furb"
  for home in [usual, *homes]:
    for log in sorted(home.glob("sessions/*/log")):
      if (home != usual or log.parent.name[:12] in own) and log.stat().st_size: yield home, log

def speaks(log):
  """Whether a log has the tables of now. furb refuses one from before its new words by name."""
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
  try: return bool(db.execute("select 1 from sqlite_master where name = 'call'").fetchall())
  finally: db.close()

def copied(home, log, base):
  """A copy of a session with no saved page and no open call, at the place that a folder of its own has."""
  shutil.rmtree(base, ignore_errors=True)
  (base / "w").mkdir(parents=True); (base / "home/.cache").mkdir(parents=True)
  (base / "home/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")
  place = base / "h/sessions" / hashlib.sha256(os.fsencode((base / "w").resolve())).hexdigest()[:12]
  place.mkdir(parents=True); (base / "h/snapshots").mkdir()
  (base / "h/furb.toml").write_text("kits.claude.on = false\nkits.openrouter.on = false\n")
  if not (log.parent / "log-shm").exists() and not (log.parent / "log-wal").exists(): shutil.copy(log, place / "log")
  else:
    source, target = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10), sqlite3.connect(place / "log")
    source.backup(target); source.close(); target.close()
  db = sqlite3.connect(place / "log")
  db.execute("delete from page"); db.execute("delete from call"); db.execute("update agent set saved = 0, size = 0"); db.commit()
  agents = [name for name, in db.execute("select name from agent")]
  calls = db.execute("select count(*) from log where cause > 0").fetchone()[0]
  for texts, in db.execute("select distinct base from agent").fetchall(): shutil.copy(home / f"snapshots/{texts}.json", base / "h/snapshots")
  db.close()
  return place, agents, calls

def opened(base, place, agents, most=300):
  """Open the copy, and give why an agent stands still, or nothing once each one took one more event."""
  env = {**os.environ, "HOME": str(base / "home"), "FURB_HOME": str(base / "h")}
  with open(base / "daemon.log", "wb") as log:
    daemon = subprocess.Popen(["sandbox-exec", "-p", WALL.format(base.resolve()), FURB, "serve", str(base / "w")], env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
  end, link, rest, took = time.monotonic() + most, None, b"", set()
  try:
    while time.monotonic() < end:
      if daemon.poll() is not None: return f"the daemon ended: {(base / 'daemon.log').read_text()[-400:]}"
      if not link:
        link = socket.socket(socket.AF_UNIX)
        try: link.connect(str(place / "socket"))
        except OSError: link.close(); link = None; time.sleep(0.05); continue
        link.settimeout(1)
        link.sendall("".join(json.dumps(line) + "\n" for line in [{"who": "check", "entries": 1 << 40}, *({"key": f"again {agent}", "to": agent, "stop": "none"} for agent in agents)]).encode())
      try: got = link.recv(1 << 20)
      except socket.timeout: continue
      *lines, rest = (rest + got).split(b"\n")
      for line in map(json.loads, lines):
        if line.get("halted"): return "; ".join(f"{agent}: {why}" for agent, why in line["halted"])
        if "kept" in line: took.add(line["kept"][6:])
      if took == set(agents): return
    return f"no end after {most} s: {sorted(set(agents) - took)} took no event"
  finally:
    daemon.kill(); daemon.wait()
    if link: link.close()

def main():
  homes = [pathlib.Path(word) for word in sys.argv[1:]] or sorted((TMP / "v2-self").glob("*"))
  all_logs = [*sessions(homes)]
  found = [(home, log) for home, log in all_logs if speaks(log)]
  if len(found) < len(all_logs): print(f"{len(all_logs) - len(found)} sessions are from before the words of now, and furb refuses to play them")
  if not found: print("FAULT no session of furb v2 on itself is found, so nothing is shown"); return True
  base, faults, all_, longest = TMP / f"furb-again/{os.getpid()}", [], 0, (0, None)
  for home, log in found:
    place, agents, calls = copied(home, log, base)
    if why := opened(base, place, agents): faults.append(f"{log.parent}: {why[:600]}")
    all_ += calls; longest = max(longest, (calls, (home, log)), key=lambda one: one[0])
  place, agents, _ = copied(*longest[1], base)
  db = sqlite3.connect(place / "log")
  [(n, row, said)] = db.execute("select n, row, said from log where cause > 0 and kind in ('bash', 'read') and said is not null order by n limit 1").fetchall()
  db.execute("update log set said = ? where n = ?", [json.dumps([*json.loads(said)[:2], "another", *json.loads(said)[3:]]), n]); db.commit(); db.close()
  why = opened(base, place, agents) or "nothing"
  if "gives other calls now" not in why: faults.append(f"the control is not seen: {why[:300]}")
  shutil.rmtree(base, ignore_errors=True)
  print(*[f"FAULT {one}" for one in faults] or [f"{len(found)} sessions of v2 on itself play again with {all_} calls and 0 that differ, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
