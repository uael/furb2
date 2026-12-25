WORDS = """slow = await bash("echo start; sleep 5; echo end")
print(slow)
---
bad = await bash("echo one; echo two; echo boom; exit 3")
await bash("echo deploy")
---
await bash("echo one; echo two")
---
await bash("echo the lock is held; exit 4")
---
say("You must " + "unlock it.")"""
PLANT = """@wrap("foot")
def _(below, *_): return column(text("bad is bound all the same"), below)
"""

import re

def failed(w):
  """What a command writes while it runs stands with the number of its own line, and one that failed shows its own last words, with none of the advice that its agent gets."""
  w.resize(100, 45); w.until("to main +script"); w.type("go\r"); w.until(r"(?m)^ +└ start"); w.shown("runs")
  w.until("▸ Ran 3 commands, .+ failed"); w.until("Done"); w.press(*w.find("▸ Ran 3 commands")); w.until("✗ Ran echo one.* retried"); w.rest(0.5); w.shown("shut"); page = w.text()
  assert "all the same" not in page and "Write anew" not in page, "a text for the model stands there:\n" + page
  w.press(*w.find("retried")); w.until(r"(?m)^ *1  await bash..echo one; echo two..")
  w.press(*w.find("✗ Ran echo one")); w.until(r"(?m)^ +two *$"); w.rest(0.3); w.shown("open"); page = w.text()
  assert "exit 3" in page and "all the same" not in page, page
  w.until("You must unlock it"); w.rest(1); w.shown("given_up"); page = w.text()
  assert re.search(r"the lock is held *\n", page.split("exit 4")[-1]) and not re.search("exit 4.*(retried|went on)", page), "a command that nobody ran again reads as repaired:\n" + page
