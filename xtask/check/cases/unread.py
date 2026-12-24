def unread(s):
  """What a person sent stood as `sending` for eleven minutes: a window that had not read 1 MB of what it was told was heard no more. What it says is taken at once, and what it asks to see comes once it reads."""
  import socket
  (s.work / "big.png").write_bytes(os.urandom(1 << 21))
  link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(60)
  say = lambda line: link.sendall(json.dumps(line).encode() + b"\n")
  say({"entries": {}, "window": True})
  for n in range(12): say({"look": f"look{n}", "bytes": "big.png"})
  say({"key": "late", "to": "main", "say": "are you there"})
  s.until("the words of who has read nothing", 60, lambda: s.rows("select count(*) from log where said like '%are you there%'")[0][0])
  seen = set()
  for line in link.makefile("r"):
    said = json.loads(line)
    if "bytes" in said: seen.add(said["seen"]); law(len(said["bytes"].get("data", "")) > 1 << 21, "a picture came as", str(said)[:200])
    if len(seen) == 12: break
  law(len(seen) == 12, "of 12 pictures came", sorted(seen))
  link.close()
