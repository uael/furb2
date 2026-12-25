WORDS = 'await bash("sleep 3")\nsay("You are welcome.")'
PLANT = '@wrap("input")\ndef _(below): return column(text("to main   script"))\n'

def begins(w):
  """The empty input of a narrow window names three keys and no more: how to name a command, how to name a file or an agent, and where all others stand. While work runs they stay, and a press writes the sign."""
  w.resize(66, 40)
  w.until("to main +script"); w.until(r"/ commands +@ files +⌃P palette"); assert "skills" not in w.text() and "find" not in w.text(), w.text()
  w.type("go\r"); w.until("sleep 3"); w.until("esc esc stop"); assert "@ files" in w.text(), w.text()
  w.press(*w.find("@ files")); w.until("◇ main +agent"); assert "/ commands" not in w.text(), w.text()
  w.type("\x15"); w.until("@ files"); w.until("You are welcome")
