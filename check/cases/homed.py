def homed(s):
  """A window on another machine wrote the paths of a session with the whole home of its owner, since nobody told it where that is."""
  import json, socket
  with socket.socket(socket.AF_UNIX) as link:
    link.connect(str(s.place / "socket")); link.settimeout(60); link.sendall(b'{"entries": {}, "last": 0}\n')
    first = json.loads(link.makefile().readline())
  law(first.get("you") and first.get("home") == s.env["HOME"], "the first line of a client is", first)
