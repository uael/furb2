def goals(s):
  """An agent said that it was done while the tests of a person failed. A goal goes on until its command ends well, with no word from him between, over a kill in the middle, and each round comes once."""
  (s.folder / "h/kits/scripted/words").write_text("""tries = globals().get("tries", 0) + 1
await bash(f"echo try {tries} > door.txt; echo {tries} >> tries")
say(f"I am done, after {tries}")""")
  s.gives("/kit wishes")
  told = lambda word: [one for one in s.said("say") if word in str(one)]
  s.send({"key": "goal", "to": "main", "command": "/goal grep 'try 5' door.txt"})
  s.until("the second try", 30, lambda: (s.file("tries") or "").count("\n") > 1)
  s.end(); s.begin_again()
  s.until("the goal", 60, lambda: told("wish1 is reached"))
  s.rest(); law(s.file("tries").split() == ["1", "2", "3", "4", "5"], "the tries were", s.file("tries"))
  law(len(told("wish1 is reached")) == 1, "it was reached", len(told("wish1 is reached")), "times")
  law('proof = "grep \'try 5\' door.txt"' in (s.file(".furb/wishes/list.toml") or ""), "the list holds", s.file(".furb/wishes/list.toml"))
