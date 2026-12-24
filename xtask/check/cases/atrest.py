def atrest(s):
  """A session with nothing to do kept its process for ever: eleven of them stood on one machine, the oldest for fourteen hours. Now it ends by itself, and
  the next word finds all as it was. One that something still needs stays: a window, a command, a timer, a question to a person."""
  import socket, subprocess
  s.end(); (s.folder / "h/furb.toml").open("a").write("\nclose = 0\n"); s.begin()
  def ends():
    """Whether the process ends by itself, with no fault."""
    try: return s.daemon.wait(30) == 0
    except subprocess.TimeoutExpired: return False
  def stays(what):
    time.sleep(12)
    law(s.daemon.poll() is None, f"the process ended though {what}", s.told())
  link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.sendall(b'{"who": "eve"}\n{"entries": {}, "window": true}\n')
  stays("a window looks on"); link.close()
  first = s.ask("first", "kept = 41", "answer(kept)"); law(s.answer(first) == 41, "the first ask gives", s.said("answer"))
  law(ends(), "nothing runs and nobody looks, and the process still stands after 30 s", s.calls())
  s.begin_again()
  law(s.answer(s.ask("second", "answer(kept + 1)")) == 42, "after its return the agent gives", s.said("answer"))
  runs = s.ask("runs", "answer(str(await bash('sleep 14; echo a red door | tr a-z A-Z')))")
  stays("a command runs"); law("A RED DOOR" in s.answer(runs, most=60), "the command gave", s.said("answer"))
