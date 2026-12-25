NEEDS = ["invite"]

def guestin(s):
  """Who was invited into a second session of a folder read an address of the folder alone, which means its first session, and there he was told that nobody invited him."""
  import hashlib, pty, re, subprocess
  room, bin = s.folder / "two", s.folder / "bin"; room.mkdir(); bin.mkdir()
  env = {**s.env, "PATH": f"{bin}:{os.environ['PATH']}", "TERM": "xterm-256color"}
  def furb(*words, said=None):
    got = subprocess.run([s.program, *words], cwd=room, env=env, input=said or "", capture_output=True, text=True, timeout=60)
    return got.stdout.strip() or got.stderr[-400:]
  (bin / "ssh").write_text(f"#!/bin/sh\nhead -n 1 > {s.folder}/new && mv {s.folder}/new {s.folder}/line\nexit 255\n"); (bin / "ssh").chmod(0o755)
  try:
    first, second = furb("sessions", "new", "."), furb("sessions", "new", ".")
    law(second.startswith(f"{first}-"), "a second session has the name", second)
    told = furb("--in", second, "say", f"/invite bob ssh-ed25519 {hashlib.sha256(b'bob').hexdigest()}")
    way = re.search(r"(?m)^ *furb (.*:/.*)$", told); law(way, "the invitation names no way in", told)
    for words, comes in (way[1].split(), True), (["--in", first, way[1].split()[-1]], False), ([way[1].split()[-1]], False):
      (s.folder / "line").unlink(missing_ok=True)
      pid, end = pty.fork()  # his window, whose link is written down in place of ssh
      if not pid: os.chdir(s.folder); os.execve(s.program, [s.program, *words], env)
      try: s.until("the link of a window", 40, (s.folder / "line").exists)
      finally: os.kill(pid, 9); os.waitpid(pid, 0); os.close(end)
      got = json.loads(furb("socket", "bob", said=(s.folder / "line").read_text()).splitlines()[0])
      law(("opened" in got) == comes and (comes or "nobody invited bob" in got["why"]), "furb", *words, "gives a guest", got)
  finally: subprocess.run(["pkill", "-KILL", "-f", f"serve {room.resolve()}"])
