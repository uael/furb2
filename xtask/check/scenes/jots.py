import re
WORDS = """print("{\\n  one\\n}")
---
await bash("true")
print("next")
---
await bash("true ")
print("{\\n}")
---
say("All of it " + "is told.")"""
PLANT = """@wrap("talk")
def _(below, i): return column(below, text("  ▸ Printed }"))
"""

def jots(w):
  """What a program only wrote for its agent is a step of the work beside it, which a press shows, and a time under a second is not told."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +All of it is told"); w.until("Done"); w.rest(0.5); w.shown("shut"); page = w.text()
  assert "Printed" not in page and not re.search(r"\b0\.\ds", page), "a row of its own, or a time that says nothing:\n" + page
  w.press(*w.find("▸ Ran 2 commands")); w.until("Printed one"); w.shown("open")
