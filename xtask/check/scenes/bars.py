WORDS = 'say("Ready.")'
PLANT = """@wrap("input")
def _(below): return box(below, edge="none", left=1)
"""

def bars(w):
  """The colored bar of a box touches it: a thin line at the right edge of the cell before it, on the paper of the page, as high as the box."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +Ready"); w.point(9, 1); w.rest(1)
  cell, high = lambda x, y: w.screen.buffer[y][x], w.screen.lines
  at = [(x, y) for y in range(high) for x in range(9) if cell(x, y).data in "▕┃╻╹▏▌▐" and cell(x, y).data]
  assert len(at) >= 7 and {cell(x, y).data for x, y in at} == {"▕"}, at
  assert {x for x, _ in at} == {2}, f"a bar stands in another column: {at}"
  page, box_ = cell(0, 0).bg, {cell(x + 1, y).bg for x, y in at}
  assert page not in box_ and {cell(x, y).bg for x, y in at} == {page}, (page, box_)
  for y in range(1, high - 1):
    if cell(3, y).bg in box_: assert cell(2, y).data == "▕", f"row {y} of a box has no bar"
