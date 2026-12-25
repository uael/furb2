def displaced(s):
  """A project moved away and another one stood at its old path. The list called the old session ready, and the press on it closed the window and left its person in the shell. So the list says of each session whether it opens."""
  import subprocess, sys
  s.end()
  one, two = s.folder / "q1", s.folder / "q2"
  def furb(at, *words):
    got = subprocess.run([s.program, *words], cwd=at, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return got.returncode, got.stdout + got.stderr
  try:
    for at in one, two:
      one.mkdir(); furb(one, "say", "/run 1")
      subprocess.run(["pkill", "-KILL", "-f", f"serve {one.resolve()}"])
      if at is one: one.rename(two)
    rows = [row for row in json.loads(furb(s.folder, "sessions", "--json")[1])["sessions"] if row["folder"].endswith("/q1")]
    law(rows, "no session of that path is on the list")
    law(len(rows) == 2 or sys.platform != "darwin", "the list has", rows)
    for row in rows:
      code, said = furb(s.folder, "--in", row["id"], "config", "model")
      law(row["gone"] == (code != 0), "the list says gone", row["gone"], "of a session that opens with", code, said)
  finally: subprocess.run(["pkill", "-KILL", "-f", f"serve {one.resolve()}"])
  s.start(); s.until("socket", 60, s.open)
