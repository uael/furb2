def movelist(s):
  """A project got another name, and what its person wanted there was on no list any more. The list goes along: with the session that goes on, for a new one, and to another disk by its repository."""
  import shutil, subprocess
  s.end()
  one, two, three = [s.folder / name for name in ("q1", "q2", "q3")]; one.mkdir()
  def furb(at, *words):
    got = subprocess.run([s.program, *words], cwd=at, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return got.stdout + got.stderr
  lists = lambda: sorted(path.parent.name.rpartition("-")[0] for path in (s.folder / "h").glob("wishes/at/*/list.toml"))
  try:
    furb(one, "config", "kits.wishes.on", "true")
    subprocess.run(["git", "init", "-q", one], check=True); subprocess.run(["git", "-C", one, "remote", "add", "origin", "https://example.org/door"], check=True)
    furb(one, "say", "/wish paint the door red")
    law(lists() == ["q1"], "the list of a new project stands in", lists())
    one.rename(two)
    for _ in range(2): got = furb(two, "say", "/wishes")  # the session that goes on looks for its folder at each word
    law("paint the door red" in got, "after another name the list says", got)
    s.until("the list at its new name", 20, lambda: lists() == ["q2"])
    subprocess.run(["pkill", "-KILL", "-f", f"serve {two.resolve()}"])
    shutil.copytree(two, three); shutil.rmtree(two)  # as a move to another disk, where a new session begins
    got = furb(three, "say", "/wishes")
    law("paint the door red" in got and lists() == ["q3"], "in another place the list says", got, "and stands in", lists())
  finally:
    for room in one, two, three: subprocess.run(["pkill", "-KILL", "-f", f"serve {room.resolve()}"])
  s.start(); s.until("socket", 60, s.open)
