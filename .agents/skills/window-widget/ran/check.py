"""The scenario of ran/window.py: what a person must be able to do there."""
def ran(w):
  """A command stands in /ran with how it ended, and a press shows what it wrote."""
  w.until("to main +script"); w.type("go\r"); w.until("It is done")
  w.type("/ran\r"); w.until("✗ echo wrong.*exit 3")
  w.press(*w.find("echo wrong")); w.until("(?m)^ +wrong$")
  w.type("\x1b\x1b"); w.until("It is done")
WINDOWS = {"ran": ('await bash("echo wrong; exit 3", ok=(0, 3))\nsay("It is done.")', ran)}
