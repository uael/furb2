def kidhelps(s):
  """The main agent could not go on, and a person asked another one for help. The session kept his question and that agent worked on it, but `furb ask` ended at once and never gave the answer that was paid."""
  import sqlite3, subprocess
  law(s.answer(s.ask("a", "await bash('echo one')\nanswer(await start_agent('kid'))"), most=60) == "kid", "no other agent began")
  s.until("creation of kid", 40, lambda: s.created("kid")); s.rest(); s.end()
  db = sqlite3.connect(s.place / "main/log")
  with db: law(db.execute("update log set said = replace(said, 'echo one', 'echo two') where kind = 'bash' and said like '%echo one%'").rowcount == 1, "its past was not changed, so this proves nothing")
  db.close(); (s.place / "main/pages").unlink(missing_ok=True)
  (s.folder / "h/kits/scripted/words").write_text("answer('helped')")
  s.begin_again()
  def furb(*words):
    got = subprocess.run([s.program, *words], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return got.returncode, got.stdout, got.stderr
  for _ in range(2):  # the second one meets a main agent that stood still long before
    got = furb("ask", "why does it stand still?")
    law(got[0] == 1 and "cannot go on" in got[2] and " rollback`" in got[2], "a question to the agent that stands still gives", got)
  got = furb("ask", "@kid why does main stand still?")
  law(got[:2] == (0, "helped\n"), "a question to the other agent gives", got)
