def packaged(s):
  """A furb in whose folder nobody may write, as one that belongs to the system or that runs behind a wall, stood still at its start: it wanted to keep the first memories there. They go to the home of the person then."""
  import shutil
  own, home = s.folder / "root/snapshots", s.folder / "h/snapshots"
  s.end(); shutil.rmtree(s.place); home.is_symlink() and home.unlink(); shutil.rmtree(home, ignore_errors=True); own.mkdir(); own.chmod(0o555)
  try:
    s.begin_again(); law(s.answer(s.ask("first", "answer(1)")) == 1, "a furb that may not write into its folder answers nothing")
    law(not [*own.iterdir()] and [*home.iterdir()], "no first memory stands in the home, so this proves nothing")
  finally: own.chmod(0o755)
