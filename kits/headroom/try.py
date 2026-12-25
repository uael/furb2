#!/usr/bin/env python3
"""headroom with real commands under the real supervisor of furb, on a machine whose memory the test counts: a command says how much it holds, since macOS moves what one really holds out of sight once it is full itself. `sees` plays what the system says.
python3 -B kits/headroom/try.py [CASE..]. FURB_BIN names the furb whose supervisor runs them."""
import concurrent.futures, json, os, pathlib, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
FURB = os.environ.get("FURB_BIN") or str(HERE.parent.parent / "target/ready/furb")
# A command that says it takes 20 MB more at each look of the guard, eight times, holds them until one was held, and says at its end that it is whole. So a busy machine plays the same as an idle one.
GROWS = """import os, pathlib, signal, time
signal.alarm(500)  # one whose test got KILL ends too
free, size, held, last = pathlib.Path("../free"), pathlib.Path("../sizes", str(os.getpid())), [], 0
print("ready", flush=True)
while not pathlib.Path("../go").exists(): time.sleep(.02)
for _ in range(8):
  while (at := len(free.read_bytes().split()) if free.exists() else 0) <= last: time.sleep(.02)
  last = at; held.append(20 << 10); size.with_suffix(".new").write_text(str(sum(held))); size.with_suffix(".new").replace(size)
while not pathlib.Path("../held").exists(): time.sleep(.02)
print("whole", len(held))"""
GROWS_NOT = """import os, pathlib, signal, time
signal.alarm(500); (pathlib.Path.cwd().parent / "sizes" / str(os.getpid())).write_text(str(40 << 10))
while True: sum(range(10 ** 5)); time.sleep(.002)"""
# The guard with the memory of the test in place of that of the machine, and with a clock of two seconds for each look.
GUARD = """import os, pathlib, sys, time, types
sys.path.insert(0, sys.argv.pop(1)); import headroom as h
room, most, look, h.HEAVY, h.LIGHT, h.LARGE = pathlib.Path(sys.argv.pop(1)), int(sys.argv.pop(1)), h.processes, 30 << 10, 1, 30 << 10 if os.environ.get("LARGE") else 1e9; h.TURN = 12; h.LEFT = 4
def memory():
  sizes = {int(one.name): int(one.read_text()) for one in (room / "sizes").iterdir() if not one.suffix}
  all_ = {pid: (*row[:2], sizes.get(pid, row[2]), *row[3:]) for pid, row in look().items()}; h.processes = lambda: (room / "slow").exists() and time.sleep(90) or all_
  free = 100 - sum(job.size for job in h.jobs(os.path.realpath(sys.argv[1]), all_).values()) / 1024 * 100 / most
  with open(room / "free", "a") as file: file.write(f"{free:.0f}\\n")
  return free, False
h.time = types.SimpleNamespace(time=lambda: 2 * len((room / "free").read_bytes().split()) if (room / "free").exists() else 0, sleep=lambda _: time.sleep(.1))
h.fetched = lambda: int((room / "back").read_text()) * h.time.time()
h.memory, h.load, left = memory, lambda: float((room / "load").read_text() or 0), h.left
h.left = lambda all_, sessions: left({one: row for one, row in all_.items() if str(room) in row[4] or row[4].endswith("systemd --user")}, sessions)  # a planted fault ends nothing of the real machine
h.main(*sys.argv[1:])"""

