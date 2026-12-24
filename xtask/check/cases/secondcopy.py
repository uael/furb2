def secondcopy(s):
  """The disk with the sessions was gone, and each session with it. By a setting each one is copied to another disk while it works, and opens there with all that it knew."""
  import shutil, sqlite3
  to = s.folder / "other disk"; to.mkdir()
  with open(s.folder / "h/furb.toml", "a") as f: f.write(f"kits.copies.on = true\nkits.copies.minutes = 0.05\nkits.copies.to = '{to}'\n")
  s.again()
  at = to / s.place.name / "main/log"
  def holds(words):
    """Whether the copy, read with nothing beside it, holds a row with these words."""
    if not at.exists(): return False
    db = sqlite3.connect(f"{at.as_uri()}?mode=ro&immutable=1", uri=True)
    try: return db.execute("select count(*) from entry where instr(said, ?)", (words,)).fetchone()[0]
    finally: db.close()
  told = lambda words: [row for row, in s.rows("select said from entry where kind = 'say'") if words in row]
  law(s.answer(s.ask("first", "kept = 41", "answer(kept)")) == 41, "the first ask gives", s.said("answer"))
  s.until("a copy with the first ask", 30, lambda: holds("kept = 41"))
  to.rename(s.folder / "away")
  s.answer(s.ask("second", "kept += 1", "answer(kept)"))
  s.until("a word that the disk is gone", 60, lambda: told("is not copied to")); time.sleep(8)
  law(len(told("is not copied to")) == 1, "a disk that stays away is told", len(told("is not copied to")), "times")
  (s.folder / "away").rename(to)
  s.until("a word that it is copied again", 60, lambda: told("again."))
  s.until("a copy with the second ask", 60, lambda: holds("kept += 1"))
  s.end(); shutil.rmtree(s.place); shutil.copytree(to / s.place.name, s.place); s.begin_again()
  law(s.answer(s.ask("third", "answer(kept)")) == 42, "the session that came back from the copy gives", s.said("answer"))
