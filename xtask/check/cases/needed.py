def needed(s):
  """The other half of `atrest`: a session at rest that ended with a timer or an open question in it woke nobody, and nobody could answer."""
  import subprocess
  s.end(); (s.folder / "h/furb.toml").open("a").write("\nclose = 0\n"); s.begin()
  def ends():
    """Whether the process ends by itself, with no fault."""
    try: return s.daemon.wait(30) == 0
    except subprocess.TimeoutExpired: return False
  def stays(what):
    time.sleep(12)
    law(s.daemon.poll() is None, f"the process ended though {what}", s.told())
  s.ask("timer", "loop().call_later(14, lambda: print('RUNG'))\nanswer(1)")
  stays("a timer is set")
  law(ends(), "the timer rang, and the process still stands", s.calls()); s.begin_again()
  s.ask("asks", "answer(await ask(bool, 'Red?', '@people'))")
  stays("a question waits for a person")
  s.send({"key": "stop", "stop": ""})
  law(ends(), "the question was stopped, and the process still stands", s.calls()); s.begin_again()
