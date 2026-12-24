def asked(s):
  """Kits in a folder that could not be read for a moment stayed away for good."""
  home, mine = s.folder / "h", s.folder / "h/furb.toml"
  says = lambda key="": s.gives(f"/config {key}".strip())
  first = mine.read_text()
  for name in "aa", "dd":
    (home / "kits" / name).mkdir(); (home / "kits" / name / "kit.toml").write_text(f'about = "The kit {name}."\n'); (home / "kits" / name / "agent.py").write_text(f"{name}_here = 1\n")
  mine.write_text("kits.aa.on = true\nkits.dd.on = true\n" + first)
  s.until("two kits of his", 60, lambda: "kits.dd.on" in says())

  (home / "kits").chmod(0)
  try:
    s.until("a word on the folder that cannot be read", 60, lambda: "no kit in it can be found" in says())
    law("kits.aa.on" in says(), "while their folder cannot be read the kits are gone", says()[-600:])
  finally: (home / "kits").chmod(0o755)
  s.until("the end of that word", 60, lambda: "no kit in it can be found" not in says())
  law(s.answer(s.ask("still", "answer('here')")) is not None, "no model answers after it")

  code = home / "kits/dd/agent.py"
  s.end(); code.chmod(0); s.begin()
  law("the kit dd is left out until this file can be read" in (got := says()), "a session with a kit that cannot be read says", got[-600:])
  code.chmod(0o644)
  s.until("the kit after its file can be read again", 60, lambda: "is left out" not in says() and "kits.dd.on" in says())

  mine.write_text(first + '[project]\n"~/x" = 3\n')
  s.until("a word on a part that is no table", 60, lambda: "what counts in ~/x alone is a table" in says())
