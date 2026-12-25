def coldpast(s):
  """A window asked for the past of its agents, and until the disk gave it, up to 2.5 s, no key and no message of anybody was taken."""
  import socket
  s.send({"key": "gone", "to": "gone", "begin": {"model": "", "given": {}}})
  s.answer(s.ask("before", "say('one'); answer(1)", to="gone"), "gone")
  s.send({"key": "end", "to": "gone", "end": "keep"})
  s.until("the end of an agent, whose log closes", 20, lambda: (s.place / "gone/begins1.json").exists())
  s.rest()
  # Who opens it waits for a writer, as for a disk that gives nothing.
  log = s.place / "gone/log"
  log.rename(log.with_name("kept")); os.mkfifo(log)
  link, got = socket.socket(socket.AF_UNIX), b""
  link.settimeout(20); link.connect(str(s.place / "socket"))
  for line in {"window": True, "view": "main", "most": 1000}, {"key": "word", "to": "main", "say": "hi"}: link.sendall((json.dumps(line) + "\n").encode())
  try:
    while b'"kept":"word"' not in got: got += link.recv(1 << 20)
  except TimeoutError: law(False, "while its past is read, a window that says a word hears", got[-300:])
  law(b'"past":' not in got, "the past came from a log that gives nothing, so this proves nothing")
  link.close()
  law(s.answer(s.ask("beside", "answer(2)"), most=10) == 2, "an agent does not answer while a past is read")
  def waits():
    try: os.close(os.open(log, os.O_WRONLY | os.O_NONBLOCK)); return True
    except OSError: return False
  s.until("who reads that past", 20, waits)
  log.unlink(); log.with_name("kept").rename(log)
