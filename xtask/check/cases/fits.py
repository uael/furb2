def fits(s):
  """A text that a new agent takes and those at work refuse stood on main, and each open session found it only then."""
  import shutil, subprocess
  new = s.folder / "new"
  shutil.copytree(s.folder / "root", new, symlinks=True)
  def tries():
    done = subprocess.run([s.program, "fits", "serve", str(s.work)], env={**s.env, "FURB_ROOT": str(new)}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    return done.returncode, {name: why for name, why in map(json.loads, done.stdout.splitlines())}, done.stderr
  s.answer(s.ask("a", "animal = 'walrus'\nanswer(await start_agent('kid'))"), most=40)
  s.answer(s.ask("b", "answer(await start_agent('gone'))"), most=40)
  s.answer(s.ask("c", "animal = 'seal'\nanswer(1)", to="kid"), "kid", most=40)
  law("kept" in s.send({"key": "end", "to": "gone", "end": "keep"})[0], "gone did not end"); s.rest()
  rows = lambda: {name: s.rows("select max(row) from log", name)[0][0] for name in ("main", "kid", "gone")}
  before = rows()
  law((got := tries())[:2] == (0, {"main": None, "kid": None}), "the texts of now give", got)
  # Each of these runs in an agent that begins, and the second one breaks where the agent has lived for a while.
  kit, engine = new / "kits/plan/agent.py", new / "crates/furb-agent/text/engine.py"
  was = kit.read_text(); kit.write_text(was + "\nsaid_by_a_check = 1\n")
  law((got := tries())[:2] == (0, {"main": None, "kid": None}), "a good text gives", got)
  kit.write_text(was + "\nif names.get('animal') == 'seal': raise ValueError('no seals')\n")
  code, told, why = tries()
  law(code == 3 and told["main"] is None and "no seals" in (told["kid"] or ""), "a kit that one agent refuses gives", code, told, why)
  kit.write_text(was); engine.write_text(engine.read_text() + "\nraise ValueError('too old')\n")
  code, told, why = tries()
  law(code == 3 and all("too old" in (told.get(name) or "") for name in ("main", "kid")), "an engine that all refuse gives", code, told, why)
  law(rows() == before, "a trial left rows in the session", before, rows())
