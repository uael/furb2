#!/usr/bin/env python3
"""headroom.py SESSIONS RESERVE [FIRST..]: keep the machine of a person usable while the sessions under this folder work on it. One of these works for all sessions, and the others wait for its lock.

A command of a session is `furb keep SESSIONS/ID/AGENT/jobs/bashN` with all that it started, so it is seen from outside, whatever the project. FIRST are the folders that go first, in this order. Programs that ask a model, daemons, windows and servers are never touched.
Slowed: while the processor is full, what the other projects run gets the slow cores and the disk last once it has computed for some seconds, and it is taken back once there is room. On a machine that is full for hours that alone is a standstill, so a third of these commands goes at full pace at each look, in turn.
In line: while the processor is full or the memory begins to fill, one large command of the other projects works at a time and the next stands still, since two type checks of 5 GB that push each other out of the memory take longer than one after the other. While the system fetches back what it had pressed together, each heavy one that computed for some seconds waits in that line, but for a server. What only waits, as for another machine, never stands in it.
Held: while less than RESERVE percent of the memory is free, or soon will be, the heaviest command of the last project stands still (SIGSTOP), one more at each look, and goes on by itself. Those of the first projects are held only when it is critical, and one heavy command always goes on, so the work never stands.
Ended: what a command or a check left behind, once nothing that began it lives and the folder of the sessions in which it works is gone.
now.json in the state folder says what holds now, for the window and for who begins commands. It is also what the next one goes on from after a kill. said.jsonl says when each command was held and let go, with the numbers of that moment."""
import collections, contextlib, ctypes, fcntl, json, os, pathlib, re, signal, subprocess, sys, time

EACH, CALM = 2, 6  # seconds between two looks, and between those at a machine with much room
HEAVY = 300 << 10  # KB that a command holds before it helps to hold it
AHEAD = 10  # seconds: what fell in so many is taken to fall again
ROOM, REST = 5, 10  # what goes on needs so many percent over the reserve, for so many seconds since the last change
ALONE = 60  # seconds after which one goes on all the same when nothing heavy runs, since what fills the memory is then no command
LARGE = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") // 1024 // 16  # KB from which a command of another project waits for the one before it
BACK = os.sysconf("SC_PHYS_PAGES") // 400  # pages that a second fetches back from swap or from what was pressed together, over which the memory holds more than it can. Under a quarter of it there is room again
TURN = 600  # seconds after which the next one has its turn all the same, since one can be a watch that never ends
SHORT, LINE = "memory is short", "one large command at a time"
FULL, FREE = 1.5, .8  # the load for each core over which others are slowed, and under which they are not
LIGHT = 30  # seconds of the processor that a command has at full pace, since a short one helps nobody by standing, and can hold a lock
WORKS = .2  # seconds of the processor in the last AHEAD by which a command works. One that waits, as for another machine, fetches nothing back, so nothing is won while it stands
LOCKS = re.compile(r"\bgit\b[^;|&\n]*\b(commit|push|pull|merge|rebase|cherry-pick)\b")  # and what changes a repository holds one for as long as it runs
LEFT = 60  # seconds between two looks at what was left behind. It ends when both find it
SERVER = 12 * 3600  # a command that may take so many seconds is meant to stay, as a server
STATE = pathlib.Path(os.environ.get("XDG_STATE_HOME") or pathlib.Path.home() / ".local/state") / "furb/headroom"
MAC = sys.platform == "darwin"
HERE = pathlib.Path(__file__)
TEXT = HERE.read_bytes()

def memory():
  """The share of the memory that is free in percent, and whether the system calls it critical."""
  if MAC:
    level, free = subprocess.run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level", "kern.memorystatus_level"], stdout=subprocess.PIPE, universal_newlines=True).stdout.split()
    return int(free), level == "4"
  rows = dict(re.findall(r"(\w+):\s+(\d+)", pathlib.Path("/proc/meminfo").read_text()))
  return 100 * int(rows["MemAvailable"]) // int(rows["MemTotal"]), False

