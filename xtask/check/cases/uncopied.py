def uncopied(s):
  """A write that a kill cut left its hidden copy in the folder of the person for ever."""
  import signal
  hidden = lambda: [p.name for p in s.work.iterdir() if p.name[0] == "." and p.name != ".furb"]
  def held():
    """The daemon stands still while the copy is there. On a quick disk the write was over between the look and the kill."""
    if not hidden(): return False
    s.daemon.send_signal(signal.SIGSTOP); time.sleep(0.05)
    return hidden() or s.daemon.send_signal(signal.SIGCONT)
  s.ask("a", "for n in range(200): await write('big', f'{n:03}' * 1_300_000)"); s.until("a hidden copy", 20, held); s.end()  # over 4 MB the second write is refused
  law(hidden(), "no copy stood there at the kill, so this proves nothing")
  s.begin_again(); s.send({"key": "k", "to": "main", "stop": s.said("ask", calls=False)[-1][1]}); s.until("a folder without it", 20, lambda: not hidden())
