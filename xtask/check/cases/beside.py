def beside(s):
  """A folder had room for one session alone, and what stood beside it ended with who began it."""
  import subprocess
  room, other = s.folder / "b1", s.folder / "b2"; room.mkdir()
  def furb(at, *words):
    got = subprocess.run([s.program, *words], cwd=at, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(not got.returncode, "furb", *words, "ends with", got.returncode, got.stdout + got.stderr)
    return got.stdout.strip()
  kept = lambda at, *name: furb(at, *name, "say", "/run (kept, str(await bash('pwd')).strip().rpartition('/')[2])")
  own = ""
  try:
    one, two = furb(s.folder, "sessions", "new", "b1"), furb(room, "sessions", "new", ".")
    own = furb(s.folder, "sessions", "new")
    law(len({one, two, own}) == 3 and two.startswith(one), "three sessions have the names", one, two, own)
    for name, n in (one, 1), (two, 2), (own, 3): furb(s.folder, "--in", name, "say", f"/run kept = {n}")
    told = furb(s.folder, "sessions")
    law(all(any(line.split()[:2] == [name, "runs"] for line in told.splitlines()) for name in (one, two, own)), "each one goes on by itself, and the list says", told)
    law("1" in kept(room) and "2" in kept(s.folder, "--in", two), "the words for one of the two reach the other")
    law("3" in (got := kept(s.folder, "--in", own)) and "files" in got, "the one with no folder says", got)
    subprocess.run(["pkill", "-KILL", "-f", f"serve {room.resolve()}"])
    law("2" in kept(s.folder, "--in", two), "after a kill the second one lost what it knew")
    room.rename(other)
    furb(other, "move", two)
    law("2" in (got := kept(s.folder, "--in", two)) and "b2" in got and "1" in kept(other), "after another name of the folder the second one says", got)
  finally:
    for at in (room.resolve(), other.resolve(), f"{s.folder.resolve()}/h/sessions/{own or 'none'}"): subprocess.run(["pkill", "-KILL", "-f", f"serve {at}"])
