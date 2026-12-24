WORDS = 'say("heard")'
PLANT = '@key("ctrl+g")\ndef deaf(): return True\n'

def lends(w):
  """While he writes in his own editor the terminal is its alone, and then the window stands there again with the draft and all that came meanwhile."""
  w.until("to main +script"); w.kill()
  own = w.base / "own"; own.write_text("#!/bin/sh\nprintf 'EDITOR HAS IT\\r\\n'; read one\n"); own.chmod(0o755)
  w.env = {**w.env, "EDITOR": str(own), "VISUAL": ""}
  w.open(); w.until("to main +script"); w.type("my plan"); w.until("┃ +my plan"); w.type("\x07"); w.until("EDITOR HAS IT")
  said = bytes(w.raw)
  other = type(w)(w.base); other.until("to main +script"); other.type("from the other window\r"); other.until("heard")
  assert w.raw == said, "the window draws over the editor"
  w.type("\n"); w.until("from the other window"); w.until("heard"); w.until("┃ +my plan")
