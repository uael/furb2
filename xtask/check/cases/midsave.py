def midsave(s):
  """A newer furb took over while a saved memory went to the disk: the new program began only once the system had let go of that file, and a session of forty agents stood still for 12 s."""
  from after import listed
  pages, new, kept = (s.place / "main" / name for name in ("pages", "pages.new", "pages.kept"))
  def works(what, there):
    """Let it compute until so much work came that its memory is saved."""
    for n in range(60):
      s.answer(s.ask(f"{what}{n}", "n = 0\nfor i in range(1_500_000): n += i\nanswer(1)"), most=120); end = time.time() + 0.3
      while time.time() < end:
        if there(): return
        time.sleep(0.02)
    law(False, "no memory was saved, so this proves nothing")
  works("first", pages.is_file); s.until("the furb of now", 60, lambda: s.note()["opened"]); was = s.note()["good"]
  # The next save copies what stands and changes some pages of it. It waits at a pipe that nobody writes, as at a disk that is busy.
  pages.rename(kept); os.mkfifo(pages); new.write_text("")
  works("next", lambda: not new.exists())
  def readies():
    try: s.send({"key": f"poke{time.time()}", "to": "main", "stop": "none"})  # with nobody there it looks once a minute
    except Exception: pass  # its socket is between two furbs
    return any(" warm " in row[3] and str(s.folder) in row[3] for row in listed())
  s.rebuild(); s.until("a newer furb that is made ready", 90, readies); s.until("a newer furb that is ready", 90, lambda: not readies()); time.sleep(2)
  law(s.note()["good"] == was, "the newer furb took over while a memory went to the disk")
  law(s.answer(s.ask("meanwhile", "answer(7)"), most=30) == 7, "nobody was answered while a memory went to the disk")
  try: writer = os.open(pages, os.O_WRONLY | os.O_NONBLOCK)
  except OSError: law(False, "no save waited at the pipe, so this proves nothing")
  kept.replace(pages); os.close(writer)
  s.until("the newer furb", 60, lambda: s.note()["good"] != was and s.note()["opened"])
  law(s.answer(s.ask("after", "answer(8)"), most=60) == 8, "it does not work in the newer furb")
