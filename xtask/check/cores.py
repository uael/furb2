"""cores.py [SECONDS]: who uses the processor of this Mac now, and who begins programs, by the agent of furb whose command it is and whether that holds a place.

A load says nothing of it, and `ps` misses each program that ends between two looks. So this counts for each process also what its ended children used, as the kernel keeps it."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: a person or an agent calls it
# ///
import collections, ctypes, re, subprocess, sys, time

class Usage(ctypes.Structure): _fields_ = [("uuid", ctypes.c_uint8 * 16), *((f"n{n}", ctypes.c_uint64) for n in range(16))]  # rusage_info_v1 of <sys/resource.h>

LIB = ctypes.CDLL("/usr/lib/libproc.dylib") if sys.platform == "darwin" else None

def used(pid):
  """The seconds of a process and of its ended children, in all and in the system, then the same of these children alone."""
  if LIB.proc_pid_rusage(pid, 1, ctypes.byref(got := Usage())): return 0, 0, 0, 0
  return tuple(n * 125 / 3e9 for n in (got.n0 + got.n1 + got.n10 + got.n11, got.n1 + got.n11, got.n10 + got.n11, got.n11))

def begun(seconds):
  """Each program that begins meanwhile and lives for some milliseconds, as its number, its parent and its name."""
  ids, info, had, found, until = (ctypes.c_int * 20000)(), ctypes.create_string_buffer(136), None, [], time.monotonic() + seconds
  while time.monotonic() < until:
    now = {*ids[:LIB.proc_listallpids(ids, ctypes.sizeof(ids))]}
    for pid in now - (now if had is None else had):
      if LIB.proc_pidinfo(pid, 3, ctypes.c_uint64(0), info, 136) > 0: found.append((pid, int.from_bytes(info.raw[16:20], "little"), info.raw[48:64].split(b"\0")[0].decode(errors="replace")))
    had = now; time.sleep(0.004)
  return found

def look():
  rows = (row.split(None, 2) for row in subprocess.run(["ps", "-axo", "pid=,ppid=,command="], stdout=subprocess.PIPE, universal_newlines=True, errors="replace").stdout.splitlines())
  return {int(row[0]): (int(row[1]), row[2], *used(int(row[0]))) for row in rows if len(row) == 3}

def whose(pid, those):
  chain = []
  while pid > 1 and pid in those and len(chain) < 30: chain.append(those[pid][1]); pid = those[pid][0]
  for one in reversed(chain):
    if found := re.search(r"/sessions/[0-9a-f]+/([\w-]+)/jobs/", one): return f"{found[1]}, {'in a place' if any('team.py heavy' in one for one in chain) else 'outside of the places'}: {next((re.sub(r'^bash -o pipefail -c ', '', one) for one in reversed(chain) if one.startswith('bash -o pipefail')), chain[0])[:110]}"
  return re.sub(r"\d{3,}|[0-9a-f]{8,}", "N", chain[-1])[:110] if chain else "ended"

def main():
  if sys.platform != "darwin": sys.exit("it reads the counters of macOS: elsewhere take pidstat")
  if sys.argv[2:] or not "".join(sys.argv[1:] or "1").isdecimal(): sys.exit(__doc__)
  most = int(sys.argv[1]) if sys.argv[1:] else 10
  before, began, first = look(), time.monotonic(), subprocess.Popen(["true"])
  new = begun(most)
  after, took, last = look(), time.monotonic() - began, subprocess.Popen(["true"])
  first.wait(); last.wait()
  cores, system, ended = collections.Counter(), collections.Counter(), {}
  below = lambda pid: "commands of agents that ended meanwhile, under " * (" serve " in after[pid][1]) + whose(pid, after)  # with them a daemon that used a third of a core seemed to use two
  for pid, row in after.items():
    old = before[pid] if pid in before and before[pid][1] == row[1] else (0, "", 0, 0, 0, 0)
    for who, now in ((whose(pid, after), [row[n] - old[n] - row[n + 2] + old[n + 2] for n in (2, 3)]), (below(pid), [row[n] - old[n] for n in (4, 5)])): cores[who] += now[0] / took; system[who] += now[1] / took
  for pid, row in before.items():  # it ended meanwhile, so its parent has now what it had used before the first look too
    if pid in after: continue
    heir = row[0]
    while heir in before and heir not in after: heir = before[heir][0]  # a whole family that ended counts for who began it: without this one check that ended gave its session 80 of 14 cores
    if heir in after and heir in before: had = ended.setdefault(heir, [0, 0]); had[0] += row[2]; had[1] += row[3]
  for heir, had in ended.items():  # no more than came to it: what nobody waited for went to the system, and once gave a session -80 cores
    who, came = below(heir), [after[heir][n] - before[heir][n] for n in (4, 5)]; cores[who] -= min(had[0], came[0]) / took; system[who] -= min(had[1], came[1]) / took
  print(f"{sum(cores.values()):.1f} cores, {sum(system.values()):.1f} of them in the system, and {(last.pid - first.pid) % 99999 / took:.0f} new programs a second")
  for who, share in cores.most_common(16):
    if share > .05: print(f"{share:5.1f} ({system[who]:.1f} system) {' '.join(who.split())}")
  known = {**{pid: (parent, name) for pid, parent, name in new}, **before, **after}
  print("programs that began, a second:", ", ".join(f"{name} {n / took:.0f}" for name, n in collections.Counter(name for *_, name in new).most_common(12)))
  for who, n in collections.Counter(whose(parent, known) for _, parent, _ in new).most_common(8): print(f"{n / took:5.1f} {' '.join(who.split())}")

if __name__ == "__main__": main()
