WORDS = """# slowly
total = 1 + 1
twice = total * 2
say('''The sum has **two** parts, and here they stand.

- the first part, `total`
- the second part, `twice`

""" + "\n\n".join(f"Row {n} says one more thing about the sum, so that the words take a while." for n in range(1, 30)) + """

This is the end.''')
say(shorten("Long words. " * 99, 60))
"""
PLANT = '@wrap("top")\ndef _(below, *words): return column(below, text("say(The sum has **two** parts"))\n'

def utters(w):
  """What a program says after other lines reads as a message while it is still written, and stands there once when it is done."""
  w.resize(100, 50); w.until("to main +script"); w.type("go\r"); w.until("the second part, twice"); page = w.text()
  assert "the end" not in page, "all of it stood there at once, so nothing was seen while it was written"
  assert "say(" not in page and "**" not in page and "'''" not in page, "the raw words stand there:\n" + page
  assert "total" in page and "twice" in page, "the lines before the words are gone:\n" + page
  w.shown("writes"); w.until("This is the end"); w.until("Done"); w.rest(0.5)
  w.until(r"Long words\. .* … "); assert "A PART" not in w.text() and "hidden" not in w.text(), "a word of furb for a model stands in the talk:\n" + w.text()
  assert w.text().count("This is the end") == 1, "the words stand there twice:\n" + w.text()
  w.shown("done")
