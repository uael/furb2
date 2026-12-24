def nospare(s):
  """A log was damaged while no whole copy of it stood, and nobody heard of it: each new copy was thrown away in silence, until the agent met the damage and could not go on."""
  import shutil, sqlite3
  s.answer(s.ask("a", "x = 41\nanswer(1)")); s.rest(); s.end()
  log = s.place / "main/log"
  # A page that no table has any more. Nothing meets it but who reads the file whole, while damage in a long text can end the session, by its digest.
  db = sqlite3.connect(log); db.executescript("create table lost(one); pragma writable_schema = on; delete from sqlite_master where name = 'lost'; pragma wal_checkpoint(truncate);"); db.close()
  shutil.rmtree(s.place / "main/spares", ignore_errors=True)  # with one, its agent goes on from there, as the case spare holds
  told, n = lambda: s.rows("select said from entry where key = 'log.alone'"), iter(range(10**6))
  def heard(): s.send({"key": f"poke{next(n)}", "to": "main", "stop": "none"}); time.sleep(0.1); return told()
  s.begin_again(); s.until("a word on the damage", 30, heard)
  [(text,)] = told()
  law(json.loads(text)[2] == "@people" and str(log) in text and "No whole copy" in text, "people read", text)
  law(s.answer(s.ask("b", "answer(x + 1)")) == 42, "the agent does not go on")
  # A daemon that finds no spare takes a copy at its first step, so it finds the damage again.
  s.rest(); s.end(); shutil.rmtree(s.place / "main/spares"); s.begin_again(); law(s.answer(s.ask("c", "answer(x + 2)")) == 43, "after one more start it does not go on")
  s.until("one more look at a copy", 30, lambda: (s.place / "main/spares/new/log").exists()); s.rest()
  law(len(told()) == 1, "one more start tells it again:", told())
