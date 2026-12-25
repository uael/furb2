WORDS = 'say("See [the log](/nowhere/x.log).")\nawait bash("sleep 66")'
PLANT = '@key("enter")\ndef raw():\n  if state("draft").text == "/model": send(command="/model"); return\n  return False\n'

def strays(w):
  """What a stranger tried first: enter on a command that needs a word opens its choices, each model says what it is in a page of 80 columns too, a picture that is nowhere is said at once, what failed is over with his next act, and what he stopped says so."""
  w.resize(120, 34); w.until("to main +script")
  w.type("/model script"); w.until("script +.*current"); w.type("\x15"); w.until("What shall we do")  # the models are here
  w.type("/model"); w.until("/model +Change the model"); w.type("\r"); w.until("script +.*current"); assert "needs name" not in w.text(), w.text()
  w.type("\x1b"); w.rest(0.3); w.type("\x15"); w.until("What shall we do")
  w.type("\x10model\r"); w.until("Type to filter"); w.until("script +current"); w.type("\x1b"); w.rest(0.3); w.type("\x1b"); w.until("What shall we do")
  w.type("\x1b[200~/nowhere/shot.png\x1b[201~"); w.until("there is no /nowhere/shot.png"); w.until("┃ /nowhere/shot.png"); assert "image-1" not in w.text(), w.text()
  w.type("\x15go\r"); w.until("See the log"); w.until("sleep 66")
  w.press(*w.find("the log")); w.until("x.log is not there")
  w.type("\x1b"); w.until(r"(?s)\A(?!.*x.log is not there)")
  w.rest(0.2); w.type("\x1b"); w.until("Press esc again"); w.type("\x1b"); w.until("Ran sleep 66 +stopped")
