def makes(s):
  """What an agent made for its session reached no other agent, or each session of the folder, and was gone after a restart."""
  define = "def land(branch: str):\n  'Land a branch.'\n  return 'landed ' + branch"
  s.answer(s.ask("a", "await start_agent('kid')", define, "answer(await make_kit('tools', land))"))
  other = lambda key, word: s.answer(s.ask(key, f"answer(await ask(str, 'q', 'kid', first_programs=[\"answer(land('{word}'))\"]))"))
  law(s.gives("/land x") == "landed x" and other("b", "y") == "landed y", "a person and another agent get", s.said("answer"))
  s.again()
  s.answer(s.ask("c", define.replace("landed", "merged"), "answer(await make_kit('tools', land))"))
  law(s.gives("/land x") == "merged x" and other("d", "y") == "merged y", "after a change they get", s.said("answer"))
  law("default = false" in s.file(".furb/kits/tools/kit.toml") and s.file(".furb/kits/tools/.gitignore") == "*\n" and "tools" in (s.place / "furb.toml").read_text(), "another session of the folder has it too")
  s.answer(s.ask("e", "answer(await make_kit('tools', on=False))"))
  law(s.answer(s.ask("f", "answer(await ask(bool, 'q', 'kid', first_programs=[\"answer('land' in globals())\"]))")) is False, "it was taken back, and another agent has it")
