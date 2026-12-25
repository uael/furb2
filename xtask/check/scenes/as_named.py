WORDS = """await asyncio.gather(*[write(path, "a = 1\\n") for path in ("docs/note.md", "docs/my notes.md", "Makefile", "pics/door.png", ".github/work.yml", "src/a-b_c.test.py")])
await write(".agents/skills/paint/SKILL.md", "---\\nname: paint\\ndescription: Use when a door wants paint.\\n---\\nPaint it.\\n")
await start_agent("winner"); await start_agent("window-rest2")
say("They are " + "here.")
---
await bash("while [ ! -f go ]; do sleep 0.1; done")
say("Work is " + "over.")
---
say("Heard " + "it.")
---
say("Heard " + "more.")"""
PLANT = '@widget("chipped")\ndef _(piece, *_): return [piece]\n'
NAMES = {"@winner": "◇winner", "@window-rest2": "◇window-rest2", "@docs/note.md": "≡docs/note.md", "@Makefile": "≡Makefile", '@"docs/my notes.md"': '≡"docs/my notes.md"', "@docs/": "◧docs/", "@everyone": "◉everyone", "$paint": "$paint", "@pics/door.png": "≡pics/door.png", "@.github/work.yml": "≡.github/work.yml", "@src/a-b_c.test.py": "≡src/a-b_c.test.py"}

def as_named(w):
  """A name behind @ or $ keeps the sign and the ink of its kind by each way in which it comes into the input, waits, is sent and is read again."""
  import re
  bad, inks = [], {}  # the ink of each kind, from the first look at which all were known
  def look(way, only=NAMES):
    for _ in range(20):  # a kind is known once the session answered
      w.rest(0.2); rows, wrong, seen = w.text().split("\n"), [], dict(inks)
      for said, shown in only.items():
        got = [set(w.inks(y)[at + 1:at + len(shown)]) for y, row in enumerate(rows, 1) for at in [m.start() for m in re.finditer(re.escape(shown) + r"(?![\w/])", row)]]
        plain = said != shown and any(re.search(re.escape(said) + r"(?![\w/])", row) for row in rows)
        if not got or plain or any(one != seen.setdefault(shown[0], one) for one in got): wrong.append((way, said, "plain" if plain else got))
      if not wrong: return inks.update(seen)
    bad.append((way, wrong, w.text()))
  def clear(): w.type("\x05\x15\x0b"); w.rest(0.3)
  third = lambda n: dict([*NAMES.items()][n::3])  # a queued message has one row
  every = "ask " + " ".join(NAMES)
  w.resize(150, 50); w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("They are here"); w.until("Done")
  w.type(every); look("typed"); clear()
  w.type(f"\x1b[200~{every} now\x1b[201~"); look("pasted"); clear()
  for said, shown in NAMES.items():
    if said == "@everyone": continue  # he types it, and no list offers it
    name = said[1:].strip('"').rstrip("/"); w.type(f"see {said[0]}{name[:-1].split()[0]}")  # a blank ends the word that he seeks
    row = r"^ {3,7}(\W ?)?" + re.escape(name) + r"/?(?!\S)"
    w.until("(?m)" + row, 20); w.rest(0.3); y = w.find(row)[1]; w.press(w.text().split("\n")[y - 1].index(name) + 1, y); look("pressed", {said: shown}); clear()
  assert len({repr(one) for one in inks.values()}) == len(inks), f"two kinds have one ink: {inks}"
  w.type("work\r"); w.until("while \\[")
  for n in 0, 1, 2: w.type("ask " + " ".join(third(n)) + "\x1b\r"); look("queued", third(n))
  (w.room / "go").write_text(""); w.until("Work is over"); w.until("Heard it"); w.until("Done"); look("sent")
  w.press(*w.find("◇winner")); w.until("← winner"); w.type(every); look("in the view of another"); w.type("\r"); w.until("Heard more|Done"); look("sent to another")
  w.type("\x1b"); w.until(r"\A(?!.*← winner)"); look("on the page of main")
  w.kill(); w.open(); w.until("Heard it"); look("after a kill")
  w.resize(66, 55); w.until(r"\A(?!.*Agents)"); look("on a phone")
  assert not bad, "\n".join([*(f"{way}: {wrong}" for way, wrong, _ in bad), *(page for *_, page in bad)])
