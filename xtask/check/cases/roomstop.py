import subprocess, time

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
  # A program that only sleeps has no open call, and goes on with its next command once it wakes.
  (s.folder / "h/kits/scripted/words").write_text("await bash('echo on > asleep')\nawait asyncio.sleep(15)\nawait bash('echo on > later')")
  s.send({"key": "sleeps", "to": "main", "say": "look again later"})
  s.until("sleep of the program", 40, lambda: s.file("asleep") and s.quiet())
  told = stop()
  law("what main does in the room" in told, "while a program sleeps it says", told)
  law(stop() == "nothing goes on here", "after that stop it says", stop())
  time.sleep(16)
  law(not s.file("later"), "the program woke after the stop and went on")
