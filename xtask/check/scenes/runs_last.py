WORDS = """job = bash("echo build; until test -e ../go; do sleep 0.2; done")
await bash("echo one")
say("The build " + "goes on.")
---
say("It is " + "built.")"""
PLANT = """@wrap("room")
def _(below): return [*below[:2], below[2][::-1]] if below and below[0] == "f" else below
"""

def runs_last(w):
  """What runs is the last thing of the page, as one row once its agent told something after it, and once it ended it stands above the words that came later."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +The build goes on"); w.until("Running echo build"); w.rest(0.5); w.shown("runs")
  at = lambda word: w.find(word)[1]
  assert at("(?m)^ +The build goes on") < at("Running") and "until test -e" not in w.text().split("goes on.")[-1].split("Running")[0], "what runs is not the last row:\n" + w.text()
  (w.base / "go").touch(); w.until("(?m)^ +It is built"); w.until("Done"); w.rest(0.5); w.shown("ended")
  assert at("(?m)^ +The build goes on") < at("Ran .*echo") < at("(?m)^ +It is built"), "the rows do not stand in the order of their ends:\n" + w.text()
