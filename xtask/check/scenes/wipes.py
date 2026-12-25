import os, subprocess

WORDS = """await bash("printf 'a,b\\\\n' > shelf.csv; wc -l shelf.csv")
await bash("wc -c shelf.csv")
say("It is counted.")"""
KITS = "the name of a session comes from projects"
PLANT = """@wrap("top")
def _(below): return column(below, text("ordershelf"))
"""

def wipes(w):
  """The first row names the session, a folded row names a command that made a file and not only the look at it, ctrl+u empties what he seeks in the talk, and words that stand nowhere are named as such."""
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  w.resize(100, 45); w.until("to main +script"); w.type("Count the shelf\r"); w.until("(?m)^ +It is counted"); w.until("Done")
  w.until("▸ Ran printf, wc"); furb("sessions", "rename", w.session().name, "Shelf count"); w.until(r"Shelf count +\S*room")
  w.type("\x06order"); w.until("order"); w.type("\x15shelf"); w.until("shelf +.*\\d+ of \\d+|\\d+ of \\d+.*shelf|shelf"); w.rest(0.4)
  assert "ordershelf" not in w.text(), "ctrl+u left the word before:\n" + w.text()
  w.type("\x15zebra"); w.until("no match for “zebra”")
