import signal, struct, subprocess

def frozen(s):
  """The daemon of a session hung with its lock held. `furb say` and `furb stop` waited for ever with no word, and somebody had to end a process by hand."""
  def furb(*words, most=60):
    got = subprocess.run([s.program, *words], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=most)
    return got.returncode, got.stdout, got.stderr
  law(s.answer(s.ask("a", "kept = 41\nanswer(1)")) == 1, "the session does not begin")
  hung = s.daemon.pid
  os.kill(hung, signal.SIGSTOP)
  say = subprocess.Popen([s.program, "say", "--key", "once", "/run kept + 1"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  try:
    told = say.stderr.readline()
    law("answers nothing" in told and "restart`" in told, "a command that waits for a daemon that hangs says", told)
    law(say.poll() is None, "it gave up, though the session can go on")
    code, out, why = furb("restart")
    law(code == 0 and "was ended" in out, "furb restart ends with", code, out, why)
    out, why = say.communicate(timeout=60)
    law(say.returncode == 0 and "42" in out, "what was said to the daemon that hung ends with", say.returncode, out, why)
    law(furb("say", "--key", "once", "/run kept + 1")[1] == out, "the words that were said before the restart count twice")
    s.daemon.wait(20)
    code, out, why = furb("restart")
    law(code == 0 and "was ended" in out, "a daemon that runs is not begun again by a restart:", code, out, why)
  finally:
    say.kill(); say.wait()
    try: os.kill(hung, signal.SIGCONT)
    except ProcessLookupError: pass
    [last] = struct.unpack("<I", (s.place / "lock").read_bytes()[:4])  # the daemon that the restart began is no child of this case
    if last != hung:
      try: os.kill(last, signal.SIGKILL)
      except ProcessLookupError: pass
  s.start(); s.until("socket", 60, s.open)
