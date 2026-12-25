WORDS = 'say("heard")'
PLANT = '@on("note")\ndef raw(said): notices.clear()\n'

def fulldisk(w):
  """While the disk refuses what he writes, nothing that he asks for takes the window from him, and one that must end leaves his words in the terminal. A key that went elsewhere threw the draft away."""
  import os, signal, sys, time
  w.until("to main +script"); w.type("first"); w.until("┃ +first")
  late = time.monotonic() + sys.modules["__main__"].LAST
  while not (those := [*w.session().glob("window.*.json")]): assert time.monotonic() < late, "no draft reached the disk"; w.rest(0.1)
  [state] = those; state.unlink(); state.mkdir(); (state / "x").touch()  # no text can take its place now
  w.type(" and an hour of words"); w.until(r"not\s+kept\s+until\s+the\s+disk")
  w.type("\x07"); w.until(r"this\s+window\s+stays"); w.until("┃ +first and an hour of words")
  at = len(w.raw); os.kill(w.pid, signal.SIGTERM)
  while b"stands here alone" not in w.raw[at:]: assert time.monotonic() < late + 60, f"a window that ended said nothing of his words:\n{w.brief()}"; w.rest(0.1)
  w.rest(0.3); assert b"first and an hour of words" in w.raw[w.raw.rfind(b"stands here alone"):], w.brief()
