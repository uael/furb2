"""builds: does a session go on while newer builds of furb take it over, and does the one before come back, whole, when a newer one fails?

Each build is a folder of its own with the program and its texts, and a link names the newest one, as an install does. A command, a program
that waits and a reply are under way at each take-over. `history` also plays, at each run, a build
that cuts the command, the reply or the program as it takes over: each must be found.
A build that is a script around the real program is known to its session by the real one once that took over, so no later build at the link is seen: play it last.

  python3 xtask/check/builds.py [CASE...]    each case, or some, by the names of the functions at the end of this file"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.builds]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# ///
import concurrent.futures, contextlib, json, os, shutil, socket, subprocess, sys, threading, time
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
STARTS = 3  # and so many times a start of that session on a machine that is full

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

  def runs(self, id, most=60): self.until(f"build {id} at work", most, lambda: (note := self.note()).get("good") == id and note["opened"])
  def refused(self): return [json.loads(x)[4] for x, in self.rows("select said from entry where kind = 'message' and said like '%cannot serve this session%'")]
  def bad(self):
    """The folder of the build that the session left, and why."""
    left = self.note().get("left") or {"furb": {"root": ""}, "why": ""}
    return left["why"] and left["furb"]["root"], left["why"]
  def folder_of(self, n): return str((self.folder / f"app{n}").resolve())
  def slow(self): return (self.work / "slow.txt").read_text().split() if (self.work / "slow.txt").exists() else []
  def says(self, key, text, who="ada"):
    """Say a message and give its row. As a window does, it says it once more until the log holds it, since a daemon that goes to another build forgets what it had only read."""
    def heard():
      with contextlib.suppress(OSError): to_inbox(self, who, {"key": key, "say": text})
      for _ in range(40):
        if got := self.rows(f"select row from entry where key like '% {key}' or undone is not null and said like '%{text}%'"): return got
        time.sleep(0.05)
    return self.until("message", 60, heard)[0][0]
  def answers(self, key):
    """Say a message, which wakes the main agent, and wait for the end of its reply."""
    row = self.says(key, key)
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
    row = s.says(f"m{n}", f"message {n}")
    [(reply,)] = s.until("reply under way", 30, lambda: s.rows(f"select name from call where name like 'reply%' and row > {row}"))
    id = s.put(planted(plant, s.place) if plant and n == 2 else newer)
    s.runs(kills.build(real) if (real := s.folder / "app/real").exists() else id)
    s.hold.unlink()
    [said] = s.until("end of the reply", 30, lambda: ended(reply))
    if said[3] is not None or "heard" not in json.dumps(said[2]): wrong.append(f"a reply was cut: {json.dumps(said):.300}")
  runs = lambda: [path for kit, path in NEWER.items() if s.held()[kit] != (s.folder / "app" / path).read_text()]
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
  s.until("the other folder", 60, lambda: s.note()["root"] == str(app.resolve()))
  def taken():
    """An agent at rest gave back its place, and takes the texts of now as it wakes."""
    s.answers(f"at {time.time()}"); return all(s.held()[kit] == (app / path).read_text() for kit, path in NEWER.items())
  s.until("the texts of the other folder", 60, taken)
  if s.shut: wrong.append(f"the door was shut for {s.shut * 1000:.0f} ms, so the session began again")
  if (note := s.note())["good"] != good or note["root"] != str(app.resolve()): wrong.append(f"the session notes {note}")
  s.end(); shutil.rmtree(was)
  s.start(); s.answers("last")

def soon(s, wrong):
  """An open session went on with the build from before long after a newer one stood there. On a full machine all that computes is slow, so past the
  bound a start of the same session tells how slow: what waits by the clock takes longer than some of these."""
  s.start(); s.answers("first"); s.until("build at work", 60, lambda: s.note().get("good"))
  took = []
  while len(took) < 3 and min(took, default=SOON + 1) > SOON:  # the best of three, since another program can hold up one take-over
    n = len(took); id, began = s.put(), time.monotonic()
    s.runs(id); told = s.note().get("took"); ran = time.monotonic() - began
    if not told or not 0 < told <= ran: wrong.append(f"the session says that the newer build had it after {told} seconds, and it was at work after {ran:.1f}")
    s.answers(f"after {n}"); took.append(round(time.monotonic() - began, 1))
  print(f"soon: a newer build ran and had answered after {took} seconds")
  if min(took) > SOON:
    s.end(); began = time.monotonic(); s.start(); s.answers("after a start"); start = round(time.monotonic() - began, 1)
    print(f"soon: a start of the same session had answered after {start} seconds")
    if min(took) > STARTS * start: wrong.append(f"the newer builds had answered after {took} seconds, {SOON} are allowed, and on a full machine {STARTS} times the {start} of a start")

def script(app, text):
  """The program of a build becomes a script, which can begin the real one."""
  (app / "furb").rename(app / "real"); (app / "furb").write_text(f"#!/bin/sh\n{text}\n"); (app / "furb").chmod(0o755); os.utime(app / "furb", (1, 1))

HEAD = "  match [kind, *words]:"
def rare(app):
  """An engine that begins, and fails at a word that comes later. Its fault names no word that it fails at."""
  engine = app / NEWER[""]; was = engine.read_text()
  if was.count(HEAD) != 1: raise ValueError("the engine holds this line no more, so no fault is planted")
  engine.write_text(was.replace(HEAD, f'  if "PLANTED" in str(words):\n    raise ValueError("a rare fault")\n{HEAD}'))

def worse(s, wrong):
  """A build that does not run here never gets the session, and people hear so once. One that came while furb was off gives it back."""
  s.start(); s.answers("first"); good = s.until("build at work", 60, lambda: s.note().get("good"))
  def dead(app): script(app, "echo planted >&2; exit 3")
  def deaf(app): [(app / "crates/furb-agent/interpreter" / name).write_bytes(b"no interpreter") for name in ("interpreter.wasm", "library.json")]
  def wrongs(app): (app / NEWER["memory"]).write_text("raise ValueError('no such kit')\n")
  def text(app): (app / NEWER[""]).write_text("def (\n")
  for name, spoil, same, part in ("dead", dead, False, "planted"), ("deaf", deaf, False, "interpreter"), ("kit", wrongs, False, "no such kit"), ("text", text, True, "SyntaxError"):
    s.put(spoil, same)
    s.until(f"refusal of the build {name}", 60, lambda: s.bad()[0] == s.folder_of(s.n))
    s.until("word of it", 10, lambda: s.refused() and part in s.refused()[-1])
    s.answers(f"after {name}")
    if (note := s.note())["good"] != good or note["root"] != s.folder_of(1): wrong.append(f"the build {name} took the session: {note}")
  if len(s.refused()) != 4: wrong.append(f"told {s.refused()}")
  s.put(deaf); s.until("one more refusal", 60, lambda: len(s.refused()) == 5)
  s.end(); s.start(); s.answers("after a start")
  if s.note()["good"] != good: wrong.append(f"the build before did not come back: {s.note()}")
  if len(s.refused()) != 5: wrong.append(f"after a start it was told again: {s.refused()}")
  s.runs(s.put()); s.answers("on the good build")
  s.end(); s.put(deaf); s.start(); s.answers("on the one before")
  s.until("refusal of a build that came while furb was off", 60, lambda: len(s.refused()) == 6)

def whole(s, wrong):
  """A build that opened the session failed at a word of a person, and each text of it was taken back alone: the session now goes back to the build before, with all of it."""
  s.start(); s.answers("first"); good = s.until("build at work", 60, lambda: s.note().get("good"))
  s.runs(s.put(lambda app: (newer(app), rare(app)))); s.answers("on the newer one")
  s.answers("PLANTED")
  if (note := s.note())["good"] != good or note["root"] != s.folder_of(1): wrong.append(f"after a fault of furb the session runs on {note}")
  for kit, path in NEWER.items():
    if s.held()[kit] != (s.folder / "app1" / path).read_text(): wrong.append(f"it went back and has another text of {kit or 'the engine'}")
  s.until("word of it", 10, lambda: "a rare fault" in str(s.refused()))
  told = s.until("the fault for who repairs it", 10, lambda: s.rows("select said from entry where kind = 'untaken'"))
  if len(told) != 1 or "app2/" + NEWER[""] not in told[0][0]: wrong.append(f"who repairs it reads {told}")
  s.end(); s.start(); s.answers("after a start"); time.sleep(2)
  if s.note()["good"] != good or len(s.refused()) != 1: wrong.append(f"it took the build that failed once more: {s.note()} {s.refused()}")
  s.runs(s.put()); s.answers("on the next one")
  if cut := s.rows("select said from entry where undone is not null"): wrong.append(f"a step is lost: {cut}")

def both(s, wrong):
  """An event that fails in the build before as well is the fault of neither: that step is undone, and the newer one serves."""
  rare(s.folder / "app1"); s.start(); s.answers("first"); s.until("build at work", 60, lambda: s.note().get("good"))
  id = s.put(lambda app: (newer(app), rare(app))); s.runs(id); s.answers("on the newer one")
  s.says("bad", "PLANTED")
  s.until("step that is undone", 60, lambda: s.rows("select 1 from entry where said like '%PLANTED%' and undone is not null"))
  s.runs(id); s.answers("after it"); time.sleep(1)
  if s.note()["good"] != id or s.bad()[0]: wrong.append(f"after an event that no build takes the session runs on {s.note()}")

def much(s, wrong):
  """One event with which one agent computed too long threw the session back to the furb before, three times in six minutes, and one that held 1 GB of texts did, though no furb was to blame. A furb that cuts a second agent too is."""
  def endless(app):
    engine = app / NEWER[""]; was = engine.read_text()
    if was.count(HEAD) != 1: raise ValueError("the engine holds this line no more, so no fault is planted")
    engine.write_text(was.replace(HEAD, f'  zeros = bytes(10 ** 7)\n  while "PLANTED" in str(words): zeros.count(1)\n  if "FULL" in str(words): raise MemoryError\n{HEAD}'))
  s.start(); s.answers("first"); good = s.until("build at work", 60, lambda: s.note().get("good"))
  with contextlib.suppress(OSError): to_inbox(s, "ada", {"key": "kid", "to": "kid", "begin": {"model": "", "given": {}}})
  s.until("second agent", 20, lambda: (s.place / "kid/log").exists())
  id = s.put(endless); s.runs(id); s.answers("on the endless one")
  # All fuel of a step is some half a minute of a free core, and more where other cases play.
  to_inbox(s, "ada", {"key": "bad", "say": "PLANTED"})
  s.until("step that is undone", 200, lambda: s.rows("select 1 from entry where said like '%PLANTED%' and undone is not null"))
  to_inbox(s, "ada", {"key": "full", "say": "FULL"})
  s.until("step whose memory is full", 60, lambda: s.rows("select 1 from entry where said like '%FULL%' and undone is not null") or s.note()["good"] != id)
  s.answers("after it")
  if s.note()["good"] != id or s.bad()[0]: wrong.append(f"after one agent computed too long and filled its memory the session runs on {s.note()}")
  def tells(key, word):
    with contextlib.suppress(OSError): to_inbox(s, "ada", {"key": key, "to": "kid", "say": word})
  # What an agent at rest hears first is played on the engine that it had, so it wakes before the word that counts.
  s.until("endless engine in the second agent", 60, lambda: tells("wake", "wake") or s.rows("select 1 from entry where kind = 'furb' and said like '%PLANTED%' and undone is null", "kid"))
  s.until("furb before", 200, lambda: tells("worse", "PLANTED") or s.note()["good"] == good)
  if "kid" not in s.bad()[1]: wrong.append(f"the way back does not say whose step it was: {s.bad()}")

def twice(s, wrong):
  """Two builds within a second: the last one serves, and the way back leads to one in which the session was open."""
  s.start(); s.answers("first"); first = s.until("build at work", 60, lambda: s.note().get("good"))
  second, third = s.put(newer), s.put(newer)
  s.runs(third); s.answers("on the third")
  if (before := s.note()["before"]["good"]) not in (first, second): wrong.append(f"the way back leads to {before}")
  if s.refused(): wrong.append(f"a good build was refused: {s.refused()}")

def late(s, wrong):
  """A landing came every 40 seconds, so the furb before had the fault of the newest one too, and no session could leave it. The way back leads to one from an hour ago or more, and a session that is opened once a day has one as well."""
  def takes(spoil=None): s.runs(s.put(spoil)); s.answers(f"on {s.n}")
  def next_day(): s.end(); note = s.note(); note["moved"] = note.get("moved", 0) - 86400; (s.place / "build.json").write_text(json.dumps(note)); s.start(); s.answers(f"a day after {s.n}")
  def bad(app): newer(app); rare(app)
  def way(n):
    if (root := (s.note()["before"] or {"root": "nowhere"})["root"]) != s.folder_of(n): wrong.append(f"on the furb {s.n} the way back leads to {root}, and not to that of {n}")
  s.start(); s.answers("first"); s.until("build at work", 60, lambda: s.note().get("good"))
  for word in "PLANTED", "PLANTED again":
    takes(bad); takes(bad); s.says(word, word)
    s.until("furb with no such fault", 30, lambda: s.note()["root"] == s.folder_of(1)); s.answers(f"after {word}")
  takes(); way(1); next_day(); takes(); way(1); next_day(); takes(); way(6); takes(); way(6)

def gone(s, wrong):
  """The folder of a build goes while the session names it: the one before, the one that serves, and one that a session at rest ran on last."""
  s.start(); s.answers("first"); s.until("build at work", 60, lambda: s.note().get("good"))
  id = s.put(rare); s.runs(id); s.answers("on the second"); shutil.rmtree(s.folder / "app1/crates")  # its program still stands, as when a delete is under way
  s.says("bad", "PLANTED")
  s.until("step that is undone", 60, lambda: s.rows("select 1 from entry where said like '%PLANTED%' and undone is not null"))
  s.answers("with no way back")
  if s.note()["good"] != id: wrong.append(f"with the one before gone it runs on {s.note()}")
  third = s.put(); shutil.rmtree(s.folder / "app2"); s.runs(third); s.answers("on the third")
  s.end(); fourth = s.put(); shutil.rmtree(s.folder / "app3"); s.start(); s.runs(fourth); s.answers("a day later")

def within(s, wrong):
  """A kit started the daemon again by the path of the texts within the session. It looked for a newer build in that place, where none ever comes, so for 45 minutes no landing reached the session."""
  s.start(); s.answers("first"); s.until("build at work", 60, lambda: s.note().get("good")); s.end()
  own, s.program = s.program, str(s.place / ".build/furb")
  s.start(); s.answers("second"); s.runs(s.put()); s.answers("on the newer one")
  if s.note()["link"] != own: wrong.append(f"after it the session looks for newer builds at {s.note()['link']}")

def crash(s, wrong):
  """A build that runs here, and is gone each time before it opened the session."""
  s.start(); s.answers("first"); good = s.until("build at work", 60, lambda: s.note().get("good"))
  def dies(app):
    kernel, note = app / NEWER["/kernel"], s.place / "build.json"  # with a pipe in its place the build waits there, until it is ended as soon as it has said that it begins
    script(app, f"""if [ "$1" = serve ]; then
  rm -f "{kernel}"; mkfifo "{kernel}"
  begins() {{ grep -o '"opened":false,"starts":[0-9]*' "{note}"; }}
  was=$(begins)
  while kill -0 $$ && now=$(begins); do [ "$now" = "$was" ] || kill -9 $$; sleep 0.05; done >/dev/null 2>&1 &
