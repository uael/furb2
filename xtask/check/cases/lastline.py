def lastline(s):
  """Who handed many lines over and closed at once lost the last one: the first receipt that found his end closed threw away what he had written and nobody had read yet. Lines that the log knows already get their receipt in the same moment, so the end is met while the last line is unread."""
  import socket
  def hands(*keys, stays=None):
    link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket"))
    link.sendall("".join(json.dumps({"key": key, "to": "main", "stop": "none"}) + "\n" for key in keys).encode())
    if stays: s.until("each line of a link that stays", 60, stays)
    link.close()
  has = lambda part: s.rows(f"select count(*) from log where key like '%{part}'")[0][0]
  known = [f"w{n}known" for n in range(400)]
  hands(*known, stays=lambda: has("known") == 400)
  for n in range(6): hands(*known, f"last{n}unread")
  try: s.until("the last lines", 30, lambda: has("unread") == 6)
  finally: law(has("unread") == 6, "of the last lines of six who closed at once came", has("unread"))
