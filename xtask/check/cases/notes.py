def notes(s):
  """A note between two steps, in words alone, was taken for the answer of an ask, and the work of hours ended with it."""
  said = s.folder / "h/kits/scripted/words"
  said.write_text("The port is 8080.")
  def asks(text): return "ask" + str(s.send({"key": text, "to": "main", "ask": text, "answer_type": "str"})[0]["row"])
  law(s.answer(asks("which port?")) == "The port is 8080.", "a question that is answered in words alone gives", s.said("answer"))
  s.rest(); s.again()
  said.write_text("print('one')\n---\nprint('two')\n---\nNow the rich states: running, opened, narrow, stopped.\n---\nanswer('all is done')")
  law(s.answer(asks("do the work")) == "all is done", "after a program, words alone end the ask with", s.said("answer"))
  read = " ".join(text for _, text in s.said("reply")[-1][-1])
  law("answer(value) ends your" + " ask" in read, "after its note the agent reads", read[-600:])
