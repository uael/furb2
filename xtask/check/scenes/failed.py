WORDS = """slow = await bash("echo start; sleep 5; echo end")
print(slow)
---
bad = await bash("echo one; echo two; echo boom; exit 3")
await bash("echo deploy")
---
pass"""
PLANT = """@wrap("foot")
def _(below, *_): return column(text("bad is bound all the same"), below)
"""

def failed(w):
  """What a command writes while it runs stands with the number of its own line, and one that failed shows its own last words, with none of the advice that its agent gets."""
  w.resize(100, 45); w.until("to main +script"); w.type("go\r"); w.until(r"(?m)^ +└ start"); w.shown("runs")
  w.until("▸ Ran 2 commands, .+ failed"); w.until("Done"); w.press(*w.find("▸ Ran 2 commands")); w.until("✗ Ran echo one.* retried"); w.rest(0.5); w.shown("shut"); page = w.text()
  assert "all the same" not in page and "Write anew" not in page, "a text for the model stands there:\n" + page
  w.press(*w.find("retried")); w.until(r"(?m)^ *1  pass")
  w.press(*w.find("✗ Ran echo one")); w.until(r"(?m)^ +two *$"); w.rest(0.3); w.shown("open"); page = w.text()
  assert "exit 3" in page and "all the same" not in page, page
