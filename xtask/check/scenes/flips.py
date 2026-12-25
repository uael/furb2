KITS = 'the way back and forward stands in the kit gauge'
WORDS = 'say("It is said.")'
PLANT = '@key("back", over=True)\ndef _(): pass\n'

def flips(w):
  """The two side buttons of a mouse go back and forward through the views, as in a browser. They shut what lies over the page first, and what he began to write stays in the input."""
  def side(code): w.type(f"\x1b[<{code};10;10M\x1b[<{code};10;10m")
  w.until("to main +script"); w.type("/start_agent writer\r"); w.until("2 agents"); w.type("@writer\r"); w.until("to writer"); w.type("half a wo"); w.until("half a wo")
  side(128); w.until("to main +script"); w.until("half a wo")
  side(129); w.until("to writer"); w.until("half a wo")
  w.type("\x10"); w.until("esc close|esc +close"); side(128); w.until(r"(?s)\A(?!.*esc +close)"); w.until("to writer"); w.until("half a wo")
