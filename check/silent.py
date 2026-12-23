"""silent: does each open request say at each moment what it waits on, since when, and who can act?

Requests of every kind run side by side: some wait on a command, a timer, a person, another mind, a reply that never ends, a provider that waits
for its limit, or on nothing at all. Programs start more of them, a person stops some, and the daemon is killed again and again. A reader looks
at the store as fast as it can, each time in one transaction, and a client reads along at the door. In each state that either of them sees:
  named    each open request of a mind names at least one thing that it waits on, and that thing is open
  since    each thing that is open carries the moment at which it began
  who      each thing that is open has somebody who moves it: a keeper that lives, a mind that holds the request, or the person who is asked
  told     what the client was told is what the store holds, once both are at rest
  answered a request of a form that nobody knows is refused by its key, and a `furb ask` whose prompt a person stops ends and says so
At the end a person answers what he was asked, and everything ends.

  python3 check/silent.py [seconds] [seed]
  python3 check/silent.py --plant    the control: a request that names nothing, one that names a thing that is over, and a command whose keeper
                                     and whose processes are gone are put into a store, and each must be seen"""
import ast, collections, fcntl, json, os, pathlib, random, shutil, signal, socket, sqlite3, struct, subprocess, sys, threading, time
from breaks import Broken, Play
from kills import FURB

QUICK = 5.0  # an act that no command, model, mind or person ends is over within so many seconds
SCRIPT = '''import json, pathlib, sys, time
ask = json.loads(pathlib.Path("ask.json").read_text())
said = " ".join(text for name, text in ask["turns"] if name.startswith("prompt"))
last = [name for name, _ in ask["turns"] if name.startswith("prompt")][-1:]
turn = ask["turns"][-1][1]
text = next((text for name, text in ask["turns"] if name == turn.split(" ")[0]), "")
def say(**line): print(json.dumps(line), flush=True)
if "HANG" in text: time.sleep(600)
if "LIMIT" in text: say(waits="the limit of the account", until=time.time() + 1); time.sleep(1)
if "REFUSE" in text and sum("the provider" in t for _, t in ask["turns"]) < 2: sys.exit("the provider refuses")
say(text="close('done')" if text else "pass"); say(done={"used": 1000})
'''
WORK = {  # each kind of request, by the programs that it begins with
  "command": "await bash('sleep 0.6'); close(1)", "gather": "await asyncio.gather(bash('sleep 0.3'), bash('sleep 0.7'), asyncio.sleep(0.5)); close(1)",
  "timer": "await asyncio.sleep(0.8); close(1)", "person": "close(await prompt(str, 'which one', '@people'))", "one person": "close(await prompt(int, 'how many', '@ada'))",
  "mind": "close(await prompt(str, 'deep', await chain('kid'), craft=[\"await bash('sleep 0.4'); close('kid')\"]))", "self": "close(await prompt(int, 'again', craft=['await asyncio.sleep(0.4); close(2)']))",
  "nothing": "await asyncio.Event().wait()", "cleanup": "try: await asyncio.Event().wait()\nfinally: await asyncio.Event().wait()", "queue": "box = asyncio.Queue()\nasync def give(): await asyncio.sleep(0.6); box.put_nowait(1)\nt = asyncio.create_task(give())\nawait box.get(); close(1)",
  "left": "a = bash('sleep 0.9'); close(1)", "HANG reply": "print('hang')", "LIMIT reply": "print('limit')", "REFUSE reply": "print('refuse')", "raises": "raise ValueError('mine')",
  "stopped": "a = bash('sleep 60')\nawait asyncio.sleep(0.2)\nstop(a.id); close(1)", "keeper": "await bash('sleep 1.5', ok=(0, 1)); close(1)",
}

def state(db):
  """What the store holds at one moment: the last row, what each request waits on, and each open act with its words, its state and its moment."""
  db.execute("begin")
  try:
    head = db.execute("select coalesce(max(n), 0) from log").fetchone()[0]
    waits = {mind: json.loads(said) for mind, said in db.execute("select mind, said from waits")}
    acts = {(mind, name): (json.loads(said), state, at) for mind, name, said, state, at in db.execute("select act.mind, act.name, fact.said, act.state, fact.at from act join fact on fact.mind = act.mind and fact.row = act.row")}
  finally: db.execute("rollback")
  return head, waits, acts

def runs(job):
  """Whether somebody still brings a job to its end: its end stands, or its keeper or a process of it lives. The daemon needs a moment to begin."""
  if not job.exists() or (job / "end").exists(): return True
  for name in ("lock", "alive"):
    try:
      with open(job / name, "r+") as lock: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: return True
    except FileNotFoundError: pass
  return False

