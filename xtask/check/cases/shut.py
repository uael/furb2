def shut(s):
  """One helper whose log did not open ended the daemon at each start, so nobody in the session worked."""
  import shutil, sqlite3
  def change(log, *lines):
    db = sqlite3.connect(log)
    for line in lines: db.execute(line).fetchall()
    db.commit(); db.close()
  def folder(log): log.unlink(); log.mkdir()
  def newer(log):
    db = sqlite3.connect(log); [[now]] = db.execute("pragma user_version"); db.close(); change(log, f"pragma user_version = {now + 1}")
  def texts(log):
    """The texts that its sandbox begins with are no JSON any more, and no saved memory stands for them."""
    log.with_name("pages").unlink(missing_ok=True); change(log, "update long set said = '[' where digest = (select base from life)")
  ways = {"kid0": ("a folder in its place", folder), "kid1": ("no right to read it", lambda log: log.chmod(0)), "kid2": ("a log of a newer furb", newer), "kid3": ("damaged texts", texts)}
  s.answer(s.ask("begin", f"answer(len(await asyncio.gather(*[start_agent(name) for name in {[*ways, 'other']}])))"), most=60)
  for name, key in [(name, s.ask(f"b{name}", "x = 41\nanswer(1)", to=name)) for name in (*ways, "other")]: s.answer(key, name, 60)
  s.rest(); s.end()
  for name, (_, harm) in ways.items():
    log = s.place / name / "log"; change(log, "pragma wal_checkpoint(truncate)"); shutil.copy(log, log.with_name("kept"))
    shutil.rmtree(log.with_name("spares"), ignore_errors=True)  # with one, a damaged log goes on from there, as the case spare holds
    harm(log)
  try: s.begin_again()
  except Exception as why: law(False, "the session does not open:", str(why)[-200:], s.told()[-300:])
  law(s.answer(s.ask("c", "answer(3)"), most=60) == 3, "main does not work"); law(s.answer(s.ask("d", "answer(x)", to="other"), "other", 60) == 41, "another helper does not work")
  asked = {name: s.ask(f"e{name}", f"try: answer(await asyncio.wait_for(ask(str, 'say it', '{name}'), 50))\nexcept Refused as why: answer(str(why))") for name in ways}
  tells = lambda name: s.rows(f"select said from entry where key like 'not open {name} %'")
  for name, (how, _) in ways.items():
    got = str(s.answer(asked[name], most=60)); law(got.startswith(f"{name} cannot go on: " if how == "damaged texts" else f"no agent is named {name}"), "with", how, "main hears of its ask", got)
    if how != "damaged texts":  # its log opens, and only its sandbox does not
      told = [json.loads(text) for [text] in tells(name)]
      law(len(told) == 1 and told[0][2] == "@people" and str(s.place / name / "log") in told[0][4] and "all others go on without it" in told[0][4], "with", how, "people read", told)
  s.again(); law(all(len(tells(name)) == 1 for name, (how, _) in ways.items() if how != "damaged texts"), "one more start tells it again")
  s.end()
  for name in ways:
    log = s.place / name / "log"
    if log.is_dir(): log.rmdir()
    for one in (log, log.with_name("log-wal"), log.with_name("log-shm")): one.unlink(missing_ok=True)
    log.with_name("kept").rename(log); log.chmod(0o600)
  s.begin_again()
  for name, key in [(name, s.ask(f"f{name}", "answer(x + 1)", to=name)) for name in ways]: law(s.answer(key, name, 60) == 42, "after the repair of", ways[name][0], "it does not go on with what it knew")
