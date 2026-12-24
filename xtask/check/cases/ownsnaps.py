def ownsnaps(s):
  """The home of a person held 273 first memories after two days, 5.3 GB: each newer furb made its own there, and nothing took one away."""
  import shutil
  own, home = s.folder / "root/snapshots", s.folder / "h/snapshots"
  s.end(); shutil.rmtree(s.place); home.is_symlink() and home.unlink(); shutil.rmtree(home, ignore_errors=True); own.mkdir()
  s.begin_again(); law(s.answer(s.ask("first", "answer(1)")) == 1, "a furb with a folder for its first memories answers nothing"); s.rest()
  had = {one.name: one.stat().st_mtime_ns for one in own.iterdir()}
  law(had and not home.exists(), "the first memories stand in", list(had), "of the furb and in", home.exists() and [one.name for one in home.iterdir()], "of the home")
  s.again(); law(s.answer(s.ask("second", "answer(2)")) == 2, "after a start it does not go on")
  law({one.name: one.stat().st_mtime_ns for one in own.iterdir()} == had, "a start makes them again")
