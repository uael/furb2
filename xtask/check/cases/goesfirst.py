def goesfirst(s):
  """With more work than cores the loop of a session got an eighth of one, so a window said for 43 s that it loads."""
  if os.uname().sysname != "Darwin": return
  turn = lambda told: int(told.splitlines()[1].split()[5].rstrip("T"))
  look = lambda: turn(os.popen(f"ps -M -p {s.daemon.pid}").read())
  s.until("the turn of the daemon before that of other work", 10, lambda: look() >= 37)
  told = s.answer(s.ask("a", "answer(str(await bash('ps -M -p $$')))"))
  law(turn(told) <= 31, "a command of an agent goes before the work of others, by", told)
