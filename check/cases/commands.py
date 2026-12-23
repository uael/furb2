def commands(s):
  """A program made the call by which an agent tells its commands, with words of another form. The daemon ended for all agents, and the session never opened again."""
  for key, words in ("a", ""), ("b", ", 'x'"), ("c", ", [1]"):
    s.answer(s.ask(key, f"call('commands'{words})", "answer(1)"))
    law(s.gives("/run 1 + 1") == "2", "after it a person still has the commands", s.said("answer"))
  s.again()
  law(s.gives("/run 1 + 1") == "2" and s.agents() == ["main"], "after a start there stand", s.agents())
