import re
WORDS = "pass"
KITS = "the models of more than one provider"
PLANT = '@wrap("list")\ndef _(below): return column(below, *[""] * 14) if below else below'

def list_keys(w):
  """A list that he opens on the first page of a low window leaves its keys on the screen, and what a row says whole stands there once."""
  w.resize(110, 30); w.until("to main +script"); w.type("/model "); w.until("script +current"); w.until(" 1 of \\d\\d"); w.rest(0.5)
  assert re.search("enter use script.*esc close", w.text()), w.text()
  assert len(re.findall("current", w.text())) == 1, w.text()
