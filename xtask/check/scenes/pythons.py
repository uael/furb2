WORDS = 'say("You are welcome.")'
PLANT = '@key("ctrl+y")\ndef _(): pass\n'

def pythons(w):
  """A person runs Python in the agent that he looks at, and what he began to write in words waits for him until he comes back."""
  w.until("to main +script"); w.type("half a wo"); w.until("half a wo")
  w.type("\x19"); w.until("Python that runs in main"); assert "half a wo" not in w.text(), w.text()
  w.type("print(6 * 7)"); w.until("print.6 . 7"); x, y = w.find(r"print\(6")
  inks = [w.screen.buffer[y - 1][x - 1 + at].fg for at in (0, 6, 8)]; assert len({*inks}) == 3, inks  # a call, a number and a sign, as in the program of an agent
  w.type("\r"); w.until("(?m)^ +42$"); assert "/run" not in w.text(), w.text()
  w.type("pri"); w.until(r"(?s)print\(6 \* 7\).*\n.*print\(6 \* 7\)")  # the rest of what he ran stands behind it
  w.press(*w.find("  Prompt")); w.until("half a wo"); w.until("to main +script")
  w.type("rd\r"); w.until("You are welcome")
