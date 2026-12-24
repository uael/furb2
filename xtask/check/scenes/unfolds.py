WORDS = 'await bash("mkdir -p src")\nlog = await write("src/log.py", "a = 1\\nb = 2\\n")\nawait write(log.replace("b = 2", "b = 3"))\nawait bash("echo one; echo two; echo three")\nsay("It is done.")'
PLANT = '@wrap("call write")\ndef _(below, a, named=False, whole=False): return None\n'

def unfolds(w):
  """Who opens the work of an agent sees each change itself under the line that made it, and the last rows of a command under its own. A second press on that line folds the change alone."""
  w.resize(80, 50); w.until("to main +script"); w.type("go\r"); w.until("It is done"); w.until("Done")
  w.press(*w.find("src/log.py")); w.until("2 . +b = 2"); w.until("2 . +b = 3"); w.until("\\n +two *\\n")
  w.press(*w.find("await write\\(log")); w.until(r"(?s)\A(?!.*2 . +b = 3)")