class Room:
  def __init__(self, at, text):
    self.at, self.runs = at, []
    (at / "kit").mkdir(); (at / "kit/headroom.py").write_text(text)
    (at / "load").write_text("0"); (at / "back").write_text("0"); (at / "sizes").mkdir()
    self.env = {**os.environ, "XDG_STATE_HOME": str(at / "state")}
  def job(self, project, n, program, timeout=600):
    """A command of a session in this project, as the daemon begins one."""
    folder = self.at / "home/sessions" / project / "main/jobs" / f"bash{n}"
    folder.mkdir(parents=True); (self.at / project).mkdir(exist_ok=True); (folder.parents[2] / "folder").write_text(str(self.at / project)); (folder / "stdin").write_text("")
    (folder / "job.json").write_text(json.dumps({"program": [sys.executable, "-c", program], "cwd": str(self.at / project), "env": [], "timeout": timeout, "memory": None, "apart": False}))
    self.runs.append(subprocess.Popen([FURB, "keep", str(folder)])); return folder
  def guard(self, most, *first):
    self.runs.append(run := subprocess.Popen([sys.executable, "-B", "-c", GUARD, str(self.at / "kit"), str(self.at), str(most), str(self.at / "home/sessions"), "25", *[str(self.at / one) for one in first]], env=self.env)); return run
  def now(self):
    try: return json.loads((self.at / "state/furb/headroom/now.json").read_text())
    except (OSError, ValueError): return {"held": {}, "slowed": []}
  def least(self): return min(map(int, (self.at / "free").read_text().split()))
  def end(self):
    for folder in self.at.glob("home/sessions/*/*/jobs/*"): (folder / "stop").touch()
    for run in self.runs: run.args[1] != "keep" and run.kill()
    for run in self.runs:
      try: run.wait(20)
      except subprocess.TimeoutExpired: run.kill()

def until(so, most=240):
  end = time.time() + most
  while time.time() < end:
    if got := so(): return got
    time.sleep(.05)

wrote = lambda folder: (folder / "out").read_text() if (folder / "out").exists() else ""

def fills(room, jobs, most, *first):
  """Let these commands grow under a guard until one is held, for the guard and what it holds, or why it holds nothing."""
  one = room.guard(most, *first)
  if not until(lambda: all("ready" in wrote(job) for job in jobs) and room.now().get("at")): return one, "nothing begins"
  (room.at / "go").touch()
  got = until(lambda: room.now()["held"] or room.least() <= 0 and "the memory ran out with no command held")
  (room.at / "held").touch(); return one, got or "nothing is held"

def runs_out(room):
  """Five commands that want 800 MB on a machine of 700: it never runs out, none is lost, and one of the others stands still first."""
  ours = [room.job("ours", n, GROWS) for n in range(2)]
  others = [room.job("others", n, GROWS) for n in range(3)]
  _, first = fills(room, ours + others, 700, "ours")
  if type(first) is not dict: return first
  if any("/ours/" in one for one in first): return "what goes first is held before the others"
  if not until(lambda: all("whole" in wrote(one) for one in ours)): return f"those that go first do not end: {[*map(wrote, ours)]}"
  if not until(lambda: all("whole 8" in wrote(one) for one in others)): return f"a command that was held is lost: {[*map(wrote, others)]}, {room.now()}"
  if (least := room.least()) <= 0: return f"the memory ran out: {least} % was free"
  if left := [str(one) for one in (room.at / "home").rglob("held")]: return f"a mark stays behind: {left}"

def fetches(room):
  """Half of the memory is free by the word of the system, and each page is fetched back again and again: of two heavy commands of the others one stands still, and that of the first project and a server go on. With room again both go on, and a file says when and why."""
  folders = [room.job(project, n, "import socket; at = socket.create_server(('127.0.0.1', 0))\n" * (project == "serves") + GROWS_NOT) for n, project in enumerate(("ours", "serves", "others", "others2"))]
  if not until(lambda: len([*room.at.glob("sizes/*")]) == 4): return "nothing begins"
  (room.at / "back").write_text(str(10 ** 9)); room.guard(500, "ours")
  if not until(lambda: room.now()["held"]): return "no command of the others stands still"
  if not until(lambda: room.now().get("at", 0) > 10): return "the guard does not look"
  held = room.now()["held"]
  if len(held) != 1 or {*map(str, folders[:2])} & {*held}: return f"these stand still: {[*held]}"
  (room.at / "back").write_text("0")
  if not until(lambda: not room.now()["held"]): return "what stood still never goes on"
  said = [json.loads(row) for row in (room.at / "state/furb/headroom/said.jsonl").read_text().splitlines()]
  if [one["what"] for one in said][:1] != ["held"] or said[-1]["what"] != "goes on" or not said[0]["back"]: return f"the file does not say what was done: {said}"

