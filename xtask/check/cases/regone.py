def regone(s):
  """The name of the first agent led to the eldest once it was deleted, also where a line meant that agent alone: a delete that came again took a second agent with its files."""
  for name in "kid", "next", "third": s.send({"key": name, "to": name, "begin": {"model": "", "given": {}}})
  live = lambda: sorted(p.parent.name for p in s.place.glob("*/log") if not s.rows("select ended from life", p.parent.name)[0][0])
  def stands():
    file = s.place / "stands"
    return [one["born"] for one in json.loads(file.read_text())["agents"]] if file.exists() else []
  s.until("four agents", 30, lambda: len(live()) == 4); s.until("four in the list", 30, lambda: len(stands()) == 4)
  s.send({"key": "away", "to": "main", "end": "keep"})
  s.until("the first agent out of the list", 20, lambda: "main" not in stands())

  # A kill inside the delete: its folder is aside, and no file stands in its place yet.
  s.end(); (s.place / ".gone").mkdir(exist_ok=True); (s.place / "main").rename(s.place / ".gone/main"); s.begin_again()
  law(live() == ["kid", "next", "third"] and not (s.place / "main").is_dir(), "after a kill inside a delete live", live())

  gone = {"key": "gone", "to": "main", "end": "delete"}
  for _ in range(2): law((got := s.send(gone)[0]).get("agent") == "main", "a delete that comes again says", got)
  law("why" in (got := s.send({"key": "name", "to": "main", "rename": "other"})[0]), "a new name for one that is gone:", got)
  law("why" in (got := s.send({"key": "halt", "to": "main", "stop": "reply1"})[0]), "a stop for one that is gone:", got)
  law(live() == ["kid", "next", "third"], "after a delete that came again live", live())

  word = {"key": "again", "to": "main", "say": "hi"}; first = s.send(word)[0]; at = first["agent"]
  s.send({"key": "off", "to": at, "end": "keep"}); s.until("its end", 20, lambda: at not in live())
  law((got := s.send(word)[0]) == first, "a word that comes again stands at", got, "and first at", first)

  # Who asks for a page of one that is gone is told that there is none.
  import socket
  with socket.socket(socket.AF_UNIX) as link:
    link.settimeout(20); link.connect(str(s.place / "socket")); link.sendall(b'{"view": "main", "before": {"main": 10}, "most": 1}\n')
    lines, got = link.makefile(), {}
    while "past" not in got: got = json.loads(lines.readline())
  law(got["past"] == [] and got["before"] is None, "the past of one that is gone:", got)

  # Who read the first agent up to a row has read nothing of another one.
  with socket.socket(socket.AF_UNIX) as link:
    link.settimeout(20); link.connect(str(s.place / "socket")); link.sendall(b'{"entries": {"main": 99999}}\n{"view": "kid", "most": 1}\n')
    lines, rows = link.makefile(), None
    while rows is None:
      got = json.loads(lines.readline()); law("named" not in got, "one that is gone has a new name:", got); rows = got.get("rows") if "past" in got else None
  law(all(rows.get(name, 0) < 1000 for name in ("kid", "next", "third")), "the place in the log of one that is gone counts for another:", rows)
