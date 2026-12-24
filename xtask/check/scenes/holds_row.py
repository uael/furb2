import re, time
WORDS = """say("\\n\\n".join(f"line {n} of the text" for n in range(40)))
---
await bash("echo a")
await bash("echo b")
say("\\n\\n".join(f"note {n} beside it" for n in range(9)))
for n in range(150):
  await asyncio.sleep(1)
  bash(f"echo {n}; sleep 600")
---
say("heard")"""
PLANT = '@wrap("room")\ndef _(below):\n  if below and below[0] == "f": below[1].pop("stay", None)\n  return below\n'

def holds_row(w):
  """The rows that a person reads stay where they are, while the program below them or above them gets longer."""
  w.resize(100, 30); w.until("to main +script"); w.type("go\r"); w.until("line 39 of the text"); w.rest(1); w.type("and on\r"); w.until("note 8 beside it")
  def stays(words):
    """These words stand still while three more commands begin."""
    rows = lambda: {word: y for y, row in enumerate(w.screen.display) for word in re.findall(words, row)}
    many = lambda: int((re.findall(r"Running (\d+) commands", w.text()) or [0])[-1])
    w.rest(0.7); was, had, late = rows(), many(), time.monotonic() + 25
    assert len(was) > 2, w.text()
    while many() < had + 3:
      w.rest(0.2); now = rows()
      assert now == was, f"{was} became {now}, with {many()} commands after {had}\n{w.text()}"
      assert time.monotonic() < late, f"{many()} commands after {had}, so nothing grew\n{w.text()}"
  w.shown("holds_row_end")
  stays(r"note \d+")
  for _ in range(40):
    if len(re.findall(r"line \d+", w.text())) > 5: break
    w.type("\x1b[<64;20;10M"); w.rest(0.1)
  w.shown("holds_row_above")
  stays(r"line \d+")
