WORDS = """await asyncio.gather(*[write(path, "a = 1\\n") for path in ("docs/note.md", "docs/my notes.md", "Makefile")])
await write(".agents/skills/paint/SKILL.md", "---\\nname: paint\\ndescription: Use when a door wants paint.\\n---\\nPaint it.\\n")
await start_agent("winner")
say("They are " + "here.")
---
say("Heard " + "first.")
---
say("Heard " + "last.")"""
PLANT = '@widget("chipped")\ndef _(piece, *_): return [piece]\n@wrap("theme")\ndef _(looks): return {**looks, "chip-agent": looks["chip-file"]}\n'
NAMES = {"@winner": "◇winner", "@docs/note.md": "≡docs/note.md", "@Makefile": "≡Makefile", '@"docs/my notes.md"': '≡"docs/my notes.md"', "@docs/": "◧docs/", "@everyone": "◉everyone", "$paint": "$paint"}
ALL = "ask @winner, read @docs/note.md. Then (@Makefile) or @docs/ and tell @everyone: $paint now"

def bears(w):
  """What stands behind `@` or `$` has one sign and one ink: in the list, in the input whether it was picked or typed, with the caret in it and signs around it, after a restart, in the past and in a message.
  A name that nothing bears stays the words that it is."""
  import re
  def ink(shown, last=True):
    got = [w.inks(y)[at + 1:at + len(shown)] for y, row in enumerate(w.text().split("\n"), 1) for at in [row.find(shown)] if at >= 0]
    assert got, f"{shown} stands nowhere:\n{w.text()}"
    assert len({*got[-last]}) == 1, f"{shown} has inks {got[-last]}"
    return got[-last][0]
  def clear(): w.type("\x05\x15\x0b"); w.until("Message main"); w.rest(0.3)
  def whole(where):
    for shown in ("◇winner", "≡docs/note.md", "≡Makefile", "◧docs/", "◉everyone", "$paint"):
      w.until(re.escape(shown) + r"(?![\w/])"); w.rest(0.2); w.until(re.escape(shown) + r"(?![\w/])")  # a frame can come in two reads
      assert ink(shown) == seen[shown], f"{shown} {where} has the ink {ink(shown)}, and {seen[shown]} once it was typed"
  w.resize(100, 40); w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("They are here"); w.until("Done"); w.rest(1)
  seen = {}
  for said, shown in NAMES.items():
    w.type(said); w.until(r"(?m)┃ " + re.escape(shown)); w.rest(0.5); seen[shown] = ink(shown); clear()
  assert len({seen[one] for one in ("◇winner", "≡Makefile", "◧docs/", "◉everyone", "$paint")}) == 5, f"two kinds have one ink: {seen}"
  for few, row, shown in (("@winn", "◇ winner", "◇winner"), ("@note.", r"≡ docs/note\.md", "≡docs/note.md"), ("@Makef", "≡ Makefile", "≡Makefile"), ("$pai", r"\$paint", "$paint")):
    w.type("see " + few + " now" + "\x1b[D" * 4); w.until(r"(?m)^ *" + row); w.rest(0.5)
    y, line = next((y, line) for y, line in enumerate(w.text().split("\n"), 1) if re.match(" *" + row, line))
    got, was = w.inks(y)[re.match(" *" + row, line).end() - 1], seen[shown]  # the lit row has a lighter ground, so its ink can be a step lighter
    assert all(abs(int(got[n:n + 2], 16) - int(was[n:n + 2], 16)) < 28 for n in (0, 2, 4)), f"{shown} has the ink {got} in the list, and {seen[shown]} in the input"
    w.type("\t"); w.until(r"(?m)┃ see " + re.escape(shown) + r" now$"); w.rest(0.3); assert ink(shown) == seen[shown], f"{shown} was picked and has the ink {ink(shown)}"; clear()
  w.type(ALL); whole("in a line"); w.shown("typed")
  w.type("\x1b[D" * 40); whole("with the caret at another place")
  w.type("\x05\x13"); w.until("draft saved"); w.type("\x13"); whole("after it was put away")
  w.rest(1.5); w.kill(); w.open(); w.until("Describe|Message main|to main"); whole("after a kill")
  w.resize(60, 40); whole("at 60 columns"); w.shown("narrow"); w.resize(100, 40); w.rest(0.5)
  w.type("\x05\r"); w.until("Heard first"); w.until("Message main"); whole("in the message"); w.shown("sent")
  w.drag(w.find("ask ◇winner"), w.find("and tell")); w.rest(0.5); assert "ask @winner, read @docs/note.md." in (w.copied() or ""), w.copied()
  w.type("\x1b[A"); w.until("┃ ask ◇winner"); whole("in what came back"); clear()
  w.type("mail @nobody, a@winner, @gone/none.md"); w.until("┃ mail @nobody, a@winner, @gone/none.md"); w.rest(1.5); w.until("┃ mail @nobody, a@winner, @gone/none.md")
