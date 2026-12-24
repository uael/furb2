import os, signal, subprocess, sys
WORDS = 'say("heard")'
PLANT = '@wrap("screen")\ndef raw(below): return text("nothing") if "my draft and more" in str(below) else below\n'

def signals(w):
  """A signal that ends the window left its person in a shell with no echo, where each move of the pointer typed signs, and took what he wrote last."""
  main = sys.modules["__main__"]; base = w.base; w.kill(); draft = "my draft"
  for name in "SIGTERM", "SIGHUP", "SIGINT":
    w = main.Window(base, 110, 34, run=["/bin/sh", "-c", f"cd {base}/room || exit; FURB_HOME={base}/home FURB_ROOT={main.ROOT} {main.FURB}; stty -a | tr '\\n' ' '; echo; echo SHELL-IS-BACK; sleep 60"])
    try:
      if name == "SIGTERM": w.until(r"to main +script"); w.type(draft)
      else: w.until("┃ " + draft); w.type(" and more"); draft += " and more"
      w.until("┃ " + draft)
      os.kill(int(subprocess.run(["pgrep", "-P", str(w.pid)], capture_output=True, text=True).stdout.split()[0]), getattr(signal, name))
      w.until("SHELL-IS-BACK"); after = w.raw[w.raw.rfind(b"\x1b[?1049h"):]; said = " " + w.text().replace("\n", "")
      lost = [mode for mode in ("1049", "1003", "2004") if f"\x1b[?{mode}l".encode() not in after] + [flag for flag in ("icanon", "echo", "isig") if f" {flag}" not in said]
      assert b"\x1b[<u" in after and not lost, f"after {name} the shell did not get back {lost}"
    finally: w.kill()
