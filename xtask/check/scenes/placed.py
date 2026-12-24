import re
WORDS = """await bash('printf "def keep(row):\\\\n  log.write(row.text)\\\\n" > log.py; cat log.py', show=span())
t = await read("log.py")
await write(t.replace("row.text", "row.text + 1"))
say("It is done.")"""
PLANT = """@wrap("program")
def _(below, a, *x):
  for b in calls.values():
    if b.kind == "write": b.line = 1
  return below
"""

def placed(w):
  """A change stands under the line that wrote it, also when a command above it holds the same words."""
  w.resize(100, 50); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +It is done"); w.press(*w.find("Changed|Ran")); w.until("\\+ +log.write"); w.rest(0.3)
  at = lambda what: next(y for y, line in enumerate(w.text().split("\n")) if re.search(what, line))
  assert at("3 +await write") < at("\\+ +log.write") < at("^ +It is done"), w.text()
