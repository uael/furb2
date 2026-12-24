WORDS = 'say("Ready.")'
PLANT = """@wrap("input")
def _(below): return text("no box")
"""

def bars(w):
  """The colored bar of a box has a cell of its own at the left of it, as high as the box with its air."""
  w.resize(100, 40); w.until("to main +script"); w.rest(0.5)
  w.until(r"(?m)^ *╻▄+ *$"); w.until(r"(?m)^ *┃ +(?:Message main|Describe a task)"); w.until(r"(?m)^ *╹▀+ *$")
