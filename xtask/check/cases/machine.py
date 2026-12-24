def machine(s):
  """An agent knew neither its system nor its time zone, so it wrote commands for another system and took UTC for the time of its person. Nor did it know its folder, and paid a reply for `pwd`."""
  told = lambda: [(was, now) for _, key, now, was, *_ in s.said("set", calls=False) if key == "machine"]
  s.env["TZ"] = "Asia/Tokyo"; s.again()
  s.answer(s.ask("a", "answer(1)"))
  first = told()
  law(len(first) == 2 and ", Asia/Tokyo" in first[-1][1] and first[-1][0] == first[0][1], "a person who travels to Tokyo leaves", first)
  law(os.uname().machine in first[0][1].replace("aarch64", "arm64") and first[0][0] is None, "the system is told as", first[0])
  _, _, place = first[0][1].partition(", in ")
  home = s.env.get("HOME") or os.environ["HOME"]
  law(place and os.path.realpath(home + place[1:] if place[0] == "~" else place) == os.path.realpath(s.work), "the folder of the session is told as", first[0])
  s.again(); s.answer(s.ask("b", "answer(1)"))
  law(told() == first, "a start that changed nothing tells it again", told())
