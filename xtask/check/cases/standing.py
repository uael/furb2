def standing(s):
  """The list of all sessions named each one and never said how it stands, so who wanted to know which one waits for him opened one after the other."""
  import signal, sqlite3, subprocess
  def row():
    got = subprocess.run([s.program, "sessions", "--json"], cwd=s.folder, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(got.returncode == 0, "the list ends with", got)
    return next(one for one in json.loads(got.stdout)["sessions"] if one["id"] == s.place.name)
  def stands(state): return s.until(f"state {state}, not {row()}", 40, lambda: (now := row())["state"] == state and now)
  law(stands("rests")["asks"] == [], "at rest it asks", row())
  s.send({"key": "long", "to": "main", "command": "/bash sleep 600"}); stands("works")
  s.send({"key": "end", "to": "main", "stop": ""}); stands("rests")
  law(s.answer(s.ask("a", "answer(await start_agent('kid'))"), most=60) == "kid", "no other agent began")
  s.until("creation of kid", 40, lambda: s.created("kid")); s.send({"key": "name", "to": "kid", "rename": "ann"})
  s.send({"key": "asks", "to": "ann", "command": "/run await ask(str, 'Which door?\\nRed or blue', '@people')"})
  now = stands("asks"); law([[who, text] for who, call, text in now["asks"]] == [["ann", "Which door?"]], "it asks", now)
  law(abs(now["at"] - time.time()) < 60, "it last heard something at", now["at"])
  s.send({"key": "red", "to": "ann", "answer": now["asks"][0][1], "value": "red"}); stands("rests")
  s.send({"key": "pause", "to": "main", "command": "/pause"}); law("main" in stands("paused")["why"], "a pause says", row())
  s.send({"key": "wake", "to": "main", "command": "/resume"}); stands("rests")
  os.kill(s.daemon.pid, signal.SIGSTOP)
  try: stands("silent")
  finally: os.kill(s.daemon.pid, signal.SIGCONT)
  stands("rests"); s.ask("b", "bob = await start_agent('bob')\nawait ask(str, 'work', bob, first_programs=[\"await bash('touch up; sleep 60')\"])"); s.until("work", 40, lambda: s.file("up") is not None); s.end(); stands("works")  # its command goes on
  db = sqlite3.connect(s.place / "bob/log")
  with db: law(db.execute("update log set said = replace(said, 'sleep 60', 'sleep 61') where kind = 'bash' and said like '%touch up; sleep 60%'").rowcount == 1, "its past was not changed, so this proves nothing")
  db.close(); (s.place / "bob/pages").unlink(missing_ok=True); s.begin_again(); s.send({"key": "hi", "to": "bob", "ask": "hi", "answer_type": "str"})
  law("bob" in stands("halted")["why"], "who cannot go on is told as", row())