def idles(room):
  """While each page is fetched back again and again, a command that held much and computed before, and now waits for another machine, never stands still, and neither does one of a moment."""
  holds = "import os, pathlib, signal, time; signal.alarm(500); pathlib.Path('../sizes', str(os.getpid())).write_text(str(40 << 10))\n"
  burns = "end = time.process_time() + {}\nwhile time.process_time() < end: pass\nprint('ready', flush=True)\n"
  room.job("others", 0, GROWS_NOT)
  far = room.job("others2", 1, holds + burns.format(2) + "time.sleep(400)")
  brief = room.job("others3", 2, holds + "print('stands', flush=True)\nwhile not pathlib.Path('../go').exists(): time.sleep(.02)\n" + burns.format(.5) + "time.sleep(400)")
  if not until(lambda: "ready" in wrote(far) and "stands" in wrote(brief) and len([*room.at.glob("sizes/*")]) == 3): return "nothing begins"
  (room.at / "back").write_text(str(10 ** 9)); room.guard(500, "ours")
  if not until(lambda: room.now().get("tight")): return "the guard sees no page that comes back"
  (room.at / "go").touch(); at = until(lambda: "ready" in wrote(brief) and room.now().get("at"))
  if not until(lambda: room.now().get("at", 0) > at + 12): return "the guard does not look"
  said = room.at / "state/furb/headroom/said.jsonl"
  if room.now()["held"] or said.exists() and "held" in said.read_text(): return f"one stands still: {said.read_text()}"

def killed(room):
  """What a guard held that got KILL goes on by the next one."""
  jobs = [room.job("others", n, GROWS) for n in range(3)]
  one, got = fills(room, jobs, 300, "ours")
  if type(got) is not dict: return got
  one.kill(); one.wait(); (room.at / "state/furb/headroom/now.json").unlink(); room.guard(3000, "ours")  # killed right after it stopped one, it had written nothing down. The next has room, so it stops none itself
  if not until(lambda: all("whole" in wrote(one) for one in jobs)): return f"what stood still never went on: {[*map(wrote, jobs)]}, {room.now()}"

def orphaned(room):
  """What a guard held goes on by the next one also when its keeper was killed along with that guard."""
  jobs = [room.job("others", n, f"import subprocess, sys; subprocess.run([sys.executable, '-c', {GROWS!r}], start_new_session=True)") for n in range(3)]  # with a session of its own, since the system ends or wakes what stands still in the group of a keeper that is gone
  one, got = fills(room, jobs, 300, "ours")
  if type(got) is not dict: return got
  one.kill(); one.wait()
  (folder, how), *_ = got.items()
  for run in room.runs:
    if run.args[-1] == folder: run.kill(); run.wait()
  stands = lambda: [row for row in subprocess.run(["ps", "-o", "stat=", "-p", ",".join(map(str, how["pids"]))], capture_output=True, text=True).stdout.split() if row[0] == "T"]
  if not stands(): return "nothing stood still"
  room.guard(300, "ours")
  if not until(lambda: not stands()): return "it stands still for ever"

def ends(room):
  """A guard that is ended lets all go on, and nothing keeps the slow cores."""
  jobs = [room.job("others", n, GROWS) for n in range(3)]
  one, got = fills(room, jobs, 300, "ours")
  if type(got) is not dict: return got
  (room.at / "slow").touch(); one.terminate()  # its list of the processes takes longer than anybody waits
  def whole():
    with open(room.at / "free", "a") as file: file.write("99\n")  # by its lines the commands count on
    return all("whole" in wrote(one) for one in jobs)
  if not until(whole, 60): return f"what stood still never went on: {[*map(wrote, jobs)]}"

