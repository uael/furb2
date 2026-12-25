import socket
def mainless(s):
  """The first agent could never end: it was where people came in, so a session kept it for ever."""
  law(s.answer(s.ask("begin", "answer(await start_agent('kid'))"), most=40) == "kid", "no second agent began")
  s.gives("/config memory 0.3 place=session")
  s.rest()
  heard = lambda agent: [said[4] for said in s.said("message", agent, calls=False)]
  def went(key, words, **more):
    [got] = s.send({"key": key, "say": words, **more})
    law(got.get("agent") == "kid" and "kept" in got, words, "goes to", got)
  def opens(view):
    """The first agent as a window is told that opens on this view, and whose page it gets."""
    with socket.socket(socket.AF_UNIX) as link:
      link.settimeout(20); link.connect(str(s.place / "socket")); link.sendall(json.dumps({"window": True, "view": view, "most": 50}).encode() + b"\n")
      lines, got = link.makefile(), {}
      while "past" not in got: got |= json.loads(lines.readline())
      return got["first"], got["view"]

  # One that was only put away comes back by a word to it, and is the first one again.
  law(opens("main") == ("main", "main"), "a window on main opens as", opens("main"))
  law("kept" in (got := s.send({"key": "away", "to": "main", "end": "keep"})[0]), "the first agent is not put away:", got)
  went("meanwhile", "zero"); law(opens("main") == ("kid", "kid"), "once main was put away a window opens as", opens("main"))
  law((got := s.send({"key": "back", "to": "main", "say": "again"})[0]).get("agent") == "main", "a word to main goes to", got)
  law(opens("kid") == ("main", "kid"), "once main came back a window opens as", opens("kid")); s.rest()

  law("kept" in (got := s.send({"key": "gone", "to": "main", "end": "delete"})[0]), "the first agent does not go:", got)
  s.until("its folder is gone", 20, lambda: not (s.place / "main").is_dir())
  went("none", "one"); went("older", "two", to="main")
  for view in "main", "nobody": law(opens(view) == ("kid", "kid"), "with main deleted a window on", view, "opens as", opens(view))
  law("why" in (got := s.send({"key": "last", "to": "kid", "end": "delete"})[0]), "the last agent goes:", got)

  # What furb tells people reaches one that lives, and a start makes no new first agent and keeps the settings of the session.
  s.allow("bob", "speak"); s.until("the right of bob", 20, lambda: any("bob" in text for text in heard("kid")))
  s.again()
  went("after", "three"); went("older after", "four", to="main"); went("none", "one")
  law(not (s.place / "main").is_dir(), "a start made the first agent again")
  law([text for text in heard("kid") if " " not in text] == ["zero", "one", "two", "three", "four"], "kid heard", heard("kid"))
  law("0.3" in str(got := s.answer(s.ask("sees", "answer(str(await config('memory')))", to="kid"), "kid")), "the setting of the session is gone:", got)
