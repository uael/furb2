WORDS = """await bash("printf 'a,b\\\\n' > shelf.csv; wc -l shelf.csv")
await bash("wc -c shelf.csv")
say("It is counted.")"""
PLANT = """@wrap("top")
def _(below): return column(below, text("ordershelf"))
"""

def wipes(w):
  """The first row names the session, a folded row names a command that made a file and not only the look at it, and ctrl+u empties what he seeks in the talk."""
  w.resize(100, 45); w.until("to main +script"); w.type("Count the shelf\r"); w.until("(?m)^ +It is counted"); w.until("Done")
  w.until("▸ Ran printf, wc"); w.until("Count the shelf +room")
  w.type("\x06order"); w.until("order"); w.type("\x15shelf"); w.until("shelf +.*\\d+ of \\d+|\\d+ of \\d+.*shelf|shelf"); w.rest(0.4)
  assert "ordershelf" not in w.text(), "ctrl+u left the word before:\n" + w.text()
