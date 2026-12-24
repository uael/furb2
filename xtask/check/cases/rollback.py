def rollback(s):
  """A new furb that broke left a Python trace on the first screen, and no word of what helps. One command opens the session with the furb of before, also a session that the new one began."""
  import hashlib, pathlib, shutil, subprocess
  from kills import ROOT
  s.end()
  text = pathlib.Path(os.environ.get("FURB_ROOT", ROOT))
  env = {name: value for name, value in s.env.items() if name != "FURB_ROOT"}
  rooms = [s.folder / name for name in ("r1", "r2", "r3")]
  for room in rooms: room.mkdir()
  def whole(name):
    at = s.folder / name; at.mkdir()
    for part in "crates/furb-agent/interpreter", "crates/furb-agent/text", "crates/furb-window/widgets", "kits": shutil.copytree(text / part, at / part, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(s.program, at / "furb")
    return at
  def furb(at, room, *words, most=60):
    got = subprocess.run([at / "furb", *words], cwd=room, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=most)
    return got.returncode, got.stdout, got.stderr
  def place(room): return s.folder / "h/sessions" / hashlib.sha256(os.fsencode(room.resolve())).hexdigest()[:12]
  def opened(room): return json.loads((place(room) / "build.json").read_text())["root"]
  def comes(what, check, most=60):
    end = time.monotonic() + most
    while not check():
      law(time.monotonic() < end, what, "never came", [f.read_text()[-600:] for f in (s.folder / "h").glob("sessions/*/daemon.log")], [str(f) for f in (s.folder / "h").glob("*")])
      time.sleep(0.05)
  try:
    one = whole("one")
    law(furb(one, rooms[0], "say", "/run kept = 41")[0] == 0, "the first furb begins no session")
    comes("the copy of the first furb", lambda: [at for at in (s.folder / "h").glob("furbs/[!.]*") if at.is_dir()])
    code, out, why = furb(one, rooms[0], "rollback")
    law(code == 1 and "no furb from before" in why, "with one furb alone it says", code, out, why)
    two = whole("two")
    engine = two / "crates/furb-agent/text/engine.py"; good = engine.read_text()
    engine.write_text(good + "\nraise ValueError('what broke')\n")
    shutil.rmtree(one)  # as an install that writes over the one before
    code, out, why = furb(two, rooms[1], "say", "/run 40 + 2")
    first = [line for line in why.splitlines() if "cannot go on" in line]
    law(code == 1 and first and first[0].endswith("cannot go on: ValueError: what broke") and " rollback`" in why, "a furb that broke says", code, out, why)
    code, out, why = furb(two, rooms[1], "rollback")
    law(code == 0 and "goes on with the furb before" in out, "a new session goes back with", code, out, why)
    got = furb(two, rooms[1], "say", "/run 40 + 2"); law(got[1] == "42\n", "the session that went back says", got, out, (place(rooms[1]) / "daemon.log").read_text()[-900:])
    link = subprocess.run([s.folder / "h/furb", "socket"], env=env, input=json.dumps({"open": str(rooms[1])}) + "\n", capture_output=True, text=True, timeout=60)
    law('"opened"' in link.stdout, "after it the furb that a guest reaches says", link.stdout[:300], link.stderr[-300:])  # its key names this link
    law(furb(two, rooms[1], "rollback")[0] == 0 and "/furbs/" in opened(rooms[1]), "a second time it goes forth again, to", opened(rooms[1]))
    code, out, why = furb(two, rooms[0], "rollback")
    law(code == 0 and furb(two, rooms[0], "say", "/run kept + 1")[1] == "42\n", "a session that stood goes back with", code, out, why)
    engine.write_text(good)
    law("/furbs/" in opened(rooms[1]), "the new one came back unasked")
    code, out, why = furb(two, rooms[1], "restart")
    law(code == 0, "a restart ends with", code, out, why)
    comes("the furb that was mended", lambda: opened(rooms[1]) == str(two.resolve()))
    law(furb(two, rooms[1], "say", "/run 40 + 2")[1] == "42\n", "the mended furb does not work")
    engine.write_text(good + "\nraise ValueError('what broke')\n")  # its texts alone change, and the program stays the same file
    law(furb(two, rooms[2], "say", "/run 40 + 2")[0] == 1, "texts that broke open a session")
    code, out, why = furb(two, rooms[2], "rollback")
    law(code == 0 and furb(two, rooms[2], "say", "/run 40 + 2")[1] == "42\n", "after texts alone broke, a session goes back with", code, out, why)
    engine.write_text(good)
    furb(two, rooms[1], "stop")
    subprocess.run(["pkill", "-KILL", "-f", f"serve {rooms[1].resolve()}"])
    (place(rooms[1]) / "furb.build").unlink()
    shutil.copy(next(at for at in (s.folder / "h").glob("furbs/[!.]*") if at.is_dir()) / "furb", place(rooms[1]) / "furb.build")  # a kill after the first of the two files that a rollback writes
    code, out, why = furb(two, rooms[1], "say", "/run 40 + 2")
    law(out == "42\n", "after a kill between the two files the session says", code, out, why)
  finally:
    for room in rooms: subprocess.run(["pkill", "-KILL", "-f", f"serve {room.resolve()}"])
  s.start(); s.until("socket", 60, s.open)
