def unfit(s):
  """A line with a number in the place of a text was refused under no key, so an agent whose call held one waited for ever, and no client could tell which of its lines it was."""
  [said, looked] = s.send({"key": "k", "to": "main", "say": 5}, {"look": "l", "to": "main", "past": "0"}, most=20)
  law(said.get("refused") == "k" and "integer" in said["why"], "a message that does not fit gives", said)
  law(looked.get("refused") == "l", "a look that does not fit gives", looked)
  id = s.ask("a", "try: got = await talk('main', look='', past='0')\nexcept Refused as why: got = f'refused: {why}'\nanswer(str(got))")
  law(s.answer(id, most=40).startswith("refused: "), "the agent gets", s.said("answer"))
  [strange] = s.send({"look": "n", "to": "main", "nonsense": True}, most=20)
  law(strange.get("refused") == "n" and "knows" in strange["why"], "a look with no word that this furb knows gives", strange)
