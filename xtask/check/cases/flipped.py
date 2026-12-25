def flipped(s):
  """One changed byte in the saved memory of an agent gave a wrong answer with no fault, and the session then stood still, since its past gave another one.
  To find it each wake read all of the memory, 250 MB/s of the disk for 60 agents. Now only the first wake after a start of the machine does."""
  from breaks import checkpoint
  s.answer(s.ask("a", "order = '-'.join(['SHIP', str(93825)])\nanswer(True)")); s.rest(); checkpoint(s)
  pages = s.place / "main/pages"; s.until("its memory is on the disk", 30, lambda: pages.exists() and b"SHIP-93825" in pages.read_bytes())
  marks = s.place / "main/prints"; was = marks.stat().st_mtime_ns
  s.again(); s.answer(s.ask("wake", "answer(1)")); s.rest(); law(marks.stat().st_mtime_ns == was, "a wake reads the whole memory again, though the machine did not start since its save")
  s.end(); os.utime(marks, (10**9, 10**9)); pages.write_bytes(pages.read_bytes().replace(b"SHIP-93825", b"SHIP-93824")); s.begin_again()
  law((got := s.answer(s.ask("b", "answer(order)"))) == "SHIP-93825", "from the damaged memory it answers", got)
  s.rest(); s.again(); law((got := s.answer(s.ask("c", "answer(order)"))) == "SHIP-93825", "one start later it answers", got)
  law(marks.stat().st_mtime > 10**9, "nobody read the whole memory after a start of the machine")
