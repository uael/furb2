def labels(s):
  """An agent whose label was the name of another one in other case took its log away, and one with a label of 300 letters ended each start."""
  s.answer(s.ask("a", "answer('kept')"))
  got = [s.send({"key": f"k{n}", "to": label, "begin": {"model": "", "given": {}}})[0] for n, label in enumerate(("Main", "a" * 300))]
  law(len({"main", *(one["agent"].lower() for one in got)}) == 3, "two agents have one folder:", got)
  s.again(); law(s.answer(s.ask("b", "answer(1)")) == 1 and "kept" in str(s.said("answer")), "main lost its log")
