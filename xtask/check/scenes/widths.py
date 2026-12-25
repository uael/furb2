import re

WORDS = 'say("heard")'
PLANT = '@widget("input")\ndef _(): return plate("one thing", w=28)\n'
LISTED = '@wrap("input")\ndef _(below): return row(column(below, grow=True), plate(column("one thing", "two things"), w=28))\n'

def widths(w):
  """A plate beside the input keeps the width that a kit gave it, and the input has the rest."""
  w.until("to main +script"); kit = w.base / "home/kits/listed"; kit.mkdir()
  (kit / "window.py").write_text(LISTED); (kit / "kit.toml").write_text('about = "a list"\ndefault = true\n')
  w.until("one thing"); w.until("to main +script"); assert re.search("(?<!▀) ▀{27}(?!▀)", w.text()), w.text()  # its first cell is kept for a bar
