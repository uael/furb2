def plans(s):
  """A person wanted to talk before anything is done, and after a kill the agent ran the command all the same. It answers alone until he takes it back."""
  (s.folder / "h/kits/scripted/words").write_text("""try:
  await bash("echo ran >> ran")
  say("the command " + "ended")
except Refused:
  say("I would " + "run it")""")
  told = lambda words: sum(said[-1] == words for said in s.said("say"))
  law("only thinks and answers" in (got := s.gives("/plan")), "/plan says", got)
  def says(key, words, count):
    s.send({"key": key, "to": "main", "say": "run it"}); s.until(f"{key}: {words}", 60, lambda: told(words) == count)  # no rest comes while it is on, since that is an open call
  says("first", "I would run it", 1)
  s.end(); s.begin_again()
  says("after the kill", "I would run it", 2)
  law(s.file("ran") is None, "a command ran", s.file("ran"))
  law("may do all again" in (got := s.gives("/plan no")), "/plan no says", got)
  says("let go", "the command ended", 1)
  law(s.file("ran") == "ran\n", "it ran so often:", s.file("ran"))
