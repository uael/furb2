def anew(s):
  """/clear was no command: each word stayed before the model for ever, and only a new session helped. It also has to hold with no kit, so no kit is asked."""
  import sqlite3
  tell = lambda key, line, to="main": s.send({"key": key, "to": to, "command": line})[0]
  backs = lambda to="main": len(s.said("back", to, calls=False))
  words = lambda: [said for said in s.said("message", calls=False) if said[1] == "furb"]
  def goes(key, line, to="main", then=()):
    was, got = backs(to), tell(key, line, to)
    law("kept" in got, line, "gives", got)
    s.until(line, 30, lambda: backs(to) > was); s.send(*then) if then else None; s.rest()
  law("nothing was said to main yet" in str(got := tell("none", "/clear")), "an empty one gives", got)
  s.answer(s.ask("a", "x = 1\nanswer(1)")); s.rest()
  held = s.ask("b", "x = 2\nleft = bash('echo $$ > left; sleep 600')\nawait left")
  s.until("the command", 20, lambda: s.file("left"))
  law(held in str(got := tell("busy", "/clear")) and "sleep 600" in str(got) and not backs(), "with open work it gives", got)
  goes("clear", "/clear stop"); s.dies("left")
  law(len(words()) == 1 and "began main anew" in words()[0][4], "people read", words())
  way = words()[0][3]
  law(way in str(got := tell("list", "/clear list")) and "2 said" in str(got), "the list gives", got)
  s.end()
  db = sqlite3.connect(s.place / "main/log")
  with db:  # as a kill leaves it between the way back and the word on it
    [at] = db.execute("select row from log where key like 'clear %'").fetchone()
    db.execute("delete from log where row >= ?", (at,)); db.execute("delete from call where row >= ?", (at,))
    db.execute("insert or ignore into call(name, row) select kind || row, row from log where kind in ('files', 'config', 'bash') and cause = (select max(row) from log where kind = 'back')")
  db.close(); (s.place / "main/pages").unlink(missing_ok=True)
  s.begin_again(); s.until("the word that a kill had kept from the people", 20, words)
  law(tell("clear", "/clear stop").get("row") and backs() == 1, "the same key cleared again")
  law(s.answer(s.ask("c", "answer('x' in globals())")) is False, "a name of the past stands"); s.rest()
  goes("back", "/clear back", then=[{"key": "enough", "to": "main", "stop": held}])  # what was open then is open again
  law(s.answer(s.ask("d", "answer(x)")) == 2 and len(words()) == 2, "after the way back people read", words()); s.rest()
  s.answer(s.ask("e", "kid = await start_agent('kid')\nawait ask(int, 'one', kid, first_programs=['answer(1)'])\nanswer(1)")); s.rest()
  other = lambda key, to, of: s.answer(s.ask(key, f"try: got = await call('talk', '{to}', {{'command': '/clear'}})\nexcept Refused as why: got = why\nanswer(str(got))", to=of), of)
  law("only a person" in (got := other("f", "main", "kid")) and backs() == 2, "an agent that clears main reads", got); s.rest()
  law("still works" in (got := other("g", "kid", "main")) or backs("kid") == 1, "an agent that clears another one reads", got)
