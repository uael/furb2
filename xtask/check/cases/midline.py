import contextlib, socket, subprocess, threading

def midline(s):
  """A daemon that died in the middle of a line left `furb ask` with half of it, which no JSON is, so the ask ended and its answer was lost."""
  (s.folder / "h/kits/scripted/words").write_text("answer('a long ' + 'answer')")
  door, real, cuts = s.place / "socket", s.place / "real", []
  os.rename(door, real); server = socket.socket(socket.AF_UNIX); server.bind(str(door)); server.listen(8)
  def link(client):
    behind = socket.socket(socket.AF_UNIX); behind.connect(str(real))
    def there():
      try:
        while got := client.recv(1 << 16): behind.sendall(got)
      except OSError: pass
    threading.Thread(target=there, daemon=True).start()
    try:
      for line in behind.makefile("rb"):
        half = b"a long answer" in line and not cuts
        client.sendall(line[:len(line) // 2] if half else line)
        if half: cuts.append(line); break
    except OSError: pass
    for one in client, behind:
      with contextlib.suppress(OSError): one.shutdown(socket.SHUT_RDWR)  # on Linux a close alone tells the other side nothing while a thread still reads here
      one.close()
  def stands():
    while True:
      try: client, _ = server.accept()
      except OSError: return
      threading.Thread(target=link, args=(client,), daemon=True).start()
  threading.Thread(target=stands, daemon=True).start()
  try:
    got = subprocess.run([s.program, "ask", "go"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=50)
    law(cuts, "no line was cut:", got.stdout, got.stderr)
    law(got.returncode == 0 and got.stdout.strip() == "a long answer", "after half of a line `furb ask` ends with", got.returncode, got.stdout, got.stderr)
  finally: server.close()
