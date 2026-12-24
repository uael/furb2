import re
WORDS = """await make_kit("counts", window='''
import types
n = types.SimpleNamespace(rows=0, fast=0, only=False, at=0)
@on("line")
def _(said): n.rows += "flow" in said; n.only = "flow" in said and n.only is not None or None
@wrap("top")
def _(below):
  n.fast += bool(n.only) and me.now - n.at < 0.9
  n.only, n.at = False, me.now
  return column(below, text(f"came {n.rows} times, drew {n.fast} for it"))
''')
await start_agent("writer", first_programs=["z = await bash('until [ -e go ]; do echo row; sleep 0.02; done')"])
say("It is done")"""
PLANT = '@on("line")\ndef _(said): me.quiet = 0\n'

def quietly(w):
  """What the command of an agent that nobody looks at writes all the time draws the page once in a second, and not once for each row that comes."""
  w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("(?m)^ +It is done"); w.rest(3)
  count = lambda: [*map(int, re.search(r"came (\d+) times, drew (\d+) for it", w.text()).groups())]
  rows, drew = count(); w.rest(8)
  now, more = count()
  assert now - rows >= 8 and (more - drew) * 4 < now - rows, f"{more - drew} frames for {now - rows} rows\n{w.text()}"
  (w.room / "go").write_text("")