def fetched():
  """How many pages were fetched back since the machine began. The share that is free does not tell it: macOS says 57 % while 36 GB stand pressed into 11 and each window waits for its own."""
  if MAC: return sum(map(int, re.findall(r"(?:Decompressions|Swapins):\s+(\d+)", subprocess.run(["vm_stat"], stdout=subprocess.PIPE, universal_newlines=True).stdout)))
  return int((re.search(r"(?m)^pswpin (\d+)", pathlib.Path("/proc/vmstat").read_text()) or [0, 0])[1])

def load(): return os.getloadavg()[0] / (os.cpu_count() or 1)

def seconds(time):
  """1-02:03:04 or 3:04.05, as ps writes a time."""
  days, _, rest = time.rpartition("-")
  sum_ = 0
  for part in rest.split(":"): sum_ = sum_ * 60 + float(part)
  return int(days or 0) * 86400 + sum_

def processes():
  """Each process: its parent, its seconds of the processor, its KB in memory, its state and its command."""
  rows = (row.split(None, 5) for row in subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,time=,rss=,state=,command="], stdout=subprocess.PIPE).stdout.decode(errors="replace").splitlines())
  return {int(row[0]): (int(row[1]), seconds(row[2]), int(row[3]), row[4], row[5]) for row in rows if len(row) == 6}

class Job:
  """A command of a session with all that it started."""
  def __init__(self, folder, keeper, all_, under):
    self.folder, self.pids = folder, []
    todo = [*under[keeper]]
    while todo: one = todo.pop(); self.pids.append(one); todo += under[one]
    self.used = {one: all_[one][1] for one in self.pids}
    self.size = sum(all_[one][2] for one in self.pids)
    self.stands = [one for one in self.pids if all_[one][3][0] == "T"]

_told = {}
def told(folder):
  """The folder of the session that began a command, its limit and whether it holds a lock, which never change. A session in the folder of another one, as a test begins it, is of that one's project."""
  if folder not in _told:
    try: job, of = json.loads((pathlib.Path(folder) / "job.json").read_bytes()), (home := pathlib.Path(folder).parents[2]).joinpath("folder").read_text().strip()
    except (OSError, ValueError): return "", 1e9, False  # it is gone, or not whole yet
    if (inner := pathlib.Path(of)) and home.parent in inner.parents:
      with contextlib.suppress(OSError): of = (home.parent / inner.relative_to(home.parent).parts[0] / "folder").read_text().strip()
    _told[folder] = os.path.realpath(of), job.get("timeout") or 1e9, bool(LOCKS.search(" ".join(job["program"])))
  return _told[folder]

def jobs(sessions, all_):
  """What the sessions run now, by its folder."""
  under = collections.defaultdict(list)
  for one, row in all_.items(): under[row[0]].append(one)
  found = {}
  for one, row in all_.items():
    got = re.match(r"\S*furb\S* keep (.+/jobs/bash\d+)$", row[4])
    if got and re.fullmatch(r"/[^/]+/[^/]+/jobs/bash\d+", got[1][len(sessions):]) and got[1].startswith(sessions): found[got[1]] = Job(got[1], one, all_, under)
  return {folder: job for folder, job in found.items() if told(folder)[1] < SERVER}

def left(all_, sessions):
  """What nobody began that still lives, and that works in a folder of the sessions that is gone: no one can read what it makes."""
  alone = [one for one, row in all_.items() if row[0] == 1 and not row[4].startswith(("/System/", "/usr/libexec/", "/usr/sbin/")) or row[0] in all_ and all_[row[0]][4].endswith("systemd --user")]
  if MAC:
    rows = subprocess.run(["lsof", "-a", "-d", "cwd", "-Fpn", "-p", ",".join(map(str, alone)) or "0"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode(errors="replace").splitlines()
    at, one = {}, 0
    for row in rows:
      if row[0] == "p": one = int(row[1:])
      elif row[0] == "n": at[one] = row[1:]
  else:
    at = {}
    for one in alone:
      with contextlib.suppress(OSError): at[one] = os.readlink(f"/proc/{one}/cwd").replace(" (deleted)", "")
  return {one: all_[one][4] for one, folder in at.items() if folder.startswith(sessions + "/") and not os.path.exists(folder)}

def rank(job, first):
  """Its place among the projects: 0 goes before all, and one that nobody named is the last."""
  of = told(job.folder)[0]
  return next((n for n, one in enumerate(first) if of == one or of.startswith(one + "/")), len(first))

def send(pids, what):
  for one in pids:
    with contextlib.suppress(ProcessLookupError, PermissionError): os.kill(one, what)

def pace(pids, slow):
  """Give processes the slow cores and the disk after all others, or take that back. `nice` could not be taken back."""
  for one in pids:
    if MAC: _c.setpriority(4, one, 0x1000 if slow else 0)  # PRIO_DARWIN_PROCESS and PRIO_DARWIN_BG of sys/resource.h
    else:
      with contextlib.suppress(OSError): os.sched_setscheduler(one, os.SCHED_IDLE if slow else os.SCHED_OTHER, os.sched_param(0))
_c = ctypes.CDLL(None)

def listens(pids):
  """Whether one of these processes waits at a port: a server, whose page somebody has open."""
  if MAC: return bool(subprocess.run(["lsof", "-a", "-nP", "-iTCP", "-sTCP:LISTEN", "-t", "-p", ",".join(map(str, pids))], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip())
  with contextlib.suppress(OSError):
    open_ = {f"socket:[{row.split()[9]}]" for name in ("tcp", "tcp6") for row in pathlib.Path("/proc/net", name).read_text().splitlines()[1:] if row.split()[3] == "0A"}
    for one in pids:
      with contextlib.suppress(OSError):
        if any(os.readlink(at) in open_ for at in pathlib.Path(f"/proc/{one}/fd").iterdir()): return True
  return False

class Guard:
  def __init__(self, sessions, reserve, first):
    self.sessions, self.reserve, self.first = sessions, reserve, first
    self.slowed, self.held, self.seen, self.changed, self.full, self.turn, self.used = {}, {}, collections.deque(), 0, False, 0, {}
    self.most, self.line, self.since = {}, [], 0  # the most that each command held, the large ones in their order, and since when the first of them has its turn
    self.tight, self.back, self.numbers = False, collections.deque(), {}
    self.spent = collections.deque()  # the seconds of the processor that each command had used, at each of the last looks
    self.left, self.looked, self.ended = {}, 0, []  # what was found left behind at the last look at it, when that was, and what was ended
    with contextlib.suppress(OSError, ValueError):  # what one left that was killed
      was = json.loads((STATE / "now.json").read_text())
      self.held, self.slowed = was["held"], {folder: [] for folder in was["slowed"]}

  def look(self):
    now, (free, critical) = time.time(), memory()
    self.seen.append((now, free))
    while self.seen[0][0] < now - AHEAD: self.seen.popleft()
    ahead = min(free, 2 * free - self.seen[0][1])
    low, critical = ahead < self.reserve or critical, critical or ahead < self.reserve / 2
    busy = load()
    self.full = busy > (FREE if self.full else FULL)
    self.back.append((now, fetched()))
    while len(self.back) > 2 and self.back[1][0] <= now - AHEAD: self.back.popleft()
    rate = (self.back[-1][1] - self.back[0][1]) / max(now - self.back[0][0], 1)
    self.tight = rate > (BACK / 4 if self.tight else BACK)
    self.numbers = {"free": free, "back": round(rate), "load": round(busy, 2)}
    every = processes()
    all_ = jobs(self.sessions, every)
    for folder, job in all_.items():  # one that a guard stopped which was killed before it wrote that down
      if folder not in self.held and (pathlib.Path(folder) / "held").exists(): self.held[folder] = {"since": now, "why": SHORT, "size": job.size}
    theirs = self.slows(all_)
    self.lines(all_, now, self.full or self.tight or free < 2 * self.reserve)
    self.holds(all_, now, free, low, critical)
    if now - self.looked >= LEFT and not low: self.sweeps(every); self.looked = now
    keep(STATE / "now.json", {"at": now, "ended": self.ended, "low": low, "critical": critical, "tight": self.tight, **self.numbers, "held": self.held, "slowed": theirs})
    return EACH if low or self.held or self.full or self.tight or free < 2 * self.reserve else CALM

  def other(self, job):
    """Whether it is of a project that he did not name, while he named one. One for which a person waits goes as those that he named."""
    return 0 < len(self.first) == rank(job, self.first) and not (pathlib.Path(job.folder) / "ahead").exists()

  def slows(self, all_):
    self.used = {folder: {**self.used.get(folder, {}), **job.used} for folder, job in all_.items()}  # with what its processes used that ended
    theirs = sorted(folder for folder, job in all_.items() if self.full and self.other(job) and sum(self.used[folder].values()) > LIGHT and not told(folder)[2])
    self.turn += 1
    goes = theirs[self.turn % 3::3]
    for folder, job in all_.items():
      if folder in theirs and folder not in goes:
        pace({*job.pids} - {*self.slowed.get(folder, ())}, True)
        self.slowed[folder] = job.pids
      elif folder in self.slowed: pace(job.pids, False); del self.slowed[folder]
    for folder in [*self.slowed]:
      if folder not in all_: del self.slowed[folder]
    return theirs

  def sweeps(self, all_):
    found, under = left(all_, self.sessions), collections.defaultdict(list)
    for one, row in all_.items(): under[row[0]].append(one)
    for one, command in found.items():
      if self.left.get(one) != command: continue  # one more look, since it can be about to end by itself
      todo, those = [one], []
      while todo: last = todo.pop(); those.append(last); todo += under[last]
      send(those, signal.SIGKILL)
      self.ended = [*self.ended, command[:200]][-20:]
    self.left = found

  def lines(self, all_, now, short):
    self.most = {folder: max(self.most.get(folder, 0), job.size) for folder, job in all_.items()}
    waits = {folder for folder, how in self.held.items() if how["why"] == LINE}
    spent = {folder: sum(self.used[folder].values()) for folder in all_}
    self.spent.append((now, spent))
    while len(self.spent) > 2 and self.spent[1][0] <= now - AHEAD: self.spent.popleft()
    def stays(folder, job):
      """Whether it has a place in the line. One whose turn has just begun is not judged by what it did while it stood."""
      if not self.other(job) or told(folder)[2]: return False
      if self.most[folder] < LARGE and not (self.tight and self.most[folder] >= HEAVY and spent[folder] > LIGHT): return False
      if folder in waits or folder in self.line[:1] and now - self.since < AHEAD: return True
      return spent[folder] - self.spent[0][1].get(folder, 0) >= WORKS and (self.most[folder] >= LARGE or not listens(job.pids))
    large = [folder for folder, job in all_.items() if stays(folder, job)]
    was, self.line = self.line[:1], [one for one in self.line if one in large] + [one for one in sorted(large, key=lambda one: one in waits) if one not in self.line]
    if was and self.line[:1] == was and now - self.since >= (TURN / 5 if self.tight else TURN):  # they are smaller, and more of them wait
      self.line.append(self.line.pop(0))
    if self.line[:1] != was: self.since = now
    for folder in waits & {*all_} - {*self.line}: self.goes(folder, all_[folder].pids)
    for n, folder in enumerate(self.line):
      if folder in waits and (n == 0 or not short): self.goes(folder, all_[folder].pids)
      elif n and short and folder not in self.held:
        self.held[folder] = {"since": now, "why": LINE, "size": all_[folder].size}
        self.notes(folder, "held")
        self.stops(folder, all_[folder])

  def holds(self, all_, now, free, low, critical):
    for folder in [*self.held]:
      if folder not in all_: self.goes(folder, self.held[folder]["pids"])  # its keeper is gone, and what stands still could never end
      else: self.stops(folder, all_[folder])  # what it had just begun when it was stopped
    runs = [job for folder, job in all_.items() if folder not in self.held and job.size >= HEAVY]
    last = [job for job in runs if critical or self.other(job)]
    if low and last and len(runs) > 1:
      job = max(last, key=lambda job: (rank(job, self.first), job.size))
      self.held[job.folder] = {"since": now, "why": SHORT, "size": job.size}
      self.notes(job.folder, "held")
      self.stops(job.folder, job)
      self.changed = now
    elif (short := [one for one, how in self.held.items() if how["why"] == SHORT]) and (not low and free >= self.reserve + ROOM and now - self.changed >= REST or not runs and now - self.changed >= ALONE):
      folder = min(short, key=lambda one: (rank(all_[one], self.first), self.held[one]["since"]))
      self.goes(folder, all_[folder].pids)
      self.changed = now

  def stops(self, folder, job):
    self.held[folder]["pids"] = job.pids
    with contextlib.suppress(OSError): (pathlib.Path(folder) / "held").write_text(self.held[folder]["why"])  # before it stands still, so its time does too
    send({*job.pids} - {*job.stands}, signal.SIGSTOP)

  def notes(self, folder, what):
    with contextlib.suppress(OSError), open(STATE / "said.jsonl", "a") as file: file.write(json.dumps({"at": round(time.time()), "what": what, "command": folder, **{k: v for k, v in self.held[folder].items() if k != "pids"}, **self.numbers}) + "\n")

  def goes(self, folder, pids):
    self.notes(folder, "goes on")
    send(reversed(pids), signal.SIGCONT)
    with contextlib.suppress(OSError): (pathlib.Path(folder) / "held").unlink()
    del self.held[folder]

  def ends(self):
    """Leave all as it would be with no guard."""
    for how in self.held.values(): send(reversed(how["pids"]), signal.SIGCONT)  # first of all: a list of the processes takes half a minute on a full machine, and who ends this one waits two seconds
    all_ = jobs(self.sessions, processes())
    for folder in [*self.held]: self.goes(folder, all_[folder].pids if folder in all_ else self.held[folder]["pids"])
    for folder in self.slowed: folder in all_ and pace(all_[folder].pids, False)
    with contextlib.suppress(OSError): (STATE / "now.json").unlink()

def keep(path, what):
  path.with_suffix(".new").write_text(json.dumps(what))
  path.with_suffix(".new").replace(path)

def main(sessions, reserve, *first):
  STATE.mkdir(parents=True, exist_ok=True)
  with open(STATE / "lock", "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)  # the system frees it when its holder dies
    with contextlib.suppress(OSError): said = STATE / "said.jsonl"; said.write_text("".join(said.read_text().splitlines(True)[-2000:]))
    guard = Guard(os.path.realpath(sessions), float(reserve), [os.path.realpath(os.path.expanduser(one)) for one in first])
    for one in signal.SIGTERM, signal.SIGINT, signal.SIGHUP: signal.signal(one, lambda *_: sys.exit(1))
    try:
      while True:
        time.sleep(guard.look())
        with contextlib.suppress(OSError):  # it lives longer than its text, and now.json tells the newer one what stands still
          if HERE.read_bytes() != TEXT: os.execv(sys.executable, [sys.executable, "-B", str(HERE), *sys.argv[1:]])
    finally: guard.ends()

if __name__ == "__main__": main(*sys.argv[1:])
