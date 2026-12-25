import re
WORDS = """a = 1
await bash("echo built 3 of 9; until test -e ../go; do sleep 0.2; done")
b = 2
c = 3
await bash("echo wrong; exit 3")
d = 4
---
say("It has " + "failed.")"""
PLANT = """@wrap("program")
def _(below, i): return column(below, text("  2⠿ a = 1"))
"""

def one_sign(w):
  """The sign of a line that runs or failed stands alone in the place of its number, the code keeps its column, and output below other lines says whose it is."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("└ built 3 of 9"); w.rest(0.5); w.shown("runs"); page, x = w.text(), w.find("a = 1")[0]
  both = r"(?m)^ *\d+ ?[\u2801-\u28ff✗]"
  assert not re.search(both, page) and re.search(r"(?m)^ +[\u2801-\u28ff]  await bash", page), "a number stands beside the sign:\n" + page
  assert re.search(r"(?m)^ +└ built 3 of 9 +output of line 2", page), "nothing says whose output this is:\n" + page
  (w.base / "go").touch(); w.until("(?m)^ +It has failed"); w.until("Done"); w.rest(0.5); w.shown("failed"); page = w.text()
  assert not re.search(both, page) and re.search("(?m)^ +✗  await bash", page) and w.find("a = 1")[0] == x, "the line that failed:\n" + page
