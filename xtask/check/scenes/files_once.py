WORDS = """
said = [t for w, t in history if w[0] == "@"]
if said[-1] == "go":
  await bash("seq 40 > notes.txt; echo one > other.txt")
  notes = await read("notes.txt", span(1, 9))
  await read("notes.txt", span(20, 30))
  await bash("wc -l notes.txt", show=span())
  await write(notes.edit(3, 3, "three, in words"))
  await read("other.txt", span())
  say("Both are read now.")
else: say("There is nothing more to read.")
"""
PLANT = '@wrap("part")\ndef _(below, i): return column(text((i.key, "")), below)\n'

def files_once(w):
  """In the context a file that was read twice and changed once is one row, and a press on it shows each version, also where a program printed them between other things."""
  w.resize(140, 50); w.until("Describe a task|Message main"); w.type("go\r"); w.until("Both are read now"); w.until("Done"); w.type("on\r"); w.until("There is nothing more to read")
  w.press(*w.find("Context +▸")); w.until("■ Everything"); w.rest(1); w.press(*w.find("■ Everything")); w.until("Everything of main"); w.until("■ Files"); w.rest(0.5); w.press(*w.find("■ Files"))
  w.until("■ notes.txt +3 times"); w.until("■ other.txt"); w.rest(0.5); w.shown("files")
  page = [row for row in w.text().split("\n") if "■" in row[:12]]
  assert sum("notes.txt" in row for row in page) == 1, "a file stands there more than once:\n" + w.text()
  assert "part main" not in w.text(), "a row stands there that is no file:\n" + w.text()
  assert "of furb failed" not in w.text(), "a file that was drawn whole before broke its row:\n" + w.text()
  w.press(*w.find("■ notes.txt")); w.until("(?s)■ notes.txt +read +\\d\\d:\\d\\d.*■ notes.txt +read.*■ notes.txt +changed.*Changed at 3"); w.rest(0.5); w.shown("versions")
  assert w.text().count("Next  ") == 1, "what comes next stands not once, behind the last version:\n" + w.text()
  assert "other.txt" not in w.text()[:w.text().find("Largest")] or "■ other.txt" not in w.text(), "the versions of another file stand there too:\n" + w.text()
  w.press(*w.find("■ Files")); w.until("■ other.txt"); w.rest(0.5)
  w.press(*w.find("■ Results")); w.until("■ Output of a program"); w.rest(0.5); assert "week=" not in w.text(), "what a kit runs for itself stands as read:\n" + w.text()
  w.type("\x1b"); w.until("There is nothing more to read")
