KITS = 'the way back and forward stands in the kit gauge'
WORDS = 'say("The sum is right now.")'
PLANT = '@key("alt+right", over=True)\ndef _(): pass\n'

def trails(w):
  """A view that he left by esc comes back by one key, and the way back too. A command that he uses each day has a key of its own, which the list of all that he can do names."""
  w.resize(140, 50); w.until("Describe a task|Message main"); w.type("go\r"); w.until("The sum is right now")
  w.type("\x1bOS"); w.until("■ Instructions"); w.until("■ Talk"); w.rest(0.5); w.press(*w.find("■ Instructions")); w.until("Your reply is one")
  w.type("\x1b"); w.until("The sum is right now"); w.until("(?m)^ *furb .* → \\S"); w.type("\x1b[1;3C"); w.until("Your reply is one")
  w.type("\x1b[1;3D"); w.until("The sum is right now")
  w.until("(?m)^ *furb .* → \\S"); w.type("more\r"); w.until(r"(?s)\A(?!.* → ).*more"); w.rest(1); assert " → " not in w.text(), "the way forward stands though he went on"
  w.type("\x10"); w.until(r"Change the model.* f2 *\n +/model\n +Take another"); w.type("\x1b"); w.rest(0.3); w.type("\x1bOP"); w.until("Find all that you can do")
