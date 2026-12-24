import subprocess

def roomstop(s):
  """`furb stop` said that nothing goes on while the model still answered words of a person in the room, and it went on and was paid for."""
  (s.folder / "h/kits/scripted/words").write_text("await bash('sleep 600')\n\fsay('done')")
  def stop():
    got = subprocess.run([s.program, "stop"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(got.returncode == 0, "it ends with", got.returncode, got.stderr)
    return got.stdout.strip()
  s.send({"key": "words", "to": "main", "say": "work for an hour"})
  s.until("command of a reply that still comes", 40, lambda: {name[:4] for _, name in s.calls()} >= {"repl", "bash"})
  told = stop()
  law("what main does in the room" in told, "it says", told)
  s.until("end of all", 20, s.quiet)
  law(stop() == "nothing goes on here", "at rest it says", stop())
