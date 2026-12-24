WORDS = """await bash("mkdir -p src")
await write("src/log.py", "def keep(row): return row\\n")
await bash("echo 'Ran 2 tests'; echo OK")
say("Both tests hold.")
print("on")
---
await bash("echo start")
await bash("echo FAILED; echo 'cannot open logs/a.log: Permission denied'; exit 2")
---
await bash("echo next")
say("The folder belongs to root.")"""
PLANT = """@wrap("program")
def _(below, i): return below and column("", text("Ran something", lead="  "))
"""

def outcomes(w):
  """A folded row says what came out with no press: what changed first, the last word of a command, and of a fault the command and its reason."""
  w.resize(66, 55); w.until("to main +script"); w.type("go\r"); w.until("The folder belongs")
  w.until(r"▸ Changed src/log.py \+1, ran .* OK *(\n|$)")
  w.until(r"✗ Ran echo FAILED.*exit 2"); w.until(r"cannot open logs/a.log: Permission denied")
