def dead_door(s):
  """At a kill a command that was just being born held the door of the dead daemon, so a client was let in there, and its link closed with no word."""
  import socket, subprocess, threading
  s.end()
  (s.place / "socket").unlink()
  held = socket.socket(socket.AF_UNIX); held.bind(str(s.place / "socket")); held.listen()
  asked = subprocess.Popen([s.program, "say", "from a terminal"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  link, _ = held.accept()
  def opens():
    s.start(); s.until("a new door", 60, s.open)
    held.close(); link.close()
  threading.Timer(0.5, opens).start()
  law("kept" in s.send({"key": "door", "to": "main", "say": "from a client"})[0], "the client is not heard")
  out = asked.communicate(timeout=60)[0]
  told = str(s.rows("select said from entry where kind = 'message'"))
  law(not asked.returncode and told.count("from a client") == told.count("from a terminal") == 1, "furb say ends with", asked.returncode, out, "and the log has", told[-600:])
