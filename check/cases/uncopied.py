def uncopied(s):
  """A write that a kill cut left its hidden copy in the folder of the person for ever."""
  hidden = lambda: [p.name for p in s.work.iterdir() if p.name[0] == "." and p.name != ".furb"]
  s.ask("a", "for n in range(200): await write('big', str(n) * 9_000_000)"); s.until("a hidden copy", 20, hidden); s.end()
  law(hidden(), "no copy stood there at the kill, so this proves nothing")
  s.begin_again(); s.send({"key": "k", "to": "main", "stop": s.said("ask", calls=False)[-1][1]}); s.until("a folder without it", 20, lambda: not hidden())
