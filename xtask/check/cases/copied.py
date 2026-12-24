def copied(s):
  """After a damaged log a person read the words that are meant for the agent. How old the copy is from which it goes on, what came after it and where the damaged one stands, nobody told him."""
  import shutil
  spares = s.place / "main/spares"
  s.answer(s.ask("a", "x = 41\nanswer(1)")); s.rest(); s.end(); shutil.rmtree(spares, ignore_errors=True); s.begin_again()
  def poke(): s.send({"key": f"poke{time.time()}", "to": "main", "stop": "none"}); return [one for one in spares.glob("*") if one.name.isdigit()]
  s.until("a spare", 60, poke); s.rest()
  for n in 1, 2: s.answer(s.ask(f"b{n}", f"await bash('echo {n}')\nanswer({n})"))
  s.rest(); s.end()
  for one in "log-wal", "log-shm": (s.place / "main" / one).unlink(missing_ok=True)
  (s.place / "main/log").write_bytes(b"the state of a window\n" * 9000)
  s.begin_again(); law(s.answer(s.ask("c", "answer(x + 1)"), most=60) == 42, "it does not go on from its copy")
  told = lambda: [text for _, who, to, _, text in s.said("message", calls=False) if to == "@people"]
  law(len(told()) == 1, "people read", told()); [text] = told()
  law("The log of main was damaged or gone, and main goes on from a copy of less than a minute ago. Messages of people that came after it, which main reads first: 2. " in text, "people read", text)
  law(str(s.place / "main/log.lost") in text and list((s.place / "main").glob("log.lost*"))[0].read_bytes()[:12] == b"the state of", "it names no place of the damaged log", text)
  law("Your log" not in text, "people read the words for the agent:", text)
  law([1 for _, who, *_, text in s.said("message", calls=False) if who == "@furb" and "log.lost" in text], "the agent reads nothing of it")
  s.again(); law(len(told()) == 1, "one more start tells it again:", told())
