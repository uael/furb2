import json, socket


def playing(s):
  """An open with no saved memory played its log for 28 s, and nothing said so."""
  for n in range(6): s.answer(s.ask(f"work {n}", "x = sum(i * i for i in range(4_000_000)); red = 41\nanswer(1)"), most=60)
  s.rest(); s.end(); (s.place / "main/pages").unlink(missing_ok=True); s.begin_again()

  link = socket.socket(socket.AF_UNIX); link.settimeout(50); link.connect(str(s.place / "socket"))
  link.sendall(b'{"who": "eve"}\n{"entries": {}, "window": true}\n')
  s.ask("again", "answer(2)")
  told = []
  for line in link.makefile():
    if "plays" in (said := json.loads(line)): told.append(said["plays"])
    if told and not told[-1]: break
  link.close()

  far = [percent for [[_, percent]] in told[:-1]]
  print("told of the play:", far, flush=True)
  law(s.answer(s.ask("kept", "answer(red + 1)")) == 42, "a name of before the kill is gone")
  law(far and far == sorted(set(far)) and 0 < far[0] and far[-1] <= 100, told)
