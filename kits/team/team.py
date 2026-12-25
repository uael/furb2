#!/usr/bin/env python3
"""team.py heavy MOST PLACES | slow | edit | open | alone | landed | named | pace [CAUSE]: what several agents in one worktree share, for the verbs of the kit team. Each but pace reads its words on stdin, as JSON.

heavy    {command, stdin, disk}, run in one of the few places that all share, once the disk has so many GB free. A short one goes before the longer ones, and one that only waits, as for a model, gives its place back. While it waits it says so in a line, which who asked for the command never gets.
slow     {who, what, seconds}: keep one line on lost time.
edit     {who, path}: keep that he changes it, and say who else has an edit there that has not landed. git says whether one is open, and only what write() wrote is known.
open     {who, paths}: the open edits of the others at these paths, by who made them.
alone    {who, paths, why, minutes}: he does a step there alone, and nobody else begins one before it ended or its time is over. {who, done} ends it.
landed   {who, title, paths, first, seconds, ok}: keep one line on a change that landed, or did not.
named    {old, new}: an agent has a new name.
pace     how long a change takes until it landed, how many repair another, and what the time was lost on. With a CAUSE, that one is repaired and counts anew.

All of it stands in the folder `team` of the git folder, so no commit holds it and every worktree has the same."""
import collections, contextlib, fcntl, json, os, pathlib, re, resource, shlex, shutil, signal, statistics, subprocess, sys, tempfile, time

for name in [name for name in os.environ if name[:4] == "GIT_"]: del os.environ[name]
LOOK, LOOKS = 2, 10  # the seconds between two looks at a command that holds a place, and how many looks say whether it computes
FREE = .25  # the share of the processor that must be free before a place more is given
BESIDE, ROOM = 3, 25  # how many go side by side while macOS says that memory is short, and the share of it in percent that must be free for that
LATER = 5 * 60  # seconds that each place of an agent puts his next command later
AGAIN, LATE = 10, 30 * 60  # a command goes later by so many times what it took before, and by so many seconds at most, so no stream of short ones holds a long one for ever
FRESH, STOOD = 20, 6  # the seconds for which the word of the kit headroom counts, and after which a look that comes so late means that this program stood still
LONG = 5 * 60  # seconds with a place after which a command that others waited for says so
EACH = 2  # seconds between two looks at the machine of one that waits, since each look is a process or two
SLOW, GONE = 20, 5 * 60  # seconds after which another machine that took nothing cost more than it gives, and for which it is asked no more
LOUD = 15 * 60  # seconds that one cause may take before who owns the tools is told

