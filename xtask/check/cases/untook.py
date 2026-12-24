def untook(s):
  """A statement that raised on a wrong name had started the calls before that name: they ran, and ran again with the repaired program."""
  id = s.ask("a", "await asyncio.gather(bash('echo one >> ran'), raed('f'))", "await bash('sleep 1; echo two >> ran')\nanswer(await bash('cat ran'))")
  law(s.answer(id, most=30) == "two\n", "the calls of a statement that raised left", s.file("ran"))
