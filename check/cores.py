"""cores.py [SECONDS]: who uses the processor of this Mac now, and who begins programs, by the agent of furb whose command it is and whether that holds a place.

A load says nothing of it, and `ps` misses each program that ends between two looks. So this counts for each process also what its ended children used, as the kernel keeps it."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: a person or an agent calls it
# ///
import collections, ctypes, re, subprocess, sys, time

class Usage(ctypes.Structure): _fields_ = [("uuid", ctypes.c_uint8 * 16), *((f"n{n}", ctypes.c_uint64) for n in range(16))]  # rusage_info_v1 of <sys/resource.h>

def used(pid, lib=ctypes.CDLL("/usr/lib/libproc.dylib") if sys.platform == "darwin" else None):
  """The seconds of a process and of its ended children: in all, and in the system."""
  if lib.proc_pid_rusage(pid, 1, ctypes.byref(got := Usage())): return 0, 0
  return (got.n0 + got.n1 + got.n10 + got.n11) * 125 / 3e9, (got.n1 + got.n11) * 125 / 3e9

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
  most = float(sys.argv[1]) if sys.argv[1:] else 10
  before, began, first = look(), time.monotonic(), subprocess.Popen(["true"])
  time.sleep(most)
  after, took, last = look(), time.monotonic() - began, subprocess.Popen(["true"])
  first.wait(); last.wait()
  cores, system = collections.Counter(), collections.Counter()
  for pid, row in after.items():
    old = before[pid] if pid in before and before[pid][1] == row[1] else (0, "", 0, 0)
    who = whose(pid, after); cores[who] += (row[2] - old[2]) / took; system[who] += (row[3] - old[3]) / took
  for pid, row in before.items():  # it ended meanwhile, so its parent has now what it had used before the first look too
    if pid in after: continue
    heir = row[0]
    while heir in before and heir not in after: heir = before[heir][0]  # a whole family that ended counts for who began it: without this one check that ended gave its session 80 of 14 cores
    if heir in after: who = whose(heir, after); cores[who] -= row[2] / took; system[who] -= row[3] / took
  print(f"{sum(cores.values()):.1f} cores, {sum(system.values()):.1f} of them in the system, and {(last.pid - first.pid) % 99999 / took:.0f} new programs a second")
  for who, share in cores.most_common(16):
    if share > .05: print(f"{share:5.1f} ({system[who]:.1f} system) {' '.join(who.split())}")

if __name__ == "__main__": main()
