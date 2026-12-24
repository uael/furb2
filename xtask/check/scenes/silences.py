WORDS = 'say("heard one")\n---\nsay("heard two")'
PLANT = '@wrap("requests")\ndef loud(below): me.heard = me.now; again(1); return below\n'

def silences(w):
  """The program of a session hangs. What he sent waits, one row says since when, and one press begins it again: his message is there once and its answer comes."""
  import os, signal, struct
  w.resize(66, 40); w.until("to main +script"); w.type("one\r"); w.until("heard one"); w.until("Done")
  [hung] = struct.unpack("<I", (w.session() / "lock").read_bytes()[:4])
  os.kill(hung, signal.SIGSTOP)
  try:
    w.type("are you there\r"); w.until(r"The session does not answer +\d+s +restart it", 30)
    w.press(*w.find("restart it")); w.until("Restarting the session"); w.until("heard two")
    w.until(r"(?s)\A(?!.*does not answer)(?!.*Restarting)"); assert w.text().count("are you there") == 1, w.text()
  finally:
    try: os.kill(hung, signal.SIGCONT)
    except ProcessLookupError: pass
