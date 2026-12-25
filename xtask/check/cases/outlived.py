def outlived(s):
  """A session whose daemon was killed was told as ended while its command ran on, and one that became a newer build too, so a window said of both that they were done."""
  import signal, subprocess
  def stands():
    told = json.loads(subprocess.run([s.program, "sessions", "--json"], cwd=s.folder, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=60).stdout)
    return next(one["state"] for one in told["sessions"] if one["id"] == s.place.name)
  go, begun = s.folder / "go", s.folder / "begun"
  s.send({"key": "long", "to": "main", "command": f"/run await bash('touch {begun}; until [ -e {go} ]; do sleep 0.1; done')"})
  s.until("the command", 60, begun.exists)
  s.until("the list that tells its work", 40, lambda: stands() == "works")  # the daemon writes how it stands at each look, not at each row
  s.end()
  law((now := stands()) == "works", "with its daemon killed and its command at work it is told as", now)
  go.touch()
  late = time.monotonic() + 60  # s.until() gives up once the daemon is gone
  while (now := stands()) != "ended": law(time.monotonic() < late, "with nothing left of it it is told as", now); time.sleep(0.2)
  s.begin_again()
  os.kill(s.daemon.pid, signal.SIGSTOP); (s.place / "socket").rename(s.place / "away")  # so stands a daemon that becomes a newer build: it lives and has no socket. One that runs makes a new one
  now = stands()
  (s.place / "away").rename(s.place / "socket"); os.kill(s.daemon.pid, signal.SIGCONT)
  law(now == "silent", "while its daemon lives and has no socket it is told as", now)
