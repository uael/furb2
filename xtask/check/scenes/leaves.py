WORDS = 'say("heard you")'
PLANT = '@widget("input")\ndef _(): return text("nothing to write in")\n'

def leaves(w):
  """The page that the last window left stands there at once, before a widget of the new one runs, also after a kill. He looked at an empty screen until its sandbox stood, which takes seconds after a landing."""
  import sys, time
  w.until("to main +script"); w.type("hello there\r"); w.until("(?m)^ +heard you"); late = time.monotonic() + sys.modules["__main__"].LAST
  while not any(row[:1] == b"{" and b"heard you" in row for one in w.base.rglob("left.*.json") for row in one.read_bytes().split(b"\n")): assert time.monotonic() < late, "no page is kept"; w.read(0.05)
  w.kill(); made = lambda: [*w.base.rglob("snapshots/*.window.*"), *w.base.rglob("*.past*")]
  assert made(), "nothing that makes a start fast stands where this looks"
  for one in made(): one.unlink()
  w.open(); began, late = [], time.monotonic() + sys.modules["__main__"].LAST
  while "heard you" not in w.text(): assert time.monotonic() < late, w.text(); began = [one.name for one in made()]; w.read(0.02)  # what stood before the page came, since a slow machine sees the page late
  assert not began, f"the page came only with the widgets, after {began}"
  w.type("a new plan"); w.until("┃ +a new plan"); assert made() and w.text().count("hello there") == 1, w.text()
