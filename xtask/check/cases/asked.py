def asked(s):
  """A kit that another one keeps off was told as turned off by a line that says on, and kits in a folder that could not be read for a moment stayed away for good."""
  home, mine = s.folder / "h", s.folder / "h/furb.toml"
  says = lambda key="": s.gives(f"/config {key}".strip())
  first = mine.read_text()
  for name, more in ("aa", 'needs = ["dd"]\n'), ("dd", ""):
    (home / "kits" / name).mkdir(); (home / "kits" / name / "kit.toml").write_text(f'about = "The kit {name}."\n{more}'); (home / "kits" / name / "agent.py").write_text(f"{name}_here = 1\n")
  mine.write_text("kits.aa.on = true\nkits.dd.on = false\n" + first)
  s.until("a kit that its need keeps off", 60, lambda: "needs dd" in says("kits.aa.on"))
  got = s.gives("/run await kit('aa')")
  law("off, since it needs dd" in got and "turned off in" not in got, "why the kit is off is told as", got)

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
