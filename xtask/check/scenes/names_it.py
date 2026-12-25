WORDS = '''await asyncio.gather(*[write(path, "a = 1\\n") for path in ("src/theme.rs", "docs/my themes.md")])
say("They are here.")'''
PLANT = '@complete("@")\ndef _(so): return []\n'

def names_it(w):
  """ctrl+p finds a file by a few letters too, below all that stood there before it came, and enter puts its name into the message."""
  w.resize(66, 40); w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("They are here"); w.until("Done")
  w.type("\x10"); w.until("Search commands"); w.type("theme"); w.until("Find “theme”"); w.rest(1); w.type("\x1b[A"); w.until(r"(?s)Find “theme”.*\n +Files\n.*src/theme\.rs")
  w.press(*w.find(r"(?<=  )src/theme\.rs")); w.until(r"(?m)┃ ≡src/theme\.rs$")
