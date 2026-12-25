def spoken(s):
  """A person asked an agent while many others worked. What it looked at first was there after a second, but the agent stood behind all others for its place: 19 to 32 s in a session of 315 agents."""
  busy, slow = [f"busy{n}" for n in range(14)], [f"slow{n}" for n in range(10)]
  s.send(*[{"key": name, "to": name, "begin": {"model": "", "given": {"bare": True}}} for name in [*busy, *slow]])
  for name in busy: s.ask(f"work of {name}", "while True: say('on'); await asyncio.sleep(0.1)", to=name)
  s.until("work of each", 60, lambda: all(s.rows("select 1 from entry where kind = 'say' limit 1", name) for name in busy))
  s.ask("for all", f"for one in {slow}: ask(str, 'look', one, [\"await bash('sleep 12')\\nanswer('so')\"])\nanswer(1)", to=busy[0])
  s.until("the look of each", 90, lambda: all(s.rows("select 1 from entry where kind = 'bash' and said like '%sleep 12%' limit 1", name) for name in slow))
  s.ask("a person", "await bash('sleep 12')\nanswer('me')")
  answered = lambda name: next((at for at, in s.rows("select at from entry where kind = 'answer' order by row desc limit 1", name)), None)
  s.until("each answer", 120, lambda: all(answered(name) for name in ["main", *slow]))
  before = [name for name in slow if answered(name) < answered("main")]
  law(len(before) < 7, "a person waits until", len(before), "of", len(slow), "agents have their place, which nobody asked")
