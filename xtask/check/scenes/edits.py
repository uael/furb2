WORDS = 'say("heard")'
PLANT = '@key("ctrl+g")\ndef deaf(): return True\n'

def edits(w):
  """His own editor gets the draft and the terminal, and what he saved stands in the input. One that fails leaves the draft as it was."""
  w.until("to main +script"); w.kill()
  own = w.base / "own"; own.write_text("#!/bin/sh\ngrep -q broken \"$1\" && exit 3\nprintf 'EDITOR HAS IT\\r\\n'; read one; printf ' and more\\nof it\\n' >> \"$1\"\n"); own.chmod(0o755)
  w.env = {**w.env, "EDITOR": str(own), "VISUAL": ""}
  w.open(); w.until("to main +script")
  w.type("my plan"); w.until("┃ +my plan"); w.type("\x07"); w.until("EDITOR HAS IT")
  assert b"\x1b[?1049l" in w.raw, "the editor has the screen of the window"
  said = w.raw; w.rest(0.6)
  assert w.raw == said, "the window draws over the editor"
  w.type("\n"); w.until("┃ +my plan and more"); w.until("┃ +of it"); w.until("to main +script")
  w.type(" broken"); w.until("of it broken"); w.type("\x07"); w.until("ended with a fault"); w.until("of it broken")
