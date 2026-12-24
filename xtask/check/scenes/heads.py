WORDS = """x = await read("a.txt")
y = "a brief that is written in one long string, so its end stands far behind the edge of a window that is as narrow as a phone"
z = await bash("sleep 9; echo over")
say("It is done")"""
PLANT = '@wrap("program")\ndef _(below, i): return text("a program")\n'

def heads(w):
  """The head of a program that runs says first what goes on now, and a line that made no call says what it holds under the pointer."""
  (w.room / "a.txt").write_text("one\n"); w.resize(66, 45); w.until("Describe a task, or ask anything"); w.type("go\r")
  w.until(r"(?m)^ +Running 1 command, read a\.txt"); w.rest(0.5)
  w.point(*w.find("a brief that")); w.until("click to show all of the line"); assert "failed" not in w.text(), w.text()
  w.until("(?m)^ +It is done")
