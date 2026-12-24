def followed(s):
  """Each round of the loop opened the output of each running command anew for each window. With 20 commands and 5 windows a third of its time went there."""
  import socket
  # Sums, since the program that the model writes comes to the window too, and its words would pass for the output.
  id = s.ask("a", "answer(str(await bash('echo a-$((40+2)); until [ -e go ]; do sleep 0.1; done; echo a-$((50+3)); until [ -e over ]; do sleep 0.1; done')))")
  with socket.socket(socket.AF_UNIX) as window:
    window.connect(str(s.place / "socket")); window.sendall(b'{"who": "eve"}\n{"entries": {}, "last": 1}\n'); window.settimeout(0.2)
    got = [b""]
    def flows(word):
      try: got[0] += window.recv(1 << 20)
      except socket.timeout: pass
      return any(line.startswith(b'{"flow"') and word in line for line in got[0].split(b"\n"))
    s.until("the first words of the command", 30, lambda: flows(b"a-42"))
    out = next(out for out in s.place.glob("main/jobs/bash*/out") if "a-42" in out.read_text()); moved = out.with_name("moved"); out.rename(moved)  # only who holds it open reads on
    try:
      (s.work / "go").touch()
      s.until("what the command wrote on into the file that the loop holds open", 30, lambda: flows(b"a-53"))
    finally: moved.rename(out); (s.work / "over").touch()
  law((told := s.answer(id, most=60)) == "a-42\na-53\n", "the command gives", told)
