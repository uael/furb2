def starves(s):
  """An agent that waited for a command never went on while many others worked: none of them was idle for half a second, so none gave its place away."""
  names = [f"busy{i}" for i in range(16)]
  s.send(*[{"key": name, "to": name, "begin": {"model": "", "given": {"bare": True}}} for name in [*names, "waits"]])
  for name in names: s.ask(f"work of {name}", "while True: say('on'); await asyncio.sleep(0.1)", to=name)
  s.until("work of each", 60, lambda: all(s.rows("select 1 from entry where kind = 'say' limit 1", name) for name in names))
  s.ask("goes on", "await bash('sleep 12')\nanswer('so')", to="waits")
  s.until("the answer of the one that waited for its commands", 60, lambda: s.rows("select 1 from entry where kind = 'answer' limit 1", "waits"))
