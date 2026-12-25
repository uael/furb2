import re, subprocess
WORDS = 'say("It is said.")'
PLANT = '@wrap("top")\ndef _(below): return below if me.whole else column(below, text("loading the session"))'

def loads_once(w):
  """A window on a session that is busy says once that it loads and since when, in the middle of the empty page, and not at the top too."""
  w.until("to main +script"); w.rest(1); w.kill()
  for kept in w.base.rglob("window.*.json"): kept.unlink()
  subprocess.run(["pkill", "-STOP", "-f", f"serve {w.room}"], check=True)
  try:
    w.open(); w.until("Loading the session [2-9]s"); w.until("Loading the session \\d+s")
    assert len(said := re.findall("(?i)loading the session|starting", w.text())) == 1, f"{said}:\n{w.text()}"
  finally: subprocess.run(["pkill", "-CONT", "-f", f"serve {w.room}"], check=True)
  w.until("to main +script"); w.until(r"(?s)\A(?!.*Loading the session)")
