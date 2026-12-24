"""after.py: when a check was stopped or killed, what it started goes too.

`place` and `goes` of xtask/check/kills.py start it once for each process that opens a session, and tell it each folder by a line. The pipe between the two ends with that process, however it ended, also by a SIGKILL. Then each
daemon and each command that still runs on such a folder is ended. The folder goes too, but for a check that ended by itself, which says so in its last line: one with a fault leaves its folder on purpose, to be read.
What a killed check leaves can still write there for a moment, such as a clone of git that works from another folder, so the folder is taken away again until it is gone, for a minute at most. One that stays has a line in `after.log` beside all folders of checks.
No name is searched for but those of these folders, so nothing of a person and of another check is met. xtask/check/gone.py proves it."""
# /// script
# [tool.furb]  # no check: xtask/check/kills.py starts it
# ///
import ctypes, fcntl, re, os, select, shutil, signal, subprocess, sys, time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.tmp/after.log")
TURN = f"/tmp/furb-look-{os.getuid()}.lock"  # one look at a time on this machine, since many side by side slow each other
MOST = 60  # seconds for what a stopped check left

def works(pid):
  """The folder in which a process works, from the system itself. `lsof` for all of them took a second at each look."""
  if sys.platform != "darwin":
    try: return os.readlink(f"/proc/{pid}/cwd")
    except OSError: return ""
  info = ctypes.create_string_buffer(2352)  # proc_vnodepathinfo of <sys/proc_info.h>: 152 bytes on the folder, then its path
  return info.raw[152:1176].split(b"\0")[0].decode(errors="replace") if LIB.proc_pidinfo(pid, 9, ctypes.c_uint64(0), info, 2352) > 0 else ""

LIB = ctypes.CDLL("/usr/lib/libproc.dylib") if sys.platform == "darwin" else None

def near(folder):
  """Whether a process works in this folder or runs a program of it, in some milliseconds and with no `ps`."""
  top = os.path.realpath(folder) + "/"
  return any((works(pid) + "/").startswith(top) or program(pid).startswith(top) for pid in pids())

def pids():
  """The number of each process, with no `ps`."""
  held = (ctypes.c_int * 65536)()
  return held[:LIB.proc_listallpids(held, ctypes.sizeof(held))] if LIB else [int(name) for name in os.listdir("/proc") if name.isdigit()]

def file(path):
  """What a file is under each of its names."""
  try: stat = os.stat(path)
  except OSError: return None
  return stat.st_dev, stat.st_ino

def programs():
  """Each file that a process runs, as `file` tells it, in some milliseconds: `lsof` took 7 to 29 s for it while the machine was busy. xtask/check/eye.py runs a furb under a name of its own."""
  return {file(path) for path in {program(pid) for pid in pids()}} - {None}

def program(pid):
  """The file of its program."""
  if not LIB:
    try: return os.readlink(f"/proc/{pid}/exe")
    except OSError: return ""
  path = ctypes.create_string_buffer(4096)
  return path.value.decode(errors="replace") if LIB.proc_pidpath(pid, path, 4096) > 0 else ""

class About(ctypes.Structure):
  """proc_bsdinfo of <sys/proc_info.h>."""
  _fields_ = [("head", ctypes.c_uint32 * 4), ("parent", ctypes.c_uint32), ("ids", ctypes.c_uint32 * 7), ("names", ctypes.c_char * 48), ("group", ctypes.c_uint32 * 3), ("terminal", ctypes.c_int32), ("rest", ctypes.c_uint32 * 2), ("began", ctypes.c_uint64 * 2)]

def words(pid, room=ctypes.create_string_buffer(1 << 20)):
  """The command of a process on macOS, as `ps` writes it, and nothing of its environment."""
  size = ctypes.c_size_t(len(room))
  if ctypes.CDLL(None).sysctl((ctypes.c_int * 3)(1, 49, pid), 3, room, ctypes.byref(size), None, ctypes.c_size_t(0)) or size.value < 4: return ""  # KERN_PROCARGS2 of <sys/sysctl.h>: how many words, the file of the program, zeros, then the words
  said = ctypes.string_at(room, size.value)
  return b" ".join(said[4:].partition(b"\0")[2].lstrip(b"\0").split(b"\0")[:int.from_bytes(said[:4], sys.byteorder)]).decode(errors="replace")

