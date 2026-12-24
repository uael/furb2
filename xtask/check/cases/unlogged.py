def unlogged(s):
  """A log that was lost with each of its copies closed the session for good, though the last request to its model held its past. Once it began anew instead, a new command got the output of an old one."""
  s.answer(s.ask("a", "answer((await bash('echo old')).strip())"))
  s.send({"key": "word", "to": "main", "say": "paint the door blue"}); s.until("a reply to it", 30, lambda: s.rows("select 1 from log where key like 'done reply%'")); s.rest(); s.end()
  os.rename(s.place / "main/spares", s.folder / "spares")  # with a spare it goes on, as the case spare holds
  for one in (s.place / "main").glob("log*"): one.unlink()
  s.begin_again()
  law((got := s.answer(s.ask("b", "answer((await bash('echo new')).strip())"))) == "new", "a new command gave", got)
  [(text,)] = s.rows("select said from entry where key like 'log.lost%'")
  asked = sorted((s.place / "main/jobs").glob("reply*/ask.json"), key=lambda one: one.stat().st_mtime)
  law(any(str(one) in text and "paint the door blue" in one.read_text() for one in asked), "the agent does not read where its past stands:", text)
  law("paint the door blue" in (s.place / "main/words.jsonl").read_text() and "words.jsonl" in text, "it does not read where the words of people stand:", text)
  s.rest(); s.again(); law(s.answer(s.ask("c", "answer((await bash('echo more')).strip())")) == "more", "after one more start it goes on wrongly")
