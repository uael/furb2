import subprocess
WORDS = 'await bash("sleep 6")\nawait bash("echo > late")\nsay("All of it ran.")'
PLANT = '@command\ndef stop(*_): """Stop nothing."""\n'

def stops_cut(w):
  """A stop that he gives while the session stands still, and that dies with its daemon before it is read, holds in the next one: what comes after the command never begins."""
  w.until("to main +script"); w.type("go\r"); w.until("sleep 6"); w.rest(0.7)
  subprocess.run(["pkill", "-STOP", "-f", f"serve {w.room}"], check=True)
  w.type("/stop\r"); w.rest(0.5); w.daemon()
  w.rest(10); assert not (w.room / "late").exists(), f"what came after the stop ran\n{w.text()}"
  w.until("stopped by you")