def git(*words):
  got = subprocess.run(["git", *words], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
  if got.returncode: sys.exit(f"git {words[0]}: {(got.stderr or got.stdout).strip()}")
  return got.stdout.strip()

OWN = pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "team"
OWN.mkdir(exist_ok=True)

# What it keeps

@contextlib.contextmanager
def alone(name):
  """One at a time. The system frees the lock when its holder dies."""
  with open(OWN / f"{name}.lock", "w") as file:
    fcntl.flock(file, fcntl.LOCK_EX)
    yield

def kept(name, new=None):
  path = OWN / f"{name}.json"
  if new is None: return json.loads(path.read_text()) if path.exists() else {}
  path.with_suffix(f".{os.getpid()}").write_text(json.dumps(new))
  path.with_suffix(f".{os.getpid()}").replace(path)

def now(who):
  """The name that an agent has now, from any that he had."""
  return kept("names").get(who, who)

def named(old, new):
  """An agent has a new name. What is kept by the old one counts for him, so nothing of it is written again."""
  with alone("names"): kept("names", {**{one: new if to == old else to for one, to in kept("names").items() if one != new}, old: new})

def line(kind, **what):
  with open(OWN / "lines.jsonl", "ab+") as file:
    cut = file.tell() and (file.seek(-1, 2), file.read())[1] != b"\n"  # a full disk left half a row, which takes no other along
    file.write(b"\n" * bool(cut) + json.dumps({"kind": kind, "at": round(time.time(), 1), **what}).encode() + b"\n")

def lines():
  """Each row that was written whole."""
  path = OWN / "lines.jsonl"
  for row in path.read_bytes().splitlines() if path.exists() else ():
    with contextlib.suppress(ValueError): yield json.loads(row)

# A place for what is heavy

def held(path, mode="a+"):
  """The file, locked, or None while another process holds it."""
  file = open(path, mode)
  try: fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
  except BlockingIOError: return file.close()
  return file

def ahead(me):
  """Whether a living command goes before this one. Each place that an agent holds puts what he asks for next as much later as a long command, so one who cut his work in many parts leaves the others a place."""
  holds = collections.Counter(now(path.read_text()) for path in OWN.glob("place*"))
  turn = lambda when, pid, who="": [when + LATER * (holds[now(who)] if who else 0), pid]
  for path in OWN.glob("*.waits"):
    if path == me[1]: continue
    with contextlib.suppress(FileNotFoundError):  # it took its place since the look
      if own := held(path, "r+"): path.unlink(); own.close()
      elif turn(*json.loads(path.read_text())) < turn(*me[0]): return True
  return False

def words(command):
  """What a command runs, by which its past is found: the folder, the variables and the paths before it differ from clone to clone."""
  return re.sub(r"[^\s=]*/", "", re.sub(r"^(?:cd \S+ *(?:&&|;) *|env +|(?:export +)?\w+=(?:'[^']*'|\"[^\"]*\"|\S)* *(?:&&|;)? *)+", "", command))[:160]

def lasts(what, most):
  """The seconds for which this command held a place, in the middle of the last five times. One that nobody ran is judged by the time that it was given."""
  took = [row.get("held", row["seconds"]) for row in lines() if row["kind"] == "heavy" and row.get("like", row["what"]) == words(what)][-5:]
  return statistics.median(took) if took else 60 if most <= 120 else LONG

def memory():
  """How short macOS says that memory is, and the share of it that is free, from a look that is EACH seconds old at most."""
  if time.time() - memory.at >= EACH:
    memory.at = time.time()
    memory.said = subprocess.run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level", "kern.memorystatus_level"], stdout=subprocess.PIPE, universal_newlines=True).stdout.split()
  return memory.said
memory.at = 0

def reserved():
  """Whether the kit headroom, which looks after the whole machine, says that commands have used what they may of the memory."""
  try: now = json.loads((pathlib.Path(os.environ.get("XDG_STATE_HOME") or pathlib.Path.home() / ".local/state") / "furb/headroom/now.json").read_text())
  except (OSError, ValueError): return False
  return now["low"] and time.time() - now["at"] < FRESH

def tight(places):
  """While macOS says that memory is short, one more heavy command could take the machine down, and none begins while it is critical.
  It says so for hours while half of the memory is free, so what is free decides how many go side by side: BESIDE, or one alone."""
  if reserved(): beside = 1
  elif sys.platform != "darwin" or (said := memory())[0] not in ("2", "4"): return False
  elif said[0] == "4": return True
  else: beside = BESIDE if int(said[1]) >= ROOM else 1
  spots = [held(OWN / f"place{n}") for n in range(places)]
  for one in spots: one and one.close()
  return spots.count(None) >= beside

def idle():
  """The share of the processor that nobody uses, from a look of one second. The load says nothing of it: at a load of 60 half of the cores can be free. It is 0 until EACH seconds after the look before."""
  if time.time() - idle.at < EACH: return 0
  idle.at = time.time()
  try: rows = [row.split() for row in subprocess.run(["iostat", "-n", "0", "-w", "1", "-c", "2"] if sys.platform == "darwin" else ["vmstat", "1", "2"], stdout=subprocess.PIPE, universal_newlines=True).stdout.splitlines()]
  except FileNotFoundError: return 0
  return next((int(rows[-1][row.index("id")]) / 100 for row in rows if "id" in row), 0)
idle.at = 0

def why_waits(places):
  """How many places there are and who holds them, in the 48 columns of a row: a number that is too small is then seen by who waits."""
  who = collections.Counter(filter(None, (now(path.read_text()) for path in OWN.glob("place*"))))
  names, there = [f"{one} {n}" if n > 1 else one for one, n in who.most_common()], f"{places} place{'s' * (places > 1)}"
  if not names: return f"{there}, other commands go first"
  said = f"{there}, held by {', '.join(names)}"
  return said if len(said) < 28 or len(names) == 1 else f"{there}, {names[0]} and {len(names) - 1} more"

def full(disk):
  """What a wait says while the disk of this repository has less than so many GB free, or nothing: a build there would end half way, and with it whatever else writes."""
  free = shutil.disk_usage(OWN).free / 1e9
  return f"{int(free)} GB free on the disk, {disk:g} needed" if free < disk else ""

class Seat:
  """The place of a command that runs. Who computes needs one, and who waits for a model or a timer does not, so that one runs on without it."""
  spot, since, held = None, 0, 0
  def __init__(self, who, most): self.who, self.most = who, most
  def takes(self, spots):
    """The first of these that is free. It bears his name, so his next command counts it."""
    if spot := next(filter(None, (held(OWN / f"place{n}") for n in spots)), None): spot.truncate(0); spot.write(self.who); spot.flush(); self.spot, self.since = spot, time.time()
    return spot
  def gives(self): self.spot.truncate(0); self.spot.close(); self.spot = None; self.held += time.time() - self.since
  def turns(self, computes):
    """He that computes again takes a place when one is free, and else goes on: what runs cannot wait any more. One alone stays one: who asks for that wants no two at once."""
    if self.most > 1 and computes and not self.spot: self.takes(range(self.most))
    if self.most > 1 and self.spot and not computes: self.gives()

@contextlib.contextmanager
def place(places, later, who, what, disk=0):
  """Hold one of the places. Who came first goes first, as if each had come so many seconds later. While the processor has room there are twice as many, but one alone stays one, since who asks for that wants no two at once: the first that waits looks, and the next one looks again once that one runs."""
  if os.environ.get("TEAM_PLACE") == str(OWN): yield 0, None; return  # its parent holds one of this repository
  began = time.time()
  me = [began + later, os.getpid(), who], OWN / f"{os.getpid()}.waits"
  (new := me[1].with_suffix(".new")).write_text(json.dumps(me[0]))
  mine, told, low, most = held(new), False, False, places * 2 if places > 1 else 1
  seat = Seat(who, most)
  new.rename(me[1])  # it is locked before others see it, since they take one with no lock for that of a process that died
  while not seat.spot:
    if not (few := full(disk)) and not ahead(me) and not tight(most) and (seat.takes(range(places)) or told and most > places and idle() >= FREE and seat.takes(range(places, most))): break
    if few and not low or not told: print(f"[waits for a place: {few or why_waits(places)}]", flush=True)
    told, low = True, low or bool(few)
    time.sleep(.2)
  me[1].unlink(); mine.close()
  waited = time.time() - began
  if told: print("[has its place]", flush=True)
  try: yield waited, seat
  finally:
    if waited > 1: line("lost", who=who, what="wait for room on the disk" if low else "wait for a place", of=what[:80], seconds=round(waited))
    if seat.spot: seat.gives()

def processes():
  """Each process, with its parent and its state."""
  rows = [row.split() for row in subprocess.run(["ps", "-axo", "pid=,ppid=,state="], stdout=subprocess.PIPE, universal_newlines=True).stdout.splitlines()]
  return {int(pid): (int(parent), state) for pid, parent, state in rows}

def below(pid, all_):
  """A process and all that it started."""
  found = [pid]
  for one in found: found += [child for child, (parent, _) in all_.items() if parent == one]
  return found

def marked(those, mark):
  """Which of these processes bear the mark among the names that they were given. What else stands there is looked at by nobody."""
  if sys.platform == "darwin":
    rows = subprocess.run(["ps", "-Eww", "-o", "pid=,command=", "-p", ",".join(map(str, those))], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.splitlines()
    return {int(row.split(None, 1)[0]) for row in rows if mark.encode() in row}
  found = set()
  for one in those:
    with contextlib.suppress(OSError): found |= {one} if mark.encode() in pathlib.Path(f"/proc/{one}/environ").read_bytes() else set()
  return found

def busy(pid, mark, known):
  """How many processes of a command run now, or wait for the processor or the disk. The seconds that it used would say nothing: on a full machine one that computes gets few of them. What left its parent, as a daemon does, is known by its mark, and known says of each such process whether it is his."""
  all_ = processes(); under = {*below(pid, all_)}
  lost = [one for one, (parent, _) in all_.items() if (parent == 1 if sys.platform == "darwin" else one not in under)]  # on Linux a daemon goes to the nearest process that takes orphans, which need not be the first
  if new := [one for one in lost if one not in known]: own = marked(new, mark); known.update({one: one in own for one in new})
  those = under.union(*[below(one, all_) for one in lost if known[one]])
  return sum(all_[one][1][0] in "RUD" for one in those if one in all_)

def ran(command, most, stdin="", seat=None):
  """The exit code of a shell command, which gives way to what a person does. At 15 and more macOS keeps a program on its slow cores, where it takes three times as long.
  It writes to where this program does, so it is over once it ended, also when something that it left behind still holds that open."""
  mark = f"{os.getpid()}-{time.time_ns()}"
  with tempfile.TemporaryFile() as given:
    given.write(stdin.encode()); given.seek(0)
    run = subprocess.Popen(["nice", "-n", "10", "bash", "-o", "pipefail", "-c", command], stdin=given, stderr=subprocess.STDOUT, env={**os.environ, "TEAM_PLACE": str(OWN), "TEAM_MARK": mark})
  until, looks, known, last = time.time() + most, collections.deque(maxlen=LOOKS), {}, time.time()
  while True:
    with contextlib.suppress(subprocess.TimeoutExpired): return run.wait(max(0, min(LOOK, until - time.time())))
    if (late := time.time() - last) > LOOK + STOOD: until += late  # it was held while memory was short, and that is no time of the command
    last = time.time()
    if time.time() >= until: break
    if seat: looks.append(busy(run.pid, f"TEAM_MARK={mark}", known))
    if len(looks) == LOOKS: seat.turns(sum(looks) >= LOOKS / 2)
  for pid in reversed(below(run.pid, processes())):
    with contextlib.suppress(ProcessLookupError): os.kill(pid, signal.SIGKILL)
  run.wait()
  print(f"\n[ended after {most:g} s, its timeout]", flush=True)  # as the core says it of a command that waits for no place
  return 124

def elsewhere(program, command, most):
  """The exit code of a command that another machine runs, by a program that the person named. None when nothing ran there, which that program says in a line: then it takes its place here.
  One that takes {seconds} ends the command itself after that time, since it alone knows when a wait over there is over.
  When it let a command wait and took it not, as one that gives no answer, the next ones go without it for a while, and then one alone tries it again."""
  began, theirs, gone = time.time(), "{seconds}" in program, kept("elsewhere").get("gone", 0)
  if began - gone < GONE: return None
  if gone and not (_tries := held(OWN / "elsewhere.tries")): return None  # one tries it at this time, however long that takes: the lock goes with this program
  if (code := ran(f"{program.replace('{seconds}', f'{most:g}')} {shlex.quote(command)}", 86400 if theirs else most)) == 69:
    if time.time() - began > SLOW: kept("elsewhere", {"gone": time.time()})
    return None
  if gone: kept("elsewhere", {})
  line("elsewhere", who=os.environ.get("TEAM_WHO", ""), what=" ".join(command.split())[:80], seconds=round(time.time() - began, 1), code=code)
  if code == 75: print("[the link to the other machine broke, so nobody knows how far it came there, and it does not run again by itself]")
  elif code and code != 124: print("[it ran on another machine, whose system can be why it failed]")
  return code

def writable():
  """Whether this program may write here. One of an agent that changes no file may not, since the kit guard holds it to a folder of its own."""
  try: open(OWN / "writable", "a").close()
  except OSError: return False
  return True

def heavy(most, places, command, stdin="", there="", disk=0):
  if not writable(): return ran(command, most, stdin)  # nobody could see that it waits or holds a place, and with none it runs at least
  if there and (code := elsewhere(there, command, most)) is not None: return code
  what = " ".join(command.split())
  with place(places, min(LATE, AGAIN * lasts(what, most)), os.environ.get("TEAM_WHO", ""), what, disk) as (waited, seat):
    began = time.time()
    code = ran(command, most, stdin, seat)
    used, took = resource.getrusage(resource.RUSAGE_CHILDREN), time.time() - began
    if seat: line("heavy", who=os.environ.get("TEAM_WHO", ""), what=what[:80], like=words(what), seconds=round(took, 1), held=round(seat.held + (time.time() - seat.since if seat.spot else 0), 1), cpu=round(used.ru_utime + used.ru_stime, 1), code=code)
  if waited > 1: print(f"[it waited {waited:.0f} s for a place{': what takes long goes behind what is short' * (waited > 60 and lasts(what, most) > 120)}]")
  if seat and seat.held > LONG and (behind := len([*OWN.glob('*.waits')])): print(f"[it held a place for {seat.held:.0f} s, and {behind} wait: play it as several commands of two minutes, which go before]")
  return code

# Who changes what

def edit(who, path):
  full = os.path.abspath(os.path.expanduser(path))
  open_ = subprocess.run(["git", "status", "--porcelain", "--", full], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
  if open_.returncode: return {}  # it stands outside of this repository
  with alone("edits"):
    all_ = {key: those for key, those in kept("edits").items() if time.time() - max(those.values()) < 7 * 86400}
    those = {now(one): at for one, at in (all_.get(full, {}) if open_.stdout.strip() else {}).items()}
    all_[full] = {who: time.time(), **those}
    kept("edits", all_)
  one = kept("alone")
  meets = one and one["who"] != who and time.time() < one["until"] and any(inside(full, top) for top in one["tops"])
  return {"others": {one: clock(at) for one, at in those.items() if one != who}, "alone": told_of(one) if meets else ""}

def clock(at): return time.strftime("%H:%M", time.localtime(at))
def inside(full, top): return full == top or full.startswith(top.rstrip(os.sep) + os.sep)
def told_of(one): return f"{one['who']} works alone at {', '.join(one['paths'])} since {clock(one['at'])}, until {clock(one['until'])} at most: {one['why']}"

def open_edits(who, paths):
  """What the others changed there and did not land. An edit that was taken back is none."""
  top, tops, found = git("rev-parse", "--show-toplevel"), [os.path.abspath(path) for path in paths], {}
  changed = {os.path.join(top, row[3:]) for row in subprocess.run(["git", "status", "--porcelain", "-z", "-uall", "--", *tops], stdout=subprocess.PIPE, universal_newlines=True).stdout.split("\0") if row}
  for full, those in kept("edits").items():
    if full in changed:
      for one in map(now, those): one == who or found.setdefault(one, []).append(os.path.relpath(full))
  return {"open": found}

def lone(who, paths=(), why="", minutes=0, done=False):
  """One step alone at a time in the whole folder: two that wait for each other's edits would both begin. One whose program died holds it until its time is over."""
  with alone("alone"):
    one = kept("alone")
    if one and one["who"] != who and time.time() < one["until"]: return {} if done else {"busy": told_of(one)}
    kept("alone", {} if done else {"who": who, "paths": paths, "tops": [os.path.abspath(path) for path in paths], "why": why, "at": time.time(), "until": time.time() + 60 * minutes})
  return {}

def took(who, paths, ok):
  """Whose open edits a landing brought along. All that stood at these paths is in main now, so nothing there is open."""
  if not ok: return {}
  tops, found = [os.path.abspath(path) for path in paths], {}
  with alone("edits"):
    all_ = kept("edits")
    for full in [full for full in all_ if any(inside(full, top) for top in tops)]:
      for one in map(now, all_.pop(full)): one == who or found.setdefault(one, []).append(os.path.relpath(full))
    kept("edits", all_)
  return found

# The numbers

def causes():
  """The seconds lost on each cause since it was repaired, the largest first."""
  lost = {}
  for row in lines():
    if row["kind"] == "repaired": lost.pop(row["what"], None)
    if row["kind"] == "lost": one = lost.setdefault(row["what"], [0, 0, set()]); one[0] += row["seconds"]; one[1] += 1; one[2].add(now(row["who"]))
  return sorted(lost.items(), key=lambda one: -one[1][0])

def loud():
  """The cause that took more than it may, or twice as much as when its owner was last told, for the one that adds to it now."""
  with alone("loud"):
    told_, found = kept("told"), None
    for what, (seconds, times, who) in causes():
      if seconds < told_.get(what, 0): told_[what] = 0  # it was repaired
      if not found and seconds >= max(LOUD, 2 * told_.get(what, 0)): found = f"{what}: {seconds / 60:.0f} minutes in {times} times, of {', '.join(sorted(who))}"; told_[what] = seconds
    kept("told", told_)
  return found

def slower():
  """What costs all of them much more in this hour than in the day before, which something new must have brought. Each cause is told once a day, and none while there is no day to compare with."""
  now_, rows = time.time(), [row for row in lines() if row["kind"] == "lost"]
  first = min((row["at"] for row in lines()), default=now_)
  hours = (now_ - 3600 - max(first, now_ - 25 * 3600)) / 3600
  if hours < 3: return None
  sums = lambda since, until: sum((collections.Counter({row["what"]: row["seconds"]}) for row in rows if since <= row["at"] < until), collections.Counter())
  hour, day = sums(now_ - 3600, now_ + 1), sums(now_ - 25 * 3600, now_ - 3600)
  with alone("loud"):
    told_ = kept("slower")
    for what, seconds in hour.most_common():
      if seconds < LOUD or seconds < 3 * day[what] / hours or now_ - told_.get(what, 0) < 86400: continue
      kept("slower", {**told_, what: now_})
      return f"{what}: {seconds / 60:.0f} minutes in the last hour, and {day[what] / hours / 60:.0f} in an hour of the day before"

def told(brief=False):
  rows = [*lines()]
  landed = [row for row in rows if row["kind"] == "landed"][-20:]
  minutes = lambda those: f"{statistics.median(those) / 60:.1f} min" if those else "?"
  held = [row for row in landed if row["ok"]]
  mends = lambda row: re.match("(?i)(fix|repair|revert)", row["title"]) and any(one["kind"] == "landed" and one["ok"] and 0 < row["at"] - one["at"] < 3 * 86400 and {*one["paths"]} & {*row["paths"]} for one in rows)
  said = [f"The last {len(landed)} landings: {minutes([row['first'] for row in held if row['first']])} from the first edit until it stood, {minutes([row['seconds'] for row in held])} of it in the landing, {len(landed) - len(held)} refused, and {sum(map(bool, map(mends, held)))} repaired what had landed at the same paths in the three days before"] if landed else []
  said.append("Time lost since it was last repaired: " + ("; ".join(f"{what} {seconds / 60:.0f} min in {times}" for what, (seconds, times, _) in causes()[:3 if brief else 12]) or "none told"))
  cost = {}
  for row in rows:
    if row["kind"] == "heavy": cost.setdefault(row["what"], []).append(row.get("held", row["seconds"]))
  if cost and not brief: said.append("What held a place, the dearest first:\n" + "\n".join(f"  {sum(took) / 60:.0f} min in {len(took)}, median {statistics.median(took):.0f} s: {what}" for what, took in sorted(cost.items(), key=lambda one: -sum(one[1]))[:10]))
  return "\n".join(said)

def main():
  word, *rest = sys.argv[1:] or ["-h"]
  if word == "heavy": return heavy(float(rest[0]), int(rest[1]), **json.load(sys.stdin))
  elif word == "slow": line("lost", **json.load(sys.stdin)); print(json.dumps({"loud": loud(), "slower": slower()}))
  elif word == "edit": print(json.dumps(edit(**json.load(sys.stdin))))
  elif word == "open": print(json.dumps(open_edits(**json.load(sys.stdin))))
  elif word == "alone": print(json.dumps(lone(**json.load(sys.stdin))))
  elif word == "named": named(**json.load(sys.stdin))
  elif word == "landed":
    said = json.load(sys.stdin)
    line("landed", **said); (OWN / "pace.txt").write_text(told(brief=True))
    print(json.dumps({"loud": loud(), "slower": slower(), "took": took(said["who"], said["paths"], said["ok"])}))
  elif word == "pace":
    if rest: line("repaired", what=" ".join(rest))
    print(told())
  else: sys.exit(__doc__)

if __name__ == "__main__": sys.exit(main())
