def shuttake(s):
  """A helper whose log or whose sandbox does not open kept each newer build from its session."""
  import shutil, sqlite3
  from kills import build, clone
  for n, name in enumerate(("kid", "other")): s.answer(s.ask(f"a{n}", f"answer(await start_agent('{name}'))"), most=60); s.answer(s.ask(f"b{n}", "x = 41\nanswer(1)", to=name), name, 60)
  s.rest(); s.end()
  for name in ("kid", "other"):
    db = sqlite3.connect(s.place / name / "log"); db.execute("pragma wal_checkpoint(truncate)").fetchall(); db.close()
    shutil.rmtree(s.place / name / "spares", ignore_errors=True)  # with one, a damaged log goes on from there, as the case spare holds
  log = s.place / "kid/log"; log.rename(log.with_name("kept")); log.mkdir()  # a build meets this one as it copies the log
  (s.place / "other/pages").unlink(missing_ok=True)                          # and this one as it opens the agent
  db = sqlite3.connect(s.place / "other/log"); law(db.execute("update long set said = '[' where digest = (select base from life)").rowcount == 1, "no text was harmed, so this proves nothing"); db.commit(); db.close()
  link = s.folder / "furb"
  def stands(n):
    """A furb of its own file, and then the link that names it, as an install does: so the one before still stands when the newer one begins."""
    at = s.folder / f"app{n}"; at.mkdir(); clone(at / "furb", n)
    new = link.with_name("furb.new"); new.symlink_to(at / "furb"); new.replace(link); return build(at / "furb")
  stands(1)  # the same program and time as the file that stood at the link, so its path leads to this one: the two gave way to each other for ever
  s.begin_again(); s.until("the furb of now", 60, lambda: s.note()["opened"]); newer = stands(2)
  def taken():
    try: s.send({"key": f"poke{time.time()}", "to": "main", "stop": "none"})  # with nobody there it looks once a minute
    except Exception: pass  # its socket is between the two builds
    return (note := s.note())["good"] == newer and note["opened"]  # it may go back once and then begin again
  s.until("a newer build that serves", 60, taken); law(not (s.note()["left"] or {}).get("why"), "the note blames", s.note())
  law(s.answer(s.ask("g", "answer(7)"), most=60) == 7, "main does not work in the newer build")
