def goesout(s):
  """A session that nobody used held the open memory of its first agent for as long as it ran, 15 MB for a new one and 400 after a long day."""
  held = lambda: int(os.popen(f"ps -o rss= -p {s.daemon.pid}").read()) >> 10
  law(s.answer(s.ask("a", """x = bytearray(b'x' * (40 << 20))
async def rings():
  await asyncio.sleep(40)
  await bash('echo rang >> rang')
ringing = loop().create_task(rings())
answer(1)""")) == 1, "it does not begin")
  s.rest(); full = held()
  s.until("the memory of the first agent goes", 38, lambda: held() < full - 30)
  law(not s.file("rang"), "its timer rang before it went, so this proves nothing")
  s.until("a timer that comes due meanwhile", 60, lambda: s.file("rang"))
  s.until("it goes once more", 60, lambda: held() < full - 30)
  rows = lambda: s.rows("select row, kind, key from log order by row desc limit 1")[0]
  was = rows(); time.sleep(4)
  law((rows(), held() < full - 30) == (was, True), "it comes back by itself, from row", was, "to", rows(), "with", held(), "MB of", full)
  began = time.monotonic()
  law(s.answer(s.ask("b", "answer([len(x) >> 20, ringing.done()])")) == [40, True], "at the next word it lost its names:", s.said("answer"))
  law(time.monotonic() - began < 10 and s.file("rang").split() == ["rang"], "after", time.monotonic() - began, "s the timer rang", s.file("rang"))
