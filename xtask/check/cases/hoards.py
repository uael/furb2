def hoards(s):
  """One command took all the memory of a machine, which then went down with all that ran on it."""
  s.gives("/config memory 0.3 place=session")
  (s.work / "holds.py").write_text("""import os, time
os.setsid(); all = bytearray(os.urandom(1 << 20) * 400)
open("new", "w").write(str(os.getpid())); os.rename("new", "holds"); time.sleep(600)""")
  why, one = s.answer(s.ask("a", "try: got = str(await bash('python3 holds.py & sleep 600'))\nexcept Refused as why: got = str(why)\nanswer([got, await bash('echo on')])"), most=60)
  law("GB of memory" in why and "ython" in why, "a command that takes too much memory gives", why)
  law(one == "on\n", "the next command gives", one)
  if s.file("holds"): s.dies("holds")
