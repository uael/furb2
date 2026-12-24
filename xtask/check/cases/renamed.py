def renamed(s):
  """A project that got another name lost its talk: furb began a new session there, and the old one stood where nobody finds it."""
  import hashlib, shutil, subprocess
  s.end()
  one, two, three = [s.folder / name for name in ("p1", "p2", "p3")]
  five, six = s.folder / "p5", s.folder / "p6"; five.mkdir()
  four = s.folder / "disk/p2"; four.parent.mkdir(); one.mkdir()
  def furb(at, *words, most=60):
    got = subprocess.run([s.program, *words], cwd=at, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=most)
    return got.returncode, got.stdout, got.stderr
  heard = lambda at: furb(at, "say", "/run (kept, str(await bash('pwd')).strip().rpartition('/')[2])")
  try:
    law(furb(one, "say", "/run kept = 41")[0] == 0, "the project begins no session")
    one.rename(two)
    got = heard(two)
    law("41" in got[1] and "p2" in got[1], "after another name, with its daemon still there, the project says", got)
    one.mkdir()
    got = furb(one, "say", "/run 'kept' in globals()")
    law(got[1].strip() == "False", "a new folder with the old name has the talk of the other one:", got)
    shutil.copytree(two, three)
    got = furb(three, "say", "/run 'kept' in globals()")
    law(got[1].strip() == "False", "a copy has the talk of the project that it was made from:", got)
    got = heard(two)
    law("41" in got[1] and "p2" in got[1], "beside them the project says", got)
    name = hashlib.sha256(os.fsencode(one.resolve())).hexdigest()[:12]
    law(furb(four.parent, "--in", name, "say", "/run kept")[1].strip() == "41", "its name no longer leads to it")
    got = furb(four.parent, "move", name)
    law(got[0] == 1 and "still stands" in got[2], "a session is taken from a folder that stands:", got)
    shutil.copytree(two, four); shutil.rmtree(two)  # as a move to another disk
    got = furb(three, "--in", name, "say", "/run kept")
    law(got[0] == 1 and f"furb move {name}" in got[2], "with its folder gone it says", got)
    got = furb(three, "move", name)
    law(got[0] == 1 and "of its own" in got[2], "a folder with a session takes another one:", got)
    got = furb(four, "move", name)
    law(got[0] == 0 and "goes on in" in got[1], "to go on in another place ends with", got)
    got = heard(four)
    law("41" in got[1] and "p2" in got[1], "in its new place the project says", got)
    if os.path.exists("/.vol"):  # where a folder is found by its number
      law(furb(five, "say", "/run kept = 41")[0] == 0, "one more project begins no session")
      five.rename(six); five.mkdir()
      got = furb(five, "say", "/run 'kept' in globals()")
      law(got[1].strip() == "False", "a new folder that opens before the moved project takes its talk:", got)
      name = hashlib.sha256(os.fsencode(five.resolve())).hexdigest()[:12]
      got = furb(three, "--in", name, "config", "--session", "model", "opus/high")
      law(got[0] == 1 and "another project stands" in got[2], "the name of the moved project reaches the new one:", got)
      got = furb(six, "say", "/run kept")
      law(got[1].strip() == "41", "and the moved project says", got)
    shutil.rmtree(four); four.mkdir()  # as a new clone in place of the old one
    got = heard(four)
    law("41" in got[1], "a new clone at the same path says", got)
  finally:
    for room in one, two, three, four, four.parent, five, six: subprocess.run(["pkill", "-KILL", "-f", f"serve {room.resolve()}"])
  s.start(); s.until("socket", 60, s.open)
