WORDS = """if [*asks][1:]:
  if me.name == "cy": answer(Refused("the log is gone"), [*asks][-1])
  else: answer(f"{me.name.upper()} read all of the log and found nothing in it.", [*asks][-1])
elif me.name == "main":
  for one in ("ann", "ben", "cy"): await talk(one, begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
  await asyncio.gather(*[ask(str, "What does it say?", one) for one in ("ann", "ben", "cy")], return_exceptions=True)
  say("All of it " + "is done.")"""
PLANT = '@click("agent")\ndef _(name): pass\n'

def answers(w):
  """The row of a program at rest says who was asked and the first words that each answered, or why one did not. A press on a name opens the page of that agent, and one beside it the program."""
  w.resize(110, 45); w.until("to main +script"); w.type("go\r"); w.until("All of it is done"); w.until("Done")
  row = r"▸ Asked ann +ANN read .*, ben +BEN read .*, cy +the log is "; w.until(row); w.shown("rest")
  x, y = w.find(row); w.press(x + 3, y); w.until("elif me.name"); w.press(x + 3, y); w.until(row)
  w.press(w.find("ben +BEN")[0], y); w.until("to ben +script"); assert "All of it is done" not in w.text(), w.text()
