WORDS = '''await asyncio.gather(*[write(path, "a = 1\\n") for path in ("README.md", "docs/my notes.md")])
say("They are here.")'''
PLANT = """@key("tab")
def _():
  d, got = state("draft"), show("found")
  if not got: return False
  lo = d.text.rfind("@", 0, d.caret) + 1
  d.text, d.caret = f"{d.text[:lo]}{got[0][0]} {d.text[d.caret:]}", lo + len(got[0][0]) + 1
"""

def midword(w):
  """A name taken behind `@` with the caret inside of an old one leaves no part of that behind, and a word that he wrote stays. A file with a blank in its name goes in as one thing."""
  w.resize(66, 40); w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("They are here")
  w.type("see @READxx.md now" + "\x1b[D" * 9); w.until(r"(?m)^ *≡ README\.md"); w.type("\t"); w.until(r"(?m)┃ see ≡README\.md now$")
  w.type("\x15\x0b"); w.until("Message main"); w.type("@REnow" + "\x1b[D" * 3); w.until(r"(?m)^ *≡ README\.md"); w.type("\t"); w.until(r"(?m)┃ ≡README\.md now$")
  w.type("\x15\x0b"); w.until("Message main"); w.type("@my"); w.until(r"(?m)^ *≡ docs/my notes\.md"); w.type("\r"); w.until(r'(?m)┃ ≡"docs/my notes\.md"$')
  w.type("\x7f\x7f"); w.until("Message main")
