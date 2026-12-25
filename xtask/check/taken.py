"""taken: does a session as large as one of a day of work stand still while a newer furb takes it over?

Agents that each hold a memory of their own do a small step every four seconds, and a person types all the while. Two newer builds come,
one after the other. Through each take-over the key that he presses is on the screen at once, and no agent begins its next step late. The better
of the two is held to the bound, since one machine in three is slow for a moment, and the other one to twice as much.

  uv run -q --no-project xtask/check/taken.py [agents] [megabytes of each memory]
  uv run -q --no-project xtask/check/taken.py --control      the daemon is held for eight seconds in a take-over, and that must show"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb.taken]
# when = "after"
# builds = true
# ///
import os, shlex, shutil, signal, subprocess, sys, threading, time
sys.dont_write_bytecode = True
import window
from open import Large

EACH, LATE, KEY = 4, 3, 0.15  # seconds: between two steps of an agent, how much later one may come than on the same machine with nothing new, and until a key is seen
SIZE = 50  # MB for each agent. A disk with no clones, as at GitHub, copies the whole memory for each save: with 150 all waited 14 s for that disk alone
AROUND = 45  # seconds that count from the moment at which a newer build comes: what it leaves to do comes after it serves

class Taken(Large):
  words = Large.words.replace('await bash("sleep 600")', f"""
  while True:
    await asyncio.sleep({EACH})
    await bash("true")""")
  def fills(self, size):
    """Give the main agent a memory of so many megabytes that no page of it is empty, before it is copied."""
    self.start(); self.until("socket", 60, self.open)
    self.answer(self.ask("fill", f"kept = [random.randbytes(1_000_000) for _ in range({size})]\nanswer(len(kept))"), most=300); self.rest(); self.end(); self.folds()

  def late(self, since):
    """How late the latest step of each agent began since that moment, the worst first. One that has not come yet counts until now."""
    said = []
    for name in self.agents():
      times = [at for at, in self.rows(f"select at from entry where kind = 'bash' and at > {since - EACH - LATE} order by row", name)]
      times = [*times, max(times[-1] + EACH, time.time())] if times else [since, time.time()]
      said.append((round(max(b - a for a, b in zip(times, times[1:]) if b > since) - EACH, 1), name))
    return sorted(said, reverse=True)

class Hand(threading.Thread):
  """A person at a window of the session: he types a sign and takes it back, and each time he looks when that is seen."""
  def __init__(self, s):
    super().__init__(daemon=True); self.took, self.ends = [], False
    keeps = [f"{name}={s.env[name]}" for name in ("HOME", "FURB_HOME", "FURB_ROOT")]
    self.w = window.Window(s.folder, 100, 30, run=["/usr/bin/env", *keeps, "sh", "-c", f"cd {shlex.quote(str(s.work))} && exec {shlex.quote(s.program)}"])
    self.w.until("to main"); self.w.type("zz"); self.w.until("zz")
  def run(self):
    while not self.ends:
      for key, there in ("7", True), ("\x7f", False):
        began = time.monotonic(); self.w.type(key)
        while any("zz7" in row for row in self.w.screen.display) != there and time.monotonic() < began + 60: self.w.read(0.01)
        self.took.append((time.time(), time.monotonic() - began))
        while time.monotonic() < began + 0.2: self.w.read(0.02)
  def worst(self, since): return max((took for at, took in self.took if at > since), default=60)

def main(words):
  given = [int(one) for one in words if one.isdigit()]; agents, size = [*given, *(40, SIZE)[len(given):]]
  s, wrong, worst = Taken("taken"), [], []
  try:
    s.works(); s.fills(size); s.busy(); print("grown", *s.grow(agents), flush=True)
    s.behind, [(s.kept,)] = s.agents(), s.rows("select max(row) from log")
    s.start(); s.peak(); s.until("socket", 300, s.open); s.until("work of each agent", 600, s.went_on)
    s.until("furb at work", 60, lambda: s.note().get("opened")); hand = Hand(s); hand.start()
    time.sleep(40); since = time.time(); time.sleep(AROUND); quiet = s.late(since)[0][0]
    print(f"{agents} agents with {size} MB each, and nothing new: a step comes {quiet} s late, a key is seen after {hand.worst(since) * 1000:.0f} ms, load {os.getloadavg()[0]:.0f}", flush=True)
    for name in "first", "second":
      was, since = s.note()["good"], time.time(); s.rebuild()
      if "--control" in words and name == "second":
        s.until("newer build", 120, lambda: s.note()["good"] != was); s.daemon.send_signal(signal.SIGSTOP); time.sleep(8); s.daemon.send_signal(signal.SIGCONT)
      s.until(f"{name} newer build", 300, lambda: (note := s.note())["good"] != was and note["opened"]); came = time.time() - since
      time.sleep(max(0, AROUND - came)); late, key = s.late(since), hand.worst(since)
      print(f"the {name} newer build served after {came:.1f} s, {s.note()['took']:.1f} of it to take over: the steps of {[*late[:3]]} came late, a key is seen after {key * 1000:.0f} ms, {s.most} MB, load {os.getloadavg()[0]:.0f}", flush=True)
      worst.append((late[0], key))
    for bound, (by, who), key in zip((1, 2), sorted(late for late, _ in worst), sorted(key for _, key in worst)):
      wrong += [f"FAULT {who} began its next step {by} s late, {quiet} with nothing new, and this take-over may add {bound * LATE}"] * (by > quiet + bound * LATE) + [f"FAULT a key is seen after {key:.2f} s"] * (key > bound * KEY)
    hand.ends = True; hand.join(65)
  finally:
    s.daemon.kill(); s.daemon.wait(); subprocess.run(["pkill", "-9", "-f", f"{s.place}[/]"]); subprocess.run(["pkill", "-9", "-f", f"{s.folder}/furb"])
    shutil.rmtree(s.folder, ignore_errors=True)
  if "--control" in words:
    print("the control is seen" if wrong else "FAULT a daemon that stood still for eight seconds is not seen"); return not wrong
  print(*wrong or ["nobody waits for a newer build"], sep="\n"); return bool(wrong)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