class Judge:
  def __init__(self, jobs): self.jobs, self.faults, self.seen, self.dead, self.old = jobs, collections.Counter(), collections.Counter(), {}, {}

  def law(self, holds, name, *seen):
    if not holds: self.faults[f"{name}: {' '.join(map(str, seen))[:400]}"] += 1

  def look(self, head, waits, acts, up, now=None):
    """Judge one moment. up says since when a daemon serves the session, or nothing while none does."""
    now = now or time.time()
    self.seen["moments"] += 1
    for mind, open_ in waits.items():
      for id, names in open_.items():
        self.law(names, "named", mind, id, "waits on nothing")
        for name in names: self.law(name == "clock" or (mind, name) in acts, "named", mind, id, "names", name, "and that is over")
        self.seen[f"a request that waits on {'a timer' if names == ['clock'] else ' and '.join(sorted({n.rstrip('0123456789') for n in names}))}"] += 1
    for (mind, name), (said, how, at) in acts.items():
      kind, words, who, key = said[0], said[2:], "the daemon", f"{mind}.{name}"
      self.law(0 < at <= now + 1, "since", key, "began at", at)
      if kind in ("bash", "reply"):
        who = "a keeper"
        if runs(self.jobs / key) or not up: self.dead.pop(key, None)
        elif now - max(self.dead.setdefault(key, now), up) > 2: self.law(False, "who", key, words[0][:60], "is open, and nothing brings it to its end")
      elif kind == "prompt" and words[0][:1] == "@": who = "a person"
      elif kind == "prompt":
        who, id = "a mind", name if words[0] == mind else key
        held = id in waits.get(words[0], {})
        if held or not up: self.old.pop(key, None)
        elif now - max(self.old.setdefault(key, now), up) > QUICK: self.law(False, "who", key, "asks", words[0], "which does not hold it")
      elif up and now - max(at, up) > QUICK: self.law(False, "who", key, "is open for", round(now - at, 1), "s, and nobody moves it")
      self.seen[f"moved by {who}"] += 1

class Reader:
  """A client that reads along at the door, through each kill."""
  def __init__(self, play):
    self.play, self.waits, self.halted, self.over, self.n = play, {}, [], False, 0
    threading.Thread(target=self.live, daemon=True).start()

  def live(self):
    while not self.over:
      door, rest = socket.socket(socket.AF_UNIX), b""
      try:
        door.connect(str(self.play.place / "door")); door.settimeout(0.5)
        door.sendall(json.dumps({"who": "eve", "facts": 0, "last": 0}).encode() + b"\n")
        while not self.over:
          try: got = door.recv(1 << 20)
          except socket.timeout: continue
          if not got: break
          *lines, rest = (rest + got).split(b"\n")
          for line in map(json.loads, lines):
            self.waits.update(line.get("waits", {})); self.halted = line.get("halted", self.halted); self.n = line.get("fact", {}).get("n", self.n)
      except OSError: time.sleep(0.01)
      finally: door.close()

