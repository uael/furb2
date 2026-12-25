import subprocess
WORDS = 'say("It is ready")'
PLANT = '@on("open")\ndef _(*_): me.commands.setdefault("main", [])\n'

def early_orders(w):
  """A command of the session that he gives in the first moment of a window, before the session told which ones it has, runs as soon as it answers."""
  w.until("to main +script"); w.type("go\r"); w.until(r"(?m)^ +It is ready"); w.until("Done"); w.rest(1.5); w.kill()
  subprocess.run(["pkill", "-STOP", "-f", f"serve {w.room}"], check=True)
  try: w.open(); w.until(r"(?m)^ +It is ready"); w.until("script"); w.type("/bash echo it$((1 + 1))came\r"); w.rest(2); assert "unknown command" not in w.text(), w.text()
  finally: subprocess.run(["pkill", "-CONT", "-f", f"serve {w.room}"], check=True)
  w.until("it2came")
