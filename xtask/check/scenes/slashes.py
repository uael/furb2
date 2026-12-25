WORDS = '''await write(".agents/skills/tidy-up/SKILL.md", "---\\nname: tidy-up\\ndescription: Use to tidy a folder.\\n---\\nTidy it.\\n")
say("It stands.")
---
say("Done with it.")'''
PLANT = """@complete("$")
def skills(_): return []
"""

def slashes(w):
  """A skill goes behind a slash as behind its sign: the list shows it once letters stand there, with these letters lit, and its line goes out as a message. A name that nothing has is still told."""
  w.resize(120, 34); w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("It stands")
  w.type("/tidy"); w.until("/tidy-up +Tidy a folder.*skill")
  x, y = w.find("/tidy-up +Tidy"); typed, other = (w.screen.buffer[y - 1][x - 1 + n].fg for n in (1, 6)); assert typed != other, "the letters that he typed look like the others"
  w.shown("slashes"); w.type("\r"); w.until("┃ /tidy-up"); assert "It stands" in w.text()
  w.type("now\r"); w.until("Done with it"); w.until("┃ /tidy-up now"); assert "no command has the name" not in w.text(), w.text()
  w.type("/tidy-app\r"); w.until("no command has the name /tidy-app")