def clients(s, judge):
  """What a person starts at the door or in a terminal is answered, whatever becomes of it."""
  try: got = s.send({"key": "unknown", "typo": "value"}, {"key": "known", "to": "", "stop": "nothing"}, most=30)
  except Broken as why: got = [{"why": str(why)}]
  judge.law(any(one.get("refused") == "unknown" for one in got), "answered", "a request that nobody knows gets", got)
  asks = subprocess.Popen([FURB, "ask", "HANG in a terminal"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  try:
    [(row,)] = s.until("the prompt of furb ask", 30, lambda: s.rows("select row from fact where kind = 'prompt' and said like '%HANG in a terminal%'"))
    s.send({"key": "stops the ask", "to": "", "stop": f"prompt{row}"})
    out = asks.communicate(timeout=60)[0]
    judge.law(asks.returncode != 0 and out.strip(), "answered", "furb ask exits", asks.returncode, "with", repr(out[-200:]), "after its prompt was stopped")
  except subprocess.TimeoutExpired: judge.law(False, "answered", "furb ask still waits 60 s after its prompt was stopped")
  finally: asks.kill(); asks.wait()

def play(seconds, seed):
  chance, met = random.Random(seed), collections.Counter()
  s = Play("silent")
  script = s.folder / "h/kits/scripted/script.py"
  script.write_text(f"#!{sys.executable}\n{SCRIPT}")
  judge, reader, up, over = Judge(s.place / "jobs"), Reader(s), [time.time()], []
  def watch():
    db = sqlite3.connect(f"file:{s.place / 'log'}?mode=ro", uri=True, timeout=10, isolation_level=None)
    while not over:
      serving = up[0]
      seen = state(db)
      if serving == up[0]: judge.look(*seen, serving)
      time.sleep(0.003)
    db.close()
  watcher = threading.Thread(target=watch); watcher.start()
  try:
    end, n, names, hung = time.monotonic() + seconds, 0, [], []
    while time.monotonic() < end or n < 2 * len(WORK):
      kind = [*WORK][n] if n < len(WORK) else chance.choice([*WORK])
      n += 1; met[kind] += 1
      [got] = s.send({"key": f"k{n}", "to": "", "prompt": f"{kind} of {n}", "shape": "typing.Any", "craft": [WORK[kind]]})
      if "kept" not in got: judge.law(False, "told", "a request is refused:", got); break
      names.append(f"prompt{got['row']}")
      if kind == "HANG reply": hung.append(names[-1])
      elif hung or chance.random() < 0.1: s.send({"key": f"s{n}", "to": "", "stop": hung.pop() if hung else chance.choice(names)}); met["a stop"] += 1
      if kind == "keeper":
        time.sleep(0.2)
        for claim in (s.place / "jobs").glob("main.bash*/claim"):
          if (claim.parent / "end").exists(): continue
          try: os.kill(struct.unpack("<II", claim.read_bytes())[0], signal.SIGKILL); met["a keeper dies"] += 1
          except (ProcessLookupError, struct.error): pass
      time.sleep(chance.uniform(0, 0.25))
      if n % 6 == 0:
        up[0] = 0; s.end(); s.begin_again(); up[0] = time.time(); met["a kill"] += 1
    clients(s, judge)
    limit = time.monotonic() + 90
    while time.monotonic() < limit:  # a person answers what he is asked and stops what hangs, and then all must end
      waits, acts = state(sqlite3.connect(f"file:{s.place / 'log'}?mode=ro", uri=True, timeout=10, isolation_level=None))[1:]
      for (mind, name), (said, *_) in acts.items():
        if said[0] == "prompt" and said[2][0] == "@": s.send({"key": f"a {mind} {name}", "to": mind, "answer": name, "value": 3 if said[3] == "int" else "this"}, who="ada"); met["an answer"] += 1
      for id in [id for id in waits.get("main", {}) if any(said[0] == "reply" and said[1] == id and time.time() - at > 3 for said, _, at in acts.values())]: s.send({"key": f"e {id}", "to": "", "stop": id})
      if not acts and not any(waits.values()): break
      time.sleep(0.3)
    else: judge.law(False, "end", "after 90 s these still wait:", waits, [*acts])
    time.sleep(1)
    waits = state(sqlite3.connect(f"file:{s.place / 'log'}?mode=ro", uri=True, isolation_level=None))[1]
    judge.law(reader.waits == waits, "told", "the client was told", reader.waits, "and the store holds", waits)
    judge.law(not reader.halted, "end", "a mind cannot go on:", reader.halted)
  finally:
    over.append(True); reader.over = True; watcher.join()
    s.daemon.kill(); s.daemon.wait()
  if not judge.faults: shutil.rmtree(s.folder, ignore_errors=True)
  return judge, met, s.folder

def control(folder):
  """Each fault in a moment that is made by hand."""
  job = folder / "main.bash9"; job.mkdir(parents=True)
  for name in ("lock", "alive", "claim"): (job / name).touch()
  bash, now = (["bash", "prompt1", "sleep 9", "", 600, "."], None, time.time()), time.time()
  cases = {
    "a request that names nothing": ({"main": {"prompt1": []}}, {}),
    "one that names what is over": ({"main": {"prompt1": ["bash7"]}}, {}),
    "a command that nobody keeps": ({"main": {"prompt1": ["bash9"]}}, {("main", "bash9"): bash}),
    "a request to a mind that lost it": ({"main": {"prompt1": ["prompt3"]}}, {("main", "prompt3"): (["prompt", "prompt1", "kid", "str", "deep", []], None, now)}),
    "an act that nobody ends": ({"main": {"prompt1": ["read4"]}}, {("main", "read4"): (["read", "prompt1", "a", "."], None, now)}),
  }
  unseen = []
  for name, (waits, acts) in cases.items():
    judge = Judge(folder)
    for later in 0, 1, 6, 9: judge.look(1, waits, acts, now, now + later)
    if not judge.faults: unseen.append(name)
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
  lacks = [kind for kind in [*WORK, "a kill", "a stop", "an answer", "a keeper dies"] if not met[kind]]
  faults += [f"never met: {lacks}"] * bool(lacks)
  print(f"seed {seed}: {sum(met[kind] for kind in WORK)} requests of {len(WORK)} kinds, {met['a kill']} kills. {dict(judge.seen.most_common(14))}")
  print(*[f"FAULT {one}" for one in faults] or [f"at {judge.seen['moments']} moments each open request names what it waits on and who moves it, and the control is seen"], sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
