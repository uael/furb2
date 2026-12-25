WORDS = 'say("heard")'
PLANT = '@on("note")\ndef raw(said): notices.clear()\n'

def rescues(w):
  """What he saved in his own editor is there also when that one ends with a fault, as `:cq` of vim: his message stays as it was, and he reads which file holds the rest. When the terminal closes over the editor it stands in the message of the next window. The file was deleted, or no window named it."""
  import re
  w.until("to main +script"); w.kill()
  open_ = w.base / "open"; open_.write_text("#!/bin/sh\nprintf ' and an hour of words' >> \"$1\"; echo saved; exec sleep 600\n"); open_.chmod(0o755)
  w.env = {**w.env, "EDITOR": str(open_), "VISUAL": ""}
  w.open(); w.until("to main +script"); w.type("the plan"); w.until("┃ +the plan"); w.type("\x07"); w.until("saved"); w.kill()
  w.open(); w.until("┃ +the plan and an hour of words"); w.type("\x15"); w.until(r"(?s)\A(?!.*an hour of words)"); w.rest(1.5)
  assert not [*w.session().glob("edit.*")], "the file of a text that stands in the window again is still there"; w.kill()
  own = w.base / "own"; own.write_text("#!/bin/sh\necho 'an hour of words' >> \"$1\"; exit 1\n"); own.chmod(0o755)
  w.env = {**w.env, "EDITOR": str(own), "VISUAL": ""}
  w.open(); w.until("to main +script"); w.type("my plan"); w.until("┃ +my plan"); w.type("\x07")
  w.until("ended with a fault"); w.until("What\\s+you\\s+saved\\s+there\\s+stands\\s+in"); w.until("┃ +my plan")
  [at] = w.session().glob("edit.*")
  assert at.name in re.sub(r"\s", "", w.text()) and at.read_text() == "my planan hour of words\n", f"{at.name} is not named or holds something else:\n{w.brief()}"