def lines(room):
  """Of the others one large command works at a time, in their order, and one that never ends gives its turn away. What goes first never waits."""
  large = "import os, pathlib, signal, time; signal.alarm(500); print('ready', flush=True)\npathlib.Path('../sizes', str(os.getpid())).write_text(str(60 << 10))\nwhile not pathlib.Path('../end' + os.environ['N']).exists(): sum(range(10 ** 5))\nprint('whole')"
  ours, *others = [room.job(of, n, large.replace("os.environ['N']", repr(str(n)))) for of, n in (("ours", 0), ("others", 1), ("others", 2), ("others", 3))]
  if not until(lambda: all("ready" in wrote(one) for one in (ours, *others))): return "nothing begins"
  room.env["LARGE"] = "1"; (room.at / "load").write_text("9"); room.guard(5000, "ours")
  goes = lambda: [str(one) for one in others if os.path.realpath(one) not in room.now()["held"] and "whole" not in wrote(one)]
  if not until(lambda: room.now().get("at") and len(goes()) == 1, 60): return f"{len(goes())} work at once"
  if any("/ours/" in one for one in room.now()["held"]): return "what goes first waits"
  first = goes()
  if not until(lambda: len(goes()) == 1 and goes() != first): return "one that never ends keeps the others from their turn"
  for n in 1, 2, 3: (room.at / f"end{n}").touch()
  if not until(lambda: all("whole" in wrote(one) for one in others)): return f"one stands for good: {[*map(wrote, others)]}, {room.now()}"
  (room.at / "end0").touch()

def sweeps(room):
  """What a check left behind ends once its folder is gone, with what it began. What works in a folder that stands goes on, and so does what is of no session."""
  work = "import signal, subprocess, sys, time; signal.alarm(500); subprocess.Popen([sys.executable, '-c', 'import signal, time; signal.alarm(500); time.sleep(400)']) if len(sys.argv) > 2 else 0; print('ready', flush=True); time.sleep(400)"
  with tempfile.TemporaryDirectory(dir="/tmp") as other:
    gone, stands, far = room.at / "home/sessions/one/main/tmp/gone", room.at / "home/sessions/one/main/tmp/stands", pathlib.Path(other).resolve() / "gone"
    def leaves(folder, *more):
      folder.mkdir(parents=True)
      return int(subprocess.run(["sh", "-c", 'out=$1; shift; "$@" > "$out" 2>&1 & echo $!', "sh", str(room.at / f"said-{folder.name}-{len(folder.parts)}"), sys.executable, "-c", work, str(room.at), *more], cwd=folder, stdout=subprocess.PIPE).stdout)
    those = lost, stays, his = leaves(gone, "child"), leaves(stands), leaves(far)
    if not until(lambda: sum("ready" in one.read_text() for one in room.at.glob("said-*")) == 3): return "nothing begins"  # one that begins in a folder that is gone ends by itself
    below = until(lambda: subprocess.run(["pgrep", "-P", str(lost)], stdout=subprocess.PIPE).stdout.split())
    lives = lambda pid: subprocess.run(["ps", "-o", "state=", "-p", str(pid)], stdout=subprocess.PIPE).stdout.strip()[:1] not in (b"", b"Z")
    room.job("others", 0, "import time; time.sleep(400)")  # beside a command that runs
    try:
      gone.rmdir(); far.rmdir(); room.guard(500, "ours")
      if not until(lambda: room.now().get("at", 0) > 14): return "the guard does not look"
      if lives(lost) or lives(int(below[0])): return "what was left behind lives on"
      if not lives(stays): return "what works in a folder that stands is ended"
      if not lives(his): return "what is of no session is ended"
    finally:
      for one in (*those, *map(int, below or [])): subprocess.run(["kill", "-9", str(one)], stderr=subprocess.DEVNULL)

def sees(room):
  """What the system says of a real command: how much it holds and how long it computed."""
  one = room.job("others", 0, "import os, time\nheld = bytearray(os.urandom(60_000_000))\nwhile time.process_time() < 2: pass\nprint('ready', flush=True)\nwhile True: sum(held[::4096]); time.sleep(.05)")
  if not until(lambda: "ready" in wrote(one)): return "nothing begins"
  got = subprocess.run([sys.executable, "-B", "-c", "import json, os, sys; sys.path.insert(0, sys.argv[1]); import headroom as h; print(json.dumps([[job.size, sum(job.used.values())] for job in h.jobs(os.path.realpath(sys.argv[2]), h.processes()).values()]))", str(room.at / "kit"), str(room.at / "home/sessions")], capture_output=True, text=True)
  if got.returncode or len(found := json.loads(got.stdout)) != 1: return f"it is not found: {got.stdout}{got.stderr}"
  if not 50 << 10 < found[0][0] < 150 << 10 or not 2 <= found[0][1] < 60: return f"60 MB and 2 s are read as {found}"

