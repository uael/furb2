def naps(s):
  """An agent that nobody used could only end, and then no word brought it back. One that rests takes no step by itself, and goes on with its names at the next word."""
  law(s.answer(s.ask("a", "answer(await start_agent('kid'))")) == "kid", "no agent was made")
  law(s.answer(s.ask("b", """async def beats():
  global n
  while True: await asyncio.sleep(0.2); n += 1
n = 0
beating = loop().create_task(beats())
answer('begun')""", to="kid"), "kid") == "begun", "the kid did not begin")
  s.rest()
  rows = lambda: s.rows("select count(*) from log", "kid")[0][0]
  since = "answer([one.get('rests') for one in await agents() if one['name'] == 'kid'])"
  law(s.answer(s.ask("c", since)) == [None], "one that works for nobody rests already", s.said("answer"))
  law(s.answer(s.ask("d", "answer(await talk('kid', end='rest'))")) == "kid", "it does not rest", s.said("answer"))
  s.until("its memory is on the disk", 20, lambda: (s.place / "kid/pages").exists())
  was = rows(); time.sleep(1.5)
  law(rows() == was, "its timer still counts:", was, rows())
  law(s.answer(s.ask("e", since))[0] > 0, "nothing says that it rests", s.said("answer"))
  s.again(); time.sleep(1)
  law(rows() == was and s.answer(s.ask("f", since))[0] > 0, "a start wakes it:", was, rows())
  law(s.answer(s.ask("g", "answer(await fork('twin', source='kid'))")) == "twin" and rows() == was, "a copy of it wakes it", s.said("answer"))
  law(s.answer(s.ask("h", "answer(n > 0)", to="kid"), "kid") is True, "it lost its names", s.said("answer", "kid"))
  law(s.answer(s.ask("i", since)) == [None], "it rests after a word", s.said("answer"))
  was = rows(); s.until("its timer counts again", 20, lambda: rows() > was + 2)
  s.ask("j", "await bash('sleep 30')", to="kid"); s.until("a command", 20, lambda: s.said("bash", "kid"))
  law("works" in s.answer(s.ask("k", """try: answer(await talk('kid', end='rest'))
except Refused as why: answer(str(why))""")), "one that works is let rest", s.said("answer"))
