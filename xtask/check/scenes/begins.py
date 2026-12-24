WORDS = 'await bash("sleep 3")\nsay("You are welcome.")'
PLANT = '@wrap("input")\ndef _(below): return column(text("to main   script"))\n'

def begins(w):
  """The empty input of a narrow window says how to name a file, an agent, a command and a skill, also while work runs, and a press writes the sign."""
  w.resize(66, 40)
  w.until("to main +script"); w.until(r"/ commands +@ files +⌃P palette +\$ skills")
  w.type("go\r"); w.until("sleep 3"); w.until("esc esc stop"); assert "@ files" in w.text(), w.text()
  w.press(*w.find("@ files")); w.until("◇ main +agent"); assert "/ commands" not in w.text(), w.text()
  w.type("\x15"); w.until("@ files"); w.until("You are welcome")
