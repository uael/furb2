def warmlogs(s):
  """A newer furb read each log from a cold disk while the session waited for it: 49 s with 333 logs. What makes it ready reads them before."""
  import ctypes, mmap, os, sqlite3, subprocess, sys
  warm = lambda *place: subprocess.run([s.program, "warm", *map(str, place)], env=s.env, cwd=s.folder, capture_output=True, text=True, timeout=120)
  law((got := warm()).returncode == 0 and got.stdout, "a session that was started from a folder with no session of its own takes no newer furb:", got.stderr[-400:])
  if sys.platform != "linux": return  # only there can a check have the system let go of what it holds of a file
  s.answer(s.ask("a", "answer(1)")); s.rest(); s.end(); log = s.place / "main/log"
  db = sqlite3.connect(log); db.execute("pragma wal_checkpoint(truncate)").fetchall(); db.close()
  def held():
    """How many pages of the log are in memory."""
    with log.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_COPY) as pages:
      many = (len(pages) + mmap.PAGESIZE - 1) // mmap.PAGESIZE; each = (ctypes.c_ubyte * many)(); start = ctypes.c_char.from_buffer(pages)
      failed = ctypes.CDLL(None, use_errno=True).mincore(ctypes.c_void_p(ctypes.addressof(start)), ctypes.c_size_t(len(pages)), each); del start
      law(not failed, "nobody can say what is in memory:", os.strerror(ctypes.get_errno())); return sum(one & 1 for one in each)
  with log.open("rb") as file: os.fsync(file.fileno()); os.posix_fadvise(file.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
  law((was := held()) == 0, "so many pages stayed in memory, so this proves nothing:", was)
  got = warm(s.place)
  law(got.returncode == 0 and got.stdout, "it made nothing ready:", got.stderr[-400:])
  law((now := held()) > 3, "it read so many pages of the log:", now)
  s.begin_again()
