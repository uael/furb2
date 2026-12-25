WORDS = 'say("heard")'
PLANT = """@wrap("top")
def _(below): return column(below, text(("▕", "accent on:#334455"), (" a gap", "bold on:#334455")))
"""

def touches(w):
  """The bar of a box touches it: a thin line at the last edge of a cell on the ground of the terminal, as high as the box, which begins in the next cell."""
  w.until("to main +script"); w.type("go\r"); w.until("┃ go"); w.until("heard"); w.until("Done"); w.rest(0.5)
  bars = [(w.screen.buffer[y][x].bg, w.screen.buffer[y][x + 1].bg) for y, row in enumerate(w.screen.display) for x, sign in enumerate(row[:-1]) if sign == "▕"]
  assert len(bars) >= 4 and all(a == "default" != b for a, b in bars), f"a bar does not touch its box: {bars}\n{w.text()}"
