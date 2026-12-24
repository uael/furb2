def paidfor(s):
  """A command that `furb run` could not stop took the answer along: stdout stayed empty and the exit code was 1, so a script paid for the whole task again."""
  import signal, subprocess
  (s.folder / "h/kits/scripted/words").write_text("""a = bash("echo $$ > number; sleep 600")
await bash(f'while [ ! -s number ]; do sleep 0.05; done; chmod 500 "$TMPDIR/../jobs/{a.id}"')
answer("worth it")""")
  try:
    got = subprocess.run([s.program, "run", "--model", "scripted", "go"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    law((got.returncode, got.stdout) == (0, "worth it\n"), "the run gives", got.returncode, got.stdout, got.stderr[-600:])
    law("may still go on: " in got.stderr, "nothing says what still runs:", got.stderr[-600:])
  finally:
    for folder in (s.folder / "h/sessions").glob("*/main/jobs/bash*"): folder.chmod(0o700)
    if s.file("number"):
      try: os.killpg(int(s.file("number")), signal.SIGKILL)
      except ProcessLookupError: pass
