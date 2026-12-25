def flipped(s):
  """One changed byte in the saved memory of an agent gave a wrong answer with no fault, and the session then stood still, since its past gave another one.
  Each wake reads that memory whole on a thread of its own, so it finds what the disk changed."""
  from breaks import checkpoint
  s.answer(s.ask("a", "order = '-'.join(['SHIP', str(93825)])\nanswer(True)")); s.rest(); checkpoint(s)
  pages = s.place / "main/pages"; s.until("its memory is on the disk", 30, lambda: pages.exists() and b"SHIP-93825" in pages.read_bytes())
  s.end(); pages.write_bytes(pages.read_bytes().replace(b"SHIP-93825", b"SHIP-93824")); s.begin_again()
  law((got := s.answer(s.ask("b", "answer(order)"))) == "SHIP-93825", "from the damaged memory it answers", got)
  s.rest(); s.again(); law((got := s.answer(s.ask("c", "answer(order)"))) == "SHIP-93825", "one start later it answers", got)
