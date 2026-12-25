def lets(s):
  """A write that was told to stop while it waited for its turn changed the file later, when nothing named it as open any more."""
  import fcntl
  target = s.work / "p"; target.write_text("old")
  writes = lambda: s.rows("select state from call join entry on call.name = 'write' || entry.row where kind = 'write' and said like '%\"mine\"%'")  # a kit writes files of its own
  for n, killed in enumerate((False, True)):
    held = os.open(s.work, os.O_RDONLY); fcntl.flock(held, fcntl.LOCK_EX)
    try:
      id = s.ask(f"edit{n}", "await read('p'); await write('p', 'mine'); answer(1)")
      s.until("a planned write", 30, lambda: any(str(state).startswith("[") for state, in writes()))
      s.send({"key": f"stop{n}", "to": "main", "stop": id})
      law(s.answer(s.ask(f"next{n}", "answer(1)")) == 1 and writes(), "a stopped write still waits for its turn, and nothing names it")
      if killed: s.end(); s.begin_again()  # with the daemon its write is gone too, so the next one looks what stands there and closes it at once
    finally: os.close(held)
    s.until("the end of the write", 30, lambda: not writes())
    law(target.read_text() == "old", "after its stop", "and a kill" * killed, "it wrote", target.read_text())
