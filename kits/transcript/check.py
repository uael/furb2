"""/export gives the whole talk, also what this window had not loaded."""
import base64, re

def exports(w):
  """The copy holds each message with who said it and each program, also those from before the page, and the window says how many."""
  w.until("to main +script")
  for n in range(3): w.type(f"question {n}\r"); w.until(f"answer to question {n}"); w.until("Done")
  w.type("/export\r"); w.until("copied \\d+ messages as Markdown")
  got = [base64.b64decode(one).decode() for one in re.findall(rb"\x1b\]52;c;([A-Za-z0-9+/=]+)\x07", bytes(w.raw))][-1]
  for one in ("question 0", "answer to question 0", "question 2", "```python", "## main ran"): assert one in got, f"the copy lacks {one}:\n{got[:2000]}"
  assert got.index("question 0") < got.index("answer to question 0") < got.index("question 2"), got[:2000]

WINDOWS = {"exports": ('said = [t[1] for t in history if t[0][:1] == "@"][-1].split("\\n")[0]\nsay(f"answer to {said}")', exports)}
WINDOW_PLANTS = {"exports": ('if i.sort == "program" and i.call.value:', "if False:")}
