def oldbase(s):
  """An agent whose first memory an older furb had made in the home of the person stood still at a row of its past once it had to play that again: a newer furb made that memory anew in its own folder, where each object lay elsewhere, so a set gave its members in another order."""
  law(s.answer(s.ask("first", "answer(1)")) == 1, "it answers nothing"); s.rest(); s.end()
  old, own = s.folder / "h/snapshots", s.folder / "root/snapshots"
  had = {one.name for one in old.iterdir()}; own.mkdir()
  law(had, "no first memory stands in", old)
  (s.place / "main/pages").unlink(missing_ok=True); s.begin_again()
  law(s.answer(s.ask("second", "answer(2)")) == 2, "with no saved memory it answers nothing")
  law(not (anew := had & {one.name for one in own.iterdir()}), "a newer furb makes the first memory of a living agent anew", anew)
