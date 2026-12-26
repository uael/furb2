"""starts.py [SECONDS]: who starts processes on this Mac, in 12 s: the oldest parent that was there before, and what it began, so that one script of many agents is one row. Each one that lives longer than a look is seen: about half of them.

A processor that is busy in the system and not in programs often pays for these: 176 a second came with 30 to 40 % of it. `top -l 2 -s 5 -c d -stats pid,command,cpu,sysbsd -o sysbsd` names who makes the most system calls."""
import collections, ctypes, re, sys, time

if sys.platform != "darwin": sys.exit("this looks by libproc, which only macOS has")
LIB, ROOM = ctypes.CDLL("/usr/lib/libproc.dylib"), (ctypes.c_int * 8192)()
class Info(ctypes.Structure):  # proc_bsdinfo of sys/proc_info.h
  _fields_ = [("head", ctypes.c_uint32 * 4), ("parent", ctypes.c_uint32), ("ids", ctypes.c_uint32 * 7), ("short", ctypes.c_char * 16), ("name", ctypes.c_char * 32), ("rest", ctypes.c_uint32 * 6), ("began", ctypes.c_uint64 * 2)]

def about(pid):
  """The parent and the name of a process, or nothing of one that is gone."""
  one = Info()
  return (one.parent, (one.name or one.short).decode(errors="replace")) if LIB.proc_pidinfo(pid, 3, 0, ctypes.byref(one), ctypes.sizeof(one)) > 0 else (0, "gone")

def words_of(pid):
  """The command of a process, or nothing of one that is gone."""
  size, room = ctypes.c_size_t(1 << 18), ctypes.create_string_buffer(1 << 18)
  if LIB.sysctl((ctypes.c_int * 3)(1, 49, pid), 3, room, ctypes.byref(size), None, 0): return ""
  return b" ".join(room.raw[4:size.value].partition(b"\0")[2].lstrip(b"\0").split(b"\0")[:int.from_bytes(room.raw[:4], "little")]).decode(errors="replace")

def kind(text):
  """What a command is, without what differs from run to run. A script of furb says it in its first comment."""
  said = re.search(r"\n# ([^\n]{5,60})", text)
  return "# " + said[1] if said else re.sub(r"[0-9a-f]*\d{2,}[0-9a-f]*", "N", " ".join(text.split()))[-110:]

def living(): return set(ROOM[:LIB.proc_listallpids(ROOM, ctypes.sizeof(ROOM))])

def main():
  seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 12
  known = {pid: about(pid) for pid in living()}
  old, said, new, until = set(known), {}, [], time.time() + seconds
  while time.time() < until:
    for pid in living() - known.keys(): known[pid] = about(pid); said[pid] = words_of(pid); new.append(pid)
  def began(pid):
    chain = [pid]
    while (up := known.get(chain[-1], (0,))[0]) > 1 and up not in old and len(chain) < 15: chain.append(up)
    script = next((said[one] for one in chain if "\n# " in said.get(one, "")), said.get(chain[-1], ""))
    return f"{known[up][1] if up in old and up > 1 else 'one that is gone'} > {kind(script) or known[pid][1]}"
  print(f"{len(new)} seen in {seconds:.0f} s", *(f"{many:5} {who}" for who, many in collections.Counter(map(began, new)).most_common(20)), sep="\n")
  print(*(f"{name} {many}" for name, many in collections.Counter(known[pid][1] for pid in new).most_common(12)), sep=", ")

if __name__ == "__main__": main()
