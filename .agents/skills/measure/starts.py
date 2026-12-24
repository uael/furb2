"""starts.py: who starts processes on this Mac, by the oldest parent that was there before, in 12 s. Each one that lives longer than a look is seen: about half of them.

A processor that is busy in the system and not in programs often pays for these: 176 a second came with 30 to 40 % of it. `top -l 2 -s 5 -c d -stats pid,command,cpu,sysbsd -o sysbsd` names who makes the most system calls."""
import collections, ctypes, subprocess, sys, time

if sys.platform != "darwin": sys.exit("this looks by libproc, which only macOS has")
LIB, ROOM = ctypes.CDLL("/usr/lib/libproc.dylib"), (ctypes.c_int * 8192)()
class Info(ctypes.Structure):  # proc_bsdinfo of sys/proc_info.h
  _fields_ = [("head", ctypes.c_uint32 * 4), ("parent", ctypes.c_uint32), ("ids", ctypes.c_uint32 * 7), ("short", ctypes.c_char * 16), ("name", ctypes.c_char * 32), ("rest", ctypes.c_uint32 * 6), ("began", ctypes.c_uint64 * 2)]

def about(pid):
  """The parent and the name of a process, or nothing of one that is gone."""
  one = Info()
  return (one.parent, (one.name or one.short).decode(errors="replace")) if LIB.proc_pidinfo(pid, 3, 0, ctypes.byref(one), ctypes.sizeof(one)) > 0 else (0, "gone")

def living(): return set(ROOM[:LIB.proc_listallpids(ROOM, ctypes.sizeof(ROOM))])

def main():
  words = {int(pid): text for pid, _, text in (row.strip().partition(" ") for row in subprocess.run(["ps", "-Awwo", "pid=,command="], capture_output=True, text=True, errors="replace").stdout.splitlines())}
  known, new, until = {pid: about(pid) for pid in living()}, [], time.time() + 12
  while time.time() < until:
    for pid in living() - known.keys(): known[pid] = about(pid); new.append(pid)
  def starter(pid):
    for _ in range(9):
      pid = known.get(pid, (0,))[0]
      if pid in words: return f"{pid} {words[pid][:150]}" if pid > 1 else "one that is gone"
    return "one that is gone"
  print(f"{len(new)} seen in 12 s", *(f"{many:5} {who}" for who, many in collections.Counter(map(starter, new)).most_common(12)), sep="\n")
  print(*(f"{name} {many}" for name, many in collections.Counter(known[pid][1] for pid in new).most_common(12)), sep=", ")

if __name__ == "__main__": main()
