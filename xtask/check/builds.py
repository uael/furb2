"""builds: does a session go on while newer builds of furb take it over, and does the build before come back when a newer one cannot open it?

Each build is a folder of its own with the program and its texts, and a link names the newest one, as an install does. A command, a program
that waits and a reply are under way at each take-over. `history` also plays, at each run, a build
that cuts the command, the reply or the program as it takes over: each must be found.
A build that is a script around the real program is known to its session by the real one once that took over, so no later build at the link is seen: play it last.

  python3 xtask/check/builds.py [CASE...]    each case, or some: history, moves, soon, worse, cut, late, crash, hand, reaped, ticks"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.builds]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# ///
import concurrent.futures, json, os, shutil, socket, subprocess, sys, threading, time
sys.dont_write_bytecode = True
import kills
from changes import to_inbox

WORK = r'''if asking.get().id != "room":
  slow, x = bash("i=0; until [ -e enough ]; do i=$((i+1)); echo s$i >> slow.txt; sleep 0.1; done"), 41
  print("the next program waits for it")
else: say("heard")
---
if asking.get().id != "room":
  await asyncio.sleep(4)
  x += 1
  await slow
  answer(str(x))
else: say("heard")'''

SOON = 10  # seconds until an open session runs a newer build and answers

class Builds(kills.Session):
  def __init__(self, name):
    super().__init__(kills.TMP / f"furb-builds/{os.getpid()}-{name}", 1)
    shutil.rmtree(self.folder / "root"); del self.env["FURB_ROOT"]
    self.n, self.shut, self.halted, self.program = 0, 0, False, str(self.folder / "app/furb")
    script, self.hold = self.folder / "h/kits/scripted/script.py", self.folder / "held"
    before, after = script.read_text().split("\nfor i, piece in ")
    script.write_text(f"{before}\nwhile (here.parents[3] / 'held').exists(): time.sleep(0.01)\nfor i, piece in {after}")
    (self.folder / "h/kits/scripted/words").write_text(WORK)
    self.put()

  def put(self, spoil=None, same=False):
    """A newer build comes: its folder, and then the link that names it. With `same` its program is the first one, as after a landing that changed no Rust."""
    self.n += 1; app = self.folder / f"app{self.n}"; app.mkdir()
    for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "kits": shutil.copytree(kills.ROOT / part, app / part)
    kills.clone(app / "furb", 1 if same else self.n)
    if spoil: spoil(app)
    link = self.folder / "app.new"; link.symlink_to(app.name); link.replace(self.folder / "app")
    return kills.build(self.folder / "app/furb")

  def runs(self, id, most=60): self.until(f"build {id} at work", most, lambda: self.note().get("good") == id)
  def args(self): return subprocess.run(["ps", "-o", "args=", "-p", str(self.daemon.pid)], capture_output=True, text=True).stdout
  def refused(self): return [json.loads(x)[4] for x, in self.rows("select said from entry where kind = 'message' and said like '%cannot open this session%'")]
  def left(self): return [p.name for p in self.place.iterdir() if p.name == ".take"]
  def slow(self): return (self.work / "slow.txt").read_text().split() if (self.work / "slow.txt").exists() else []
  def answers(self, key):
    """Say a message, which wakes the main agent, and wait for the end of its reply."""
    self.until("door", 60, lambda: to_inbox(self, "ada", {"key": key, "say": key}))
    [(row,)] = self.until("message", 30, lambda: self.rows(f"select row from log where key like '% {key}' and undone is null"))
    self.until("reply to it", 30, lambda: self.rows(f"select 1 from entry where kind = 'done' and said like '[\"done\", \"reply%' and row > {row}") or self.rows(f"select 1 from entry where kind = 'done' and said like '[\"done\",\"reply%' and row > {row}"))

def watched(s, over):
  """A window that looks on, and connects again whenever its link ends. `s.shut` is how long the door was shut at most. While nobody looks on
  and nothing runs, a session looks for a newer build once a minute."""
  gone = None
  while not over.is_set():
    with socket.socket(socket.AF_UNIX) as link:
      try: link.connect(str(s.place / "socket"))
      except OSError: time.sleep(0.002); continue
      if gone: s.shut = max(s.shut, time.monotonic() - gone)
      link.settimeout(0.2)
      try:
        link.sendall(b'{"who": "eve"}\n{"entries": {}, "last": 1}\n')
        while not over.is_set():
          try:
            if not (got := link.recv(1 << 16)): break
            s.halted |= b'"halted":[[' in got
          except (TimeoutError, socket.timeout): pass  # two kinds before Python 3.10: as one of them it ended the link, and that looked like a door that was shut
      except OSError: pass
      gone = time.monotonic()

NEWER = {"/kernel": "crates/furb-agent/interpreter/kernel.py", "": "crates/furb-agent/text/engine.py", "memory": "kits/memory/agent.py"}
def newer(app):
  """A build changes most of what it brings, so each take-over gives the open agent another kernel, engine and kit too."""
  for path in NEWER.values():
    with open(app / path, "a") as text: text.write(f"\n# {app.name}\n")

# The kernels and engines that the open agent took, and the texts of the kit memory. A kit comes again for a new folder too, with the text of before.
TOOK = """select (select count(*) from entry where kind = 'furb' and undone is null), (select count(distinct json_extract(said, '$[2]')) from entry
  where kind = 'kit' and undone is null and json_extract(said, '$[1]') = 'memory' and said like '%# app%')"""

def planted(kind, place):
  """What a build does that cuts one thing as it takes over. It kills the process group of each command or reply that runs, or takes from the program what it held."""
  def spoil(app):
    newer(app)
    if kind == "program":
      with open(app / "crates/furb-agent/text/engine.py", "a") as text: text.write('\nnames["x"] = 0\n')
      return
    (app / "furb").rename(app / "real")
    (app / "furb").write_text(f"""#!/bin/sh
