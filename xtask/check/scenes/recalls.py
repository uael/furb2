WORDS = 'say("heard")'
PLANT = '@wrap("top")\ndef more(below): return column(below, text("→ accept"))\n'

def recalls(w):
  """What he sent comes back as he begins it, by the arrows and after a kill, one with a key in it does not, and a draft that he put aside waits for its turn."""
  w.until("to main +script")
  for said in "repair the sum", "count the words", "use sk-abcdefghij1234567890": w.type(said + "\r"); w.until("is not saved" if "sk-" in said else "to main +script"); w.rest(0.4)
  w.type("rep"); w.until("→ accept"); w.until("┃ repair the sum"); w.type("\x1b[1;3C"); w.type("\x1b[CX"); w.until("repair the sumX")
  w.type("\x15THE"); w.type("\x1b[A"); w.until("1 of 2"); w.until("┃ count the words"); w.rest(0.3); *_, (y, x) = [(y, row.find("count the words")) for y, row in enumerate(w.text().split("\n"), 1) if "count the words" in row]; inks = w.inks(y)[x:]; assert inks[6] == inks[8] != inks[0] == inks[10], f"the word that he seeks stands in {inks[:15]}"
  w.type("\x1b[A"); w.until("2 of 2")
  w.type("\x1b"); w.until("┃ THE"); w.type("\x15use"); w.rest(0.3); assert "accept" not in w.text(), w.text()
  w.type("\x15/members\r"); w.until("is here"); w.rest(0.5)
  w.type("\x1b[A"); w.until("┃ /members"); w.rest(0.5); w.type("\x1b[A"); w.until("2 of 3"); w.until("┃ count the words")  # its list of commands takes no arrow
  w.type("\x15half a thought\x13"); w.until("draft saved")
  w.type("quick\r"); w.until("┃ half a thought"); assert "draft saved" not in w.text(), w.text()
  w.type("\x13"); w.until("draft saved"); w.rest(0.8)
  w.kill(); w.open(); w.until("draft saved"); w.type("cou"); w.until("→ accept"); w.type("\x1b[C\x13"); w.until("┃ half a thought")
  w.press(*w.find("draft saved")); w.until("┃ count the words")
