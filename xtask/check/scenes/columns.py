import re
WORDS = "pass"
KITS = "the models of more than one provider"
PLANT = '@wrap("list")\ndef _(below): [setattr(d, "broad", 40) for d in dialogs]; again(0.2); return below'

def columns(w):
  """What a list says of each choice begins right behind the longest name, so a narrow window cuts neither for the empty columns between them. The first one is lit, also when the choices come later than the list."""
  w.resize(66, 40); w.until("to main +script"); w.type("\x1bOQ"); w.until("Type to filter"); w.until("script +.*current"); w.until(" 1 of \\d\\d"); w.rest(0.5)
  rows = [m for row in w.text().split("\n") if (m := re.match(r"\W*(\S+)( {2,})(?=\S)", row)) and re.search("current|ready|context", row)]
  assert min(len(m[2]) for m in rows) <= 4, w.text()
