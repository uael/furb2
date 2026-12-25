def unsent(s):
  """A reply that failed before any model was asked counted as read: the first message of a person reached no model, though each later request was answered."""
  row, words = lambda path: int(path.parent.name[5:]), s.folder / "h/kits/scripted/words"
  def last(agent="main"): return max((s.place / agent / "jobs").glob("reply*[0-9]/ask.json"), key=row, default=None)
  def holds(when, *said_, agent="main"):
    """What the program of the last request got is all that the log holds up to there, and each word of the person stands in it once."""
    path, got = s.until("what the last request holds", 30, lambda: (at := last(agent)) and at.exists() and [(at, json.loads(at.read_text())["history"])])[0]
    past = []
    asks = s.rows("select row, said from entry where kind = 'reply' and cause > 0 order by row", agent)
    for at, (_, _, _, same, new) in ((at, json.loads(said)) for at, said in asks if at <= row(path)): past = past[:same] + new
    law(got == past, when, "the model is asked with", len(got), "of", len(past), "turns:", str(got)[:300])
    law(all(sum(text == word for _, text in got) == 1 for word in said_), when, "it is asked with", str([text[:40] for _, text in got]))
  def idle(): return not any(name.startswith("reply") for _, name in s.calls())
  def on(yes): s.gives(f"/config kits.scripted.on {'true' if yes else 'false'}")
  def says(text, sent=True):
    was = last(); s.send({"key": text, "to": "main", "say": text})
    s.until(f"the end of a reply to {text}", 30, lambda: text in str(s.said("reply")) and idle() and (last() != was) == sent)
  def fails(text): on(False); says(text, False)
  fails("word one"); on(True); says("word two")
  holds("after a kit came that answers,", "word one", "word two")
  fails("word three"); s.gives("/forget keep=[] in short"); on(True); says("word four")
  holds("after the past was cut meanwhile,", "word one", "word three", "word four")
  fails("word five"); s.again(); on(True); says("word six")
  holds("after a kill of furb meanwhile,", "word five", "word six")
  fails("word seven"); on(True); s.answer(s.ask("copy", "answer(await fork('twin'))")); s.answer(s.ask("twin", "pass", to="twin"), "twin") if words.write_text("answer(1)") else None
  holds("a copy that began meanwhile:", "word one", "word seven", agent="twin")
  words.write_text("pass"); s.until("the end of what main still says to the words before", 30, idle)  # else that reply gets the next words, and nobody stops it
  s.rest()  # a reply that still runs would take these words too, and the stop would name the other one
  words.write_text("await asyncio.sleep(0)\n\fpass"); was = last(); s.send({"key": "e", "to": "main", "say": "word eight"})
  s.until("a request", 30, lambda: last() != was); s.send({"key": "stop", "to": "main", "stop": last().parent.name}); s.until("its end", 30, idle)
  words.write_text("pass"); says("word nine")
  holds("after a reply was stopped,", "word eight", "word nine")
