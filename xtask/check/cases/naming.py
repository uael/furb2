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
  label = lambda id: json.loads((home / id / "label.json").read_text())
  kill = lambda: [subprocess.run(["pkill", "-KILL", "-f", f"serve {at}"]) for at in ((s.folder / "n1").resolve(), home.resolve() / two)]
  try:
    law(row(one)["named"] == "words" and not (home / one / "label.json").exists(), "with no name it is", row(one))
    kill()
    law(new("--made", one, "red door") == {"id": one, "did": True} and row(one)["named"] == "model", "a model named it", row(one))
    law(new(one, "it's \"mine\"")["did"] and (row(one)["name"], row(one)["named"]) == ("it's \"mine\"", "person"), "a person named it", row(one))
    got = new("--made", one, "blue"); law(got["did"] is False and "a person" in got["why"] and row(one)["name"] == "it's \"mine\"", "a model took the place of a person", got)
    law(furb("--in", "red door", "config", "model") and new("red door", "red door")["did"] and label(one)["was"] == ["it's \"mine\""], "a name that came back leaves", label(one))
    for name in " ", "a\nb", "x" * 81: law("a name is one line" in furb("sessions", "rename", one, name, good=False), "this passed for a name", name)
    law(new(two, one[:5]) and new(one[:5], "red door")["id"] == one, "a name went before an id")
    law(new(two, "it's \"mine\"") and new("it's \"mine\"", "green")["id"] == two, "an older name went before one of now")
    new(two, "red door"); told = furb("sessions", "rename", "red door", "x", good=False)
    law("more than one" in told and one in told and two in told, "two with one name are told as", told)
    many = [subprocess.Popen([s.program, "sessions", "rename", one, f"at once {n}"], cwd=s.folder, env=s.env, stdout=subprocess.DEVNULL) for n in range(8)]
    law(not any(p.wait(60) for p in many), "renames at once fail")
    kept = label(one); law(sorted(name for name in (kept["name"], *kept["was"]) if name.startswith("at once")) == [f"at once {n}" for n in range(8)], "of eight names at once stand", kept)
    (home / one / "label.json").write_text(json.dumps({**kept, "later": [1]}))
    shutil.rmtree(s.folder / "n1"); new(one, "with no folder"); law(label(one)["later"] == [1], "what a newer furb kept is gone", label(one))
    law(not (home / one / "socket").exists() or subprocess.run(["pgrep", "-f", f"serve {(s.folder / 'n1').resolve()}"], capture_output=True).returncode, "a new name began a daemon")
    (home / one / "label.json").write_text("{torn"); told = furb("sessions", "rename", one, "over it", good=False)
    law("label.json" in told and (home / one / "label.json").read_text() == "{torn", "a label that nobody can read was written over", told)
    for part in "log-wal", "log-shm": (home / two / "main" / part).unlink(missing_ok=True)
    (home / two / "main/log").write_bytes(b"no log" * 999); wrong = dict(listed()["wrong"])
    law({one, two} <= {*wrong} and row(one) and two in furb("sessions"), "what cannot be read is told as", wrong)
  finally: kill()
