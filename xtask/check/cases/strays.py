from breaks import checkpoint

def strays(s):
  """An agent came to the moment to which it went back, and failed there. It was again where it had been, and waited for ever for the commands that it had stopped on the way."""
  s.answer(s.ask("first", "@on('back')\ndef spins(*_):\n  while True: pass\nanswer(1)")); s.rest()
  checkpoint(s)  # so many events lie before the moment that its memory would be kept as it opens
  s.answer(to := s.ask("second", "answer(2)")); s.rest()
  work = s.ask("work", "try: got = await bash('echo $$ > held; sleep 600')\nexcept Refused as why: got = str(why)\nanswer(str(got))")
  s.until("command", 20, lambda: s.file("held"))
  got = s.answer(s.ask("goes", f"try: await rewind({to!r}, 'the note', files=False)\nexcept Refused as why: answer(str(why))"), most=60)
  law("computed too long" in str(got), "the way back said", got)
  s.dies("held")
  law((got := s.answer(work)) == "it was stopped for a way back that failed", "who waited for the command heard", got)
