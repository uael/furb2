def finds(s):
  """A search that found nothing at the end of a command with other steps ended the program, though the text says that it raises nothing."""
  (s.work / "a.txt").write_text("one\n")
  law(s.answer(s.ask("a", "got = await bash(\"cat a.txt; grep -c 'two|three' a.txt\")\nanswer([got, got.code])")) == ["one\n0\n", 1], s.said("answer"))
  told = s.answer(s.ask("b", "try: got = await bash('cat a.txt; false')\nexcept Refused as why: got = str(why)\nanswer(got)"))
  law(told.startswith("exit 1"), "a step that failed gives", told)
