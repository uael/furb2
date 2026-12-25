import re
WORDS = """if me.name == "main" and "begun" not in globals():
  begun = True
  for name in ("ash", "birch", "cedar", "doug", "elm", "fir"): ask(str, "Go on", await start_agent(name))
await bash("sleep 600")"""
PLANT = '@wrap("card")\ndef _(below, agent, how): return below if agent != view.agent or agent == me.first else column("", below)'

def keeps_row(w):
  """An agent that he opens in the side keeps its row and the others keep theirs, so the pointer stands on the one that he pressed."""
  rows = lambda: [(one[1], w.text()[:one.start()].count("\n")) for one in re.finditer(r"  (ash|birch|cedar|doug|elm|fir)  +\S", w.text().partition(" more, ")[0])]  # the foot names one too
  w.resize(140, 44); w.until("to main +script"); w.type("go\r"); w.until("2 more, 2 working"); w.rest(1.5)
  before = rows()
  assert len(before) == 4, w.text()
  w.press(*w.find(f"{before[2][0]}  +\\S")); w.until(f"Message {before[2][0]}"); w.rest(0.5)
  assert rows() == before, f"the row that he pressed moved away under the pointer: {before} became {rows()}\n{w.text()}"
