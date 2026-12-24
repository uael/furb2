WORDS = 'say("heard")'
PLANT = '@wrap("screen")\ndef raw(below): return text("nothing") if "still here" in str(below) else below\n'

def climbs(w):
  """alt with up on a page with nothing above it to press finds nothing, and stays. After an esc, the second one ended the window."""
  w.until("to main +script")
  for key in ("\x1b[1;3A", "\x1b", "\x1b[1;3A", "\x1b[1;3A"): w.type(key); w.rest(0.3)
  w.type("still here"); w.until("┃ still here")
