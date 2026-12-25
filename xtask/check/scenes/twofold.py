import os, signal, struct

def hung(w):
  """Holds the program of the session still, and gives the function that lets it go on."""
  [one] = struct.unpack("<I", (w.session() / "lock").read_bytes()[:4]); os.kill(one, signal.SIGSTOP)
  def goes(how=signal.SIGCONT):
    try: os.kill(one, how)
    except ProcessLookupError: pass  # Linux ends one that stands still once the terminal of the window that began it goes
  return goes
WORDS = 'say("heard")'
PLANT = '@on("open")\ndef _(*_):\n  for one in "sent", "draft": state(one).clear() if one == "sent" else setattr(state(one), "text", "")\n'
BARE = True  # the kit shortcuts brings a draft from the session too: this is what the window keeps by itself

def twofold(w):
  """Two windows of one person each keep their draft and what they sent while the session hung, also when all of it is killed at once."""
  two = type(w)(w.base); w.until("to main +script"); two.until("to main +script"); goes = hung(w)
  try:
    for one, said, draft in (w, "first", "mine"), (two, "second", "yours"): one.type(f"@people {said}\r"); one.until(said + " "); one.type(draft); one.until("┃ " + draft); one.rest(1.2)
    w.kill(); two.kill(); goes(signal.SIGKILL)
    w.open(); w.until("to main +script"); two.open(); two.until("to main +script"); w.rest(2); two.rest(0.5)
    assert sorted(w.said()) == ["first", "second"], w.said()
    drafts = [draft for one in (w, two) for draft in ("mine", "yours") if "┃ " + draft in one.text()]
    assert sorted(drafts) == ["mine", "yours"], w.text() + two.text()
  finally: two.kill()
