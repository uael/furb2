WORDS = """
if len([1 for w, t in history if w[0] == "@"]) == 1: say("\\n\\n".join(f"The row {n} is dry." for n in range(60)))
else: await bash("sleep 40"); say("It is over.")
"""
PLANT = '@wrap("standing")\ndef _(below): return []\n'

def foot_says(w):
  """The left end of the foot says what the agent does, also while he reads further up and while a list or a view of keys is open. Before, only the foot of the newest row did."""
  w.resize(100, 30); w.until("to main +script"); w.type("go\r"); w.until("The row 59 is dry"); w.until("(?m)^ +Done")
  w.type("again\r"); w.until("(?m)^ +Working +\\d+s")
  w.type("\x1b[5~\x1b[5~"); w.until("(?m)^ +Working +\\d+s.*to the latest")
  w.type("\x1b[1;5F"); w.until("(?m)^ +Working.*esc esc stop")
  w.type("/mod"); w.until("(?m)^ +Working.*esc close")
  w.type("\x1b"); w.rest(0.6); w.type("\x15"); w.type("\x10"); w.until("(?m)^ +Working.*esc close")
