def crowded(s):
  """With more commands at work than the daemon had threads it heard nobody any more, and no stop, until one of them ended."""
  hold = s.work / "hold"
  os.mkfifo(hold)
  many = s.ask("many", "answer(len(await asyncio.gather(*[bash('read -r x < hold; true') for _ in range(300)])))")
  s.until("start of each command", 120, lambda: sum((job / "claim").exists() for job in s.jobs.glob("bash*")) >= 300)
  law(s.answer(s.ask("one", "answer((await bash('echo on')).strip())"), most=60) == "on", "another command gave", s.said("answer"))
  def goes():
    try: os.close(os.open(hold, os.O_WRONLY | os.O_NONBLOCK))
    except OSError: pass  # nobody waits at this moment
    return [said for said in s.said("answer") if said[2] == many]
  law(s.until("end of all", 120, goes)[0][3] == 300, "of the 300 there ended", s.said("answer"))
