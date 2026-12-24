def relost(s):
  """A log was lost twice before its next spare, so both times the agent went on from the same rows, and a new command took the output of an old one for its own and never ran."""
  s.until("a spare", 60, lambda: [one for one in (s.place / "main/spares").glob("*") if one.name.isdigit()]); s.rest()
  for word in "one", "two", "three":
    s.end(); (s.place / "main/log").unlink(); s.begin_again()
    s.until("word of the loss", 60, lambda: s.rows("select 1 from log where key like 'log.lost%'"))
    law((got := s.answer(s.ask(word, f"answer((await bash('echo {word} >> ran; echo {word}')).strip())"))) == word, f"after another loss echo {word} gave", got); s.rest()
  law(s.file("ran") == "one\ntwo\nthree\n", "of the three commands ran only", s.file("ran"))
