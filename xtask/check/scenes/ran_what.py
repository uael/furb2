WORDS = """await bash("hours=1; for one in a b; do LOUD=$one timeout 50 uv run -q --no-project -p 3.14 nowhere/count.py $one; done; echo over; exit 7")
---
await bash("date '+Fri Dec 25 09:56:41 CET 2026'")
---
await bash("echo 'hours: holds (8.4 s)'")
---
say("That was " + "all.")"""
PLANT = """@wrap("program")
def _(below, i): return below and column("", text("Ran something", lead="  "))
"""

def ran_what(w):
  """A row names the program that ran, past the shell words, the settings and the limit around it. A clock is no result, and of a verdict its word alone stands at the end."""
  w.resize(140, 44); w.until("to main +script"); w.type("go\r"); w.until("That was all"); w.press(*w.find("▸ Ran 3 commands"))
  w.until(r"✗ Ran nowhere/count.py"); w.until(r"(?m)Ran echo[^\n]*  holds *\d*m?s?$"); assert "09:56:41 CET 2026  " not in w.text() and "8.4 s" not in w.text().split("  holds")[-1], w.text()