fi
exec "${{0%/*}}/real" "$@\"""")
  s.put(dies)
  for n in range(1, 6):
    if n > 1: s.start()
    s.daemon.wait(60)
    if (note := s.note())["starts"] != n or note["opened"] or note["before"]["good"] != good: wrong.append(f"after {n} ends the note is {note}")
  s.start(); s.answers("after five ends")
  s.until("word of it", 60, lambda: "5 times" in str(s.refused()))
  if s.note()["good"] != good: wrong.append(f"the build before did not come back: {s.note()}")
  s.end(); id = s.put(); s.start(); s.runs(id); s.answers("on the good build")

def hand(s, wrong):
  """The lock is free for a moment while a daemon becomes another furb, and on a busy machine for many seconds: a window or a program of a kit began the furb of before then,
  and the session got no newer one. Whoever finds it so starts no other daemon. When none lives, a window does."""
  def opens():
    """Open a window, and give who serves it then and how long that took."""
    link, began = subprocess.Popen([s.program, "socket"], env=s.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL), time.monotonic()
    link.stdin.write(json.dumps({"open": str(s.work)}).encode() + b"\n"); link.stdin.flush()
    said, took = link.stdout.readline(), time.monotonic() - began
    serves = [int(pid) for pid in subprocess.run(["lsof", "-t", s.place / "lock"], capture_output=True, text=True).stdout.split()]
    link.kill(); link.communicate()
    if b"opened" not in said: wrong.append(f"the window got {said}")
    return serves, took
  begun = s.folder / "begun"
  s.start(); s.answers("first"); s.until("build at work", 60, lambda: s.note().get("good"))
  old = (s.place / ".build/furb").resolve()
  s.put(lambda app: script(app, f'[ "$1" = serve ] && echo $$ >> "{begun}" && sleep 6\nexec "${{0%/*}}/real" "$@"'))
  s.until("build that takes its time", 60, begun.exists)
  other = subprocess.Popen([old, "serve", s.work], env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  serves, came = opens()[0], begun.read_text().split()
  if (serves, came) != ([s.daemon.pid], [str(s.daemon.pid)]): wrong.append(f"while the daemon {s.daemon.pid} became a newer build a window started {came[1:]}, and {serves} serve, beside {other.pid} of a kit")
  try: other.wait(20)
  except subprocess.TimeoutExpired: wrong.append("the furb that a kit started serves the session"); other.kill(); other.wait()
  s.answers("on the newer one"); s.end(); s.put()
  serves, took = opens()
  print(f"hand: a window started a daemon by itself in {took:.1f} s after the one before was gone for good")
  if len(serves) != 1: wrong.append(f"after the end of the daemon {serves} serve")
  for other in serves: os.kill(other, 9)
  late = time.monotonic() + 60
  while subprocess.run(["lsof", "-t", s.place / "lock"], capture_output=True).stdout: assert time.monotonic() < late, "a daemon outlives its KILL"; time.sleep(0.02)  # it takes a word until it is gone, and Linux then resets that link
  s.start(); s.answers("last")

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
  cases = {f.__name__: f for f in (history, moves, soon, worse, whole, both, much, twice, late, gone, within, crash, hand, reaped)}
  if unknown := set(sys.argv[1:]) - cases.keys(): sys.exit(f"no case {sorted(unknown)}: the cases are {[*cases]}")
  picked = [cases[name] for name in sys.argv[1:] or cases]
  plays = [(case,) for case in picked] + [(history, plant) for plant in CUTS if history in picked]
  with concurrent.futures.ThreadPoolExecutor(len(plays)) as pool: wrong = [w for some in pool.map(lambda play: run(*play), plays) for w in some]
  print("\n".join(w[:1500] for w in wrong) or f"{len(picked)} cases hold" + f", and the control is seen: each of {len(plays) - len(picked)} builds that cut something is found" * (history in picked))
  sys.exit(bool(wrong))
