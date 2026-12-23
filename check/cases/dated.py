def dated(s):
  """An agent knew no date, and ran `date` to judge a note of today."""
  import datetime
  (s.folder / "h/kits/scripted/words").write_text("answer([t[1] for t in history if t[0] == 'turn'][-1])")
  before = datetime.datetime.now(datetime.UTC)
  [asked] = s.send({"key": "a", "to": "main", "ask": "work", "answer_type": "str"})
  told = s.answer(f"ask{asked['row']}")
  after = datetime.datetime.now(datetime.UTC)
  law(any(f"on {at:%a %d %B %Y, %H:%M} UTC, on {os.uname().sysname.lower().replace('darwin', 'macos')} " in told for at in (before, after)), "the date and the system in its turn are", told)
