WORDS = """await bash("echo one")
say("Begun.")
---
for n in range(30): say(f"Row {n} of the talk.")
---
got = await choose("Which color?", {"Red": [72, "warm"], "Blue": [71, "cold"], "Green": [70, "calm"]})
say(f"I take {got}.")"""
PLANT = '@wrap("room")\ndef _(below): return column(below, *[""] * 9)\n'

def settles(w):
  """What he answered stands right above the input, and so does the talk once he closed a search: no empty rows wait there for the next word. A name that nobody has says so while he types it, and an opened program says whose words made it, with no name from the inside."""
  def under(said):
    """The empty rows between the last words of the talk and the input."""
    rows = w.text().split("\n"); foot = next(n for n in range(len(rows) - 1, 0, -1) if "Message main" in rows[n])
    last = next(n for n in range(foot - 1, 0, -1) if rows[n].strip(" ┃▐") and "●" not in rows[n]); assert foot - last < 5, f"{foot - last - 1} rows stand empty {said}:\n{w.text()}"
  w.resize(66, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +Begun"); w.rest(1); w.press(*w.find("▸ Ran")); w.until(r'(?m)Asked by \w+ "go" *$')
  w.type("rows\r"); w.until("(?m)^ +Row 29"); w.rest(1)
  w.type("which\r"); w.until("weight 72|warm"); w.rest(1.5); w.type("\r"); w.until("(?m)^ +I take Red"); w.until("Message main"); w.rest(2); under("after an answer")
  w.type("\x06"); w.until("Find in this session"); w.type("trombone"); w.until("no match for “trombone”"); w.type("\x1b"); w.until("Message main"); w.rest(1); under("after a search")
  w.type("$zzq"); w.until("no match for “zzq”"); w.type("\x15"); w.until(r"(?s)\A(?!.*no match for)")
