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
  w.press(*w.find("Context +▸")); w.until("(?s)Earlier contexts.*Everything.*Instructions.*Engine.*Summary.*▾ Turns.*Said.*Results"); w.rest(0.5); w.press(*w.find("■ Instructions")); w.until("How to work in furb"); w.until("Your reply is one")
  assert "The sum is right now" not in w.text(), "the talk stands there still:\n" + w.text()
  w.type("\x1b"); w.until("The sum is right now"); assert "half a draft" in w.text(), "the draft is gone:\n" + w.text()
  w.press(*w.find("Earlier contexts")); w.until("until \\d\\d:\\d\\d"); w.press(*w.find("until \\d\\d:\\d\\d")); w.until("before \\d\\d:\\d\\d"); w.until("(?m)^ *■ "); w.type("\x1b[1;5F"); w.until("(?m)^ *■ Program")
  w.type("\x1b"); w.until("It is short now"); assert "half a draft" in w.text(), "the draft is gone:\n" + w.text()
