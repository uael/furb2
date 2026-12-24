def undo(s):
  """An agent that took back a change of a Text that nobody had changed met a fault of furb, and one undo took back two changes."""
  (s.work / "f").write_text("one\n")
  got = s.answer(s.ask("a", """t = await read("f")
def tried(f):
  try: return str(f())
  except Exception as why: return f"{type(why).__name__}: {why}"
answer([tried(lambda: t.undo()), tried(lambda: t.replace("one", "two").undo()), tried(lambda: t.replace("one", "two").append("three").undo()),
  tried(lambda: t.replace("one", "two").append("three").undo().undo().undo())])"""))
  law(got == ["one\n", "one\n", "two\n", "one\n"], "undo of no change, of one, of the last of two, and of more than there are gives", got)
  got = s.answer(s.ask("b", """await write((await read("f")).replace("one", "three"))
try: await write((await read("f")).undo()); got = "written"
except Exception as why: got = f"{type(why).__name__}: {why}"
answer(got)"""))
  law((got, s.file("f")) == ("written", "three\n"), "a write of an undo of no change is", got, "and the file holds", s.file("f"))
