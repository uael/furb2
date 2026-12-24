import sqlite3
from breaks import checkpoint

def backfails(s):
  """A way back to a moment that does not open again stopped each command first. Then the agent stood still for ever, since it waited for them."""
  s.answer(s.ask("first", "await bash('echo one')\nanswer(1)")); s.rest()
  s.answer(to := s.ask("second", "answer(2)")); s.rest()
  checkpoint(s); s.end()  # so it begins from its memory, and reads the row that is wrong only on the way back
  with (db := sqlite3.connect(s.place / "main/log")): n = db.execute("update log set said = replace(said, 'echo one', 'echo two') where kind = 'bash' and said like '%echo one%'").rowcount
  db.close(); law(n, "no row was changed, so this proves nothing")
  s.begin_again()
  work = s.ask("work", "await bash('echo $$ > held; while [ ! -e free ]; do sleep 0.1; done')\nanswer('it ran to its end')")
  s.until("command", 20, lambda: s.file("held"))
  got = s.answer(s.ask("goes", f"try: await rewind({to!r}, 'the note', files=False)\nexcept Refused as why: answer(str(why))"), most=60)
  law("does not open again" in str(got), "the way back said", got)
  (s.work / "free").touch()
  law(s.answer(work) == "it ran to its end", "the command said", s.said("answer")[-1])
