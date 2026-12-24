WORDS = """await bash("echo begun; sleep 200")"""
PLANT = '@wrap("dialog")\ndef _(below): return None\n'

def ended(w):
  try: w.until("this never stands there", 5)
  except Exception as x: return "ended" in str(x)

def quits(w):
  """Who closes a window while an agent works says whether that goes on, pauses or ends, and at rest it closes at once."""
  w.resize(66, 55); w.until("Say what you want"); w.type("go\r"); w.until("sleep 200"); w.rest(1)
  w.type("/quit\r"); w.until("main still works"); w.until("It goes on"); w.until("Pause it"); w.until("End it")
  w.type("\x1b"); w.until("(?s)^(?!.*still works)"); w.type("\x04"); w.until("main still works")
  two = type(w)(w.base); two.until("sleep 200"); two.rest(1); two.type("/quit\r"); assert ended(two), "one of his two windows asks before it closes: " + two.text()
  w.type("pause\r"); assert ended(w), "the window stays: " + w.text()
  w.open(); w.until("paused"); w.until("sleep 200")
  w.type("/wake\r"); w.until("(?s)^(?!.*paused)"); w.rest(1); w.type("\x04"); w.until("main still works"); w.type("End\r"); assert ended(w), "the window stays: " + w.text()
  w.open(); w.until("stopped"); w.rest(1); w.type("/quit\r"); assert ended(w), "it asked while nothing ran: " + w.text()
