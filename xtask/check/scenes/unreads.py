WORDS = 'say("heard")'
PLANT = 'state("draft", text="").text = ""\n@on("woken")\ndef raw(*x): state("draft").text = ""\n'

def unreads(w):
  """A draft that the disk does not give as the window opens is told and stays there. The window began empty, and its first write took the place of the draft."""
  import sys
  main = sys.modules["__main__"]
  w.until("to main +script"); w.type("half a thought"); w.until("┃ half a thought")
  at = w.session() / "window.1.json"
  while not at.exists() or b"half a thought" not in at.read_bytes(): w.read(0.05)  # the bound of the check ends it
  w.kill(); at.chmod(0); w.raw = b""; w.open()
  while w.fd in main.OPEN and "What shall we do" not in w.text(): w.read(0.05)
  told = w.raw; at.chmod(0o600)
  assert at.name.encode() in told and b"Permission denied" in told, f"it opened with no word of what it could not read:\n{w.brief()}"
  w.open(); w.until("┃ half a thought")
