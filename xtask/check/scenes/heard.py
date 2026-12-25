WORDS = """q = choose("Where do the rows live?", {"SQLite": [82, "one file"], "Postgres": [71, "many writers"]})
say("I go on until you " + "answer.")
---
got = await choose("Which color?", {"Red": [82, "warm"], "Blue": [71, "cold"]})
await bash("sleep 60")"""
PLANT = '@on("line")\ndef _(*_):\n  for a in calls.values(): a.known["heard"] = 0.0\n'

def heard(w):
  """The row of a question that he answered says that the answer is queued while its agent is paused, and that the agent read it and goes on once it does."""
  w.resize(110, 44); w.until("to main +script"); w.type("go\r"); w.until("weight 82"); w.until("(?m)^ +I go on until")
  w.type("/pause\r"); w.until("paused"); w.rest(1.2); w.type("\t"); w.rest(0.3); w.type("\r"); w.until("rows live\\? +SQLite +queued")
  w.type("/wake\r"); w.until("Which color"); w.until("rows live\\? +SQLite"); assert "queued" not in w.text(), w.text()
  w.rest(1.2); w.type("\r"); w.until("sleep 60"); w.until("Red +(main read it and goes on|read)")
