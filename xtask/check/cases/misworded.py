def misworded(s):
  """A call with words that no start can read ended the daemon, and each start after it. One that a log holds from then counts for nothing."""
  import sqlite3
  deep = "x = []\nfor _ in range(200): x = [x]\n"
  bad = ("call('commands')", "call('commands', 'x')", "call('reply')", "call('reply', 'm', 0, [5])", "answer(10 ** 400)", deep + "answer(x)", "call('ask')", "ask(str, {'a': 1})",
         "call('a1'); [call('a') for _ in range(130)]", "call('back', 40, 5, {})", "import kernel; call('odd'); kernel.lines[-1] = 5",
         "call('forget')", "call('forget', 'x', 5)")
  for n, code in enumerate(bad):
    s.ask(f"a{n}", code)
    law(s.answer(s.ask(f"b{n}", "answer(1)")) == 1, code, "ends the agent:", s.told())
  # Each call that ends hears why by itself, and the rest of its step stands: one wrong line of a kit once undid all that its step had done.
  for n, words in enumerate(("'ask'", "'ask', 'main', 'int', 5", "'reply'", "'reply', 5, 0, []", "'reply', 'm', 0, [5]", "'answer'", "'answer', 7, 1")):
    got = s.answer(s.ask(f"c{n}", f"done = bash('echo {n} >> stood')\ntry: got = await call({words})\nexcept Refused as why: got = why\nawait done\nanswer(str(got))"))
    law("takes other words" in got or f" of {words.split(chr(39))[1]}: " in got, f"call({words}) gives", got)  # the second form names the word that does not fit
    s.send({"look": f"c{n}", "to": "main", "context": True})
  law(s.file("stood").split() == [str(n) for n in range(7)], "the rest of such a step did not stand:", s.file("stood"))
  # A log of the furb before this holds such rows, and its past gives them again. So each comes from a call that stands, renamed in all of the log.
  names = {"commandx": "commands", "forgex": "forget", "replx": "reply", "answex": "answer", "7777777": "1" + "0" * 400, "range(55)": "range(200)", "[" * 56 + "]" * 56: "[" * 201 + "]" * 201}
  s.answer(s.ask("old", "for words in ((), ('x',), (7777777,)): call('commandx', *words)\nfor words in ((), ('x', 5)): call('forgex', *words)\nfor words in ((), ('m', 'x', 3), (5, 0, []), ('m', 0, [5])): call('replx', *words)\nx = []\nfor _ in range(55): x = [x]\ncall('answex', 'ask1', x)\nanswer(1)"))
  s.end()
  db = sqlite3.connect(s.place / "main/log")
  for old, new in names.items():
    db.execute("update log set kind = replace(kind, ?1, ?2), said = replace(said, ?1, ?2), key = replace(key, ?1, ?2)", [old, new]); db.execute("update long set said = replace(said, ?, ?)", [old, new])
    db.execute("update call set name = replace(name, ?, ?)", [old, new])  # one that nobody refused yet, as after a kill, is open there under its name
  db.commit(); db.close(); (s.place / "main/pages").unlink(missing_ok=True); s.begin_again()
  law(s.answer(s.ask("z", "answer(2)")) == 2, "a log with such rows does not go on:", s.told())
  law(len(s.said("commands")) > 3 and len(s.said("answer")) and s.rows("select 1 from entry where kind = 'reply' and said like '%\"m\", \"x\"%'"), "the log holds no such row")
  s.send({"look": "p", "to": "main", "past": 0}, {"look": "c", "to": "main", "context": True}, {"look": "a", "agents": True})
  law(s.daemon.poll() is None, "to look at it ends the daemon:", s.told())