def listed():
  """Each process: its number, that of its parent, its terminal and its command. macOS is asked with no `ps`, which took seconds on a busy machine: 280 of these programs stood behind each other for it, and what the checks had left ran on for 13 minutes."""
  if LIB:
    one, rows = About(), []
    for pid in pids():
      if LIB.proc_pidinfo(pid, 3, ctypes.c_uint64(0), ctypes.byref(one), ctypes.sizeof(one)) > 0: rows.append([str(pid), str(one.parent), "??" if one.terminal == -1 else "tty", words(pid)])
    return rows
  said = subprocess.run(["ps", "-axo", "pid=,ppid=,tty=,command="], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout.splitlines()
  return [row for line in said if len(row := line.split(None, 3)) == 4]

def below(rows, those):
  """These processes, with all that they started and that still has them above it."""
  found = set()
  while those:
    found |= those
    those = {int(row[0]) for row in rows if int(row[1]) in found} - found
  return found

def lives(folders):
  """The daemons and the supervisors of these folders, with all that they started, and what works in one with no terminal: a command can outlive both, and names neither."""
  names, rows = "|".join(re.escape(name) for folder in folders for name in {folder, os.path.realpath(folder)}), listed()
  those = {int(row[0]) for row in rows if re.search(f" (serve|keep) (\\S+ )?({names})(/|$)", row[3]) or row[1] == "1" and re.search(f"(^| )({names})(/|\\s|$)", row[3])}  # one that lost its parent and names the folder is of the check too
  those |= {int(row[0]) for row in rows if row[2] in ("??", "?") and re.match(f"({names})(/|$)", works(int(row[0])))}
  return below(rows, those)

def ends(pid):
  """Ends a command that took too long, with all that it started."""
  with open(TURN, "a") as turn:
    fcntl.flock(turn, fcntl.LOCK_EX)
    for one in below(listed(), {pid}):
      try: os.kill(one, signal.SIGKILL)
      except OSError: pass

def over(folders, whole):
  """Ends what works in these folders, and takes them away when they are to go whole."""
  every, pause, end = folders, 0.05, None
  while folders:
    with open(TURN, "a") as turn:
      fcntl.flock(turn, fcntl.LOCK_EX)
      end = end or time.monotonic() + MOST  # from its first look on: one that waited a minute for that gave up after it, and what it had left stayed
      for pid in (those := lives(folders)):
        try: os.kill(pid, signal.SIGKILL)
        except OSError: pass
    if not those:
      for folder in folders if whole else (): shutil.rmtree(folder, ignore_errors=True)
      folders = [folder for folder in folders if whole and os.path.exists(folder)]
    if folders and time.monotonic() > end:
      with open(LOG, "a") as log: log.writelines(f"{time.strftime('%d %H:%M')} {folder} stays after {MOST} s, with {len(those)} processes\n" for folder in folders)
      break
    if folders: time.sleep(pause); pause = min(2, pause * 1.5)  # a daemon that ends can start one more command
  for folder in () if whole else every:
    if os.path.exists(f"{folder}/.of"): os.utime(f"{folder}/.of")  # aired() of xtask/check/kills.py takes it away an hour from now

def told():
  """Each line of who began this, until he ends. A copy of him, as one of a `Pool`, can hold the pipe open after him: one waited so for seven hours, and with it the daemons of its check."""
  said, parent = b"", int(sys.argv[1])  # he says who he is, since he can be dead before this begins
  while True:
    gone = os.getppid() != parent  # asked first, so what he wrote last is read
    if select.select([0], [], [], 0 if gone else 2)[0]:
      if not (more := os.read(0, 1 << 16)): break
      said += more
    elif gone: break
  return said.decode()

if __name__ == "__main__":
  *folders, last = [*told().splitlines()] or [""]
  if last != "well": folders.append(last)
  over([folder for folder in folders if folder], last != "well")
