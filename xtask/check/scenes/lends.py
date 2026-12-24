WORDS = 'say("heard")'
PLANT = '@key("ctrl+g")\ndef deaf(): return True\n'

def lends(w):
  """While he writes in his own editor the window goes on: it stays in touch with its session and starts it again. It stood still, so after half a minute he was away for the others."""
  import subprocess, sys, time
  w.until("to main +script"); w.kill()
  own = w.base / "own"; own.write_text("#!/bin/sh\nprintf 'EDITOR HAS IT\\r\\n'; read one\n"); own.chmod(0o755)
  w.env = {**w.env, "EDITOR": str(own), "VISUAL": ""}
  w.open(); w.until("to main +script"); w.type("my plan"); w.until("┃ +my plan"); w.type("\x07"); w.until("EDITOR HAS IT")
  said = w.raw; w.daemon(); late = time.monotonic() + sys.modules["__main__"].LAST
  while subprocess.run(["pgrep", "-a", "-f", f"serve {w.room}"], capture_output=True).returncode: assert time.monotonic() < late, "the window left its session alone"; w.read(0.05)
  other = type(w)(w.base); other.until("to main +script"); other.type("from the other window\r"); other.until("heard")
  assert w.raw == said, "the window draws over the editor"
  w.type("\n"); w.until("from the other window"); w.until("heard"); w.until("┃ +my plan")
