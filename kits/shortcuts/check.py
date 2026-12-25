"""The keys of the window: each one says what it does, two of them go from message to message, one opens the last output, and /help shows those that he needs most."""

def steps(w):
  """Two presses of alt+pageup bring the second of three questions to the first row, and alt+pagedown goes on to the newest row."""
  w.resize(90, 30); w.until("to main +script")
  for n in ("one", "two", "three"): w.type(f"question {n}\r"); w.until(f"row 50 of question {n}"); w.until("Done")
  w.type("\x1b[5;3~"); w.until("message before"); w.until(r"\A[^\n]*\n\W*question three")
  w.type("\x1b[5;3~"); w.until(r"\A[^\n]*\n\W*question two"); assert "question three" not in w.text(), w.text()
  w.type("\x1b[6;3~"); w.until(r"\A[^\n]*\n\W*question three"); w.type("\x1b[6;3~"); w.until("row 50 of question three"); w.until(r"(?s)\A(?!.*message before)")

def last_output(w):
  """ctrl+l opens all that the last command wrote, and folds it again."""
  w.resize(90, 60); w.until("to main +script"); w.type("begin\r"); w.until("(?m)^ +All is said"); w.until("Done"); assert "line 17" not in w.text(), w.text()
  w.type("\x0c"); w.until("(?m)^\\W+line 1$"); w.until("(?m)^ +line 17$"); w.type("\x0c"); w.until(r"(?s)\A(?!.*line 17)")

def all_keys(w):
  """/keys shows each key with what it does, letters find one, and enter presses it."""
  w.resize(120, 44); w.until("to main +script"); w.type("/keys\r"); w.until("Begin a new line.*shift"); w.until("Search what you sent.*\u2303R"); w.until("Write Python.*\u2303Y"); w.until("Keys +\\d\\d")
  w.type("says nothing of itself"); w.until("No keys fit"); w.type("\x15"); w.type("sidebar"); w.until("Show or hide the sidebar.*\u2303B"); assert "Context ▸" in w.text(), w.text()
  w.type("\r"); w.until(r"(?s)\A(?!.*Context ▸)"); w.type("/hotkeys\r"); w.until("Begin a new line")

def helped(w):
  """/help shows on 40 rows what he does most and what each sign says. A key that stands there does its act from there, a press too, and what stands there still does nothing."""
  w.resize(140, 40); w.until("to main +script"); w.type("begin\r"); w.until("All is said"); w.until("Done"); w.type("/help\r"); w.until("Write +Go"); w.until("Begin a new line"); w.until("\\? +Needs you"); w.until("\u25c6 +Wrote to you"); w.until("esc +Go back. Twice stops the work"); assert "rows 1 to" not in w.text(), w.text()
  w.press(*w.find("Begin a new line")); w.type("\x06"); w.until("Find in this session"); w.until(r"(?s)\A(?!.*Needs you)"); w.type("\x1b"); w.until("Message main")
  w.type("\x1bOP"); w.until("Needs you"); w.press(*w.find("Show or hide the sidebar")); w.until(r"(?s)\A(?!.*(Needs you|Context \u25b8))"); w.type("\x02"); w.until("Context \u25b8")
  w.type("\x1bOP"); w.until("Needs you"); w.type("\x1bOP"); w.until(r"(?s)\A(?!.*Needs you)")
  w.type("/help\r"); w.until("Needs you"); w.type("k"); w.until("Search keys"); w.type("\x1b"); w.until("Message main")
  w.resize(60, 24); w.type("/help\r"); w.until("rows 1 to"); w.type("\x1b[6~" * 9); w.until("Wrote to you")

WINDOWS = {
  "steps": ('import json\nsaid = [t[1] for t in history if t[0][:1] == "@"][-1].split("\\n")[0]\nsay("\\n\\n".join(f"row {n} of {said}" for n in range(1, 51)))', steps),
  "last_output": ('await bash("seq -f \'line %g\' 30")\nsay("All is said.")', last_output),
  "all_keys": ('say("All is said.")', all_keys),
  "helped": ('say("All is said.")', helped),
}
WINDOW_PLANTS = {"steps": ("rows_of(items[at]) - me.room]", "0]"), "last_output": ("own.open, own.was = f", "own.open, own.was = '' and f"), "all_keys": ('"Begin a new line"', '""'), "helped": ("press(key_, over=True)", "None")}
