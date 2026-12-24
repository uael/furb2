def remains(s):
  """A part of a command had left its group, so it ran on after the limit of that command, and what the agent read said nothing of it."""
  (s.work / "stays.py").write_text("""import os, time
os.setsid(); open("new", "w").write(str(os.getpid())); os.rename("new", "stays"); time.sleep(120)""")
  for most in 3, 30:  # on a busy machine the first limit can come before that part has left
    why = s.answer(s.ask(f"a{most}", f"try: got = str(await bash('python3 stays.py & sleep 600', timeout={most}))\nexcept Refused as why: got = str(why)\nanswer(got)"), most=90)
    if s.file("stays"): break
  law(s.file("stays"), "no part of it left its group, so this proves nothing:", why)
  os.kill(int(s.file("stays")), 9)
  law("longer than its limit" in why and "a part of it still runs" in why, "a command that leaves something behind gives", why)
