def machine(s):
  """An agent knew neither its system nor its time zone, so it wrote commands for another system and took UTC for the time of its person."""
  told = lambda: [(was, now) for _, key, now, was, *_ in s.said("set", calls=False) if key == "machine"]
  s.env["TZ"] = "Asia/Tokyo"; s.again()
  s.answer(s.ask("a", "answer(1)"))
  first = told()
  law(len(first) == 2 and first[-1][1].endswith(", Asia/Tokyo") and first[-1][0] == first[0][1], "a person who travels to Tokyo leaves", first)
  law(os.uname().machine in first[0][1].replace("aarch64", "arm64") and first[0][0] is None, "the system is told as", first[0])
  s.again(); s.answer(s.ask("b", "answer(1)"))
  law(told() == first, "a start that changed nothing tells it again", told())
