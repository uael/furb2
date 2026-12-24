def tornrule(s):
  """A session that began while the file of the person was torn had the defaults, so an agent did what a rule of his refuses."""
  mine = s.folder / "h/furb.toml"
  (s.place / "furb.toml").write_text(mine.read_text())  # else a torn file takes the model of this case away too
  rules = mine.read_text() + 'kits.guard.on = true\n[[kits.guard.rules]]\nwords = "touch"\ndo = "refuse"\nwhy = "nothing is released"\n'
  for how, text in ("is whole", rules), ("is torn", rules + "x = = 1\n"), ("is empty", ""):
    s.end(); mine.write_text(text); s.begin_again()
    got = s.answer(s.ask(how, "try:\n  await bash('touch gone')\n  answer('it ran')\nexcept Refused as why: answer(str(why))"), most=40)
    law("nothing is released" in str(got) and not (s.work / "gone").exists(), "in a session that begins while the file", how, "an agent does what his rule refuses:", got)
  s.end(); mine.unlink(); s.begin_again(); s.answer(s.ask("is gone", "answer('here')"), most=40)
  s.end(); mine.write_text(""); s.begin_again()
  got = s.answer(s.ask("is new", "try:\n  await bash('touch gone')\n  answer('it ran')\nexcept Refused as why: answer(str(why))"), most=40)
  law(got == "it ran", "he deleted the file, and in a session that begins while a new one is still empty his old rule is back:", got)
