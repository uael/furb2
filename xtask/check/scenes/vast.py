WORDS = """
if history[-2][1].count("go") and not globals().get("steps"):
  steps = 1
  rows = [f"row {n % 90}" if n % 3 else "" for n in range(4500)]
  await write("vast.txt", "\\n".join(rows))
  rows[::11] = ["another"] * len(rows[::11])
  await write("vast.txt", "\\n".join(rows))
  say("All of it " + "is done.")
"""
PLANT = """
@wrap("changed")
def _(below, wide, most):
  while below: pass
"""

def vast(w):
  """A long file whose lines come again and again, changed all over: the window counts what changed and goes on. The search of difflib took more than one step may compute, and three of these in a row ended the window."""
  w.resize(140, 45); w.until("to main +script"); w.type("go\r"); w.until("All of it is done")
  w.until(r"Changed +vast\.txt|Changed +1 file"); w.until(r"\+4,?9\d{2}"); w.rest(1); w.shown("counted")
  assert "began again" not in w.text() and "failed" not in w.text() and "too long" not in w.text(), "the window did not stand:\n" + w.text()
