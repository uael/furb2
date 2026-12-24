def rootless(s):
  """A log was damaged where each start reads it, and no whole copy of it stood, so its session never opened again, for none of its agents."""
  import shutil, sqlite3, subprocess
  s.answer(s.ask("a", "answer(await start_agent('kid'))"), most=40); s.answer(s.ask("b", "answer(1)", to="kid"), "kid", 40); s.rest()
  def harm(agent, table):
    """End the session, and leave this agent a log with no spare in which nobody can read this table."""
    s.end(); log = s.place / agent / "log"
    db = sqlite3.connect(log); db.execute("pragma wal_checkpoint(truncate)").fetchall()
    [[page]] = db.execute("select rootpage from sqlite_master where name = ?", (table,)); db.close()
    with log.open("r+b") as file: file.seek((page - 1) * 4096); file.write(b"?" * 4096)
    shutil.rmtree(log.parent / "spares", ignore_errors=True)  # with one, its agent goes on from there, as the case spare holds
    return log, log.read_bytes()
  def opens(what):
    try: s.begin_again()
    except Exception as why: law(False, "with", what, "the session does not open:", str(why)[-200:], s.told()[-300:])
  words = lambda: [said[4] for said in s.said("message", calls=False) if said[2] == "@people" and "of kid" in said[4]]
  log, text = harm("kid", "life"); opens("a damaged log of kid")
  s.until("a word on kid", 30, words)
  law(len(words()) == 1 and str(log) + ".damaged" in words()[0] and (log.parent / "log.damaged").read_bytes() == text, "people read", words())
  law(s.answer(s.ask("c", "answer(await start_agent('kid'))"), most=40) == "kid2", "a new agent took the name of the lost one:", s.said("answer")); s.rest()
  log, text = harm("main", "log"); os.chmod(log, 0); s.start()
  try: s.daemon.wait(20)
  except subprocess.TimeoutExpired: law(False, "a session runs on a log that nobody may read")
  finally: os.chmod(log, 0o600)
  law(log.read_bytes() == text and str(log) in s.told(), "a log that nobody may read was taken for a damaged one:", s.told()[-300:])
  for n, table in enumerate(("log", "life"), 1):
    if n > 1: log, text = harm("main", table)
    old = max(int(one.name[4:]) for one in (s.place / "main/jobs").glob("bash*")) if n > 1 else 0
    opens(f"a damaged table {table} of main")
    law((got := s.answer(s.ask(f"new{n}", f"answer((await bash('echo new{n}')).strip())"))) == f"new{n}", "a new command gave", got)
    [(key, told)] = s.rows("select key, said from entry where key like 'log.lost%'")
    law(str(s.place / "main" / key) in told and (s.place / "main" / key).read_bytes() == text, "main reads", told)
    law(all(int(one.name[4:]) > old for one in (s.place / "main/jobs").glob("bash*") if (one / "out").exists() and f"new{n}" in (one / "out").read_text()), "a new command has the name of an old one")
    s.rest()
  s.again(); law(s.answer(s.ask("e", "answer(2)")) == 2 and len(s.rows("select 1 from log where key like 'log.lost%'")) == 1, "after one more start it does not go on")
