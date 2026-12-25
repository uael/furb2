import re
WORDS = """await make_kit("counts", window='''
import types
n = types.SimpleNamespace(rows=0, fast=0, only=False, at=0)
@on("line")
def _(said):
  mere = "flow" in said or "waits" in said or said.get("entry", {}).get("agent") == "writer"
  n.rows += mere; n.only = mere and n.only is not None or None
@wrap("top")
def _(below):
  n.fast += bool(n.only) and me.now - n.at < 0.9
  n.only, n.at = False, me.now
  return column(below, text(f"came {n.rows} times, drew {n.fast} for it"))
''')
await start_agent("writer", first_programs=["z = bash('until [ -e go ]; do echo row; sleep 0.02; done')", "while (await bash('echo one; [ -e go ]', ok=None)).code: pass"])
say("It is done")"""
PLANT = '@on("line")\ndef _(said): me.quiet = 0\n'

def quietly(w):
  """What an agent that nobody looks at does all the time, and what its commands write, draws the page once in a second, and not once for each row that comes."""
  w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("(?m)^ +It is done"); w.rest(3)
  count = lambda: [*map(int, re.search(r"came (\d+) times, drew (\d+) for it", w.text()).groups())]
  now = rows = 0
  while now <= rows: (rows, drew), _, (now, more) = count(), w.rest(8), count()  # a kit that comes late begins the window anew, and its count too
  assert now - rows >= 8 and (more - drew) * 4 < now - rows, f"{more - drew} frames for {now - rows} rows\n{w.text()}"
  (w.room / "go").write_text("")
