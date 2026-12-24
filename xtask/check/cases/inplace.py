def inplace(s):
  """A look read the mark of each text twice a second, for nothing: beside a built program nobody changes one. Who does it by hand says so, by reload()."""
  root = s.folder / "root"
  s.end(); (root / "furb").touch(); s.begin_again(); s.rest()
  (root / "kits/patience/agent.py").open("a").write("\ndef red_door():\n  \"\"\"A door.\"\"\"\n  return 7\n")
  told = s.answer(s.ask("takes", "answer(await reload())"))
  law("patience" in told and s.answer(s.ask("has", "answer(red_door())")) == 7, "reload() left out a text that was changed beside a built program:", told)
