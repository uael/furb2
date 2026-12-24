"""after.py: when a check was stopped or killed, what it started goes too.

`place` and `goes` of xtask/check/kills.py start it once for each process that opens a session, and tell it each folder by a line. The pipe between the two ends with that process, however it ended, also by a SIGKILL. Then each
daemon and each command that still runs on such a folder is ended. The folder goes too, but for a check that ended by itself, which says so in its last line: one with a fault leaves its folder on purpose, to be read.
What a killed check leaves can still write there for a moment, such as a clone of git that works from another folder, so the folder is taken away again until it is gone, for a minute at most. One that stays has a line in `after.log` beside all folders of checks.
No name is searched for but those of these folders, so nothing of a person and of another check is met. xtask/check/gone.py proves it."""
# /// script
# [tool.furb]  # no check: xtask/check/kills.py starts it
# ///
import ctypes, fcntl, re, os, shutil, signal, subprocess, sys, time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.tmp/after.log")
TURN = f"/tmp/furb-after-{os.getuid()}.lock"  # one look at a time on this machine: 24 side by side made each `ps` take 20 to 34 s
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

def listed():
  """Each process: its number, that of its parent, its terminal and its command."""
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
  every, pause, end = folders, 0.05, time.monotonic() + MOST
  while folders:
    with open(TURN, "a") as turn:
      fcntl.flock(turn, fcntl.LOCK_EX)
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

if __name__ == "__main__":
  *folders, last = [*sys.stdin.read().splitlines()] or [""]
  if last != "well": folders.append(last)
  over([folder for folder in folders if folder], last != "well")