def slowed(room):
  """While the processor is full, what others run gets the slow cores once it computed for a second. What goes first does not, nor what holds the lock of a repository, and it is taken back."""
  works = "import os, pathlib, time; print(os.getpid(), flush=True)\nwhile not pathlib.Path('../go').exists(): time.sleep(.02)\nwhile time.process_time() < 2: pass\nprint('worked', flush=True); time.sleep(200)"
  ours, other, locks = room.job("ours", 0, works), room.job("others", 0, works), room.job("others", 1, works + "  # git -C . commit")
  if not until(lambda: wrote(ours) and wrote(other) and wrote(locks)): return "nothing runs"
  room.guard(500, "ours"); state = lambda one: slow(int(wrote(one).split()[0]))
  looks = lambda: until(lambda at=room.now().get("at", 0): room.now().get("at", 0) > at + 6)
  def ever(one):
    """Whether it is slowed in one of the next looks, since each goes at full pace in some."""
    at = room.now().get("at", 0)
    return until(lambda: state(one) or room.now().get("at", 0) > at + 10) and state(one)
  if not looks(): return "the guard does not look"
  if state(other): return "it is slowed with nothing to do"
  (room.at / "load").write_text("9"); looks()
  if ever(other): return "one that did not compute yet is slowed"
  (room.at / "go").touch()
  if not until(lambda: all("worked" in wrote(one) for one in (ours, other, locks))): return "they do not come to their work"
  if not until(lambda: state(other)): return "the other one is not slowed"
  if not until(lambda: not state(other)): return "it stands for as long as the processor is full"
  if ever(ours): return "what goes first is slowed"
  if ever(locks): return "what holds the lock of a repository is slowed"
  if room.now()["slowed"] != [os.path.realpath(other)]: return f"nobody reads that it is slowed: {room.now()}"
  (other / "ahead").touch(); looks()
  if ever(other): return "one for which a person waits is slowed"
  (room.at / "load").write_text("0.1"); looks()
  if state(other): return "it stays slow with nothing to do"

def slow(pid):
  if sys.platform != "darwin": return os.sched_getscheduler(pid) == os.SCHED_IDLE
  return int(subprocess.run(["ps", "-o", "pri=", "-p", str(pid)], stdout=subprocess.PIPE).stdout or 0) == 4  # the turn of what macOS runs in the background

def alike(room):
  """With no project named, nobody is slowed, and memory is held all the same."""
  jobs = [*(room.job("others", n, GROWS) for n in range(3)), room.job("others", 3, "import time\nwhile time.process_time() < 2: pass\nprint('ready whole', flush=True); time.sleep(300)")]
  (room.at / "load").write_text("9"); _, got = fills(room, jobs, 300)
  if type(got) is not dict: return got
  if room.now()["slowed"]: return "one is slowed"
  if not until(lambda: all("whole" in wrote(one) for one in jobs)): return f"one is lost: {[*map(wrote, jobs)]}"

def once(room):
  """Two guards: one works, and the other takes over once that one is gone."""
  one = room.guard(500, "ours")
  if not until(lambda: room.now().get("at")): return "it does not begin"
  room.guard(500, "ours"); time.sleep(.5)
  one.kill(); one.wait(); at = room.now()["at"]
  if not until(lambda: room.now().get("at", 0) > at + .2): return "nobody takes over"

