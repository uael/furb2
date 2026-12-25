WORDS = """async def one():
  await bash("echo in; exit 4")

kept = await bash("echo kept")
size = len(kept)
await one()
await bash("echo never")
---
say("Now it " + "waits.")
await bash("sleep 77")
await bash("echo later")"""
PLANT = """@wrap("top")
def _(below):
  for a in calls.values(): a.printed = a.printed.replace(", in <module>", "")
  return below
"""

def undone(w):
  """The lines of a program that never ran are grey, after a fault and after a stop too. What stands between a def and its call ran, though the fault is in the def."""
  def ink(sought): x, y = w.find(sought); return w.inks(y)[x - 1]
  w.resize(100, 45); w.until("to main +script"); w.type("go\r"); w.until("Now it waits"); w.until("sleep 77"); w.rest(0.7)
  w.type("/stop\r"); w.until("▸ Ran sleep 77 +stopped by you"); w.until("✗ Ran echo in"); w.press(*w.find("Ran echo in")); w.until("echo never"); w.press(*w.find("▸ Ran sleep 77")); w.until("echo later"); w.point(9, 9); w.rest(0.5); w.shown("grey")
  ran, between, waited, never, later = map(ink, (r"bash\(.echo kept", r"len\(kept", r"bash\(.sleep 77", r"bash\(.echo never", r"bash\(.echo later"))
  assert ran == between == waited != never == later, f"what ran is {ran}, {between} and {waited}, what never did after a fault {never} and after a stop {later}"
