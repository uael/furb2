def selfsaid(s):
  """An agent that spoke to itself beside its way back stood still for ever, and heard no person any more."""
  first = s.ask("first", "answer(1)"); s.answer(first)
  s.ask("goes", f"hooks['call'].append(lambda kind, *words: kind == 'back' and talk('main', say='to me') and None)\nawait rewind({first!r}, 'the note', files=False)")  # in one step with the way back, for that looks at the files first
  s.until("the way back", 20, lambda: s.said("back", calls=False))
  law(s.answer(s.ask("after", "answer(in_history('back'))")) is True, "it does not know that it came back")
  law(any("to me" in str(said) for said, in s.rows("select said from entry where kind = 'talk'")), "it said nothing beside its way back")
  law(not s.said("message", calls=False), "it hears after its way back what it said to itself before", s.said("message", calls=False))
