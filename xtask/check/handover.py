"""handover: how long does a session with a long past stand still while a newer furb takes it over?

A session of real size: 100 agents that live and 300 that ended, each with the past of a day in a log of its own. A person asks the session something
fifty times a second, and a newer build comes, twice. The longest time with no answer is the stop, and no word waits longer for its answer than that.

  uv run -q --no-project xtask/check/handover.py [agents that live] [agents that ended]
The control is a start that is held for three seconds, and that must show."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.handover]
# when = "after"
# builds = true
# ///
import os, shutil, signal, sqlite3, subprocess, sys, threading, time
sys.dont_write_bytecode = True
from open import Large

LIVE, ENDED = 100, 300
# Seconds that the session may stand still. People are promised two on a busy machine with logs of a GB. On an idle one with these small logs a furb
# that opened each log at its start took 0.7 to 0.9, and one that opens none 0.1.
# The better of the two is held to it and the other one to twice as much, as in taken.py: beside other checks one of them took 0.46 and 0.75 s where the next took 0.06.
STOP = 0.4

class Handed(Large):
  def ends(self, many):
    """Give the session so many agents that ended, each with the past of the main one."""
    for n in range(many):
      log = self.place / f"ended{n}/log"; log.parent.mkdir(); shutil.copy(self.place / "main/log", log)
      db = sqlite3.connect(log); db.execute("update life set ended = 1, clock = null, first = replace(first, '\"main\"', ?)", [f'"ended{n}"']); db.commit()
      db.execute("pragma wal_checkpoint(truncate)"); db.close()

  def asks(self):
    """Ask who is here until `over`, and note when each answer came. A link that a take-over cuts is no answer."""
    self.seen, self.over = [], False
    def look():
      while not self.over:
        try: self.send({"look": "who", "people": True}, most=60); self.seen.append(time.time())
        except Exception: pass
        time.sleep(0.02)
    def forgets():
      # A busy machine keeps no file in memory for long, so what is asked of a log goes to the disk again. Only Linux lets a check do that.
      while not self.over and hasattr(os, "posix_fadvise"):
        for log in self.place.glob("*/log"):
          with log.open("rb") as file: os.posix_fadvise(file.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
        time.sleep(0.05)
    threading.Thread(target=forgets, daemon=True).start()
    self.hand = threading.Thread(target=look, daemon=True); self.hand.start()

  def takes(self, name, held=0):
    """A newer build comes: the longest time with no answer, and when the first reply after it began."""
    was, since = self.note()["good"], time.time(); self.rebuild()
    if held:
      self.until("newer build", 300, lambda: self.note()["good"] != was); self.daemon.send_signal(signal.SIGSTOP); time.sleep(held); self.daemon.send_signal(signal.SIGCONT)
    self.until(name, 300, lambda: (note := self.note())["good"] != was and note["opened"])
    asked = time.time(); self.answer(self.ask(name, "answer(n)"), most=60); replied = time.time() - asked
    time.sleep(3)
    stop, at = max((b - a, a - since) for a, b in zip(self.seen, self.seen[1:]) if b > since)
    print(f"{name}: no answer for {stop:.2f} s, {at:.1f} s after the newer build came. A program that was asked for then gave its answer after {replied:.2f} s. Load {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores", flush=True)
    return stop

def main(words):
  live, ended = [*map(int, words), LIVE, ENDED][:2] if len(words) != 1 else [int(words[0]), ENDED]
  s = Handed("handover")
  try:
    s.works(); s.ends(ended); print("grown", *s.grow(live), flush=True)
    s.start(); s.peak(); s.until("socket", 300, s.open); s.until("furb at work", 60, lambda: s.note().get("opened"))
    many = len(s.send({"look": "all", "agents": True}, most=120)[0]["agents"])
    assert many == live + ended, f"{many} agents stand here"
    time.sleep(20); s.asks(); time.sleep(1)
    stops = [s.takes("first"), s.takes("second")]; held = s.takes("held", 3); s.over = True; s.hand.join(65)
  finally:
    s.daemon.kill(); s.daemon.wait(); subprocess.run(["pkill", "-9", "-f", f"{s.place}[/]"]); shutil.rmtree(s.folder, ignore_errors=True)
  faults = [f"FAULT a session of {many} agents stood still for {stop:.2f} s, and {most} s are allowed" for stop, most in zip(sorted(stops), (STOP, 2 * STOP)) if stop > most] + ["FAULT the control is not seen"] * (held < 3)
  print(*faults or [f"a session of {many} agents changes to a newer furb within {STOP} s, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
