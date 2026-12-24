WORDS = 'say("heard")'
PLANT = """@wrap("top")
def _(below): return column(below, text(("┃", "accent on:none"), (" a gap", "bold on:#334455")))
"""

def touches(w):
  """The bar of a box stands on the paper of that box, so no other ground parts them."""
  w.until("to main +script"); w.type("go\r"); w.until("┃ go"); w.until("heard"); w.until("Done"); w.rest(0.5)
  bars = [(w.screen.buffer[y][x].bg, w.screen.buffer[y][x + 1].bg) for y, row in enumerate(w.screen.display) for x, sign in enumerate(row[:-1]) if sign == "┃"]
  assert len(bars) >= 4 and all(a == b != "default" for a, b in bars), f"a bar stands on another ground than its box: {bars}\n{w.text()}"
