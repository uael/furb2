import sqlite3

def asklost(s):
  """An agent took a question to another one back, and a kill came before that one had kept the question: the call stayed open for ever."""
  s.answer(s.ask("k", "answer(await start_agent('kid'))"), most=40); s.rest()
  s.ask("a", "x = ask(str, 'Q', 'kid')\nwhile not (await bash('ls')).count('free'): await asyncio.sleep(0.1)\nx.cancel()\nawait bash('touch gone; sleep 600')")
  [[row]] = s.until("the question at the other agent", 20, lambda: s.rows("select row from entry where kind = 'ask'", "kid"))
  [[name, own]] = s.rows("select name, row from call where name like 'ask%'")
  (s.work / "free").touch(); s.until("end of the question", 20, lambda: s.file("gone") is not None and not s.rows("select 1 from call where name like 'ask%'")); s.end()
  with (db := sqlite3.connect(s.place / "kid/log")):  # as a kill leaves both when the stop was kept here and the question not yet there
    db.execute("delete from log where row >= ?", (row,)); db.execute("delete from call where row >= ?", (row,)); db.execute("update life set waits = '{}', clock = null")
  db.close(); (s.place / "kid/pages").unlink(missing_ok=True)
  with (db := sqlite3.connect(s.place / "main/log")): db.execute("insert into call(name, row, state) values(?, ?, 'stop')", (name, own))
  db.close(); s.begin_again()
  s.until("end of the question that nobody heard", 20, lambda: not s.rows("select 1 from call where name like 'ask%'"))
  law(s.answer(s.ask("b", "answer(await ask(int, 'q', 'kid', first_programs=['answer(7)']))")) == 7, "the other agent answers no more:", s.said("answer"))
