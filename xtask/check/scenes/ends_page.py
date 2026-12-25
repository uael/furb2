WORDS = 'say("\\n\\n".join(f"row {n} of it" for n in range(60)))'
PLANT = '@key("end")\ndef _(): pass\n'

def ends_page(w):
  """While he reads further up and writes nothing, the key end leads to the newest row. With a draft it moves the caret alone, and the page stays."""
  w.until("to main +script"); w.type("go\r"); w.until("row 59 of it"); w.until("Done")
  w.type("\x1b[5~"); w.until("to the latest"); w.until(r"(?s)\A(?!.*row 59 of it)"); w.type("\x1b[F"); w.until("row 59 of it")
  w.type("draft\x1b[H"); w.until("┃ draft"); w.type("\x1b[5~"); w.until(r"(?s)\A(?!.*row 59 of it)"); w.type("\x1b[F!"); w.until("┃ draft!"); assert "row 59 of it" not in w.rest(0.5), w.text()
