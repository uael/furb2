def paired(s):
  """Of two sessions in one folder the words for one, or its new start, must leave the log and the daemon of the other as they are."""
  import sqlite3, subprocess
  two = s.place.with_name(f"{s.place.name}-two")
  def held(place):
    db = sqlite3.connect(f"file:{place}/main/log?mode=ro", uri=True)
    try: return db.execute("select kind, said from entry where kind in ('message', 'ask', 'reply', 'say', 'stop')").fetchall()
    finally: db.close()
  def says(place, words):
    got = subprocess.run([s.program, "--in", place.name, "say", words], env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(not got.returncode, "furb --in", place.name, "says", got.stdout + got.stderr)
    s.until(words, 60, lambda: words in str(held(place)))
  s.answer(s.ask("a", "answer(1)")); s.rest()
  other = subprocess.Popen([s.program, "serve", str(s.work), "two"], env=s.env, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  try:
    s.until("the second session", 60, lambda: (two / "socket").exists() and held(two) is not None)
    was = held(s.place); says(two, "words for the second")
    law(held(s.place) == was and s.daemon.poll() is None, "what was said in the second one reached the first one:", held(s.place)[len(was):])
    says(s.place, "words for the first"); s.rest(); s.again(); law(s.answer(s.ask("b", "answer(2)")) == 2, "the first one gave no answer")
    law("words for the first" not in str(held(two)) and other.poll() is None, "the second one has", held(two)[-3:], "and its daemon ended with", other.poll())
  finally: other.kill(); other.wait()
