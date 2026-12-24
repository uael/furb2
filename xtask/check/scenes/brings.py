WORDS = 'say("heard")'
PLANT = '@wrap("top")\ndef silent(below): return text("furb")\n'

def brings(w):
  """An agent with no saved memory plays its whole past, 28 s of it once, and the window stood there in silence. The first row says how far it is."""
  import subprocess, time
  w.until("to main +script")
  for n in range(6):
    ran = w.base / f"ran{n}"; w.type(f"/run x = sum(i * i for i in range(4_000_000)); await bash('touch {ran}')\r")
    end = time.monotonic() + 60
    while not ran.exists(): assert time.monotonic() < end, w.text(); w.rest(0.2)
  w.rest(1); w.kill(); subprocess.run(["pkill", "-KILL", "-f", f"serve {w.room}"]); w.rest(1)
  (w.session() / "main/pages").unlink(missing_ok=True)
  w.open(); w.until("to main +script"); w.type("again\r")
  w.until(r"bringing back its past, +\d+%"); w.until("heard")
