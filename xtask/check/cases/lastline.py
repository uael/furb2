def lastline(s):
  """Who handed many lines over and closed at once lost the last ones: the first receipt that found his end closed threw away what he had written and nobody had read yet."""
  import socket
  for n in range(6):
    link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket"))
    link.sendall("".join(json.dumps({"key": f"line{n}x{one}z", "to": "main", "stop": "none", "pad": "x" * 2000}) + "\n" for one in range(400)).encode()); link.close()
  came = lambda: s.rows("select count(*) from log where key like '%line%z'")[0][0]
  try: s.until("each line", 40, lambda: came() == 2400)
  finally: law(came() == 2400, "of 2400 lines of six who closed at once came", came())
