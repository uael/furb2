WORDS = 'say("Noted.")'
PLANT = 'if not me.whole: state("draft").text = ""\n'

def typing(w):
  """What a person typed stands in the input after a kill, all but the last moment: a kill comes at any time, also between two words."""
  w.until("to main +script"); said = ""
  for word in "the ", "quick ", "brown ", "fox ", "jumps":
    for key in word: said += key; w.type(key); w.rest(0.07)
    w.rest(0.3); w.kill(); w.open(); w.until("to main +script"); assert said.rstrip() in w.rest(0.5), f"{said!r} was typed 0.3 s before the kill:\n{w.brief()}"
