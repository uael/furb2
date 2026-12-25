import re
WORDS = 'await bash("seq -f \'line %g\' 30")\nsay("All is said.")'
PLANT = """@on("open")
def _(*_): brought["click", "more"][:] = []
"""

def slips(w):
  """A hand that slips by one cell between down and up still presses what it met, and marks nothing. A press that is let go on another thing does nothing, and a drag marks and copies."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("All is said"); w.until("Done")
  x, y = w.find("Ran seq"); before = len(w.raw)
  w.point(x, y, 0); w.point(x + 1, y, 32); w.point(x + 1, y, 0, "m"); w.until("await bash"); assert b"\x1b]52" not in w.raw[before:], "a slip copied a text"
  w.point(*w.find("All is said"), 0); w.point(x, y, 32); w.point(x, y, 0, "m"); w.rest(0.5); assert re.search("await bash", w.text()), w.text()
  x, y = w.find("All is said"); w.drag((x, y), (x + 5, y)); w.until("copied 6 char"); assert w.copied() == "All is", w.copied()
