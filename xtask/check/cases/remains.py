def remains(s):
  """A part of a command had left its group, so it ran on after the limit of that command, and what the agent read said nothing of it."""
  (s.work / "stays.py").write_text("""import os, time
os.setsid(); open("new", "w").write(str(os.getpid())); os.rename("new", "stays"); time.sleep(120)""")
  for most in 3, 30:  # on a busy machine the first limit can come before that part has left
    why = s.answer(s.ask(f"a{most}", f"try: got = str(await bash('python3 stays.py & sleep 600', timeout={most}))\nexcept Refused as why: got = str(why)\nanswer([got, str(inbox)])"), most=90)
    if s.file("stays"): break
  law(s.file("stays"), "no part of it left its group, so this proves nothing:", why)
  os.kill(int(s.file("stays")), 9)
  out, told = why
  law("its timeout" in out and "a part of it still runs" in told, "a command that leaves something behind gives", why)
  law("still runs" not in out, "what furb says stands in the output of the command:", out)
