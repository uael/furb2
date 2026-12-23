def allstop(s):
  """A stop of all that goes on was told as done before any agent kept it, so a kill right after it let the work go on."""
  s.ask("a", "await asyncio.sleep(600)\nanswer(1)"); s.ask("b", "await asyncio.sleep(600)\nanswer(2)")
  s.until("two at work", 30, lambda: s.rows("select waits from life")[0][0].count("clock") == 2)
  s.again()
  told = s.send({"key": "all", "to": "main", "stop": ""}); s.end()
  kept = s.rows("select count(*) from entry where kind = 'stop'")[0][0]
  law(kept == 2, "it says", told, "and the log holds", kept, "of two stops")
  s.begin_again(); s.send({"key": "after", "to": "main", "stop": "none"}); s.rest()
  law("clock" not in s.rows("select waits from life")[0][0], "after a restart goes on", s.rows("select waits from life"))
