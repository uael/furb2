WORDS = 'say("All is ready.")'
PLANT = """@wrap("sheet")
def _(below): return below
def bare(node):
  if type(node) is list and len(node) > 1 and type(node[1]) is dict and node[1].get("on") == "tell float" and node[1].get("role") == "sheet": node[1].pop("on")
  for one in node if type(node) is list else []: bare(one)
@wrap("screen")
def _(below): bare(below); return below
"""

def grounds(w):
  """A press on the plate of a list beside its rows leaves the list as it stands. One on the page behind it closes it."""
  w.resize(120, 44); w.until("Describe a task|Message main"); w.type("go\r"); w.until("(?m)^ +All is ready"); w.type("\x10"); w.until("Search commands"); w.rest(1)
  x, y = w.find("Go to  ")
  for at in (x, y), (x + 8, y + 1), w.find("(?<= )Here {4}"):
    w.press(*at); w.rest(1); assert "Search commands" in w.text(), f"a press at {at} closed the list:\n" + w.text()
  w.press(*w.find("All is ready")); w.until(r"(?s)\A(?!.*Search commands)")
