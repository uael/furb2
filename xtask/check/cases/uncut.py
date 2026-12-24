def uncut(s):
  """Right after an agent let its past go, the report on it still counted the turns of before and said that nothing was cut."""
  look = lambda key: s.send({"look": key, "to": "main", "context": True})[0]["context"]
  s.answer(s.ask("a", "answer(1)")); s.rest()
  s.answer(s.ask("b", "forget([], 'in short')\nanswer(2)"))
  got = look("cut")
  law(got["cut"] and "past" in dict(got["turns"]), "after forget() the report says", got)
