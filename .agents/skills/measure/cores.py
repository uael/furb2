"""cores.py [SECONDS]: who uses the processor of this machine now, by the program that began it, with a row for all that holds a place of the kit team, one for each agent whose commands hold none, and one for each window. 25 s when none is given.

`top` names single processes, so a hundred small ones of one command are seen by nobody. What ends between the two looks is missing here: `starts.py` counts that. A window that nobody touches and that stands high here is a fault: five of them once took 3 of 14 cores for half a day."""
import collections, re, subprocess, sys, time

def look():
  found = {}
  for row in subprocess.run(["ps", "-Awwo", "pid=,ppid=,time=,command="], capture_output=True, text=True, errors="replace").stdout.splitlines():
    if len(row := row.split(None, 3)) < 4: continue
    seconds = 0.0
    for part in row[2].replace("-", ":").split(":"): seconds = seconds * 60 + float(part)
    found[int(row[0])] = int(row[1]), seconds, row[3]
  return found

def whose(pid, all_):
  above = []
  while pid in all_ and pid > 1 and len(above) < 40: above.append(all_[pid][2]); pid = all_[pid][0]
  if not above: return "?"
  if any("team.py heavy" in one for one in above): return "what holds a place of the kit team"
  for one in above:
    if " keep " in one and (at := re.search(r"sessions/(\w+)/([\w-]+)", one)): return f"what holds no place, of {at[2]} in {at[1]}"
  if (words := above[0].split())[0].endswith("/furb"): return "furb " + " ".join(words[1:5])[:70]
  return words[0].rsplit("/", 1)[-1][:50]

def main():
  before, began = look(), time.time()
  time.sleep(float(sys.argv[1]) if sys.argv[1:] else 25)
  now, took, sums = look(), time.time() - began, collections.Counter()
  for pid, (_, seconds, command) in now.items():
    old = before.get(pid)
    sums[whose(pid, now)] += seconds - (old[1] if old and old[2] == command else 0)
  print(f"{sum(sums.values()) / took:.1f} cores in {took:.0f} s", *(f"{seconds / took:5.2f}  {who}" for who, seconds in sums.most_common(24)), sep="\n")

if __name__ == "__main__": main()
