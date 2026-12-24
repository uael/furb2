WORDS = '# made up result\nprint(await bash("echo one"))\n---\n# made up tool\nraise Refused("This reply began to call a tool, and it has none")\n---\nsay("It is read.")'
PLANT = '@wrap("side")\ndef same(below):\n  for a in calls.values():\n    if a.kind == "reply" and a.value and len(a.value) > 2: a.value[2].pop("made_up", None)\n  return below\n'

import re

def invents(w):
  """Where a model wrote a result that never came, or called a tool that it lacks, one row below that program says so, folded or open, and the next replies bear none."""
  w.resize(66, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +It is read"); w.until("Done")
  result, tool = r"The model made up a result here\.\s+furb\s+cut\s+it", r"The model called a tool it does not have\.\s+furb\s+cut\s+it"
  w.until(result); w.until(tool); assert len(re.findall("The model", w.text())) == 2, w.text()
  w.press(*w.find("ran echo one")); w.until(r"(?s)print\(await bash.*" + result)  # it stays at the end of the program that is open
