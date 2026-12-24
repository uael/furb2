WORDS = 'say("heard")'
PLANT = '@wrap("screen")\ndef raw(below): return text("nothing") if "still here" in str(below) else below\n'

def frees(w):
  """Alt with ] is an escape and a ] on many a terminal, which also begin what a terminal says of itself. The window waited for the end of that and took no key any more."""
  w.until("to main +script"); w.type("\x1b]"); w.type("still here"); w.until("still here")
