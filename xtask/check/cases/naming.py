def naming(s):
  """A session had no name but its id, and a pane that a person named was named again at the next word."""
  import json, shutil, subprocess
  def furb(*words, good=True):
    got = subprocess.run([s.program, *words], cwd=s.folder, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law((not got.returncode) is good, "furb", *words, "ends with", got.returncode, got.stdout + got.stderr)
    return (got.stdout if good else got.stderr).strip()
  new = lambda *words: json.loads(furb("sessions", "rename", "--json", *words))
  listed = lambda: json.loads(furb("sessions", "--json"))
  row = lambda id: next(one for one in listed()["sessions"] if one["id"] == id)
  (s.folder / "n1").mkdir()
  one, two = json.loads(furb("sessions", "new", "--json", "n1"))["id"], furb("sessions", "new")
  home = s.folder / "h/sessions"
  had = lambda id, by="person": (home / id / f"named.{by}").read_text().splitlines()
  kill = lambda: [subprocess.run(["pkill", "-KILL", "-f", f"serve {at}"]) for at in ((s.folder / "n1").resolve(), home.resolve() / two)]
  try:
    law((row(one)["name"], row(one)["named"]) == ("", "folder") and not [*(home / one).glob("named.*")], "with no name it is", row(one))
    kill()
    law(new("--made", one, "red door") == {"id": one, "did": True} and row(one)["named"] == "model", "a model named it", row(one))
    law(new(one, "it's \"mine\"")["did"] and (row(one)["name"], row(one)["named"]) == ("it's \"mine\"", "person"), "a person named it", row(one))
    got = new("--made", one, "blue"); law("did" not in got and "a person" in got["why"] and had(one, "model") == ["red door"] and row(one)["name"] == "it's \"mine\"", "a model took the place of a person", got)
    law(furb("--in", "red door", "config", "model") and new("red door", "red door")["did"] and had(one) == ["it's \"mine\"", "red door"] and row(one)["name"] == "red door", "a name that came back leaves", had(one))
    for name in " ", "a\nb", "x" * 81: law("a name is one line" in furb("sessions", "rename", one, name, good=False), "this passed for a name", name)
    law(new(two, one[:5]) and new(one[:5], "red door")["id"] == one, "a name went before an id")
    law(new(two, "it's \"mine\"") and new("it's \"mine\"", "green")["id"] == two, "an older name went before one of now")
    new(two, "red door"); told = furb("sessions", "rename", "red door", "x", good=False)
    law("more than one" in told and one in told and two in told, "two with one name are told as", told)
    many = [subprocess.Popen([s.program, "sessions", "rename", one, f"at once {n}"], cwd=s.folder, env=s.env, stdout=subprocess.DEVNULL) for n in range(8)]
    law(not any(p.wait(60) for p in many), "renames at once fail")
    law(sorted(had(one)[-8:]) == [f"at once {n}" for n in range(8)], "of eight names at once stand", had(one))
    shutil.rmtree(s.folder / "n1"); new(one, "with no folder"); law(row(one)["name"] == "with no folder", "with its folder gone it is", row(one))
    law(not (home / one / "socket").exists() or subprocess.run(["pgrep", "-f", f"serve {(s.folder / 'n1').resolve()}"], capture_output=True).returncode, "a new name began a daemon")
    (home / one / "named.person").write_bytes(b"\xff\n"); told = furb("sessions", "rename", one, "over it", good=False)
    law("named.person" in told and (home / one / "named.person").read_bytes() == b"\xff\n", "a name that nobody can read was written over", told)
    for part in "log-wal", "log-shm": (home / two / "main" / part).unlink(missing_ok=True)
    (home / two / "main/log").write_bytes(b"no log" * 999); wrong = dict(listed()["wrong"])
    law({one, two} <= {*wrong} and row(one) and two in furb("sessions"), "what cannot be read is told as", wrong)
  finally: kill()
