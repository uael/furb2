def unlogged(s):
  """A log that is gone beside the jobs that it named gave the output of an old command to a new one, which never ran."""
  s.answer(s.ask("a", "answer((await bash('echo old')).strip())")); s.rest(); s.end()
  logs = {one: one.read_bytes() for one in (s.place / "main").glob("log*")}
  shutil.move(s.place / "main/spares", s.folder / "spares")  # with a spare it goes on, as the case spare holds
  for one in logs: one.unlink()
  s.start()
  s.until("why it does not begin", 20, lambda: s.daemon.poll() is not None)
  law("is gone" in s.told() and str(s.place) in s.told(), "nobody reads what is gone and what to do:", s.told())
  for one, was in logs.items(): one.write_bytes(was)
  s.begin_again(); law(s.answer(s.ask("b", "answer((await bash('echo new')).strip())")) == "new", "with its log back it goes on wrongly")
