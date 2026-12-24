def yestwice(s):
  """A yes to what a folder brings counted once more when its line came again while the main agent computed, so it held for what came meanwhile."""
  import json, socket
  mine, yes = s.folder / "h/furb.toml", {"key": "yes", "to": "", "command": "/config trust all"}
  def heard(link):
    text = b""
    while b"\n" not in text or not (told := [line for line in text.split(b"\n")[:-1] if b'"yes"' in line]): text += link.recv(1 << 16) or law(False, "the link closed")
    return json.loads(told[0])
  s.answer(s.ask("one", "answer(1)"), most=60)
  first = mine.read_text()
  with socket.socket(socket.AF_UNIX) as link, socket.socket(socket.AF_UNIX) as again:
    for one in link, again: one.connect(str(s.place / "socket")); one.settimeout(60)
    for one in [{"key": f"busy{n}", "to": "main", "command": "/run sum(i * i for i in range(4_000_000))"} for n in range(4)] + [yes]: link.sendall(json.dumps(one).encode() + b"\n")
    s.until("yes", 60, lambda: "trust" in mine.read_text()); mine.write_text(first)
    kept = "select count(*) from entry where kind = 'message' and said like '%brings%, by @%'"
    law(s.rows(kept) == [(0,)], "the main agent had taken the yes already, so this proves nothing")
    again.sendall(json.dumps(yes).encode() + b"\n")
    law((one := heard(link)) == (two := heard(again)), "the first line heard", one, "and the second", two)
  law("trust" not in mine.read_text(), "the line that came again wrote the yes once more")
  law(s.rows(kept) == [(1,)], "the main agent read", s.rows(kept), "times of the yes")
