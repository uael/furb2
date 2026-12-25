WORDS = """old = 'def keep(row):\\n  path = folder / "day.log"\\n  with open(path, "a") as log:\\n    log.write(row.text)\\n  return path\\n'
await write("log.py", old)
log = await read("log.py")
await write(log.replace('  with open(path, "a") as log:\\n    log.write(row.text)', '  with open(path, "a", encoding="utf-8") as log:\\n    log.write(row.text + "!")'))
say("It is " + "mended.")"""
PLANT = '@wrap("call write")\ndef _(below, a, named=False, whole=False): return column(text(str(a.words[1])[:400]), below)\n'

def nears(w):
  """A change under its line in an opened program: the line takes one row, since the change says its text, and a line of the change that has 50 letters stands on one row in a window of 66 columns."""
  w.resize(66, 50); w.until("to main +script"); w.type("go\r"); w.until("It is mended"); w.rest(1.2)
  w.press(*w.find("Changed")); w.until("\\+   with open"); w.rest(0.5); w.shown("nears")
  assert 'encoding="utf-8") as log:' in w.text(), "a line of the change wraps: " + w.text()
  assert w.text().count("with open(path") <= 3, "the text of the change stands twice: " + w.text()
