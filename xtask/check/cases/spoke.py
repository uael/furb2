import subprocess, time

def spoke(s):
  """A window could not say which answer in another session was not read yet, since the one time that the list gave moved with housekeeping too."""
  def row():
    told = json.loads(subprocess.run([s.program, "sessions", "--json"], cwd=s.folder, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=60).stdout)
    return next(one for one in told["sessions"] if one["id"] == s.place.name)
  def runs(key, program):
    """Has a program run, until the list knows of all that it did."""
    count = lambda: s.rows("select count(*) from entry where kind = 'command'")[0][0]
    before = count(); s.send({"key": key, "to": "main", "command": f"/run {program}"}); s.until(key, 40, lambda: count() > before and s.quiet()); time.sleep(0.5)
    return row()["said"]
  law((now := runs("one", "1")) is None, "with nothing said to anybody it has", now)
  law((now := runs("other", "say('go on', 'main')")) is None, "with a word to an agent alone it has", now)
  runs("tell", "say('It is red')"); said = s.until("time of the word to people", 40, lambda: row()["said"])
  law(abs(time.time() - said) < 60, "after a word to people it has", said)
  law((now := runs("two", "2")) == said, "with housekeeping alone it went from", said, "to", now)
  s.end(); s.begin_again()
  law((now := runs("three", "3")) == said, "after a kill it went from", said, "to", now)
  s.ask("red", "answer('so')"); s.until("the answer", 40, lambda: (row()["said"] or 0) > said)
