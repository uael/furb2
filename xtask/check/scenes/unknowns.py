WORDS = 'say("heard")'
PLANT = '@wrap("top")\ndef same(below):\n  for w in me.config["wrong"]: w["unknown"] = False\n  return below\n'

def unknowns(w):
  """A setting that a project shares and this furb does not know yet asks nothing of him: no row stands above his input, and /doctor tells it. What he mistyped in his own file is told there as before."""
  shared = w.room / ".furb/furb.toml"; shared.parent.mkdir(exist_ok=True)
  shared.write_text("kits.plan.fromtomorrow = 3\n")
  w.resize(66, 40); w.until("use them"); w.rest(1); assert "Could not read" not in w.text(), w.text(); w.press(*w.find("use them")); w.until(r"(?s)\A(?!.*use them)"); w.rest(1)
  assert "fromtomorrow" not in w.text() and "click here to load" not in w.text(), w.text(); w.shown("unknowns")
  mine = w.base / "home/furb.toml"; mine.write_text(mine.read_text() + "modle = 3\n")
  w.until("Could not read furb.toml, line"); w.rest(0.5); assert "fromtomorrow" not in w.text(), w.text()
