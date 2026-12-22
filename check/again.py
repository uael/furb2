"""again: does the same log give the same session, act by act?

It takes each session that furb v2 made of itself, copies its log, throws its saved pages away and opens it from its first event, in a daemon
that can start no process, reach no network and write only into the copy. The daemon compares each act with the log, and a mind whose act
differs stands still and says so.

  python3 check/again.py [folder...]     more folders of furb, each with sessions and images. It exits 1 on a fault, and when it finds no session

The control changes one act of the longest log by one word, and the daemon must name its row."""
import hashlib, json, os, pathlib, shutil, socket, sqlite3, subprocess, sys, time
from kills import FURB, ROOT, TMP

WALL = """(version 1)(allow default)(deny process-fork)(deny network-outbound (remote ip))(deny file-write*)
(allow file-write* (subpath "{0}") (literal "/dev/null"))"""

def sessions(homes):
  """Each log under these folders of furb, and those of the usual one that belong to a working copy of this repository, with the folder of its images."""
  trees = [line.split()[1] for line in subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines() if line.startswith("worktree ")]
  own = {hashlib.sha256(os.fsencode(tree)).hexdigest()[:12] for tree in trees}
  usual = pathlib.Path.home() / ".furb"
  for home in [usual, *homes]:
    for log in sorted(home.glob("sessions/*/log")):
      if (home != usual or log.parent.name[:12] in own) and any((home / "images").glob("*.json")): yield home, log

def copied(home, log, base):
  """A copy of a session with no saved page and no open act, at the place that a folder of its own has."""
  shutil.rmtree(base, ignore_errors=True)
  (base / "w").mkdir(parents=True); (base / "home/.cache").mkdir(parents=True)
  (base / "home/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")
  place = base / "h/sessions" / hashlib.sha256(os.fsencode((base / "w").resolve())).hexdigest()[:12]
  place.mkdir(parents=True); (base / "h/images").mkdir()
  (base / "h/furb.toml").write_text("kits.claude.on = false\nkits.openrouter.on = false\n")
  if not (log.parent / "log-shm").exists() and not (log.parent / "log-wal").exists(): shutil.copy(log, place / "log")
  else:
    source, target = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10), sqlite3.connect(place / "log")
    source.backup(target); source.close(); target.close()
  db = sqlite3.connect(place / "log")
  db.execute("delete from page"); db.execute("delete from act"); db.execute("update mind set saved = 0, size = 0"); db.commit()
  minds = [name for name, in db.execute("select name from mind")]
  acts = db.execute("select count(*) from log where cause > 0").fetchone()[0]
  for texts, in db.execute("select distinct base from mind").fetchall(): shutil.copy(home / f"images/{texts}.json", base / "h/images")
  db.close()
  return place, minds, acts

def opened(base, place, minds, most=300):
  """Open the copy, and give why a mind stands still, or nothing once each one took one more event."""
  env = {**os.environ, "HOME": str(base / "home"), "FURB_HOME": str(base / "h")}
  with open(base / "daemon.log", "wb") as log:
    daemon = subprocess.Popen(["sandbox-exec", "-p", WALL.format(base.resolve()), FURB, "serve", str(base / "w")], env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
  end, door, rest, took = time.monotonic() + most, None, b"", set()
  try:
    while time.monotonic() < end:
      if daemon.poll() is not None: return f"the daemon ended: {(base / 'daemon.log').read_text()[-400:]}"
      if not door:
        door = socket.socket(socket.AF_UNIX)
        try: door.connect(str(place / "door"))
        except OSError: door.close(); door = None; time.sleep(0.05); continue
        door.settimeout(1)
        door.sendall("".join(json.dumps(line) + "\n" for line in [{"who": "check", "facts": 1 << 40}, *({"key": f"again {mind}", "to": mind, "stop": "none"} for mind in minds)]).encode())
      try: got = door.recv(1 << 20)
      except socket.timeout: continue
      *lines, rest = (rest + got).split(b"\n")
      for line in map(json.loads, lines):
        if line.get("halted"): return "; ".join(f"{mind}: {why}" for mind, why in line["halted"])
        if "kept" in line: took.add(line["kept"][6:])
      if took == set(minds): return
    return f"no end after {most} s: {sorted(set(minds) - took)} took no event"
  finally:
    daemon.kill(); daemon.wait()
    if door: door.close()

def main():
  homes = [pathlib.Path(word) for word in sys.argv[1:]] or sorted((TMP / "v2-self").glob("*"))
  found = [one for one in sessions(homes)]
  if not found: print("FAULT no session of furb v2 on itself is found, so nothing is shown"); return True
  base, faults, all_, longest = TMP / f"furb-again/{os.getpid()}", [], 0, (0, None)
  for home, log in found:
    place, minds, acts = copied(home, log, base)
    if why := opened(base, place, minds): faults.append(f"{log.parent}: {why[:600]}")
    all_ += acts; longest = max(longest, (acts, (home, log)), key=lambda one: one[0])
  place, minds, _ = copied(*longest[1], base)
  db = sqlite3.connect(place / "log")
  [(n, row, said)] = db.execute("select n, row, said from log where cause > 0 and kind in ('bash', 'read') and said is not null order by n limit 1").fetchall()
  db.execute("update log set said = ? where n = ?", [json.dumps([*json.loads(said)[:2], "another", *json.loads(said)[3:]]), n]); db.commit(); db.close()
  why = opened(base, place, minds) or "nothing"
  if "gives other acts now" not in why: faults.append(f"the control is not seen: {why[:300]}")
  shutil.rmtree(base, ignore_errors=True)
  print(*[f"FAULT {one}" for one in faults] or [f"{len(found)} sessions of v2 on itself play again with {all_} acts and 0 that differ, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
