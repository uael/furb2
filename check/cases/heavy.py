def heavy(s):
  """A message of 40 MB was sent again and again for ever, and who sent it read nothing."""
  import subprocess
  got = subprocess.run([os.environ["FURB_BIN"], "ask"], input="x" * (40 << 20), cwd=s.work, env=s.env, capture_output=True, text=True, timeout=25)
  law(got.returncode == 1 and "put it into a file" in got.stderr, "it ended with", got.returncode, got.stderr[-300:])
  law(s.answer(s.ask("a", "answer(1)")) == 1, "the session does not go on")
