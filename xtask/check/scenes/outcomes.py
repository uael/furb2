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
await bash("uv run -q --no-project -p 3.14 nowhere/count.py; exit 124", ok=None); await bash('''python3 - <<'X'
import json
X
ls | grep -c nothing''', ok=None)
say("The folder belongs to root.")"""
PLANT = """@wrap("program")
def _(below, i): return below and column("", text("Ran something", lead="  "))
"""

def outcomes(w):
  """A folded row says what came out with no press: what changed first, the last word of a command, and of a fault the command and its reason."""
  w.resize(66, 55); w.until("to main +script"); w.type("go\r"); w.until("The folder belongs")
  w.until(r"▸ Changed src/log.py \+1\b.*2 tests OK *(\d+s)? *(\n|$)")
  w.until("▸ Ran 5 commands, .+ failed"); w.press(*w.find("▸ Ran 5 commands"))
  w.until(r"✗ Ran nowhere/count.py.* ran out of time"); assert " times" not in w.text() and "exit 1 " not in w.text() and "3.14" not in w.text(), w.text()
  w.until(r"✗ Ran echo FAILED.*exit 2")
  w.press(*w.find("▸ Changed src/log.py")); w.until("await write"); w.resize(150, 55); w.rest(1); w.point(*w.find("await write")); w.until(r"\d\d:\d\d:\d\d  \d[^\n]*await write"); assert " stopped " not in w.text(), w.text()  # the first try of a write that a kit held is none of his
  w.press(*w.find("✗ Ran echo FAILED")); w.until(r"cannot open logs/a.log: Permission denied")
