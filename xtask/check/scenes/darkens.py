WORDS = 'say("You are welcome.")'
PLANT = '@wrap("theme")\ndef _(hues): return {**hues, "over": ""}\n'

def darkens(w):
  """The row under the pointer goes dark as he goes on by keys, so one row of a list alone looks chosen, and it is lit again once the pointer moves."""
  w.resize(100, 40); w.until("to main +script"); w.type("\x10"); w.until("Search commands"); w.rest(0.5)
  x, y = w.find("Show the sidebar"); dark = w.inks(y)
  for end in "\x1b[B", "x\x7f":
    w.point(x + 1, y); w.rest(0.4); assert w.inks(y) != dark, "the pointer lights nothing"
    w.type(end); w.rest(0.4); assert w.inks(y) == dark, "a row stays lit under a pointer that rests"
    w.point(x + 2, y); w.rest(0.4); assert w.inks(y) != dark, "the light did not come back with the pointer"
