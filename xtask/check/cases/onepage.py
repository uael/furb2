def onepage(s):
  """The first page of a window went out in parts of 8 KB, each in a round of the loop, so a busy session showed nothing for 13 s."""
  import array, fcntl, socket, termios
  s.answer(s.ask("a", "for n in range(20): say(str(n) * 20000)\nanswer(1)")); s.rest()
  link, there = socket.socket(socket.AF_UNIX), array.array("i", [0]); link.connect(str(s.place / "socket"))
  def waits(): fcntl.ioctl(link, termios.FIONREAD, there); return there[0] > 100_000
  try:
    link.sendall(b'{"window": true, "view": "main", "most": 300}\n')
    s.until("a page that is there before anybody reads", 20, waits)
  except TimeoutError: law(False, "of the first page only", there[0], "bytes went out at once")
  finally: link.close()
