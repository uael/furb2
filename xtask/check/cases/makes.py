def makes(s):
  """What an agent made for its session reached no other agent, or each session of the folder, and was gone after a restart."""
  define = "def land(branch: str):\n  'Land a branch.'\n  return 'landed ' + branch"
  s.answer(s.ask("a", "await start_agent('kid')", define, "answer(await make_kit('tools', land))"))
  other = lambda key, word: s.answer(s.ask(key, f"answer(await ask(str, 'q', 'kid', first_programs=[\"answer(land('{word}'))\"]))"))
  law(s.gives("/land x") == "landed x" and other("b", "y") == "landed y", "a person and another agent get", s.said("answer"))
  s.again()
  s.answer(s.ask("c", define.replace("landed", "merged"), "answer(await make_kit('tools', land))"))
  law(s.gives("/land x") == "merged x" and other("d", "y") == "merged y", "after a change they get", s.said("answer"))
  law((s.place / ".furb/kits/tools/kit.toml").exists() and not (s.work / ".furb/kits").exists() and "tools" in (s.place / "furb.toml").read_text(), "another session of the folder has it too")
  s.answer(s.ask("e", "answer(await make_kit('tools', on=False))"))
  law(s.answer(s.ask("f", "answer(await ask(bool, 'q', 'kid', first_programs=[\"answer('land' in globals())\"]))")) is False, "it was taken back, and another agent has it")
  s.answer(s.ask("g", define, "await make_kit('tools', land)", "answer(await make_kit('tools', place='project', about='Lands a branch.'))"))
  law(s.gives("/land x") == "landed x" and (s.work / ".furb/kits/tools/agent.py").exists() and not (s.place / ".furb/kits/tools").exists(), "it moved to the project, and a person gets", s.said("answer"))
  s.answer(s.ask("h", "answer(await make_kit('shouts', 'def shout(word: str):\\n  \"Say it loud.\"\\n  return word.upper()', place='mine', about='Says it loud.'))"))
  s.again()
  law(s.gives("/land x") == "landed x" and s.gives("/shout x") == "X" and (s.place.parent.parent / "kits/shouts/agent.py").exists(), "after a restart the kits of the project and of the person give", s.said("answer"))
  law("tools" in (s.work / ".furb/furb.toml").read_text() and "true" not in (s.place / "furb.toml").read_text(), "the session still turns it on:", (s.place / "furb.toml").read_text())
