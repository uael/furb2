def longsaid(s):
  """A long text went to a session that was busy for ten seconds. Half of it was sent and the rest never, so the words were lost and their command waited for ever."""
  import signal, subprocess
  daemon = s.daemon.pid
  os.kill(daemon, signal.SIGSTOP)
  say = subprocess.Popen([s.program, "say"], cwd=s.work, env=s.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  try:
    say.stdin.write(f"/run len({'x' * 300_000!r})"); say.stdin.close(); say.stdin = None
    law("answers nothing" in (told := say.stderr.readline()), "a text that the session does not take says", told)
    time.sleep(6)  # both bounds of the client are over by now
    os.kill(daemon, signal.SIGCONT)
    try: out, why = say.communicate(timeout=30)
    except subprocess.TimeoutExpired: law(False, "the session goes on, and who said a long text waits for ever")
    law((say.returncode, out.strip()) == (0, "300000"), "a long text that had to wait gives", say.returncode, out[-300:], why[-300:])
  finally: os.kill(daemon, signal.SIGCONT); say.kill(); say.wait()
