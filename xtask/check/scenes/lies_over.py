import re
WORDS = """await make_kit("tells", window='''
def three():
  "Tell three things at once."
  for n in range(3): notice(f"told thing {n}", stay=600)
command(three)
''')
say("\\n\\n".join(f"line {n} of the text" for n in range(40)))"""
PLANT = '@wrap("screen")\ndef _(below):\n  for one in below[2]:\n    if isinstance(one, list) and "told thing" in str(one): one[1].pop("lift", None)\n  return below\n'

def lies_over(w):
  """Several notices at once lie over the end of the talk, and no row of the talk moves."""
  w.resize(100, 30); w.until("to main +script"); w.type("go\r"); w.until("line 39 of the text"); w.until("Done"); w.rest(1)
  rows = lambda: {word: y for y, row in enumerate(w.screen.display) for word in re.findall(r"line \d+", row)}
  was = rows(); assert len(was) > 5, w.text()
  w.type("/three\r"); w.until("(?s)told thing 0.*told thing 1.*told thing 2"); w.until("Message main"); w.rest(0.5); w.shown("lies_over")
  now = {word: y for word, y in rows().items() if word in was}
  assert len(now) >= len(was) - 2 and all(was[word] == y for word, y in now.items()), f"{was} became {now}\n{w.text()}"