[ "$1" = serve ] && for one in "{place}"/main/jobs/{kind}*; do [ -e "$one/end" ] || kill -9 -$(od -An -tu4 -j4 -N4 "$one/claim" | tr -d ' '); done
exec "${{0%/*}}/real" "$@"
""")
    (app / "furb").chmod(0o755); os.utime(app / "furb", (1, 1))
  return spoil

CUTS = {"bash": "the command was cut", "reply": "a reply was cut", "program": "the answer is"}  # what a planted build cuts, and the law that must see it

def history(s, wrong, plant=""):
  s.start()
  s.until("door", 120, lambda: to_inbox(s, "check", {"key": "task", "ask": "work", "answer_type": "str"}))
  s.until("command", 60, lambda: len(s.slow()) > 2)
  ended = lambda name: [json.loads(said) for said, in s.rows(f"select said from entry where kind = 'done' and json_extract(said, '$[1]') = '{name}'")]
  [(slow,)] = s.rows("select call.name from call join entry on entry.row = call.row where entry.kind = 'bash' and entry.said like '%slow.txt%'")
  s.until("program that waits", 60, lambda: len(s.rows("select 1 from entry where kind = 'done' and json_extract(said, '$[1]') like 'reply%'")) > 1)
  pid, s.shut = s.daemon.pid, 0
  for n in range(3):
    s.hold.touch()  # so the reply to this message ends after the take-over, however long that takes
    s.until("door", 30, lambda: to_inbox(s, "ada", {"key": f"m{n}", "say": f"message {n}"}))
    [(row,)] = s.until("message", 30, lambda: s.rows(f"select row from log where key like '% m{n}' and undone is null"))
    [(reply,)] = s.until("reply under way", 30, lambda: s.rows(f"select name from call where name like 'reply%' and row > {row}"))
    id = s.put(planted(plant, s.place) if plant and n == 2 else newer)
    s.runs(kills.build(real) if (real := s.folder / "app/real").exists() else id)
    s.hold.unlink()
    [said] = s.until("end of the reply", 30, lambda: ended(reply))
    if said[3] is not None or "heard" not in json.dumps(said[2]): wrong.append(f"a reply was cut: {json.dumps(said):.300}")
  runs = lambda: [path for kit, path in NEWER.items() if s.held()[kit]["now"] != (s.folder / "app" / path).read_text()]
  s.until("texts of the newest build in the session", 120, lambda: not runs())
  (s.work / "enough").touch()  # the end of the command wakes the agent, which takes the newest texts before it hears anything
  [said] = s.until("end of the command", 60, lambda: ended(slow))
  if said[3] is not None or said[2][0] != 0: return wrong.append(f"the command was cut: {json.dumps(said):.300}")
  s.until("three kernels, engines and kits in the open agent", 60, lambda: s.rows(TOOK) == [(6, 3)])
  print(f"three builds took over, and the door was shut for {s.shut * 1000:.0f} ms at most")
  answers = s.until("answered", 60, s.given)
  if [json.loads(said)[3] for said, in answers] != ["42"]: wrong.append(f"the answer is {answers}")
  if s.slow() != [f"s{i}" for i in range(1, len(s.slow()) + 1)]: wrong.append(f"the command wrote {s.slow()}")
  s.until("end of each call", 30, lambda: s.rows("select 1 where not exists (select 1 from call)"))
  if cut := s.rows("select said, undone from entry where undone is not null"): wrong.append(f"steps were cut: {cut[:2]}")
  if bad := s.rows("select said from entry where kind = 'done' and json_extract(said, '$[3]') is not null"): wrong.append(f"calls failed: {bad[:2]}")
  if (said := s.rows("select count(*) from entry where kind = 'message' and said like '%message%'")) != [(3,)]: wrong.append(f"the messages stand {said} times")
  if s.daemon.poll() is not None or s.daemon.pid != pid: wrong.append("the daemon is another process")
  if s.refused(): wrong.append(f"a good build was refused: {s.refused()}")

def moves(s, wrong):
  """Each landing that changed texts alone made every session open a copy of itself and begin again, half a minute for a large one."""
  s.start(); s.answers("first")
  good = s.until("build at work", 60, lambda: s.note().get("good")); s.shut = 0
  if s.put(newer, same=True) != good: wrong.append("the program has another name, so this proves nothing")
  app, was = s.folder / "app2", s.folder / "app1"
  s.until("the texts of the other folder", 60, lambda: all(s.held()[kit]["now"] == (app / path).read_text() for kit, path in NEWER.items()))
  if s.shut: wrong.append(f"the door was shut for {s.shut * 1000:.0f} ms, so the session began again")
  if (note := s.note())["good"] != good or note["root"] != str(app.resolve()): wrong.append(f"the session notes {note}")
  s.answers("second"); s.end(); shutil.rmtree(was)
  s.start(); s.answers("last")

def soon(s, wrong):
  """An open session went on with the build from before long after a newer one stood there."""
  s.start(); s.answers("first"); s.until("build at work", 60, lambda: s.note().get("good"))
  took = []
  for n in range(3):  # the best of three, since another program can hold up one take-over
    id, began = s.put(), time.monotonic()
    s.runs(id); told = s.note().get("took"); ran = time.monotonic() - began
    if not told or not 0 < told <= ran: wrong.append(f"the session says that the newer build had it after {told} seconds, and it was at work after {ran:.1f}")
    s.answers(f"after {n}"); took.append(round(time.monotonic() - began, 1))
  print(f"soon: a newer build ran and had answered after {took} seconds")
  if min(took) > SOON: wrong.append(f"the newer builds had answered after {took} seconds, and {SOON} are allowed")

def starved(s, wrong):
  """A build that came while the one before it was tried threw that trial away, so with a landing each five minutes a large session kept the old build for hours."""
  s.start(); s.answers("first"); s.runs(kills.build(s.folder / "app/furb"))
  kernel = NEWER["/kernel"]
  def holds(app): (app / kernel).rename(app / "whole.py"); os.mkfifo(app / kernel)  # who reads it waits, as in a trial that takes long
  def tried(app):
    try: return os.open(app / kernel, os.O_WRONLY | os.O_NONBLOCK)
    except OSError: return None  # nobody reads it yet
  def lets(app, pipe):
    whole = (app / "whole.py").read_bytes()
    (app / "whole.py").replace(app / kernel); os.set_blocking(pipe, True)
    with os.fdopen(pipe, "wb") as out: out.write(whole)
  second = s.put(holds); before = s.folder / f"app{s.n}"
  pipe = s.until("trial of the second build", 60, lambda: tried(before))
  third = s.put(holds); after = s.folder / f"app{s.n}"
  lets(before, pipe)
  pipe = s.until("trial of the third build", 60, lambda: tried(after))
  s.until("the second build at work while the third is tried", 60, lambda: s.note().get("good") == second)
  s.answers("on the second"); lets(after, pipe)
  s.runs(third); s.answers("on the third")
  if s.refused(): wrong.append(f"a good build was refused: {s.refused()}")

def worse(s, wrong):
  s.start(); s.answers("first"); s.runs(kills.build(s.folder / "app/furb"))
  def dead(app): (app / "furb").unlink(); (app / "furb").write_text("#!/bin/sh\necho planted >&2; exit 3\n"); (app / "furb").chmod(0o755); os.utime(app / "furb", (1, 1))
  def deaf(app): (app / "crates/furb-agent/interpreter").mkdir(exist_ok=True); [(app / "crates/furb-agent/interpreter" / name).write_bytes(b"no interpreter") for name in ("interpreter.wasm", "library.json")]
  for name, spoil, part in ("dead", dead, "planted"), ("deaf", deaf, "interpreter"):
    good, id = s.note()["good"], s.put(spoil)
    s.until(f"refusal of the {name} build", 60, lambda: s.note()["bad"] == id and s.note()["why"])
    s.until("word of it", 10, lambda: s.refused() and part in s.refused()[-1])
    s.answers(f"after {name}")
    if s.note()["good"] != good: wrong.append(f"the {name} build took the session")
  if len(s.refused()) != 2: wrong.append(f"told {s.refused()}")
  s.end(); s.start(); s.answers("after a start")
  if " back " not in s.args(): wrong.append(f"the build before did not come back: {s.args()}")
  if len(s.refused()) != 2: wrong.append(f"after a start it was told again: {s.refused()}")
  s.runs(s.put()); s.answers("on the good build")
  if " back " in s.args(): wrong.append(f"the good build did not take over: {s.args()}")
  s.end(); s.put(deaf); s.start(); s.answers("with nobody before it")
  s.until("refusal of a build that came while furb was off", 60, lambda: len(s.refused()) == 3)
  if " back " not in s.args(): wrong.append(f"a build that fails at a start: {s.args()} {s.refused()}")
  if left := s.left(): wrong.append(f"a build that was tried left {left}")

def cut(s, wrong):
  """The daemon is killed while a build is tried that takes its time to end. The next start leaves nothing of it, also later."""
  def slow(app): (app / "furb").unlink(); (app / "furb").write_text("#!/bin/sh\ntrap '' TERM\nwhile :; do sleep 0.1; done\n"); (app / "furb").chmod(0o755); os.utime(app / "furb", (1, 1))
  s.start(); s.answers("first"); s.runs(kills.build(s.folder / "app/furb")); s.put(slow)
  s.until("build that is tried", 60, lambda: (s.place / ".take/alive").exists()); time.sleep(0.3); s.end()
  good = s.put(); s.start(); s.runs(good); s.answers("second")
  time.sleep(3)  # a command that hears no TERM is killed after two seconds
  if left := s.left(): wrong.append(f"a build that was tried and cut left {left}")

def late(s, wrong):
  """At a load of 81 the trial of a newer build was cut after 300 seconds, though it went on, and people read that it ended with code 143."""
  def slow(app):
    """Its trial never ends. It makes its limit a second, which who takes the job over from its supervisor reads."""
    (app / "furb").rename(app / "real"); (app / "furb").write_text("""#!/bin/sh
