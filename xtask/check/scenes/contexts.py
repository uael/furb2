import re, time
WORDS = """
said = [t for w, t in history if w[0] == "@"]
if said[-1] == "shrink":
  forget([], "The sum was counted once.")
  say("It is short now.")
else: say("The sum is right now.")
"""
PLANT = '@wrap("part")\ndef _(below, i): return text("")\n'

def contexts(w):
  """A press on a part of the context opens it in the place of the talk, an earlier context opens too, and esc leads back to the talk with the draft whole."""
  w.resize(140, 50); w.until("Describe a task|Message main"); w.type("go\r"); w.until("The sum is right now"); w.type("shrink\r"); w.until("It is short now"); w.type("half a draft")
  w.press(*w.find("Context +▸")); w.until("(?s)Earlier contexts.*Everything.*Instructions.*Engine.*Talk"); w.rest(0.5); w.press(*w.find("■ Instructions")); w.until("How to work in furb"); w.until("Your reply is one")
  assert "The sum is right now" not in w.text(), "the talk stands there still:\n" + w.text()
  w.type("\x1b"); w.until("The sum is right now"); assert "half a draft" in w.text(), "the draft is gone:\n" + w.text()
  w.press(*w.find("Earlier contexts")); w.until("until \\d\\d:\\d\\d"); w.press(*w.find("until \\d\\d:\\d\\d")); w.until("before \\d\\d:\\d\\d"); w.until("(?m)^ *■ "); w.type("\x1b[1;5F"); w.until("(?m)^ *■ Program")
  w.type("\x1b"); w.until("It is short now"); assert "half a draft" in w.text(), "the draft is gone:\n" + w.text()
  # over a narrow window stands the very column of a wide one, row for row
  column = lambda wide: [re.sub(r"\d", "0", row.ljust(wide)[wide - 34:]).rstrip() for row in w.text().split("\n")]
  w.resize(112, 45); w.until("■ Engine"); w.rest(1); beside = column(112)
  w.resize(60, 45); w.rest(0.5); assert "■ Engine" not in w.text(), "the column stands there with nobody asking:\n" + w.text()
  w.type("\x1bOS"); w.until("■ Engine"); late = time.monotonic() + 20
  while (over := column(60)) != beside and time.monotonic() < late: w.rest(0.5)
  assert over == beside, "\n".join(f"{a:36}|{b}" for a, b in zip(beside, over) if a != b)
  w.shown("contexts_narrow"); w.press(*w.find("Context +▾")); w.until("Context +▸"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Context +▸)")
