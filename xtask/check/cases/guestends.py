def guestends(s):
  """What the words of a guest began in the room went on after his right was gone, and the owner read that the invitation ended."""
  (s.folder / "h/kits/scripted/words").write_text("await bash('echo $$ > begun; sleep 600')\n\fsay('done')")
  s.allow("bob")
  s.send({"key": "words", "to": "main", "say": "work for an hour"}, who="bob")
  s.until("command that his words began", 40, lambda: s.file("begun"))
  s.allow("bob", "nothing")
  s.dies("begun", 20)
  s.until("end of all that his words began", 20, s.quiet)