if [ "$1" = take ]; then
  cp "$2/job.json" "${0%/*}/asked"; echo 'note: 1 of 3 agents were open' >&2
  sed 's/"timeout":[0-9.]*/"timeout":1/' "$2/job.json" > "$2/job.new" && mv "$2/job.new" "$2/job.json"
  kill -9 $PPID; exec sleep 600
fi
exec "${0%/*}/real" "$@"
"""); (app / "furb").chmod(0o755); os.utime(app / "furb", (1, 1))
  s.start(); s.answers("first"); s.runs(kills.build(s.folder / "app/furb"))
  for kid in ("one", "two"): s.until("door", 30, lambda: to_inbox(s, "check", {"key": kid, "to": kid, "begin": {"model": "", "given": {}}}))
  s.until("two more agents", 60, lambda: all((s.place / kid / "log").exists() for kid in ("one", "two")))
  id = s.put(slow)
  s.until("refusal of a build whose trial never ends", 120, lambda: s.note()["bad"] == id and s.note()["why"])
  told = s.until("word of it", 10, s.refused)[-1]
  if (most := json.loads((s.folder / f"app{s.n}/asked").read_text())["timeout"]) < 3 * 300: wrong.append(f"three agents have {most} seconds together, so a large session has too few")
  if not all(part in told for part in ("1 of 3 agents were open", "Nothing is lost")) or "code 143" in told: wrong.append(f"people read {told}")
  s.answers("second")

def crash(s, wrong):
  """A build that opens the copy and then ends each time that it gets the session."""
  def dies(app): (app / "furb").rename(app / "real"); (app / "furb").write_text('#!/bin/sh\n[ "$1" = serve ] && echo planted >&2 && exit 3\nexec "${0%/*}/real" "$@"\n'); (app / "furb").chmod(0o755); os.utime(app / "furb", (1, 1))
  s.start(); s.answers("first"); good = kills.build(s.folder / "app/furb"); s.runs(good)
  id = s.put(dies)
  for n in range(1, 6):
    if n > 1: s.start(["back", str(s.folder / "app/furb"), s.note()["root"]])  # as that build does when nobody gave it the session
    s.daemon.wait(60)
    if (got := (s.note()["bad"], s.note()["starts"], s.note()["good"])) != (id, n, good): wrong.append(f"after {n} ends the note is {got}")
  s.start(["back", str(s.folder / "app/furb"), s.note()["root"]]); s.answers("after five ends")
  s.until("word of it", 60, lambda: "5 times" in str(s.refused()))
  if " back " not in s.args() or s.note()["good"] != good: wrong.append(f"the build before did not come back: {s.args()} {s.note()}")
  s.runs(s.put())

def hand(s, wrong):
  """The lock is free for a moment while a daemon becomes another build, and on a busy machine for many seconds: a window or a program of a kit began the build of
  before then, and the session got no newer one. Whoever finds it so starts no other daemon. When none lives, a window does."""
  s.start(); s.answers("first"); s.runs(kills.build(s.folder / "app/furb"))
  def holders(): return [int(pid) for pid in subprocess.run(["lsof", "-t", s.place / "lock"], capture_output=True, text=True).stdout.split()]
  def opens(meanwhile):
    """Open a window, and give who serves it then and how long that took."""
    link = subprocess.Popen([s.program, "socket"], env=s.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    link.stdin.write(json.dumps({"open": str(s.work)}).encode() + b"\n"); link.stdin.flush()
    time.sleep(1)
    meanwhile()
    began, said = time.monotonic(), link.stdout.readline()
    serves = holders()
    link.kill(); link.communicate()
    if b"opened" not in said: wrong.append(f"the window got {said}")
    return serves, time.monotonic() - began
  s.end(); serves, took = opens(lambda: None)
  print(f"a window started a daemon by itself {1 + took:.1f} s after the one before was gone for good")
  for other in serves: os.kill(other, 9)
  late = time.monotonic() + 60
  while holders(): assert time.monotonic() < late, "a daemon outlives its KILL"; time.sleep(0.02)  # it takes a word until it is gone, and Linux then resets that link
  s.start(); s.answers("last"); s.end()
  # On the way back the build before takes five seconds here until it has the lock.
  before, real, begun = s.place / "furb.build", s.place / "furb.real", s.place / "furb.begun"
  s.put(lambda app: [(app / "crates/furb-agent/interpreter" / one.name).write_bytes(b"no interpreter") for one in (app / "crates/furb-agent/interpreter").iterdir() if one.suffix in (".wasm", ".json")])
  before.rename(real); before.write_text(f'#!/bin/sh\ncase $1 in serve|back) echo $$ >> "{begun}"; sleep 5;; esac\nexec "{real}" "$@"\n'); before.chmod(0o755)
  s.start(); s.until("way back", 20, begun.exists)
  serves, came = opens(lambda: None)[0], begun.read_text().split()
  if (serves, came) != ([s.daemon.pid], [str(s.daemon.pid)]): wrong.append(f"a window started {came[1:]} while the daemon {s.daemon.pid} went back to the build before, and {serves} serve")
  s.answers("back"); real.replace(before)
  # On the way to a newer build that one takes six seconds, with a window and the furb that a kit starts beside it. The script has the size and the time of
  # the real program, so both are one build to the session.
  begun.unlink()
  def late(app):
    one, real = app / "furb", app / "real"
    one.rename(real); one.write_text(f'''#!/bin/sh
[ "$1" = serve ] && {{ echo $$ >> "{begun}"; sleep 6; }}
exec "${{0%/*}}/real" "$@"
'''); os.truncate(one, real.stat().st_size); one.chmod(0o755); os.utime(one, ns=(real.stat().st_mtime_ns,) * 2)
  id = s.put(late); s.until("newer build", 60, begun.exists)
  other = subprocess.Popen([str(s.place / ".build/furb"), "serve", str(s.work)], env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  def ends():
    try: other.wait(20)
    except subprocess.TimeoutExpired: wrong.append("the furb that a kit started serves the session"); other.kill(); other.wait()
  serves, came = opens(ends)[0], begun.read_text().split()
  if (serves, came) != ([s.daemon.pid], [str(s.daemon.pid)]): wrong.append(f"a window started {came[1:]} while the daemon {s.daemon.pid} became a newer build, and {serves} serve")
  s.runs(id); s.answers("newer")

def reaped(s, wrong):
  """Each take-over left the supervisors of what ran as dead children that nobody asks for, 550 in three hours, and a person has room for 6,000 processes."""
  def dead(): return subprocess.run(f"ps -axo ppid=,stat=,pid= | awk '$1 == {s.daemon.pid} && $2 ~ /Z/'", shell=True, capture_output=True, text=True).stdout.split("\n")[:-1]
  s.start(); s.runs(kills.build(s.folder / "app/furb"))
  s.until("door", 60, lambda: to_inbox(s, "check", {"key": "many", "ask": "many", "answer_type": "int", "first_programs": ["answer(len(await asyncio.gather(*[bash('echo $$ >> begun; exec sleep 600') for _ in range(100)], return_exceptions=True)))"]}))
  begun = s.work / "begun"
  s.until("100 commands at work", 120, lambda: begun.exists() and begun.read_text().count("\n") == 100)
  s.runs(s.put())
  for pid in begun.read_text().split(): os.kill(int(pid), 9)
  s.until("end of each", 120, s.given)
  try: s.until("end of each dead child", 20, lambda: not dead())
  except TimeoutError: wrong.append(f"{len(dead())} dead children stay after 100 commands and one take-over")

def ticks(s, wrong):
  """An agent with a next step for ever used up the turns of a trial, so a build passed that had never opened the agents after it."""
  (s.folder / "h/kits/scripted/words").write_text("if me.name == 'zz':\n  while True: await asyncio.sleep(0.0001)\nelse: answer('1')")
  s.start(); names = ["a1", "a2", "a3", "zz"]
  s.until("door", 120, lambda: to_inbox(s, "check", {"key": "first", "to": "main", "say": "hi"}))
  for name in names: to_inbox(s, "check", {"key": name, "to": name, "begin": {"model": "", "given": {}}})
  s.until("birth of each", 60, lambda: all((s.place / name / "log").exists() and s.rows("select 1 from log", name) for name in names))
  to_inbox(s, "check", {"key": "tick", "to": "zz", "ask": "tick", "answer_type": "str"})
  s.until("agent that ticks", 60, lambda: s.rows("select count(*) from log where kind = 'tick'", "zz")[0][0] > 20)
  s.end(); s.put(newer)
  got = subprocess.run([str(s.folder / "app/furb"), "take", str(s.folder / "tried"), "serve", str(s.work)], env=s.env, cwd=s.work, capture_output=True, text=True, timeout=120)
  s.start()
  opened = [line for line in got.stderr.splitlines() if "agents were open" in line]
  if got.returncode or opened[-1:] != ["note: 4 of 5 agents were open"]: wrong.append(f"the trial ended with {got.returncode} at {opened[-1:]}, as the last of 5 begins to open: {got.stdout[-300:]} {got.stderr[-600:]}")

def run(case, *plant):
  wrong, s, over = [], Builds(*plant or [case.__name__]), threading.Event()
  window = threading.Thread(target=watched, args=(s, over)); window.start()
  try: case(s, wrong, *plant)
  except Exception as why: wrong.append(f"{type(why).__name__}: {why}")
  over.set(); window.join()
  s.end()
  wrong += s.wrong
  if plant and not any(w.startswith(CUTS[plant[0]]) for w in wrong): wrong = [f"THE CONTROL IS NOT SEEN: a build that cuts a {plant[0]} gives {wrong or 'no fault'}"]
  elif plant: print(f"a build that cuts a {plant[0]}: {wrong[0]:.160}"); wrong = []
  if not wrong: shutil.rmtree(s.folder, ignore_errors=True)
  return [f"{case.__name__}: {w}" for w in wrong]

if __name__ == "__main__":
  cases = {f.__name__: f for f in (history, moves, soon, starved, worse, cut, late, crash, hand, reaped, ticks)}
  if unknown := set(sys.argv[1:]) - cases.keys(): sys.exit(f"no case {sorted(unknown)}: the cases are {[*cases]}")
  picked = [cases[name] for name in sys.argv[1:] or cases]
  plays = [(case,) for case in picked] + [(history, plant) for plant in CUTS if history in picked]
  with concurrent.futures.ThreadPoolExecutor(len(plays)) as pool: wrong = [w for some in pool.map(lambda play: run(*play), plays) for w in some]
  print("\n".join(w[:1500] for w in wrong) or f"{len(picked)} cases hold" + f", and the control is seen: each of {len(plays) - len(picked)} builds that cut something is found" * (history in picked))
  sys.exit(bool(wrong))
