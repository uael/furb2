import pathlib, socket, subprocess, sys

def openlogs(s):
  """An agent that ended kept its log open for as long as the session ran: with 149 of them the six files of each took 35 MB of memory."""
  kids = ["one", "two", "three"]
  def held():
    """The agents whose log the daemon has open."""
    if sys.platform == "linux": paths = [os.readlink(one) for one in pathlib.Path(f"/proc/{s.daemon.pid}/fd").iterdir() if one.is_symlink()]
    else: paths = subprocess.run(["lsof", "-p", str(s.daemon.pid), "-Fn"], capture_output=True, text=True).stdout.splitlines()
    return sorted({one.split("/")[-2] for one in paths if one.split("/")[-1] in ("log", "log-wal", "log-shm") and s.place.name in one})
  def closed(when): s.until(f"{when} nobody but main has a log open", 20, lambda: held() == ["main"])
  still = lambda: s.until("main at rest", 60, lambda: not s.rows("select name from call"))  # rest() opens the log of each agent by itself
  opened = lambda: [(s.place / kid / "log-shm").stat().st_mtime_ns for kid in kids]  # SQLite begins this file anew at each first open
  for kid in kids:
    s.send({"key": kid, "to": kid, "begin": {"model": "", "given": {}}})
    s.answer(s.ask(f"of {kid}", f"animal = 'walrus of {kid}'\nsay('I am {kid}')\nanswer(1)", to=kid), kid, most=40)
  s.rest(); law(held() == sorted(["main", *kids]), "this sees no log that is open, but", held())
  word = lambda: s.send({"key": "word", "say": "who hears this"})[0]
  law("kept" in s.send({"key": "choice", "to": "one", "choose": True})[0] and (first := word()).get("agent") == "one", "a word to nobody goes not to who was chosen"); s.rest()
  for kid in kids: law("kept" in (got := s.send({"key": f"end {kid}", "to": kid, "end": "keep"})[0]), "it does not end:", got)
  s.rest(); closed("once they ended")
  was = opened(); s.again(); still(); closed("after a start")
  law(opened() == was, "a start opened the logs of", [kid for kid, old, new in zip(kids, was, opened()) if old != new], "that ended before it")
  # What a window reads as it opens is the end of the talk, and the list of all agents: that opens none of them.
  law(s.answer(s.ask("main", "say('the last word')\nanswer([m['name'] for m in await agents()])")) == ["main"], "who lives:", s.said("answer")); s.rest()
  was = opened()
  def window(line, until):
    with socket.socket(socket.AF_UNIX) as link:
      link.connect(str(s.place / "socket")); link.settimeout(60); link.sendall(json.dumps(line).encode() + b"\n")
      for got in link.makefile("r"):
        if until in (got := json.loads(got)): return got
  law(window({"window": True, "view": "main", "most": 1}, "past")["before"], "a window reads no last row")
  s.send({"key": "named", "to": "main", "say": "@main are you there"})
  law((got := s.send({"key": "new", "say": "and who hears this"})[0]).get("agent") == "main", "a new word to nobody gets", got); still()
  law(opened() == was, "a window that opened, a word to main and one to nobody opened the logs of", [kid for kid, old, new in zip(kids, was, opened()) if old != new])
  # All that each of them said is still read, and its log closes after that.
  past = window({"view": "main", "before": None, "most": 4000}, "past")
  law({one["agent"] for one in past["past"] if one["said"][0] == "say"} == {"main", *kids} and past["before"] is None, "the past of all shows", past)
  law("walrus of two" in s.answer(s.ask("reads", "answer(str(await read('agent://two')))")), "what one of them did is lost"); still()
  law(opened() != was, "a read opened no log, so this proves nothing"); closed("after a read")
  old = {kid: (s.place / kid / "begins1.json").read_bytes() for kid in kids}
  law((got := word()) == first, "a word to nobody that comes again after a kill, once its agent ended, gets", got, "and not", first); still(); closed("after that word")
  # A word of a person opens one again with all that it knew, for good.
  s.send({"key": "back", "to": "two", "say": "are you there"})
  law(s.answer(s.ask("knows", "answer(animal)", to="two"), "two", most=40) == "walrus of two", "it came back without its past"); s.rest()
  law(held() == ["main", "two"], "of one that lives again and two that ended these are open:", held())
  s.end(); (s.place / "two/begins1.json").write_bytes(old["two"]); s.begin_again()  # it still says that this one ended
  law(s.answer(s.ask("still", "answer(animal)", to="two"), "two", most=40) == "walrus of two", "after a kill it lost its past, or an old file beside its log was believed")
