def lent(s):
  """A window that was opened with the texts of another folder gave them to a session that stood already, so its agents worked on kits of hours ago and nothing named that folder."""
  import re, shutil, signal, struct, subprocess
  def made(name):
    """A furb as a landing lays it down: its program beside its texts."""
    shutil.copytree(s.folder / "root", s.folder / name, symlinks=True); shutil.copy2(s.program, s.folder / name / "furb")
    return s.folder / name
  def ends(): os.kill(struct.unpack_from("<I", (s.place / "lock").read_bytes())[0], signal.SIGKILL)
  own, other = made("landed"), made("other"); os.utime(other / "furb", (1, 1))
  bare = {name: value for name, value in s.env.items() if name != "FURB_ROOT"}
  def says(words, program, cwd=s.work, **env):
    """The furb on which the session stands after these words began its daemon."""
    got = subprocess.run([program / "furb", "say", words], cwd=cwd, env={**bare, **env}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(not got.returncode, words, "gave", got.stdout + got.stderr)
    return s.note()["root"]
  s.end(); shutil.rmtree(s.place)
  law(says("/run 1", own) == str(own.resolve()), "a session that begins runs on", s.note()["root"]); ends()
  try:
    law((now := says("/run 2", own, FURB_ROOT=str(other))) == str(own.resolve()), "with the texts of who opens it, it runs on", now); ends()
    law((now := says("/run 3", other)) == str(own.resolve()), "opened by an older furb it runs on", now); ends()
    shutil.rmtree(s.place)
    law((now := says("/run 4", own, FURB_ROOT=str(other))) == str(other.resolve()), "a session that begins on the texts that its person named runs on", now)
    lists = lambda: subprocess.run([own / "furb", "sessions"], cwd=s.work, env=bare, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60).stdout
    until = time.monotonic() + 20  # the file of how it stands is written twice a second at most, and s.until() gives up where the first daemon is gone
    while not re.search(r"with the furb of \S*/other\b", now := lists()): law(time.monotonic() < until, "the list names no furb of another folder:", now); time.sleep(0.2)
  finally:
    ends(); shutil.rmtree(s.place, ignore_errors=True)
    s.start(); s.until("socket", 60, s.open)
