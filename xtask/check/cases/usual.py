def usual(s):
  """A session of usual size, three agents and a thousand rows, let a person wait for more than a second after he opened it."""
  s.answer(s.ask("a", "for name in ('one', 'two'): await start_agent(name)\nawait write('small.txt', 'a line')\nanswer(1)"))
  agents = "main", "one", "two"
  for name in agents: s.answer(s.ask(f"fills {name}", "for _ in range(180): await read('small.txt')\nanswer(1)", to=name), name)
  s.rest(); rows = sum(s.rows("select count(*) from log", name)[0][0] for name in agents)
  law(rows > 1000, f"the session has {rows} rows, so this proves nothing")
  took = []
  for n in range(5):  # the best of five, since another program can hold up one start
    s.end(); began = time.monotonic()
    s.begin_again(); s.answer(s.ask(f"b{n}", "answer(1)")); took.append(round(time.monotonic() - began, 2)); s.rest()
  law(min(took) < 1, f"with {rows} rows the answers came after", took, "seconds")