PLANTS = [
  ("runs_out", "nothing is held", "    if low and last and len(runs) > 1:", "    if False:"),
  ("runs_out", "the first project waits for the others", "if critical or self.other(job)]", "if not self.other(job)]"),
  ("runs_out", "what is held never goes on", "    send(reversed(pids), signal.SIGCONT)\n", ""),
  ("fetches", "what is fetched back counts for nothing", "self.tight = rate >", "self.tight = False and rate >"),
  ("fetches", "a server stands still", "or not listens(job.pids))", "or True)"),
  ("fetches", "a heavy one that is not large works beside the other", "(self.tight and self.most[folder] >= HEAVY", "(False"),
  ("idles", "one that waits for another machine stands still", "self.spent[0][1].get(folder, 0) >= WORKS", "0 >= WORKS"),
  ("idles", "one of a moment stands still", " and spent[folder] > LIGHT)", ")"),
  ("killed", "what a guard stopped and did not write down stands still", '(pathlib.Path(folder) / "held").exists()', "False"),
  ("orphaned", "the next guard knows nothing of what stands still", 'self.held, self.slowed = was["held"]', 'self.held, self.slowed = {}'),
  ("ends", "a guard that ends leaves all as it stands", "    finally: guard.ends()", "    finally: pass"),
  ("ends", "a guard that ends looks at the machine first", '    for how in self.held.values(): send(reversed(how["pids"]), signal.SIGCONT)', "    pass"),
  ("lines", "all large ones work at once", "elif n and short and", "elif False and"),
  ("lines", "one keeps its turn for ever", "now - self.since >= (TURN / 5 if self.tight else TURN)", "False"),
  ("lines", "the next never goes on", "(n == 0 or not short)", "not short"),
  ("sweeps", "nothing that was left behind ends", "      send(those, signal.SIGKILL)\n", ""),
  ("sweeps", "what it began lives on", "todo += under[last]", "todo += []"),
  ("sweeps", "what still has its folder is ended", " and not os.path.exists(folder)", ""),
  ("sweeps", "what is of no session is ended", 'folder.startswith(sessions + "/") and ', ""),
  ("sees", "a command holds nothing", "self.size = sum(all_[one][2]", "self.size = sum(0"),
  ("slowed", "nothing is slowed", "0x1000 if slow else 0", "0"),
  ("slowed", "the first project is slowed too", "if self.full and self.other(job)", "if self.full"),
  ("slowed", "a command of a moment is slowed", " and sum(self.used[folder].values()) > LIGHT", ""),
  ("slowed", "one for which a person waits counts as any other", ' and not (pathlib.Path(job.folder) / "ahead").exists()', ""),
  ("slowed", "a commit is slowed", "> LIGHT and not told(folder)[2]", "> LIGHT"),
  ("slowed", "the others stand as long as it is full", "theirs[self.turn % 3::3]", "[]"),
  ("alike", "all are slowed when nobody goes first", "0 < len(self.first) == ", "len(self.first) == "),
  ("once", "two work at once", "    fcntl.flock(lock, fcntl.LOCK_EX)", "    pass"),
]
if sys.platform != "darwin": PLANTS = [(*one[:2], "os.SCHED_IDLE if slow else os.SCHED_OTHER", "os.SCHED_OTHER") if one[1] == "nothing is slowed" else one for one in PLANTS]
PLANTS.pop()  # once(): two that work are no fault that it sees

def play(case, text):
  with tempfile.TemporaryDirectory(prefix="headroom-") as at:
    room = Room(pathlib.Path(at).resolve(), text)
    try: return case(room)
    finally: room.end()

def main():
  cases, text, red = [one for one in (runs_out, fetches, idles, killed, orphaned, ends, lines, sweeps, sees, slowed, alike, once) if not sys.argv[1:] or one.__name__ in sys.argv[1:]], (HERE / "headroom.py").read_text(), 0
  names = {one.__name__: one for one in cases}
  plants = [one for one in PLANTS if one[0] in names]
  for name, what, old, _ in plants:
    if text.count(old) != 1: print(f"FAULT {what}: its line stands there {text.count(old)} times"); red += 1
  with concurrent.futures.ThreadPoolExecutor(10) as pool:
    right, wrong = [pool.submit(play, one, text) for one in cases], [pool.submit(play, names[name], text.replace(old, new)) for name, _, old, new in plants]
    for case, one in zip(cases, right): why = one.result(); red += bool(why); print(f"{'RED ' if why else 'ok  '} {case.__name__} {why or ''}", flush=True)
    for (_, what, *_), one in zip(plants, wrong): why = one.result(); red += not why; print(f"{'seen' if why else 'NOT SEEN'} {what}: {why or ''}"[:200], flush=True)
  print(f"{len(cases)} cases, {len(plants)} planted faults, {red} red"); return red > 0

if __name__ == "__main__": sys.exit(main())
