def coldwake(s):
  """A wake that read nothing of the saved memory left each page to the loop, which waited there for the disk. With 40 agents each key took 6 to 14 s."""
  import os, pathlib, sys
  from breaks import checkpoint
  if sys.platform != "linux": return  # only there can a check have the system let go of what it holds of a file
  s.answer(s.ask("a", "import random\nkept = [random.randbytes(1_000_000) for _ in range(60)]\nanswer(1)")); s.rest(); checkpoint(s)
  pages, pid = s.place / "main/pages", s.daemon.pid
  s.until("its memory is on the disk", 30, lambda: pages.exists() and pages.stat().st_size > 60_000_000)
  held = lambda: int(pathlib.Path(f"/proc/{pid}/status").read_text().split("RssAnon:")[1].split()[0]) >> 10; full = held()
  s.send({"key": "off", "to": "main", "end": "rest"})
  s.until("its sandbox is gone", 30, lambda: held() < full - 40 and "main/pages" not in pathlib.Path(f"/proc/{pid}/maps").read_text())
  with pages.open("rb") as file: os.fsync(file.fileno()); os.posix_fadvise(file.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
  waits = lambda: int(pathlib.Path(f"/proc/{pid}/task/{pid}/stat").read_text().rsplit(")", 1)[1].split()[9]); was = waits()
  law(s.answer(s.ask("b", "answer(sum(sum(one[::4096]) for one in kept) > 0)")) is True, "it lost its memory")
  law((many := waits() - was) < 60, "the loop waited for the disk at so many pages:", many)
