def folders(s):
  """The window named the folder of a command that the agent had taken back, and went on so until its next command."""
  import socket
  def told():
    """The folder that who opens a window now reads of the agent."""
    link = socket.socket(socket.AF_UNIX); link.settimeout(20); link.connect(str(s.place / "socket"))
    with link, link.makefile("rw") as lines:
      lines.write(json.dumps({"window": True, "view": "main", "most": 10}) + "\n"); lines.flush()
      while not (got := json.loads(lines.readline()).get("agents", {}).get("main")): pass
      return got["folder"]
  (s.work / "a/b").mkdir(parents=True)
  s.answer(s.ask("one", "me.cwd = 'a'\nawait bash('true')\nanswer(1)")); s.rest()
  law(told() == "a", "after a command in a it says", told())
  s.answer(back := s.ask("two", "me.cwd = 'a/b'\nawait bash('true')\nanswer(2)")); s.rest()
  law(told() == "a/b", "after a command in a/b it says", told())
  s.send({"key": "back", "to": "main", "command": f"/rewind {back[3:]}"})
  s.until("going back", 30, lambda: s.said("back", calls=False)); s.rest()
  law(told() == "a", "after it went back it says", told())
  s.send({"key": "cd", "to": "main", "command": "/cd b"}); s.until("the folder of the command", 30, lambda: told() == "a/b"); s.rest(); s.again()
  law(told() == "a/b", "after a start it says", told())
