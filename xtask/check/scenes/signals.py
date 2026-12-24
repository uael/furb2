import os, signal, subprocess, sys
WORDS = 'say("heard")'
PLANT = '@wrap("screen")\ndef raw(below): return text("nothing") if "my draft and more" in str(below) else below\n'

def signals(w):
  """A signal that ends the window left its person in a shell with no echo, where each move of the pointer typed signs, and took what he wrote last. A key and a fault end it the same way."""
  main = sys.modules["__main__"]; base = w.base; w.kill(); draft = "my draft"
  (base / "home/kits/script/window.py").write_text('@command\ndef breaks():\n  """End the window by a fault"""\n  do("quit", "it broke")\n@command\ndef renews():\n  """Begin the window anew"""\n  do("anew")\n')
  for name in "SIGTERM", "SIGHUP", "SIGINT", "/breaks\r", "/renews\r", "\x04":
    w = main.Window(base, 110, 34, run=["/bin/sh", "-c", f"cd {base}/room || exit; FURB_HOME={base}/home FURB_ROOT={main.ROOT} {main.FURB}; stty -a | tr '\\n' ' '; echo; echo SHELL-IS-BACK; sleep 60"])
    try:
      if name == "SIGTERM": w.until(r"to main +script"); w.type(draft)
      elif name[:3] == "SIG": w.until("┃ " + draft); w.type(" and more"); draft += " and more"
      else: w.until("to main"); w.type("\x15"); w.until("Describe a task"); w.type(name)
      if name == "/renews\r":
        while w.raw.count(b"\x1b[>3u") < 2: w.read(0.05)  # the bound of the check ends it
        w.until("to main"); w.type("\x04")
      if name[:3] == "SIG":
        w.until("┃ " + draft)
        os.kill(int(subprocess.run(["pgrep", "-P", str(w.pid)], capture_output=True, text=True).stdout.split()[0]), getattr(signal, name))
      w.until("SHELL-IS-BACK"); assert ("it broke" in w.text()) is (name == "/breaks\r"), w.text(); after = w.raw[w.raw.rfind(b"\x1b[?1049h"):]; said = " " + w.text().replace("\n", "")
      lost = [mode for mode in ("1049", "1003", "2004") if f"\x1b[?{mode}l".encode() not in after] + [flag for flag in ("icanon", "echo", "isig") if f" {flag}" not in said]
      assert after.count(b"\x1b[<u") == after.count(b"\x1b[>3u") and not lost, f"after {name!r} the shell did not get back {lost}"
    finally: w.kill()
  w = main.Window(base, 110, 34, run=["/bin/sh", "-c", f"cd {base}/room || exit; stty raw -echo; FURB_HOME={base}/home FURB_ROOT={main.ROOT} {main.FURB} --in nonesuch; stty -a | tr '\\n' ' '; echo; echo SHELL-IS-BACK; sleep 60"])
  try: w.until("SHELL-IS-BACK"); assert b"\x1b[?1049l" in w.raw and " echo" in " " + w.text().replace("\n", ""), "the next window never opened, and the shell stood without its terminal: " + w.text()
  finally: w.kill()
