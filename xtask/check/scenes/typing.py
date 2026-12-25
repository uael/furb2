import time
WORDS = 'say("Noted.")'
PLANT = '@on("open")\ndef _(*_): state("draft").text = ""\n'
BARE = True  # the kit shortcuts brings a draft from the session too: this is what the window keeps by itself

def typing(w):
  """What a person typed stands in the input after a kill, all but the last moment: a kill comes at any time, also between two words."""
  w.until("to main +script"); said, first = "", w.screen.cursor.x
  for word in "the ", "quick ", "brown ", "fox ", "jumps":
    for key in word: said += key; w.type(key); w.rest(0.07)
    for _ in range(200):  # a slow machine takes a key late, and the moment begins once it stands there
      if w.screen.cursor.x >= first + len(said): break
      w.rest(0.05)
    else: raise AssertionError(f"{said!r} is not in the input:\n{w.brief()}")
    late = time.monotonic() + 5
    while not any(f'{said}"'.encode() in one.read_bytes() for one in w.session().glob("window.*.json")): assert time.monotonic() < late, f"{said!r} is not kept"; w.rest(0.05)
    w.kill(); w.open(); w.until("to main +script"); w.until("┃ " + said.rstrip())  # the page of before stands until the first one of this window
