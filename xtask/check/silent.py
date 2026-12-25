"""silent: does each open request say at each moment what it waits on, since when, and who can act?

Requests of every kind run side by side: some wait on a command, a timer, a person, another agent, a reply that never ends, a provider that waits
for its limit, or on nothing at all. Programs start more of them, a person stops some, and the daemon is killed again and again. A reader looks
at the store as fast as it can, each time in one transaction, and a client reads along at the door. In each state that either of them sees:
  named    each open request of an agent names at least one thing that it waits on, and that thing is open
  since    each thing that is open carries the moment at which it began
  who      each thing that is open has somebody who moves it: a supervisor that lives, an agent that holds the request, or the person who is asked
  told     what the client was told is what the store holds, once both are at rest
  answered a request of a form that nobody knows is refused by its key, and a `furb ask` whose ask a person stops ends and says so
At the end a person answers what he was asked, and everything ends.

  python3 xtask/check/silent.py [seconds] [seed]
  python3 xtask/check/silent.py --plant    the control: a request that names nothing, one that names a thing that is over, and a command whose supervisor
                                     and whose processes are gone are put into a store, and each must be seen"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.silent]
# when = "asked"
# builds = true
# ///
import ast, collections, fcntl, json, os, random, shutil, signal, socket, sqlite3, struct, subprocess, sys, threading, time
from breaks import Broken, Play
from kills import FURB

QUICK = 5.0  # a call that no command, model, agent or person ends is over within so many seconds
WHO = 30.0  # and one that asks the programs of the kits which models answer, as crates/furb-session/src/look.rs lets them take: a kill begins them anew
SCRIPT = '''import json, pathlib, re, sys, time
past = json.loads(pathlib.Path("ask.json").read_text())["history"]
def to_inbox(**line): print(json.dumps(line), flush=True)
done = pathlib.Path(__file__).with_name("done"); done.touch()
def first(word, times=1):
  "Whether an ask with this word is here for which this did not act so often yet. One reply is for all that an agent owes, so its words alone say which ones are new."
  new = [one for name, text in past if name.startswith("ask") for one in re.findall(word + ".*", text) if done.read_text().splitlines().count(one) < times]
  if new: done.write_text(done.read_text() + new[0] + "\\n")
  return new
if first("HANG"): time.sleep(600)
if first("LIMIT"): to_inbox(waits="the limit of the account", until=time.time() + 1); time.sleep(1)
if first("REFUSE", 2): sys.exit("the provider refuses")
to_inbox(text=ANSWERS); to_inbox(done={"used": 1000})
'''
# It ends each ask that nothing of its own can end any more, as an agent does that reads what came of its programs.
ANSWERS = '''for id, one in [*asks.items()]:
  if id == "room" or one.first or any(a.ask is one and not a.before_reply for a in calls.values()): continue
  if one.last in running and one.last != program.get() and running[one.last].get_loop().timers: continue
  try: answer("done", id)
  except Refused: answer(3, id)
'''
WORK = {  # each kind of request, by the programs that it begins with
  "command": "await bash('sleep 0.6'); answer(1)", "gather": "await asyncio.gather(bash('sleep 0.3'), bash('sleep 0.7'), asyncio.sleep(0.5)); answer(1)",
  "timer": "await asyncio.sleep(0.8); answer(1)", "person": "answer(await ask(str, 'which one', '@people'))", "one person": "answer(await ask(int, 'how many', '@ada'))",
  "agent": "answer(await ask(str, 'deep', await start_agent('kid'), first_programs=[\"await bash('sleep 0.4'); answer('kid')\"]))", "self": "answer(await ask(int, 'again', first_programs=['await asyncio.sleep(0.4); answer(2)']))",
  "nothing": "await asyncio.Event().wait()", "cleanup": "try: await asyncio.Event().wait()\nfinally: await asyncio.Event().wait()", "queue": "box = asyncio.Queue()\nasync def give(): await asyncio.sleep(0.6); box.put_nowait(1)\nt = asyncio.create_task(give())\nawait box.get(); answer(1)",
  "left": "a = bash('sleep 0.9'); answer(1)", "HANG reply": "print('hang')", "LIMIT reply": "print('limit')", "REFUSE reply": "print('refuse')", "raises": "raise ValueError('mine')",
  "stopped": "a = bash('sleep 60')\nawait asyncio.sleep(0.2)\nstop(a.id); answer(1)", "supervisor": "await bash('sleep 1.5', ok=(0, 1)); answer(1)",
}

def state(place):
  """What the logs of a session hold at one moment: what each request waits on, and each open call with its words, its state and its moment. And when each agent took its last step,
  and which asks of others it holds, each by its agent and its name there: an agent names one by the row in its own log."""
  waits, calls, moved, heard = {}, {}, {}, {}
  for log in place.glob("*/log"):
    agent = log.parent.name
    try: db = sqlite3.connect(f"file:{log}?{'mode=ro' if log.with_name('log-wal').exists() else 'immutable=1'}", uri=True, timeout=10, isolation_level=None)
    except sqlite3.OperationalError: continue  # it went as we looked
    try:
      db.execute("begin")
      [(said, ended)] = db.execute("select waits, ended from life")
      if ended: continue
      waits[agent] = json.loads(said)
      [(moved[agent],)] = db.execute("select at from entry order by row desc limit 1")
      rows = [int(id[3:]) for id in waits[agent] if id[3:].isdigit()]
      heard[agent] = {key.partition(" ")[2] for key, in db.execute(f"select key from entry where key is not null and row in ({','.join(map(str, rows))})")}
      calls.update({(agent, name): (json.loads(said), state, at) for name, said, state, at in db.execute("select call.name, entry.said, call.state, entry.at from call join entry using (row)")})
    except (sqlite3.OperationalError, ValueError): continue  # a log that only begins
    finally: db.close()
  return waits, calls, moved, heard

def runs(job):
  """Whether somebody still brings a job to its end: its end stands, or its supervisor or a process of it lives. The daemon needs a moment to begin."""
  if not job.exists() or (job / "end").exists(): return True
  for name in ("lock", "alive"):
    try:
      with open(job / name, "r+") as lock: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: return True
    except FileNotFoundError: pass
  return False

class Judge:
  def __init__(self, place): self.place, self.faults, self.seen, self.dead, self.old, self.told = place, collections.Counter(), collections.Counter(), {}, {}, {}

  def law(self, holds, name, *seen):
    if not holds: self.faults[f"{name}: {' '.join(map(str, seen))[:900]}"] += 1

  def holds(self, agent, key):
    """What the log of an agent says of an ask that it should hold, once for each."""
    if (agent, key) in self.told: return self.told[agent, key]
    try:
      db = sqlite3.connect(f"file:{self.place / agent / 'log'}?mode=ro", uri=True, timeout=10)
      with db: got = db.execute("select waits, ended from life").fetchall(), db.execute("select row, kind, at from entry where kind not in ('commands', 'files') order by row desc limit 6").fetchall(), db.execute("select row, kind, at, substr(said, 1, 80) from entry where key like ?", (f"%{key}%",)).fetchall()
      db.close()
    except sqlite3.Error as why: got = f"no log that can be read: {why}"
    return self.told.setdefault((agent, key), got)

  def look(self, waits, calls, moved, heard, up, now=None):
    """Judge one moment. up says since when a daemon serves the session, or nothing while none does.
    An agent that takes steps is at work: on a busy machine what it has to do comes late, so its silence counts from its last step."""
    now = now or time.time()
    def quiet(since, agent): return now - max(since, up, moved.get(agent, 0))
    self.seen["moments"] += 1
    for agent, open_ in waits.items():
      for id, names in open_.items():
        self.law(names, "named", agent, id, "waits on nothing")
        for name in names: self.law(name[:5] == "clock" or (agent, name) in calls, "named", agent, id, "names", name, "and that is over")
        self.seen[f"a request that waits on {'a timer' if [n[:5] for n in names] == ['clock'] else ' and '.join(sorted({n.rstrip('0123456789') for n in names}))}"] += 1
    for (agent, name), (said, how, at) in calls.items():
      kind, words, who, key = said[0], said[2:], "the daemon", f"{agent}.{name}"
      self.law(0 < at <= now + 1, "since", key, "began at", at)
      if kind in ("bash", "reply"):
        who = "a supervisor"
        job = self.place / agent / "jobs" / name
        if runs(job) or not up: self.dead.pop(key, None)
        elif now - max(self.dead.setdefault(key, now), up) > 2 if (job / "claim").exists() else quiet(self.dead.setdefault(key, now), agent) > QUICK:  # until a supervisor claims it, the daemon moves it
          self.law(False, "who", key, words[0][:60], "is open, and nothing brings it to its end")
      elif kind == "ask" and words[0][:1] == "@": who = "a person"
      elif kind == "ask":
        who, id = "an agent", name if words[0] == agent else key
        held = id in waits.get(words[0], {}) or key in heard.get(words[0], ())
        self.seen["an ask that another agent holds"] += key in heard.get(words[0], ())
        if held or not up: self.old.pop(key, None)
        elif quiet(self.old.setdefault(key, now), words[0]) > QUICK: self.law(False, "who", key, "asks", words[0], "which does not hold it:", self.holds(words[0], key))
      elif up and quiet(at, agent) > QUICK + WHO * (kind == "talk" and "models" in words[-1]): self.law(False, "who", key, "is open for", round(now - at, 1), "s, and nobody moves it")
      self.seen[f"moved by {who}"] += 1

class Reader:
  """A client that reads along at the door, through each kill."""
  def __init__(self, play):
    self.play, self.waits, self.halted, self.over = play, {}, [], False
    threading.Thread(target=self.live, daemon=True).start()

  def live(self):
    while not self.over:
      link, rest = socket.socket(socket.AF_UNIX), b""
      try:
        link.connect(str(self.play.place / "socket")); link.settimeout(0.5)
        link.sendall(json.dumps({"who": "eve", "entries": {}, "last": 0}).encode() + b"\n")
        while not self.over:
          try: got = link.recv(1 << 20)
          except socket.timeout: continue
          if not got: break
          *lines, rest = (rest + got).split(b"\n")
          for line in map(json.loads, lines):
            self.waits.update(line.get("waits", {})); self.halted = line.get("halted", self.halted)
      except OSError: time.sleep(0.01)
      finally: link.close()

def clients(s, judge):
  """What a person starts at the door or in a terminal is answered, whatever becomes of it."""
  try: got = s.send({"key": "unknown", "typo": "value"}, {"key": "known", "to": "", "stop": "nothing"}, most=30)
  except Broken as why: got = [{"why": str(why)}]
  judge.law(any(one.get("refused") == "unknown" for one in got), "answered", "a request that nobody knows gets", got)
  asks = subprocess.Popen([FURB, "ask", "HANG in a terminal"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  try:
    [(row,)] = s.until("the ask of furb ask", 30, lambda: s.rows("select row from entry where kind = 'ask' and said like '%HANG in a terminal%'"))
    s.send({"key": "stops the ask", "to": "", "stop": f"ask{row}"})
    out = asks.communicate(timeout=60)[0]
    judge.law(asks.returncode != 0 and out.strip(), "answered", "furb ask exits", asks.returncode, "with", repr(out[-200:]), "after its ask was stopped")
  except subprocess.TimeoutExpired: judge.law(False, "answered", "furb ask still waits 60 s after its ask was stopped")
  finally: asks.kill(); asks.wait()

def play(seconds, seed):
  chance, met = random.Random(seed), collections.Counter()
  s = Play("silent")
  s.allow("ada")
  script = s.folder / "h/kits/scripted/script.py"
  script.write_text(f"#!{sys.executable}\nANSWERS = {ANSWERS!r}\n{SCRIPT}")
  judge, reader, up, over = Judge(s.place), Reader(s), [time.time()], []
  def watch():
    while not over:
      serving = up[0]
      seen = state(s.place)
      if serving == up[0]: judge.look(*seen, serving)
      time.sleep(0.003)
  watcher = threading.Thread(target=watch); watcher.start()
  try:
    end, n, names, hung = time.monotonic() + seconds, 0, [], []
    while time.monotonic() < end or n < 2 * len(WORK):
      kind = [*WORK][n] if n < len(WORK) else chance.choice([*WORK])
      n += 1; met[kind] += 1
      [got] = s.send({"key": f"k{n}", "to": "", "ask": f"{kind} of {n}", "answer_type": "typing.Any", "first_programs": [WORK[kind]]})
      if "kept" not in got: judge.law(False, "told", "a request is refused:", got); break
      names.append(f"ask{got['row']}")
      if kind == "HANG reply": hung.append(names[-1])
      elif hung or chance.random() < 0.1: s.send({"key": f"s{n}", "to": "", "stop": hung.pop() if hung else chance.choice(names)}); met["a stop"] += 1
      if kind == "supervisor":
        limit, before = time.monotonic() + 10, met["a supervisor dies"]
        while met["a supervisor dies"] == before and time.monotonic() < limit:  # on a busy machine its command begins late
          time.sleep(0.2)
          for claim in (s.place / "main/jobs").glob("bash*/claim"):
            if (claim.parent / "end").exists(): continue
            try: os.kill(struct.unpack_from("<II", claim.read_bytes())[0], signal.SIGKILL); met["a supervisor dies"] += 1
            except (ProcessLookupError, struct.error): pass
      time.sleep(chance.uniform(0, 0.25))
      if n % 6 == 0:
        up[0] = 0; s.end(); s.begin_again(); up[0] = time.time(); met["a kill"] += 1
    clients(s, judge)
    began = time.monotonic()
    while True:  # a person answers what he is asked and stops what hangs, and then all must end
      waits, calls, moved, _ = state(s.place)
      for (agent, name), (said, _, at) in calls.items():
        if said[0] == "ask" and said[2][0] == "@": s.send({"key": f"a {agent} {name}", "to": agent, "answer": name, "value": 3 if said[3] == "int" else "this"}, who="ada"); met["an answer"] += 1
        if said[0] == "reply" and time.time() - at > 3: s.send({"key": f"e {agent} {name}", "to": agent, "stop": name})  # one reply is for all that an agent owes
      if not calls and not any(waits.values()): break
      # One agent takes the refused and the stopped replies of all his asks one after the other, so a busy machine makes this long and loses nothing. Rows that go round without end stop at 600 s.
      if (still := time.time() - max(moved.values(), default=time.time())) > 60 or time.monotonic() - began > 600:
        judge.law(False, "end", f"{time.monotonic() - began:.0f} s after the last request, and {still:.0f} s after the last step of anybody, these still wait:", waits, [*calls]); break
      time.sleep(0.3)
    time.sleep(1)
    waits = state(s.place)[0]
    judge.law(reader.waits == waits, "told", "the client was told", reader.waits, "and the store holds", waits)
    judge.law(not reader.halted, "end", "an agent cannot go on:", reader.halted)
  finally:
    over.append(True); reader.over = True; watcher.join()
    s.daemon.kill(); s.daemon.wait()
  if not judge.faults: shutil.rmtree(s.folder, ignore_errors=True)
  return judge, met, s.folder

def control(folder):
  """Each fault in a moment that is made by hand."""
  job = folder / "main/jobs/bash9"; job.mkdir(parents=True)
  for name in ("lock", "alive", "claim"): (job / name).touch()
  bash, now = (["bash", "ask1", "sleep 9", "", 600, "."], None, time.time()), time.time()
  cases = {
    "a request that names nothing": ({"main": {"ask1": []}}, {}),
    "one that names what is over": ({"main": {"ask1": ["bash7"]}}, {}),
    "a command that nobody keeps": ({"main": {"ask1": ["bash9"]}}, {("main", "bash9"): bash}),
    "a request to an agent that lost it": ({"main": {"ask1": ["ask3"]}}, {("main", "ask3"): (["ask", "ask1", "kid", "str", "deep", []], None, now)}),
    "a look at the models that never ends": ({}, {("main", "talk5"): (["talk", None, "", {"look": "", "models": True}], None, now - 40)}),
    "a call that nobody ends": ({"main": {"ask1": ["read4"]}}, {("main", "read4"): (["read", "ask1", "a", "."], None, now)}),
  }
  unseen = []
  for name, (waits, calls) in cases.items():
    judge = Judge(folder)
    for later in 0, 1, 6, 9, 5 + QUICK + WHO: judge.look(waits, calls, {}, {}, now, now + later)
    if not judge.faults: unseen.append(name)
  works = Judge(folder)
  lost, models = cases["a request to an agent that lost it"], {("main", "talk5"): (["talk", None, "", {"look": "", "models": True}], None, now)}
  for later in 0, 1, 6, 9:
    works.look(*lost, {"kid": now + later}, {}, now, now + later)
    works.look({"main": {"ask1": ["ask3"]}, "kid": {"ask56": ["clock"]}}, lost[1], {}, {"kid": {"main.ask3"}}, now, now + later)  # as the log of the asked one names it
    works.look({}, models, {}, {}, now, now + later)
  if works.faults: unseen.append(f"what is at work is called silent: {[*works.faults]}")
  shutil.rmtree(folder)
  return unseen, len(cases)

def main():
  words = [word for word in sys.argv[1:] if word != "--plant"]
  from kills import TMP
  for kind, code in WORK.items(): compile(code, kind, "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)  # one that is no Python would only raise
  unseen, cases = control(TMP / f"furb-silent/{os.getpid()}")
  if "--plant" in sys.argv:
    print(f"FAULT the control is not seen: {unseen}" if unseen else f"the control is seen: {cases} faults"); return bool(unseen)
  seconds, seed = float(words[0]) if words else 60, words[1] if words[1:] else str(int(time.time()))
  judge, met, folder = play(seconds, seed)
  faults = [f"{what} ({count} moments, seed {seed}, in {folder})" for what, count in judge.faults.most_common(6)] + [f"the control is not seen: {unseen}"] * bool(unseen)
  lacks = [kind for kind in [*WORK, "a kill", "a stop", "an answer", "a supervisor dies"] if not met[kind]] + ["an ask that another agent holds"] * (not judge.seen["an ask that another agent holds"])
  faults += [f"never met: {lacks}"] * bool(lacks)
  print(f"seed {seed}: {sum(met[kind] for kind in WORK)} requests of {len(WORK)} kinds, {met['a kill']} kills. {dict(judge.seen.most_common(14))}")
  print(*[f"FAULT {one}" for one in faults] or [f"at {judge.seen['moments']} moments each open request names what it waits on and who moves it, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
