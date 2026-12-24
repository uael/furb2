"""upheld: does an open session go on answering while two sessions with a very long past open at once, and while a newer furb takes all three?

One look after the other asks each session who works in it, as a window does, and the longest wait of each is held to the bound. In the long ones each agent
has no saved memory, so all of its past is computed again at the opening and once more by the trial of the newer build.
The control stands a daemon still for longer than the bound, and that wait must be found.

  python3 xtask/check/upheld.py [agents]    so many in each long one"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.upheld]
# when = "asked"
# builds = true
# reads = ["xtask/check/scripted"]
# ///
import os, shutil, signal, socket, sqlite3, sys, threading, time
from builds import Builds, newer

AGENTS, WITHIN = 30, 2  # seconds that a look waits at most: 0.55 were the most of 24 December 2026, at a load of 124
LOOK = b'{"who": "bob"}\n{"look": "a", "agents": true}\n'

def grows(s, many):
  """The past of its first agent many times over, each as an agent of its own with no saved memory."""
  s.start(); [s.answers(f"m{n}") for n in range(4)]; s.end()
  db = sqlite3.connect(s.place / "main/log"); db.execute("pragma wal_checkpoint(truncate)"); db.close()
  for n in range(1, many):
    log = s.place / f"agent{n}/log"; log.parent.mkdir(); shutil.copy(s.place / "main/log", log)
    db = sqlite3.connect(log); db.execute("update life set first = replace(first, '\"main\"', ?)", [f'"agent{n}"']); db.commit(); db.execute("pragma wal_checkpoint(truncate)"); db.close()

def hears(s, over, waits):
  """How long each look at the session waits for its answer, one after the other, also while its door is shut."""
  while not over.is_set():
    began = time.monotonic()
    while not over.is_set():
      with socket.socket(socket.AF_UNIX) as link:
        try:
          link.settimeout(60); link.connect(str(s.place / "socket")); link.sendall(LOOK)
          if link.recv(1): break
        except OSError: time.sleep(0.002)
    waits.append(time.monotonic() - began); time.sleep(0.05)

def main(many):
  small, one, two = all_ = [Builds(name) for name in ("small", "one", "two")]
  over, waits, wrong = threading.Event(), {}, []
  def look(s, name): waits[name] = []; threading.Thread(target=hears, args=(s, over, waits[name])).start()
  def held(when, within=WITHIN):
    """The longest wait of each session since the last time, and a fault for one over the bound."""
    got = {name: (len(those), max(those, default=0)) for name, those in waits.items()}
    for those in waits.values(): those.clear()
    print(f"{when}: " + ", ".join(f"{name} waited {most:.2f} s at most in {n} looks" for name, (n, most) in got.items()) + f", at a load of {os.getloadavg()[0]:.0f}", flush=True)
    return [f"{when} the session {name} answered nobody for {most:.1f} s, and {within} s are allowed, in {n} looks" for name, (n, most) in got.items() if most > within or not n]
  for s in (one, two): (s.folder / "app").unlink(); (s.folder / "app").symlink_to(small.folder / "app")  # one furb for all three, as an install is
  try:
    small.start(); small.answers("first"); look(small, "small")
    time.sleep(1); held("at rest")
    os.kill(small.daemon.pid, signal.SIGSTOP); time.sleep(2 * WITHIN); os.kill(small.daemon.pid, signal.SIGCONT); time.sleep(1)
    if not held("as the control stood still"): wrong.append("THE CONTROL IS NOT SEEN: a daemon that stood still")
    for s in (one, two): grows(s, many)
    held("as their past was made"); began = time.monotonic()
    one.start(); two.start()
    for s, name in (one, "one"), (two, "two"): s.answers("opened"); look(s, name)
    print(f"both long ones had answered after {time.monotonic() - began:.1f} s", flush=True)
    time.sleep(1); wrong += held("while two long ones opened")
    began, id = time.monotonic(), small.put(newer)
    for s in all_: s.runs(id, 900)
    print(f"the newer furb ran in all three after {time.monotonic() - began:.0f} s", flush=True)
    time.sleep(1); wrong += held("while a newer furb took them")
    for s in all_: s.answers("last"); wrong += s.refused()
  finally:
    over.set()
    for s in all_: s.end(); wrong += s.wrong
  if not wrong: [shutil.rmtree(s.folder, ignore_errors=True) for s in all_]
  return wrong

if __name__ == "__main__":
  wrong = main(int(sys.argv[1]) if sys.argv[1:] else AGENTS)
  print("\n".join(f"FAULT {one}"[:1500] for one in wrong) or "an open session answered all the time, and the control was found")
  sys.exit(bool(wrong))
