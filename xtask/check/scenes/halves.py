WORDS = """await make_kit("notes", window='''
@command
async def note():
  "Write a note"
  if got := await ask("What is the note?", lines=True): notice("noted " + got)
''')
say("It is done")"""
PLANT = '@wrap("top")\ndef _(below): state("half").texts = {}; return below\n'

def halves(w):
  """What he wrote in a dialog of several rows and did not give yet stands there when he opens it again, after esc and after a kill."""
  gone = r"(?s)\A(?!.*What is the note)"
  w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("(?m)^ +It is done"); w.rest(1)
  w.type("/note\r"); w.until("What is the note"); w.type("first words"); w.until("first words"); w.type("\x1b"); w.until("What you wrote is kept"); w.until(gone)
  w.type("/note\r"); w.until("first words"); w.type(" and more"); w.until("first words and more"); w.rest(1.5)
  w.kill(); w.open(); w.rest(3); w.until(gone)
  w.type("/note\r"); w.until("first words and more"); w.type("\r"); w.until("noted first words and more"); w.until(gone)
  w.type("/note\r"); w.until("What is the note"); w.rest(1); assert "and more" not in w.text().split("What is the note")[-1], w.text()
