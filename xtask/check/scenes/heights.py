import re, time

WORDS = """
if len([1 for w, t in history if w[0] == "@"]) == 1: say("\\n\\n".join(f"The row {n} is dry." for n in range(60)))
else: await ask(bool, "Is it dry?", "@people")
"""
PLANT = '@wrap("input")\ndef _(below): return column(below, text("The row 59 is dry."))\n'

def heights(w):
  """The last row of the talk stands whole and with an empty row under it, above the input or a question, and the foot stands last, at each height from 12 rows on."""
  def wrong(last, under):
    rows = [row.rstrip(" ▐") for row in w.text().split("\n")]
    at = [n for n, row in enumerate(rows) if last in row]
    if len(at) != 1: return f"the last row of the talk stands there {len(at)} times"
    if rows[at[0] + 1].strip(" ▀"): return "the last row of the talk is not clear"
    if not re.search(under, [row for row in rows if row.strip()][-1]): return "the foot does not stand last"
  def whole(high, last, under):
    w.resize(100, high); late = time.monotonic() + 15  # a frame can come in two halves, and what he sees is where it comes to rest
    while why := wrong(last, under): w.read(0.2); assert time.monotonic() < late, f"at {high} rows {why}:\n" + w.text()
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("The row 59 is dry"); w.until("(?m)^ +Done")
  for high in (*range(12, 25), 28, 32, 36, 40): whole(high, "The row 59 is dry", "commands")
  w.type("again\r"); w.until("Is it dry")
  for high in range(24, 41, 4): whole(high, "await ask", "Waiting for your answer")
