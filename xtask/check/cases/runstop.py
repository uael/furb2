import shutil, socket, sqlite3, subprocess

def runstop(s):
  """Who stopped a run from another place read that nothing of it ran, with exit 1: the run went at the stop, and its daemon with it, before that one had his answer."""
  home = s.folder.parents[2] / f"furb-{os.getpid()}s"  # a session of a run has a longer name, and the path of its socket has a bound
  shutil.copytree(s.folder / "h", home, ignore=shutil.ignore_patterns("sessions", "*.part", "*.new"))
  env = s.env | {"FURB_HOME": str(home)}
  (home / "kits/scripted/words").write_text("await asyncio.sleep(600)")
  (s.work / "big").write_text("red " * 1_000_000)
  run = subprocess.Popen([s.program, "run", "go"], cwd=s.work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  def rows(kind):
    logs = [*(home / "sessions").glob("*/main/log")]
    if not logs: return 0
    db = sqlite3.connect(f"file:{logs[0]}?mode=ro", uri=True)
    try: return db.execute("select count(*) from entry where kind = ?", [kind]).fetchone()[0]
    except sqlite3.OperationalError: return 0
    finally: db.close()
  try:
    s.until("the ask", 60, lambda: rows("ask"))
    place = next((home / "sessions").glob("*/main")).parent
    with socket.socket(socket.AF_UNIX) as link:
      os.chdir(place); link.connect("socket"); link.settimeout(30)
      # What he asked for before is more than a link holds. Once it has begun, the word that it stopped comes behind it, so late.
      link.sendall(b'{"look": "big", "files": ["big"], "most": 8000000}\n'); got = link.recv(1)
      link.sendall(b'{"key": "all", "stop": ""}\n')
      s.until("the stop", 60, lambda: rows("stop")); time.sleep(0.3)
      while b'"all"' not in got[-9000:] and (part := link.recv(1 << 20)): got += part
    law(b'"kept":"all"' in got[-9000:].replace(b" ", b""), "who stopped the run reads last", got[-300:], "after", len(got), "bytes")
    law(run.wait(60) == 1, "the run that was stopped ends with", run.returncode)
  finally: run.kill(); shutil.rmtree(home, ignore_errors=True)
