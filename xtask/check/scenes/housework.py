WORDS = 'say("You are welcome.")'
PLANT = '@on("drawn")\ndef _(*_):\n  for a in calls.values():\n    if a.kind == "bash": a.by = "somebody"\n'

def housework(w):
  """What a kit runs for itself is told by the words of its own comment, where it lasts, and never by its shell."""
  kit = w.base / "home/kits/books"; kit.mkdir(parents=True); (kit / "kit.toml").write_text('about = "books"\ndefault = true\n')
  (kit / "agent.py").write_text('"""books"""\n@on("message")\ndef _(*_): bash("set -- a\\n# furb sorts the books, by their names\\nset -e\\nsleep 40")\n')
  w.resize(140, 44); w.until("to main +script"); w.type("hello\r"); w.until("Furb sorts the books"); w.rest(2); w.until("Furb sorts the books")
  assert "set -" not in w.text() and "running furb" not in w.text().lower() and "by their names" not in w.text(), w.text()
