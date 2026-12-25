def playsonce(s):
  """An agent with no saved memory played its whole past again for each step that was cut after it, up to four times: its memory had not gone to the disk."""
  held = s.ask("holds", """class Stuck(asyncio.Future):
  def cancel(self, msg=None): raise ValueError("it holds on")
await Stuck()""")
  s.until("a program that waits", 20, lambda: any(waits for waits, in s.rows("select waits from life") if "holds" in waits or json.loads(waits)))
  for n in range(8): s.answer(s.ask(f"work {n}", "x = sum(i * i for i in range(4_000_000)); red = 41\nanswer(1)"), most=90)
  last = lambda: s.rows("select max(row) from log")[0][0]
  s.end(); (pages := s.place / "main/pages").unlink(missing_ok=True); was = last(); s.begin_again()

  s.send({"key": "cuts", "to": "main", "stop": held})
  s.until("a step that was cut", 90, lambda: s.rows("select 1 from log where undone is not null"))
  law(pages.is_file(), "a step was cut after a play of the whole past, and no memory stands on the disk, so all of it plays again")
  row = int(pages.read_bytes()[:200].split(b"\n")[1].split()[0])
  law(row >= was, "the memory on the disk is of row", row, "and the play went to", was)
  law(s.answer(s.ask("kept", "answer(red + 1)"), most=60) == 42, "a name of before the start is gone")
