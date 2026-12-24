import sys
WORDS = 'say("heard")'
PLANT = '@wrap("screen")\ndef raw(below): return text("nothing")\n'

def heals(w):
  """A window that was killed left its terminal raw, and the next one gave just that back at its end: a return wrote ^M in the shell, and ctrl+c ended nothing."""
  main = sys.modules["__main__"]; base = w.base; w.kill()
  w = main.Window(base, 110, 34, run=["/bin/sh", "-c", f"cd {base}/room || exit; stty raw -echo; FURB_HOME={base}/home FURB_ROOT={main.ROOT} {main.FURB}; stty -a | tr '\\n' ' '; echo; echo SHELL-IS-BACK; sleep 60"])
  try:
    w.until("to main +script"); w.type("\x04"); w.until("SHELL-IS-BACK"); said = " " + "".join(row.ljust(110) for row in w.text().split("\n"))  # a row that ends in a blank comes without it
    lost = [flag for flag in ("icanon", "echo", "isig", "icrnl", "opost") if f" {flag}" not in said]
    assert not lost, f"the shell did not get back {lost}"
  finally: w.over()
