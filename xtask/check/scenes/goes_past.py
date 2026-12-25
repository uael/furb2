WORDS = """print(await asyncio.sleep(1) or nowhere)
await bash("echo never")
---
await bash("echo again; until test -e ../go; do sleep 0.2; done")
---
say("All of it " + "holds.")"""
PLANT = """@wrap("program")
def _(below, i): return column(text("Stopped at line 1"), below)
"""

def goes_past(w):
  """A fault of a program is told as a failure and by no word of a stop, and it is one quiet row as soon as its agent works on."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("Running 1 command"); w.rest(0.5); w.shown("quiet"); page = w.text()
  assert "Stopped at line" not in page and "nowhere. is not defined" not in page and "echo never" not in page, "it stands open while the work goes on:\n" + page
  w.until("Failed at line 1.* retried"); (w.base / "go").touch(); w.until("All of it holds")
