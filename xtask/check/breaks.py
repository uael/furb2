"""breaks: each order of events that once made a session lose work, do it twice or stand still, played on the real program.

  python3 xtask/check/breaks.py                each case
  python3 xtask/check/breaks.py stop supervisor    some of them, by name
  python3 xtask/check/breaks.py --broke 79e82ee stop    the same on the build of that revision, where each case must break, or it proves no repair

FURB names another program. The texts are those of the tree in which this file stands, whatever FURB_ROOT says: to see a case break on
older ones, put the older file into a clone. It prints each case
that breaks with what it saw, and exits 1. A case waits for what the log or a file says, never for a time alone. One that looks for a phrase
in what an agent read splits it in its own program, as 'holds all ' + 'of it', since the agent reads that program too."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.breaks]
# when = "after"
# builds = true
# split = 8
# reads = ["xtask/check/scripted", "xtask/check/cases", "xtask/check/log.py"]
# ///
import concurrent.futures, contextlib, fcntl, getpass, hashlib, inspect, json, os, plistlib, re, shutil, signal, socket, sqlite3, stat, struct, subprocess, sys, time
from kills import FURB, ROOT, TMP, Session, share

CASES, NEEDS, ME = {}, {}, getpass.getuser()  # NEEDS holds the kits that a case rests on, turned on also where a new person has them off
def case(f, among=CASES):
  """A second case of one name would take the place of the first in silence, so that name is red until one of them has another."""
  at = lambda one: f"{one.__code__.co_filename}:{one.__code__.co_firstlineno}"
  def twice(s): """Two cases have one name, so one of them never played."""; law(False, f"{f.__name__} stands at {at(first)} and at {at(f)}: give one of them another name")
  first = among.get(f.__name__)
  among[f.__name__] = twice if first else f
  return f

# The oldest revision whose sessions this furb goes on with. HEAD stands for it until the form of the log, of 23 December, has a revision.
OLDEST = "HEAD"

class Broken(Exception): pass

def law(holds, *seen):
  if not holds: raise Broken(" ".join(map(str, seen))[:900])

@contextlib.contextmanager
def turn(folder):
  """The turn of all writes in a folder, as furb takes it: a write that is planned waits for its end."""
  held = os.open(folder, os.O_RDONLY)
  try: fcntl.flock(held, fcntl.LOCK_EX); yield
  finally: os.close(held)

def sources(root):
  """What furb reads of this tree, in a folder of its own. The whole tree takes 7 to 11 s, and no session reads the rest."""
  for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "kits", "crates/furb-client/widgets": shutil.copytree(os.path.join(os.environ.get("FURB_ROOT", ROOT), part), root / part)

class Play(Session):
  """A session whose model never has anything to say: each ask brings its own first programs."""
  words = "pass"
  def __init__(self, name):
    self.shares = name not in ("early", "stillborn", "damaged", "foreign", "snapshot", "snapshot2")  # these harm the first snapshot, or count how many there are
    super().__init__(TMP / f"furb-breaks/{os.getpid()}/{name}", 1)
    (self.folder / "h/kits/scripted/words").write_text(self.words)
    with (self.folder / "h/furb.toml").open("a") as file: file.write("".join(f"kits.{one}.on = true\n" for one in NEEDS.get(name, [])))
    self.begin()

  def begin(self):
    self.start()
    self.until("socket", 120, self.open)
    self.until("creation", 60, lambda: self.created("main") and self.quiet())

  def again(self):
    self.end(); self.begin_again()

  def begin_again(self):
    self.start(); self.until("socket", 60, lambda: self.open() == self.daemon.pid)

  def open(self):
    """The process that listens there. After a kill that can be the dead one for a moment, whose door a command holds that is just being born: it takes a link and resets it."""
    with socket.socket(socket.AF_UNIX) as link:
      try: link.connect(str(self.place / "socket"))
      except OSError: return
      return struct.unpack("i", link.getsockopt(0, 2, 4) if sys.platform == "darwin" else link.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)[:4])[0]

  def send(self, *lines, who=None, most=60):
    """Say lines, and give what the socket says to each key, in the order in which it answers. `who` is a guest, whom his login names.
    A link that closes before the last answer is made again and all is said again, as each client of furb does: a daemon that becomes a newer furb closes it, and at a kill a command that is just being born holds the door of the dead one for a moment. Five in a row are a fault."""
    lines, until = ({"login": who},) * bool(who) + lines, time.monotonic() + most
    for _ in range(5):
      link, got, rest, more = socket.socket(socket.AF_UNIX), [], b"", b""
      with link, contextlib.suppress(socket.timeout, ConnectionResetError, BrokenPipeError):  # TimeoutError has the first name only since Python 3.10
        link.connect(str(self.place / "socket")); link.settimeout(max(0.1, until - time.monotonic()))
        link.sendall("".join(json.dumps(line) + "\n" for line in lines).encode())
        while len(got) < len(lines) and (more := link.recv(65536)):
          *whole, rest = (rest + more).split(b"\n")
          for said in map(json.loads, whole):  # answered and ended come later, and the log has them too. A search of paths answers again once the whole folder was read
            if not said.keys() & {"answered", "ended"} and not ("paths" in said and any(one.get("seen") == said["seen"] for one in got)): got.append(said)
      if len(got) >= len(lines) or time.monotonic() > until or self.daemon.poll() is not None: break
      self.until("socket", 60, self.open)
    law(len(got) == len(lines), "the socket answers", got, "to", lines)
    return got[bool(who):]

  def person(self, name):
    """What the session keeps of a person: his right, whether he is here, and since when he is gone."""
    at = self.place / "people.json"
    return json.loads(at.read_text())["people"].get(f"@{name}") if at.exists() else None

  def allow(self, who, may="speak"):
    """Say what a guest may do. This door asks for no key: a login does, and xtask/check/window.py and xtask/check/far.py go through one."""
    [got] = self.send({"key": f"allow {who} {may} {time.monotonic()}", "to": "main", "command": f"/allow {who} {may}"})
    law(got.get("text") == f"@{who} may {may} now", got)

  def gives(self, line):
    """Give a command, for its answer."""
    [got] = self.send({"key": f"{line} {time.monotonic()}", "to": "main", "command": line})
    law("row" in got, got)
    return self.until(line, 30, lambda: self.rows(f"select json_extract(said, '$[4]') from entry where kind = 'say' and json_extract(said, '$[3]') = 'command{got['row']}'"))[0][0]

  def ask(self, key, *first_programs, to="main", answer_type="typing.Any"):
    """Ask an agent with its programs, and give the name of the ask."""
    [got] = self.send({"key": key, "to": to, "ask": key, "answer_type": answer_type, "first_programs": [*first_programs]})
    law("kept" in got, got)
    return f"ask{got['row']}"

  def said(self, kind, agent="main", calls=True):
    return [json.loads(said) for said, in self.rows(f"select said from entry where kind = '{kind}' and undone is null and cause {'>' if calls else '='} 0 order by row", agent)]

  def agents(self): return sorted(log.parent.name for log in self.place.glob("*/log"))
  def stands(self, agent): return agent in self.agents()
  def created(self, agent):
    """Whether an agent began. A copy holds the creation of its source too."""
    return any(said[1] == agent for said in self.said("created", agent, calls=False))

  def answer(self, id, agent="main", most=20):
    """The value with which an agent closed an ask."""
    return self.until(f"answer of {id}", most, lambda: [said[3:] for said in self.said("answer", agent) if said[2:3] == [id]])[0][0]

  def calls(self): return [(agent, name) for agent in self.agents() for name, in self.rows("select name from call", agent)]
  @property
  def jobs(self): return self.place / "main/jobs"
  def quiet(self): return not self.calls()
  def rest(self, most=60): self.until("rest", most, self.quiet)
  def file(self, name):
    path = self.work / name
    return path.read_text() if path.exists() else None

  def dies(self, number, most=60):
    """Wait until a process is gone, by its number or by the file into which it wrote that. It lasts far longer by itself than this waits, so no time on a busy machine decides."""
    number = int(number if isinstance(number, int) else self.until(f"number in {number}", most, lambda: self.file(number)))
    self.until(f"end of process {number}, which was stopped,", most, lambda: subprocess.run(["ps", "-p", str(number)], capture_output=True).returncode)

  def asks(self):
    """What the program of each reply was given is all that the log holds up to there, and each word of a person stands in it, whatever failed before."""
    for path in sorted(self.place.glob("*/jobs/reply*[0-9]/ask.json")):
      agent, at = path.parts[-4], int(path.parent.name[5:])
      rows = self.rows(f"select row, kind, said from entry where kind in ('reply', 'message') and undone is null and row <= {at} order by row", agent)
      if not rows or rows[-1][0] != at: continue  # who went back to before it asks anew
      never = {name for name, in self.rows("select json_extract(said, '$[1]') from entry where kind = 'done' and json_extract(said, '$[3]') like 'reply takes other words%'", agent)}
      rows = [one for one in rows if f"reply{one[0]}" not in never]  # nobody was asked with the words of such a call
      try: past, words, got = [], [], json.loads(path.read_text())["history"]
      except FileNotFoundError: continue  # the folder of a reply that was stopped goes at once
      for _, kind, said in rows:
        said = json.loads(said)
        if kind == "reply": past = past[:said[3]] + said[4]
        elif said[1][:1] == "@": words.append(said[4])
      law(got == past, f"{path.parent.name} of {agent} is asked with", len(got), "of", len(past), "turns:", str(got)[:300])
      if lost := [word for word in words if len(word) < 40000 and not any(word in text for _, text in got)]: law(False, f"{path.parent.name} of {agent} is asked without the words", lost, "in", str(got)[:300])

  def question(self, text):
    """The name of the call that asks people this."""
    return self.until(f"question {text}", 20, lambda: [f"ask{row}" for row, said in self.rows("select row, said from entry where kind = 'ask' and cause > 0") if json.loads(said)[4] == text])[0]

@case
def copy(s):
  """A copy ran the cleanup of the programs of its source, and what woke in it went on."""
  id = s.ask("a", """q = asyncio.Queue()
async def waits():
  try: await q.get()
  finally: await bash(f"echo {me.name} task >> effect")
t = asyncio.create_task(waits())
try: child = await fork("twin")
finally: await bash(f"echo {me.name} word >> effect")
q.put_nowait(1)
await t
answer(child)""")
  law(s.answer(id) == "twin", "the copy has another name")
  got = s.ask("b", """import gc
q.put_nowait(2)
t.cancel()
await asyncio.sleep(0)
del t, q
gc.collect()
await bash("echo twin own >> effect")
answer("done")""", to="twin")
  s.answer(got, "twin"); s.rest()
  law(sorted(s.file("effect").splitlines()) == ["main task", "main word", "twin own"], "the effects are", s.file("effect").splitlines())

@case
def inherited(s):
  """A copy held the keys of its source, so a question to it with a key that its source knew got the answer of the source."""
  law(s.answer(s.ask("same", "answer(me.name)")) == "main", "main answered", s.said("answer"))
  law(s.answer(s.ask("copy", "answer([await fork('twin'), await fork('done')])")) == ["twin", "done2"], "the copies are", s.said("answer"))
  for more in range(2):
    id = s.ask("same", "answer(me.name)", to="twin")
    law(s.answer(id, "twin") == "twin" and id == s.ask("same", "answer(me.name)", to="twin"), "the copy answered", s.said("answer", "twin"))
    s.rest(); s.again(); s.rest()

@case
def stops(s):
  """A stop stood in the log and not yet in the folder of its job when the daemon was killed, and the next daemon ran the job."""
  s.ask("stops", "all_ = [bash('echo eight; sleep 600') for i in range(8)]\nawait bash('until [ -e go ]; do sleep 0.05; done')\nfor a in all_: stop(a.id)\nanswer(1)")
  jobs = s.until("the eight commands", 60, lambda: len(all_ := [at.parent for at in s.jobs.glob("bash*[0-9]/job.json") if "echo eight" in at.read_text()]) == 8 and all_)
  # Through a link that leads below a file no mark can be made, so the daemon ends there each time, as by a kill at that moment.
  for job in jobs: (job / "stop").symlink_to(job / "job.json/none")
  (s.work / "go").touch()
  s.daemon.wait(60)
  law(s.rows("select 1 from call where state = 'stop'") and not any((job / "stop").exists() for job in jobs), "no end came between the log and the mark, so this proves nothing")
  for job in jobs: (job / "stop").unlink()
  s.begin_again()
  s.until("end of eight commands of ten minutes that were stopped", 30, lambda: all((job / "end").exists() or not job.exists() for job in jobs))

@case
def take_back(s):
  """A kill after a copy was named and before its creation left an agent that took itself for its source."""
  id = s.ask("a", "n = 0\nfor i in range(1_500_000): n += i\nanswer(await fork('kid'))")
  s.until("copy", 40, lambda: s.stands("kid"))
  time.sleep(0.3)
  s.end()
  law(not s.created("kid"), "the copy was created before the kill, so this proves nothing")
  s.begin_again()
  law(s.answer(id, most=60) == "kid", "the copy has another name")
  s.until("creation of the copy", 30, lambda: s.created("kid"))
  law(s.answer(s.ask("b", "answer(me.name)", to="kid"), "kid", 30) == "kid", "the copy takes itself for", s.said("answer", "kid"))
  law(s.rows("select waits from life", "kid") == [("{}",)], "the copy waits for", s.rows("select waits from life", "kid"))

@case
def writes(s):
  """Two writes of one file at once both failed or both held, and the file had the text of the one that was refused."""
  (s.work / "f").write_text("AB")
  for n in range(6):
    got = s.answer(s.ask(f"w{n}", f"""t = await read("f")
got = await asyncio.gather(write(t.replace("A", "A{n}")), write(t.replace("B", "B{n}")), *[write("new{n}", str(i)) for i in range(4)], return_exceptions=True)
answer([x if isinstance(x, str) else ["refused", str(x)] for x in got])"""))
    law(sum(isinstance(x, str) for x in got[:2]) == 1, "of two writes of one text there held", got[:2])
    law(s.file("f") == next(x for x in got[:2] if isinstance(x, str)), "the file holds", s.file("f"), "and the writes gave", got[:2])
    held = [x for x in got[2:] if isinstance(x, str)]  # any of the four may be the first at the disk, since nobody awaited one before the next
    law(len(held) == 1 and s.file(f"new{n}") == held[0], "a new file of four writers holds", s.file(f"new{n}"), "and the writes gave", got[2:])

@case
def older(s):
  """A Text that was older than a write erased it, and so did one after a look at the first letters of a file."""
  (s.work / "f").write_text("AB")
  word = "try: await write({what}); got = 'written'\nexcept Refused: got = 'refused'\nanswer(got)"
  got = s.answer(s.ask("a", "t = await read('f')\nu = await write(t.replace('A', 'first'))\n" + word.format(what="t.replace('B', 'last')")))
  law((got, s.file("f")) == ("refused", "firstB"), "an older Text is", got, "and the file holds", s.file("f"))
  got = s.answer(s.ask("b", word.format(what="u.replace('B', 'last')")))
  law((got, s.file("f")) == ("written", "firstlast"), "the Text that a write gave is", got, "and the file holds", s.file("f"))
  got = s.answer(s.ask("again", "t = (await read('f')).replace('last', 'once')\nawait write(t)\nt = t.replace('once', 'twice')\n" + word.format(what="t")))
  law((got, s.file("f")) == ("written", "firsttwice"), "a Text that was written and changed once more is", got, "and the file holds", s.file("f"))
  s.answer(s.ask("e", "await call('write', 'f', 'of an older engine', me.cwd)\nanswer(1)"))
  law(s.file("f") == "of an older engine", "a write of an older engine leaves", s.file("f"))
  (s.work / "item").write_text("visible OLD")
  s.answer(s.ask("c", "old = str(await read('item'))\nanswer(old)"))
  (s.work / "item").write_text("visible NEW")
  got = s.answer(s.ask("d", "await files(['item'], most=7)\n" + word.format(what="'item', old + '!'")))
  law((got, s.file("item")) == ("refused", "visible NEW"), "after a look at a part a write is", got, "and the file holds", s.file("item"))

@case
def refused(s):
  """A task that could not be done ended with a value that looked like an answer, since who asked had no way to read why."""
  s.answer(s.ask("k", "answer(await start_agent('kid'))")); s.rest()
  got = s.answer(s.ask("a", "try: answer(await ask(int, 'how many', 'kid', first_programs=['answer(Refused(\"no such socket\"))']))\nexcept Refused as why: answer(f'it says {why}')"))
  law(got == "it says no such socket", "who asked reads", got)
  id = s.ask("b", "answer(Refused('nobody can'))", answer_type="int")
  s.until("the end", 20, lambda: [said for said in s.said("answer") if said[2:] == [id, None, "nobody can"]])

@case
def paid(s):
  """A model that answered `pass` was paid six times before a person was asked, and a session told its cost in tokens alone."""
  id = s.ask("a", answer_type="int"); s.question(f"{id} cannot go on: two replies did nothing. What now?")
  said = s.answer(s.ask("b", "answer(await cost())"))
  law(set(said) == {"main"} and "scripted, 2 replies" in said["main"] and said["main"].endswith(" $1.00 at list price, on a subscription."), "two replies of half a dollar cost", said)
  s.again()
  law(s.answer(s.ask("c", "answer(await cost())")) == said, "after one more start the cost is", s.said("answer"))

@case
def who(s):
  """`furb ask` printed the answer that another agent gave to an ask of the same name."""
  s.answer(s.ask("a", "answer(await start_agent('kid'))"))
  s.until("creation of kid", 20, lambda: s.created("kid")); s.rest()
  last = lambda: [s.rows("select max(row) from log", agent)[0][0] for agent in ("main", "kid")]
  for n in range(200):
    main, kid = last()
    if main == kid: break
    s.send({"key": f"n{n}", "to": "main" if main < kid else "kid", "stop": "none"})
  law(main == kid, "the rows of the two agents do not meet", main, kid)
  (s.folder / "h/kits/scripted/words").write_text("await asyncio.sleep(1.5)\nanswer('of main')")
  asked = subprocess.Popen([FURB, "ask", "who"], cwd=s.work, env=s.env, stdout=subprocess.PIPE, text=True)
  s.until("question", 20, lambda: last()[0] > main)
  id = s.ask("b", "answer('of kid')", to="kid")
  law(s.answer(id, "kid") == "of kid" and s.rows(f"select 1 from entry where kind = 'ask' and row = {id.removeprefix('ask')}"), "the two asks have other names, so this proves nothing")
  got = asked.communicate(timeout=30)[0].strip()
  law(got == "of main", "furb ask prints the answer", got)

def burns(s, key):
  """Work enough that the memory of the main agent goes to the disk after it, unless it is the first one."""
  s.answer(s.ask(key, "answer(sum(range(10_000_000)) > 0)"), most=60)

def checkpoint(s):
  """Let the main agent compute until the memory on the disk is the one after its last event. It goes there once it lacks so much work, and never for the number of events."""
  pages = s.place / "main/pages"
  def row():
    if not pages.is_file(): return 0
    with pages.open("rb") as file: return int(file.read(200).split(b"\n")[1].split()[0])
  last = lambda: s.rows("select max(row) from log")[0][0]
  for _ in range(20):
    burns(s, f"event{last()}"); end = time.monotonic() + 5
    while row() != last() and time.monotonic() < end: time.sleep(0.01)
    if row() == last(): return
  law(False, "no checkpoint came, so this proves nothing")

@case
def slow(s):
  """While the disk was slow to take the memory of an agent, no command of its session began and no end was heard."""
  checkpoint(s)
  pages, pipe = s.place / "main/pages", s.place / "main/pipe"
  os.mkfifo(pipe)
  pipe.rename(pages)  # who opens it waits for a writer, as for a disk that gives nothing
  burns(s, "slow")
  law(s.answer(s.ask("a", "answer((await bash('echo on')).code)"), most=10) == 0, "the command did not end well")
  try: os.close(os.open(pages, os.O_WRONLY | os.O_NONBLOCK))
  except OSError: law(False, "no save waited, so this proves nothing")
  checkpoint(s)

@case
def ticks(s):
  """After a checkpoint with no event since, a hook of the clock ran with no timer due."""
  s.answer(s.ask("a", "@on('tick')\ndef ticked(*_): bash('echo tick >> ticked')\nanswer(1)")); s.rest()
  checkpoint(s)
  came = lambda: (len(s.said("tick", calls=False)), len((s.file("ticked") or "").split()))  # an agent that begins looks at its clock itself
  was = came()
  s.again(); s.rest()
  law(came() == was, "with no timer due the clock and its hook went from", was, "to", came())
  s.answer(s.ask("b", "answer(2)")); s.rest(); now = came()
  law(now[0] - was[0] == now[1] - was[1], "the clock came", now[0] - was[0], "times, and the hook", now[1] - was[1])

@case
def build(s):
  """In a session that an older build began, the answer of a person reached nobody and no copy of an agent started."""
  root = s.folder / "older"
  sources(root)
  for path in subprocess.run(["git", "ls-tree", "-r", "--name-only", OLDEST, "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/text/engine.py", "kits"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split():
    if path.endswith(("kernel.py", "engine.py", "/agent.py")) and (root / path).exists():
      old = subprocess.run(["git", "show", f"{OLDEST}:{path}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
      (root / path).write_text(old + "\n# older\n")  # so each text changes when the build of today takes over, also when it says the same
  new = s.env; s.end(); shutil.rmtree(s.place)
  s.env = {**new, "FURB_ROOT": str(root)}; s.begin()
  asks = s.ask("a", "x = 41\nanswer([await ask(int, 'Q', '@people'), x])")
  runs = s.ask("b", "answer((await bash('while ! test -f go; do sleep 0.01; done; echo ran')).strip())")
  sleeps = s.ask("c", "await asyncio.sleep(2); answer('awake')")
  s.question("Q")
  s.end(); s.env = new; s.begin_again()
  (s.work / "go").touch()
  law(s.answer(runs) == "ran", "a command of the older build gave", s.said("answer"))
  copied = s.ask("d", "try: child = await fork('twin')\nfinally: await bash(f'echo {me.name} >> effect')\nanswer(child)")
  law(s.answer(copied) == "twin" and s.answer(s.ask("e", "answer([me.name, x])", to="twin"), "twin") == ["twin", 41], "the copy says", s.said("answer", "twin"))
  law("refused" in s.send({"key": "x", "to": "main", "answer": s.question("Q"), "value": "nine"})[0], "a value of another type is taken")
  s.send({"key": "y", "to": "main", "answer": s.question("Q"), "value": 9})
  law(s.answer(asks) == [9, 41], "the answer gave", s.said("answer"))
  law(s.answer(sleeps) == "awake", "the timer gave", s.said("answer"))
  (s.work / "f").write_text("AB")
  law(s.answer(s.ask("f", "t = await read('f')\nanswer(str(await write(t.replace('A', 'C'))))")) == "CB", "a write gave", s.said("answer"))
  s.again(); s.rest()
  law(s.file("effect").split() == ["main"] and s.answer(s.ask("g", "answer(x)")) == 41, "after one more start", s.file("effect"), s.said("answer"))
  law(not s.rows("select 1 from log where undone is not null and kind != 'answered'"), "steps were cut", s.rows("select kind, undone from log where undone is not null"))

@case
def young(s):
  """A copy of an agent that computes at that moment was that agent as it had been long before."""
  s.answer(s.ask("a", "answer(await start_agent('kid'))"))
  kid = s.ask("b", "await bash('while ! test -f go; do sleep 0.01; done')\nanswer(await fork('late', source='main'))", to="kid")
  main = s.ask("c", "x = 41\nawait bash('touch go')\nn = 0\nfor i in range(12_000_000): n += i\nanswer(n)")
  law(s.answer(kid, "kid", 60) == "late", "the copy has another name")
  law(not [1 for said in s.said("answer") if said[2] == main], "main was not computing any more, so this proves nothing")
  law(s.answer(s.ask("d", "answer(globals().get('x', 'x is not there'))", to="late"), "late", 60) == 41, "the copy lacks what its source did:", s.said("answer", "late"))

@case
def stop(s):
  """A command that was stopped before its job had a folder still ran, and one that is stopped ends although the daemon is killed."""
  s.answer(s.ask("a", "a = bash('echo ran > early'); stop(a.id); answer(1)")); s.rest()
  s.answer(s.ask("next", "answer((await bash('echo')).code)"))  # jobs begin in order, so one that comes after it ended
  law(s.file("early") is None, "the command ran after its stop had settled")
  s.ask("b", "a = bash('echo $$ > begun; sleep 600')\nawait bash('while ! test -f begun; do sleep 0.01; done')\nstop(a.id)\nanswer(2)")
  s.until("stop", 20, lambda: len(s.said("stop")) == 2)
  s.again(); s.rest()
  s.dies("begun")

@case
def alarm(s):
  """After a checkpoint with no event since, a timer woke nobody."""
  count = lambda: s.rows("select count(*) from log where cause = 0")[0][0]
  while count() < 29: s.send({"key": f"n{count()}", "to": "main", "stop": "none"})
  for wait in 1.5, 5, 15, 45:  # a busy machine can take longer to its checkpoint than a short timer lasts
    id = s.ask(f"a{wait}", f"await asyncio.sleep({wait}); answer('awake')")
    checkpoint(s)
    if not [1 for said in s.said("answer") if said[2] == id]: break
  else: law(False, "each timer was due before its checkpoint, so this proves nothing")
  s.end(); time.sleep(wait + 0.1); s.begin_again()
  law(s.answer(id, most=10) == "awake", "another answer")

@case
def cancel(s):
  """Who stopped an ask that another agent asked left the asker waiting for ever."""
  word = "try: got = await ask(str, 'Q', {to}, first_programs=[\"await asyncio.sleep(60); answer('A')\"])\nexcept Refused as why: got = f'refused: {{why}}'\nanswer(got)"
  for key, to, agent, kill in ("a", "await start_agent('kid')", "kid", True), ("b", "''", "main", False):
    id = s.ask(key, word.format(to=to))
    name = s.until("sleep", 20, lambda: [name for said, in s.rows("select waits from life", agent) for name, names in json.loads(said).items() if [n[:5] for n in names] == ["clock"] and name != id])[0]
    s.send({"key": f"stop {key}", "to": agent, "stop": name})
    if kill: s.again()
    law(str(s.answer(id, most=10)).startswith("refused: "), "the asker got", s.said("answer"))

@case
def wrong(s):
  """A client answered for an agent, and with a value of another type. No agent read who had answered."""
  s.answer(s.ask("a", "answer(await start_agent('kid'))"))
  id = s.ask("b", "answer(await ask(str, 'Q', 'kid', first_programs=[\"await asyncio.sleep(1); answer('kid')\"]))")
  got = s.send({"key": "x", "to": "main", "answer": s.question("Q"), "value": "ada"})
  law("refused" in got[0] and s.answer(id) == "kid", "a person answered for an agent:", got, s.said("answer"))
  s.allow("ada"); s.allow("bob")
  id = s.ask("c", "answer([await ask(int, 'P', '@people'), await ask(str, 'R', '@ada'), *[t[0] for t in inbox if t[0][0] == '@']])")
  first = name = s.question("P")
  got = s.send({"key": "y", "to": "main", "answer": name, "value": "nine"})
  law("refused" in got[0] and "'nine' is no int" in got[0]["why"], "a value of another type:", got)
  got = s.send({"key": "y", "to": "main", "answer": name, "value": 9})
  law("kept" in got[0], "the right value after the wrong one:", got)
  name = s.question("R")
  got = s.send({"key": "z", "to": "main", "answer": name, "value": "bob"}, who="bob")
  law("refused" in got[0], "bob answered for ada:", got)
  s.send({"key": "z", "to": "main", "answer": name, "value": "mine"}, who="ada")
  law(s.answer(id) == [9, "mine", f"@{ME} about {first}: P", f"@ada about {name}: R"], "the answers are", s.said("answer"))

@case
def twice(s):
  """Of two answers at once both read that they were kept."""
  id = s.ask("a", "answer(await ask(str, 'Q', '@people'))"); name = s.question("Q")
  got = s.send(*({"key": k, "to": "main", "answer": name, "value": k} for k in "xy"))
  law([[*one][0] for one in got] == ["kept", "refused"] or [[*one][0] for one in got] == ["refused", "kept"], "two answers at once:", got)
  law(s.answer(id) == next(one["kept"] for one in got if "kept" in one), "the kept answer is another one:", got, s.said("answer"))

@case
def supervisor(s):
  """When the supervisor of a job was killed, its command went on past its limit, and the log said that it had ended."""
  word = "try: got = str(await bash('echo ready > {n}; sleep {long}; echo late > {n}.late'{more}))\nexcept Refused as why: got = str(why)\nanswer([got, (await bash('cat {n}.late', ok=(0, 1))).code])"
  def killed(key, long, more):
    id = s.ask(key, word.format(n=key, long=long, more=more))
    s.until("command", 20, lambda: s.file(key))
    job = next(p for p in s.jobs.iterdir() if f"> {key};" in (p / "job.json").read_text())
    supervisor, group = struct.unpack_from("<II", (job / "claim").read_bytes())
    law(group, "the claim names no group")
    os.kill(supervisor, signal.SIGKILL)
    return id, group
  id, group = killed("a", 600, ", timeout=1")
  why, code = s.answer(id)
  law("its timeout" in why and code == 1, "past its limit the agent reads", why)
  s.dies(group)
  id, group = killed("b", 1, "")
  why, code = s.answer(id)
  law(code == 0 and "killed from outside" in why, "the end was told before the command ended:", why, code)

@case
def orphan(s):
  """The supervisor of a job was killed while its command ran, and no stop and no limit ended the command."""
  def left(key, more):
    id = s.ask(key, f"try: got = str(await bash('echo ready > {key}; sleep 6; echo late > {key}.late'{more}))\nexcept (Refused, asyncio.CancelledError) as why: got = str(why)\nanswer(got)")
    s.until("command", 20, lambda: s.file(key))
    job = next(p for p in s.jobs.iterdir() if f"> {key};" in (p / "job.json").read_text())
    supervisor, group = struct.unpack_from("<II", (job / "claim").read_bytes())
    s.end(); os.kill(supervisor, signal.SIGKILL)
    s.begin_again()
    return id, group, job.name
  id, group, _ = left("a", ", timeout=1")
  law("its timeout" in s.answer(id, most=5), "past its limit the agent reads", s.said("answer"))
  id, group, name = left("b", "")
  s.send({"key": "stop", "to": "main", "stop": name})
  s.until("end of the command", 20, lambda: subprocess.run(["ps", "-p", str(group)], capture_output=True).returncode)
  s.rest()
  law(s.file("a.late") is None and s.file("b.late") is None, "a command went on past its end")

@case
def message(s):
  """A placeholder was replaced in the text of any message."""
  for n, text in enumerate(["ask?", '["ask",null,"int"]']):
    [got] = s.send({"key": f"s{n}", "to": "main", "say": text})
    law(got.get("row"), "the place is", got)
    law(s.said("message", calls=False)[-1][4] == text, "the message is", s.said("message", calls=False)[-1])

@case
def people(s):
  """One key answered two questions, and an answer that came again after a kill was refused."""
  one = s.ask("a", "answer(await ask(str, 'Q', '@people'))")
  said = {"key": "ans", "to": "main", "answer": s.question("Q"), "value": "alpha"}
  first = s.send(said)
  law(s.answer(one) == "alpha", s.said("answer"))
  s.again()
  law(s.send(said) == first, "the same answer again:", s.send(said), "and first", first)
  two = s.ask("b", "answer(await ask(str, 'Q2', '@people'))")
  got = s.send({**said, "answer": s.question("Q2")})
  law("refused" in got[0], "the same key answers another question:", got)
  s.send({**said, "answer": s.question("Q2"), "key": "other", "value": "beta"})
  law(s.answer(two) == "beta", s.said("answer"))
  got = s.send({"key": "same", "to": "main", "say": "one"}, {"key": "same", "to": "main", "say": "two"}, {"key": "same", "to": "main", "say": "one"})
  law(sorted([*one][0] for one in got) == ["kept", "kept", "refused"], "one key for two messages:", got)
  law("kept" in s.send({"key": "created", "to": "main", "say": "mine"})[0], "a key of furb stands in the way of a person")

@case
def rights(s):
  """Each right lets a person do what it names and nothing more, and no line of a guest gives him another name."""
  wants = [("say", "x", 1), ("ask", "x", 1), ("command", "/config order", 2), ("command", "/allow carl read", 2), ("stop", "none", 1)]
  for level, may in enumerate(("read", "speak", "command")):
    s.allow("bob", may)
    for kind, words, needs in wants:
      [got] = s.send({"key": f"{may} {words}", "to": "main", kind: words}, who="bob")
      why = got.get("why", "")
      law(("you may " in why) == (level < needs), f"with the right {may}, {kind} {words} gives", got)
  law({said[1] for said in s.said("message", calls=False)} - {"furb"} == {"@bob"}, "the authors are", s.said("message", calls=False))
  s.allow("bob", "speak")
  for how in {"first_programs": ["await bash('echo x > crafted')"]}, {"answer_type": "__import__('os').getcwd()"}:
    [got] = s.send({"key": f"runs {[*how]}", "to": "main", "ask": "x", **how}, who="bob")
    law("not command" in got.get("why", ""), "who may only speak runs code by", how, got)
  s.allow("bob", "command")
  got = s.send({"login": ME}, {"key": "forged", "to": "main", "say": "as the owner"}, who="bob")
  law("only a login" in got[0].get("why", "") and s.said("message", calls=False)[-1][1] == "@bob", "a guest took a name:", got)
  for name in "eve", ME, "people", "a b":
    [got] = s.send({"login": name})
    law("why" in got, f"the login {name} gives", got)
  asks = lambda call: s.answer(s.ask(call, f"try: got = await {call}\nexcept Refused as why: got = str(why)\nanswer(got)"))
  law("may read now" in asks("allow('bob', 'read')"), "an agent takes no right")
  for call in "allow('bob', 'command')", "allow('eve', 'speak')": law("only a person gives a right" in asks(call), "an agent gave a right:", call)
  law("may command now" in s.send({"key": "back", "to": "main", "command": "/allow bob command"})[0].get("text", ""), "the owner gives it back")
  [got] = s.send({"key": "o", "to": "main", "command": f"/allow {ME} read"})
  law("refused" in got, "the owner lost a right:", got)
  s.again()
  law("kept" in s.send({"key": "later", "to": "main", "say": "y"}, who="bob")[0], "a right is gone after a kill")

@case
def keys(s):
  """A key of a guest opens this session alone and names one person, nobody is invited with a key that cannot be his, and his key goes once no session wants him."""
  s.gives("/config kits.invite.on yes")
  file, key = s.folder / "h/authorized_keys", lambda who: f"ssh-ed25519 {hashlib.sha256(who.encode()).hexdigest()}"
  for line, why in ("bob", "give his public key"), ("bob ssh-ed25519 short", "no public key"): law(why in s.gives(f"/invite {line}"), line, s.said("say"))
  law(not file.exists() and not s.person("bob"), "a wrong key let somebody in")
  got = s.gives(f"/invite bob {key('bob')} bob@home may=read")
  law("bob comes in with:\n    furb " in got and f":{s.work.resolve()}\n" in got, got)
  text = file.read_text()
  law(text.startswith('restrict,command="env FURB_HOME=') and text.endswith(f"/furb' socket bob\" {key('bob')} furb:bob\n") and text.count("\n") == 1 and file.stat().st_mode & 0o777 == 0o600, text)
  law("comes in" in s.gives("/invite bob") and "comes in" in s.gives(f"/invite bob {key('bob')}") and file.read_text() == text, "the same key again gives", file.read_text())
  law("that of bob" in s.gives(f"/invite eve {key('bob')}"), "one key names two")
  mine = f"# mine\n{key('ada')} laptop\n"
  file.write_text(mine + text)
  law("whole account" in s.gives(f"/invite eve {key('ada')}"), "a guest comes in as the owner")
  got = s.answer(s.ask("a", f"try: got = await invite('dan {key('dan')}')\nexcept Refused as why: got = str(why)\nanswer(got)"))
  law("only a person gives a right" in got and file.read_text() == mine + text, "an agent let somebody in:", got)
  s.allow("bob", "nothing")
  law("eve comes in" in s.gives(f"/invite eve {key('eve')}"), "no key comes after another")
  law("furb:bob" not in file.read_text() and file.read_text().startswith(mine) and file.read_text().endswith("furb:eve\n"), "the file of keys holds", file.read_text())

@case
def revoked(s):
  """A right that is taken away calls at once: on an open connection, on a command that runs, and on a question that waits for him."""
  s.allow("bob", "command")
  s.send({"key": "run", "to": "main", "command": "/bash echo $$ > begun; sleep 600"}, who="bob")
  s.send({"key": "asks", "to": "main", "ask": "work", "first_programs": ["await bash('echo $$ > asked; sleep 600')\nanswer('done')"]}, who="bob")
  s.until("work of his ask", 20, lambda: s.file("asked"))
  id = s.ask("a", "try: got = await ask(str, 'Q', '@bob')\nexcept Refused as why: got = str(why)\nanswer(got)"); s.question("Q")
  s.until("command", 20, lambda: s.file("begun"))
  link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(5)
  link.sendall(b'{"login": "bob"}\n{"entries": {}, "window": true}\n')
  s.until("window", 20, lambda: s.person("bob")["here"])
  began = time.monotonic()
  s.allow("bob", "nothing")
  got = b""
  while more := link.recv(1 << 16): got += more
  law(b"your invitation to this session ended" in got.splitlines()[-1] and time.monotonic() - began < 1, "his window heard", got[-300:], time.monotonic() - began)
  law("may not answer any more" in s.answer(id), "the question gave", s.answer(id))
  s.rest()
  for name in "begun", "asked": s.dies(name)
  law("why" in s.send({"login": "bob"})[0], "he came in again")

@case
def presence(s):
  """Who has a window open is here, a link that comes back at once is no news, and who left is told with the time since when, after a kill since the start."""
  s.allow("bob")
  def window():
    link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket"))
    link.sendall(b'{"login": "bob"}\n{"entries": {}, "window": true}\n')
    return link
  link = window(); s.until("arrival", 20, lambda: s.person("bob")["here"])
  link.close(); time.sleep(1); link = window(); time.sleep(11)
  law(s.person("bob")["here"] and not s.person("bob")["gone"], "a short loss of the link is told:", s.person("bob"))
  s.end(); left = time.time(); link.close(); s.begin_again(); back = time.time()
  gone = s.until("departure", 20, lambda: s.person("bob")["gone"])
  law(left <= gone <= back and not s.person("bob")["here"], "he is gone since", gone, "and the daemon ended at", left, "and began again before", back)
  law(not s.said("reply"), "a model was asked")

@case
def bad(s):
  """A call with words of another type ended the session for ever, or emptied a file."""
  (s.work / "kept").write_text("keep")
  id = s.ask("a", """got = []
await read("kept")
for one in files("some.txt"), call("write", "kept", None, ".", None), call("bash", 1), call("nothing"):
  try: got.append(await one)
  except Refused as why: got.append("refused")
answer(got)""")
  got = s.answer(id)
  law(got == ["refused"] * 4 and s.file("kept") == "keep", "the agent reads", got, "and the file holds", repr(s.file("kept")))

@case
def again(s):
  """A question from the command line printed the answer to the same question before it."""
  (s.folder / "h/kits/scripted/words").write_text("import re\nn = len([t for t in history if t[0].startswith('ask') and 'repeat' in t[1]])\nanswer(f'answer {n}')")
  got = [subprocess.run([FURB, "ask", "repeat"], cwd=s.work, env=s.env, capture_output=True, text=True, timeout=30).stdout.strip() for _ in range(2)]
  law(got == ["answer 1", "answer 2"], "the answers are", got)

@case
def itself(s):
  """A program that waited for itself, or two that waited for each other, made each later step fail, and nobody heard of it."""
  one = s.ask("a", "got = (await bash('while ! test -f go; do sleep 0.01; done; echo packed')).strip()\nanswer(got)")
  s.until("command", 20, lambda: any(name.startswith("bash") for _, name in s.calls()))
  two = s.ask("b", "try: await asyncio.gather(*running.values(), return_exceptions=True)\nexcept Refused as why: answer(str(why))\nelse: answer('it waited')")
  law("wait for itself for ever" in s.answer(two, most=10), "who waits for itself reads", s.said("answer"))
  first = s.ask("c", "first = asyncio.current_task()\nwhile 'second' not in globals(): await asyncio.sleep(0.05)\ntry: await asyncio.gather(second)\nexcept Refused as why: answer(str(why))\nelse: answer('went on')")
  second = s.ask("d", "second = asyncio.current_task()\nwhile 'first' not in globals(): await asyncio.sleep(0.05)\ntry: await asyncio.gather(first)\nexcept Refused as why: answer(str(why))\nelse: answer('went on')")
  got = sorted([s.answer(first, most=10), s.answer(second, most=10)], key=len)
  law(got[0] == "went on" and "wait for each other for ever" in got[1], "two that wait for each other read", got)
  (s.work / "go").touch()
  law(s.answer(one, most=10) == "packed", "the program beside them gave", s.said("answer"))
  s.rest()
  law(not s.rows("select 1 from log where undone is not null"), "steps were cut", s.rows("select kind, undone from log where undone is not null"))

@case
def alone(s):
  """A stop of a program that waited for others stopped all of them, and the program itself went on."""
  one = s.ask("a", "got = (await bash('while ! test -f go; do sleep 0.01; done; echo packed')).strip()\nanswer(got)")
  s.until("command", 20, lambda: any(name.startswith("bash") for _, name in s.calls()))
  for n, wait in enumerate(("for t in others: await t", "await asyncio.gather(*others)", "await asyncio.gather(*others, bash('sleep 30'))", "async with asyncio.timeout(0.2): await asyncio.gather(*others)")):
    two = s.ask(f"b{n}", f"others = [t for name, t in running.items() if name != program.get()]\nown{n} = program.get()\ntry:\n  {wait}\nexcept BaseException as why: answer(type(why).__name__)\nelse: answer('it waited')")
    if n < 3: s.send({"key": f"stop{n}", "to": "main", "stop": s.answer(s.ask(f"n{n}", f"while 'own{n}' not in globals(): await asyncio.sleep(0.02)\nanswer(own{n})"))})
    law(s.answer(two, most=10) == ("CancelledError" if n < 3 else "TimeoutError"), "the program that is stopped gives", s.said("answer"))
  (s.work / "go").touch()
  law(s.answer(one, most=10) == "packed", "the program that it waited for gave", s.said("answer"))

@case
def undone(s):
  """When each step of an agent failed, whatever its event was, the agent stood still for ever and read nothing of it."""
  told = s.ask("b", "x = 41\nawait bash('while ! test -f go; do sleep 0.01; done; echo hi')", "answer(x)")
  s.until("command", 20, lambda: any(name.startswith("bash") for _, name in s.calls()))
  deep = s.ask("a", """class Stuck(asyncio.Future):
  def cancel(self, msg=None): raise ValueError("it holds on")
await Stuck()""", "answer([t[1][-300:] for t in history if t[0].startswith('from') and 'it holds on' in t[1]])")
  s.until("programs that wait", 20, lambda: len([1 for said, in s.rows("select waits from life") for _ in json.loads(said)]) == 2)
  (s.work / "go").touch()
  x = s.answer(told, most=30)
  s.until("a step that failed", 30, lambda: s.rows("select 1 from log where undone is not null"))  # only once nothing runs beside that program
  why = s.answer(s.ask("d", "answer([t[1] for t in history + inbox if t[0] == 'furb'])"), most=30)
  ends = s.answer(s.ask("ends", "answer([t[1].strip().split('\\n')[-1] for t in history + inbox if t[0][:4] == 'bash' or t[1].startswith('$ while')])"), most=30)
  law(x == 41 and ends == ["hi"], "of the command and the names there is left", x, ends)
  law(len(why) == 1 and "it holds on" in why[0] and "were let go: reply" in why[0].replace("first_programs", "reply"), "the agent reads", why)
  law(s.answer(deep, most=20) == [], "a program that was let go ran on:", s.said("answer"))
  s.again()
  law(s.answer(s.ask("c", "answer(x + 1)")) == 42, "after that the agent gives", s.said("answer"))

@case
def chance(s):
  """Each new session drew the same numbers, and so did a copy of an agent."""
  draw = "answer([random.random(), uuid.uuid4().hex, os.urandom(4).hex()])"
  word = "import os\nawait bash(f'echo {uuid.uuid4().hex} {random.random()}')\n" + draw
  mine, other = s.answer(s.ask("a", word)), Play("chance2")
  try: its = other.answer(other.ask("a", word))
  finally: other.daemon.kill(); other.daemon.wait(); shutil.rmtree(other.folder, ignore_errors=True)
  law(not {*mine} & {*its}, "two sessions draw", mine, its)
  law(s.answer(s.ask("b", "answer(await fork('kid'))")) == "kid", "the copy has another name")
  s.rest()
  got = [s.answer(s.ask(f"c{agent}", draw, to=agent), agent) for agent in ("main", "kid")]
  law(not {*got[0]} & {*got[1]}, "an agent and its copy draw", got)
  s.again()
  law(s.answer(s.ask("d", "answer('played')")) == "played", "the session does not play again")

@case
def early(s):
  """The first command of a new session was refused, since its agent had not told its commands yet."""
  s.end(); shutil.rmtree(s.place); shutil.rmtree(s.folder / "h/snapshots")  # so its first agent takes a while to begin
  s.start(); s.until("socket", 120, s.open)
  got = s.send({"key": "x", "to": "main", "command": "/run 40 + 2"}, {"key": "y", "to": "main", "command": "/none"}, most=60)
  law("kept" in got[0], "the first commands are", got)
  late = [got[1]["why"]] if "why" in got[1] else []  # an agent that told its commands in between refuses it at once
  told = s.until("answers", 20, lambda: len(all_ := [said[4].strip() for said in s.said("say")] + late) == 2 and all_)
  law(told == ["42", "no command has the name /none"], "the answers are", told)
  law(s.rows("select 1 from log as a join log as b on b.kind = 'created' where a.kind = 'command' and a.row > b.row"), "a command came before the creation")

@case
def newer(s):
  """A copy that a kill and a new build kept from its creation went on as its source, and one that was asked before that forgot the ask, so who asked waited for ever."""
  s.answer(s.ask("a", """n = 0
for i in range(1_500_000): n += i
async def later():
  await asyncio.sleep(1)
  await bash(f'echo {me.name} >> effect')
task = asyncio.create_task(later())
a = fork('kid')
answer(1)"""))
  s.until("copy", 40, lambda: s.stands("kid"))
  s.end()
  law(not s.created("kid"), "the copy was created before the kill, so this proves nothing")
  law(s.file("effect") is None, "the timer of the source was over, so this proves nothing")
  time.sleep(1)
  root = s.folder / "newer"
  sources(root)
  with open(root / "crates/furb-agent/interpreter/kernel.py", "a") as text: text.write("\n# newer\n")
  s.env = {**s.env, "FURB_ROOT": str(root)}
  s.begin_again()
  law(s.answer(s.ask("b", "answer(me.name)", to="kid"), "kid", 30) == "kid", "the copy takes itself for", s.said("answer", "kid"))
  s.until("effect", 20, lambda: s.file("effect")); s.rest()
  law(s.file("effect").split() == ["main"], "the program of the source ran in", s.file("effect").split())
  law(s.answer(s.ask("c", "answer(furb.source[:8])")) == '"""furb:', "after another kernel the engine says that it is", s.said("answer"))
  texts = lambda: s.rows("select count(*) from log where kind = 'furb'")[0][0]
  was = texts()
  s.again(); s.answer(s.ask("d", "answer(1)"))
  law(was and texts() == was, "one more start gives the same texts again:", was, texts())

@case
def stillborn(s):
  """An agent that could not begin kept its name and stood there for ever."""
  [snapshot] = [p for p in (s.folder / "h/snapshots").iterdir() if "window" not in p.name]
  snapshot.unlink(); snapshot.mkdir()  # furb sets a file aside that it cannot use, but not a folder that stands there
  word = "try: got = await start_agent('kid')\nexcept Refused as why: got = f'refused: {why}'\nanswer(got)"
  law(s.answer(s.ask("a", word), most=40).startswith("refused: "), "an agent that cannot begin gives", s.said("answer"))
  snapshot.rmdir()
  law(s.answer(s.ask("b", word), most=40) == "kid", "the next one gives", s.said("answer"))
  law(s.answer(s.ask("c", "answer(me.name)", to="kid"), "kid", 40) == "kid", "it takes itself for", s.said("answer", "kid"))

@case
def named(s):
  """An agent whose name was that of a file of the session, such as its socket, ended the daemon."""
  for label in "socket", "lock":
    law((s.place / label).exists(), "no file is named", label, "so this proves nothing")
    law(s.answer(s.ask(label, f"answer(await start_agent({label!r}))")) == f"{label}2", "the agent is named", s.said("answer")[-1])
  s.rest(); s.again()
  law(s.answer(s.ask("a", "answer(me.name)", to="socket2"), "socket2") == "socket2", "after a start it says", s.said("answer", "socket2"))

@case
def damaged(s):
  """A folder that looks like a cache held the only texts of each agent, and a snapshot that was cut was taken for a whole one."""
  s.answer(s.ask("a", "x = 41\nanswer(x)")); s.rest()
  at = s.folder / "h/snapshots"
  def one():
    [path] = [p for p in at.iterdir() if "window" not in p.name and ".aside" not in p.name]
    return path
  whole = one().read_bytes()
  harms = {"gone": lambda: shutil.rmtree(at), "cut": lambda: one().write_bytes(whole[:len(whole) // 2]), "empty": lambda: one().write_bytes(b""), "changed": lambda: one().write_bytes(whole[:9_000_000] + b"?" * 5000 + whole[9_005_000:])}
  for how, harm in harms.items():
    s.end(); harm(); [saved.unlink() for saved in s.folder.rglob("pages")]; s.begin_again()  # an agent with a saved memory reads no snapshot
    law(s.answer(s.ask(how, "answer(x + 1)"), most=40) == 42, "with a snapshot that is", how, "the agent says", s.said("answer"))
    law(one().read_bytes() == whole, "a snapshot that was", how, "is made as another one")

@case
def history(s):
  """A write that was stopped kept the next one of its file from its turn, and two names of one file were two files."""
  law(s.answer(s.ask("a", "a = write('g', '1'); stop(a.id)\nawait write('g', '2')\nanswer('written')")) == "written" and s.file("g") == "2", "after a stopped write the file holds", s.file("g"))
  (s.work / "f").write_text("AB"); (s.work / "l").symlink_to("f")
  for n in range(6):
    got = s.answer(s.ask(f"l{n}", f"""t, u = await asyncio.gather(read("f"), read("l"))
got = await asyncio.gather(write(t.replace("A", "A{n}")), write(u.replace("B", "B{n}")), return_exceptions=True)
answer([x if isinstance(x, str) else ["refused", str(x)] for x in got])"""))
    law(sum(isinstance(x, str) for x in got) == 1, "of two writes by two names there held", got)

@case
def tables(s):
  """A log of another build was opened as if it were known, or was changed on the way to the refusal."""
  law(s.answer(s.ask("a", "x = 41\nanswer(x)")) == 41, "the first answer is", s.said("answer")); s.rest()
  def change(sql):
    db = sqlite3.connect(s.place / "main/log", isolation_level=None)
    try: return db.execute(sql).fetchall()
    finally: db.close()
  now = change("pragma user_version")[0][0]
  law(now > 0, "the log has no version")
  s.end()
  for version in (*range(now), now + 1):
    change(f"pragma user_version = {version}")
    asked = subprocess.run([FURB, "ask", "who"], cwd=s.work, env=s.env, capture_output=True, text=True, timeout=60)
    law(asked.returncode and f"has the version {version}," in asked.stderr, "of a log of version", version, "furb says", asked)
    law(change("pragma user_version") == [(version,)], "a log of version", version, "has another version now")
  change(f"pragma user_version = {now}")
  s.begin_again()
  law(s.answer(s.ask("c", "answer(x)")) == 41, "after all of them", s.said("answer"))

@case
def between(s):
  """A write put its text over one that came while it waited or while it was made."""
  mine = lambda name: json.loads(s.rows(f"select said from entry where row = {int(name[5:])}")[0][0])[2] == "p"  # a kit writes too
  planned = lambda: [name for name, state in s.rows("select name, state from call") if name.startswith("write") and (state or "")[:1] == "[" and mine(name)]
  (s.work / "p").write_text("A")
  with turn(s.work):
    id = s.ask("a", "t = await read('p')\ntry: await write(t.replace('A', 'mine')); got = 'written'\nexcept Refused as why: got = str(why)\nanswer(got)")
    s.until("plan of the write", 20, planned)
    (s.work / "p").write_text("theirs")
  law("changed while it was written" in s.answer(id), "a text that came between the plan and the write:", s.said("answer"))
  (s.work / "p").write_text("A")
  with turn(s.work):
    id = s.ask("b", "await read('p')\na = write('p', 'mine')\nawait bash('while ! test -f swapped; do sleep 0.01; done')\nseen = str(await read('p'))\nawait bash('echo > known')\ntry: await a; got = 'written'\nexcept Refused as why: got = str(why)\nanswer([seen, got])")
    [name] = s.until("plan of the write", 20, planned)
    (s.work / "p").write_text("theirs"); (s.work / "swapped").touch()
    s.until("look at the new text", 20, lambda: s.file("known"))
    s.end()
  db = sqlite3.connect(s.place / "main/log")
  with db: db.execute("update call set state = ? where name = ?", (json.dumps(json.loads(dict(db.execute("select name, state from call"))[name])[1]), name))  # as a kill before the plan leaves it
  db.close()
  s.begin_again()
  seen, got = s.answer(id)
  law(seen == "theirs" and got != "written" and s.file("p") == "theirs", "a write that began before its agent saw the text of another:", seen, got, "and the file holds", s.file("p"))
@case
def retired(s):
  """An agent that was ended went on with its command, left its asker waiting for ever, or gave its name to the next one."""
  id = s.ask("a", """kid = await start_agent('kid')
asked = ask(str, 'work', kid, first_programs=["bash('echo $$ > begun; sleep 600')\\nawait ask(str, 'Q', '@people')"])
await bash('while ! test -f begun; do sleep 0.01; done')
before = [m['name'] for m in await agents()]
await retire(kid)
try: got = await asked
except Refused as why: got = str(why)
answer([before, got, [m['name'] for m in await agents()], 'work' in await read('agent://kid'), await start_agent('kid')])""")
  law(s.answer(id, most=40) == [["kid", "main"], "kid has ended before it answered this", ["main"], True, "kid2"], "the asker got", s.said("answer"))
  got = s.send({"key": "x", "to": "kid", "ask": "hi", "answer_type": "str"})
  law("refused" in got[0], "an agent that has ended was asked:", got)
  s.rest(); s.again(); s.rest()
  s.dies("begun")
  law(s.answer(s.ask("b", "answer([m['name'] for m in await agents()])")) == ["kid2", "main"], "after a start there live", s.said("answer"))

@case
def leaves(s):
  """An agent that ends itself has nobody left who hears that it did, so its call stayed open."""
  id = s.ask("a", "try: got = await ask(str, 'end', await start_agent('kid'), first_programs=['await retire(me.name)'])\nexcept Refused as why: got = str(why)\nanswer(got)")
  law(s.answer(id, most=40) == "kid has ended before it answered this", "the asker got", s.said("answer"))
  s.rest(); s.again(); s.rest()

@case
def halfway(s):
  """A kill in the middle of the end of an agent left some of its calls open."""
  import signal, struct
  for n in range(8):
    id = s.ask(f"r{n}", f"""kid = await start_agent('kid')
asked = ask(str, 'work', kid, first_programs=["for i in range(5): bash('sleep 60')\\nawait bash('touch up{n}; sleep 60')"])
await bash('while ! test -f go{n}; do sleep 0.01; done')
await retire(kid)
try: await asked
except Refused: answer({n})""")
    s.until("work of the agent", 40, lambda: s.file(f"up{n}") is not None)
    held = [struct.unpack_from("<I", claim.read_bytes())[0] for claim in s.place.glob("*/jobs/*/claim") if claim.parts[-4] != "main" and not (claim.parent / "end").exists()][::2]
    for pid in held: os.kill(pid, signal.SIGSTOP)  # so every second command cannot end before the kill, however quick the machine is
    (s.work / f"go{n}").touch()
    s.until("retire", 20, lambda: [said for said in s.said("talk") if "end" in said[3]][n:])
    time.sleep(0.02 * n)
    s.end()
    for pid in held: os.kill(pid, signal.SIGCONT)
    law(held and any(agent != "main" for agent, _ in s.calls()), "the kill met no end under way, so this proves nothing:", held, s.calls())
    s.begin_again()
    law(s.answer(id, most=40) == n, "the asker got", s.said("answer"))
    s.rest()
    lives = [agent for agent in s.agents() if not s.rows("select ended from life", agent)[0][0]]
    law(lives == ["main"], "there live", lives)
    law(not s.calls(), "of an agent that ended there stand open", s.calls())

@case
def filtered(s):
  """A copy that was killed between its making and its creation read what its filter had left out, or a filter that fails left an agent behind."""
  s.answer(s.ask("old", "answer(1)"))
  id = s.ask("a", """n = 0
for i in range(1_500_000): n += i
other = asyncio.create_task(asyncio.sleep(0.5))
answer(await fork('kid', keep=[]))""")
  s.until("copy", 40, lambda: s.stands("kid"))
  s.end()
  law(not s.created("kid"), "the copy was created before the kill, so this proves nothing")
  s.begin_again()
  law(s.answer(id, most=60) == "kid", "the copy is named", s.said("answer"))
  seen = "answer([me.name, any(t[0] == 'past' for t in history), any('asks: answer with' in t[1] and t[1].startswith('old') for t in history)])"
  law(s.answer(s.ask("b", seen, to="kid"), "kid", 60) == ["kid", True, False], "the copy reads", s.said("answer", "kid"))
  law(s.answer(s.ask("c", seen)) == ["main", False, True], "its source reads", s.said("answer"))
  law(s.answer(s.ask("d", "try: await fork('bad', keep=lambda history: 1 / 0)\nexcept ZeroDivisionError: answer('raised')")) == "raised", "the fault of a filter", s.said("answer"))
  law(not s.stands("bad"), "a filter that fails left an agent")

@case
def streamed(s):
  """A statement waited for the end of its reply, ran again after a kill, or ran while the one before it still waited."""
  (s.folder / "h/kits/scripted/words").write_text("""await bash('echo one >> effect')
\fawait bash('echo two >> effect; while ! test -f gate; do sleep 0.01; done')
await bash('echo three >> effect')
\fanswer(str(await read('effect')))
---
await bash('echo four >> effect')
x = = 1
\fawait bash('echo never >> effect')
---
answer('mended')""")
  writes = lambda: any(name.startswith("reply") for _, name in s.calls())
  id = s.ask("a")
  s.until("first statement", 20, lambda: s.file("effect") == "one\n")
  law(writes(), "the first statement ran, and its reply had ended")
  s.again()
  (s.folder / "go0.1").touch()
  s.until("second statement", 20, lambda: s.file("effect") == "one\ntwo\n")
  law(writes(), "the second statement ran, and its reply had ended")
  s.again()
  (s.folder / "go0.2").touch()
  s.until("end of the reply", 20, lambda: not writes())
  law(s.file("effect") == "one\ntwo\n", "a statement ran before the one that it follows had ended:", s.file("effect"))
  (s.work / "gate").touch()
  law(s.answer(id) == "one\ntwo\nthree\n", "the reply saw", s.said("answer"))
  s.rest()
  law(s.answer(s.ask("b")) == "mended", "after a fault of form its model was not asked again:", s.said("answer"))
  s.rest()
  law(s.file("effect") == "one\ntwo\nthree\nfour\n", "with a fault after the fourth statement the effects are", s.file("effect"))
  law((got := s.rows("select sum(replies), sum(read), sum(written), sum(new) from spent")) == [(3, 900, 90, 4)], "with one reply of three that a fault stopped the cost is", got)


@case
def setup(s):
  """An agent was asked before the programs of its setup had ended, and a copy of another agent took the model of who made it."""
  got = s.answer(s.ask("a", """kid = await start_agent('kid', model='scripted-kid', first_programs=["await bash('sleep 0.3; echo made > made')\\nready = 7"])
got = await ask(int, 'ready', kid, first_programs=['answer(ready)'])
twin = await fork('twin', source=kid)
answer([got, await ask(str, 'model', twin, first_programs=['answer(me.model)'])])"""), most=60)
  law(got == [7, "scripted-kid"], "the agents gave", got)
@case
def halts(s):
  """An agent that could not go on left who asked it waiting, with no word of it."""
  id = s.ask("a", "kid = await start_agent('kid')\nawait ask(str, 'work', kid, first_programs=[\"await bash('touch up; sleep 60')\"])")
  s.until("work of the agent", 40, lambda: s.file("up") is not None)
  s.end()
  db = sqlite3.connect(s.place / "kid/log")
  with db: law(db.execute("update log set said = replace(said, 'sleep 60', 'sleep 61') where kind = 'bash' and said like '%sleep 60%'").rowcount == 1, "its past was not changed, so this proves nothing")
  db.close(); (s.place / "kid/pages").unlink(missing_ok=True)  # a saved memory that holds the row plays nothing of it
  s.begin_again()
  s.send({"key": "x", "to": "kid", "ask": "hi", "answer_type": "str"})
  s.until("word of it", 30, lambda: [1 for said in s.said("done", calls=False) if "kid cannot go on" in str(said[3])])
  law([m["halted"] is not None for m in s.answer(s.ask("b", "answer(await agents())")) if m["name"] == "kid"] == [True], "agents() shows", s.said("answer"))
  why = next(said[3] for said in s.said("done", calls=False) if "kid cannot go on" in str(said[3]))
  law(way := re.search(r"/back \d+", why), "no way on stands in", why)
  s.send({"key": "far", "to": "kid", "command": "/back 9999"}, {"key": "on", "to": "kid", "command": way[0]})
  s.until("way back", 30, lambda: s.said("back", "kid", calls=False))
  law(s.answer(s.ask("c", "answer(3)", to="kid"), "kid") == 3, "after the way back the agent says", s.said("answer", "kid"))
  left = [f"bash{row}" for [row] in s.rows("select row from entry where kind = 'bash' and said like '%touch up; sleep%'", "kid")]
  law(left and not any(name in left for of, name in s.calls() if of == "kid"), "what it left still runs", s.calls())  # a kit has commands of its own
  s.send({"key": "end", "to": "main", "stop": id})
  def asked():
    """main has no answer for kid, and nothing waits for the whole, so a person is asked and nobody else."""
    [of] = {said[1] for said in s.said("ask", calls=False) if said[5] == "kid"}
    return [name for agent, name in s.calls() if agent == "main"] == [s.question(f"{of} cannot go on: two replies did nothing. What now?")]
  s.until("one question to the people", 20, lambda: s.said("ask", calls=False)[-1][5] == "kid" and asked()); time.sleep(1); law(asked(), "after the question there runs", s.calls())
  s.again()
  law(s.answer(s.ask("d", "answer(4)", to="kid"), "kid") == 4, "after a start it says", s.said("answer", "kid"))

@case
def shared(s):
  """Two programs awaited one command, and a stop of one ended the other and the command."""
  for n, wait in enumerate(("await one", "await asyncio.gather(one)", "async with asyncio.timeout(0.3): await one")):
    first = s.ask(f"a{n}", f"one = bash('while ! test -f go{n}; do sleep 0.01; done; echo packed')\nfirst{n} = program.get()\nwhile 'second{n}' not in globals(): await asyncio.sleep(0.02)\ntry: {wait if n < 2 else 'await one'}\nexcept BaseException as why: answer(type(why).__name__)" if n < 2 else
      f"one = bash('while ! test -f go{n}; do sleep 0.01; done; echo packed')\nfirst{n} = program.get()\nwhile 'second{n}' not in globals(): await asyncio.sleep(0.02)\ntry:\n  {wait}\nexcept BaseException as why: answer(type(why).__name__)")
    second = s.ask(f"b{n}", f"while 'first{n}' not in globals(): await asyncio.sleep(0.02)\nsecond{n} = program.get()\nanswer((await one).strip())")
    name = s.answer(s.ask(f"c{n}", f"while 'second{n}' not in globals(): await asyncio.sleep(0.02)\nawait asyncio.sleep(0.1)\nanswer(first{n})"))
    if n < 2: s.send({"key": f"stop{n}", "to": "main", "stop": name})
    law(s.answer(first) == ("CancelledError" if n < 2 else "TimeoutError"), "the program that is stopped gives", s.said("answer"))
    (s.work / f"go{n}").touch()
    law(s.answer(second, most=10) == "packed", "the program beside it gave", s.said("answer"))
  law(not s.said("stop"), "the command was stopped", s.said("stop"))

@case
def owner(s):
  """The end of a command that a person had left to run woke the model, and he was not told of it."""
  for n, (kill, ends) in enumerate(((False, "echo ok"), (True, "sleep 1; echo ok"))):
    [got] = s.send({"key": f"x{n}", "to": "main", "command": f"/run bg = bash('{ends}')"})
    name = f"command{got['row']}"
    if kill:
      s.until("command", 20, lambda: any(name.startswith("bash") for _, name in s.calls())); s.again()
    told = s.until("end of the command", 20, lambda: len(all_ := [said for said in s.said("say") if said[3] == name]) == 2 and all_)
    [bash] = [f"bash{row}" for row, said in s.rows("select row, said from entry where kind = 'bash'") if json.loads(said)[1] == name]
    law([said[1:5] for said in told] == [[name, f"@{ME}", name, "done"], [name, f"@{ME}", name, f"{bash}: $ {ends}\nok"]], "he is told", told)
  s.rest()
  law(not s.said("reply"), "a model was asked", s.said("reply"))

@case
def scratch(s):
  """Two sessions, and two agents of one, named a folder in $TMPDIR by their ask, such as ask8, and met there: write() refused the file of the other."""
  shared, other = s.folder / "shared", Play("scratch2")
  shared.mkdir()
  try:
    for one in s, other: one.env["TMPDIR"] = str(shared); one.again()
    s.answer(s.ask("begin", "answer(await start_agent('kid'))"))
    got = {who: one.answer(one.ask(who, f"""at = (await bash('mkdir -p "$TMPDIR/ask8" && cd "$TMPDIR/ask8" && pwd')).strip()
try:
  await write(at + "/cases.py", "{who}")
  got = str(await read(at + "/cases.py"))
except Refused as why: got = f"refused: {{why}}"
answer([at, got])""", to=to), to) for who, one, to in (("a", s, "main"), ("b", other, "main"), ("c", s, "kid"))}
    law(all(text == who for who, (_, text) in got.items()) and len({at for at, _ in got.values()}) == 3, "the three agents have", got)
    s.rest(); s.again()
    law(s.answer(s.ask("again", "answer(await bash('cat \"$TMPDIR/ask8/cases.py\"'))")).strip() == "a", "after a start it holds", s.said("answer")[-1])
    s.answer(s.ask("shut", "await bash('mkdir \"$TMPDIR/shut\" && touch \"$TMPDIR/shut/in\" && chmod 500 \"$TMPDIR/shut\"')\nanswer(1)", to="kid"), "kid"); s.rest()
    s.answer(s.ask("end", "await retire('kid', delete=True)\nanswer(1)"))
    s.until("end of the folder of the agent", 20, lambda: not (s.place / "kid").is_dir())
  finally:
    over(other); shutil.rmtree(other.folder, ignore_errors=True)

@case
def forgets(s):
  """After forget() a model was asked with the turns that it had before, so it did its last program again."""
  (s.folder / "h/kits/scripted/words").write_text("answer('short') if in_history('past') else print('read')\n---\nforget(lambda history: history[:1], 'in short')\n---\nanswer('asked with what it forgot')")
  [got] = s.send({"key": "a", "to": "main", "ask": "work", "answer_type": "str"})
  law(s.answer(f"ask{got['row']}") == "short", "the model was", s.said("answer"))
  s.again()
  (s.folder / "h/kits/scripted/words").write_text("answer(len(history))")
  asks = lambda: s.said("reply")[-1]
  [got] = s.send({"key": "b", "to": "main", "ask": "more", "answer_type": "int"})
  s.answer(f"ask{got['row']}")
  law(asks()[3] > 0, "after a start the model was asked with nothing of what its provider has", asks()[:4])

@case
def long(s):
  """The middle of a long message was cut out of what an agent reads, and nothing gave it back."""
  middle = "\n".join(f"{n:05d} fine" for n in range(9000)).replace("04500 fine", "04500 needle")
  [got] = s.send({"key": "m", "to": "main", "say": middle})
  id = s.ask("a", """at = next(re.search(r'agent://\\S+/\\d+', t[1])[0] for t in history + inbox if 'characters hidden' in t[1])
gone = bash('seq 1 9000; exit 0')
await bash('while ! test -f go; do sleep 0.01; done')
bad = []
for path in 'agent://main/99999', 'agent://main/0', 'agent://none/1':
  try: await read(path)
  except Refused as why: bad.append(str(why))
log = await read(at)
answer([len(log), log.path, [r for r in log.lines if 'needle' in r], len(bad)])""")
  (s.work / "go").touch()
  law(s.answer(id) == [len(middle), f"agent://main/{got['row']}", ["04500 needle"], 3], "the agent finds", s.said("answer"))
  id = s.ask("b", "bash('seq 1 9000')", "at = next(re.search(r'agent://\\S+/\\d+', t[1])[0] for t in history[::-1] + inbox if t[0].startswith('bash') and 'characters hidden' in t[1])\nanswer((await read(at)).lines[4499])")
  law(s.answer(id) == "4500", "of an output that nobody awaited the agent finds", s.said("answer"))

@case
def far(s):
  """A home whose path is too long for a socket ended the daemon, and nobody was told why."""
  env = {**s.env, "FURB_HOME": str(s.folder / ("deep" * 25))}
  asked = subprocess.run([FURB, "ask", "who"], cwd=s.work, env=env, capture_output=True, text=True, timeout=60)
  law(asked.returncode and "too long for a socket" in asked.stderr and "FURB_HOME" in asked.stderr, "furb says", asked)

@case
def protocol(s):
  """A client of another version was refused whole, and lost its link."""
  got = s.send({"key": "a", "to": "main", "say": "hello", "colour": "red"}, {"look": "7", "files": ["*"], "most": 1, "depth": 3}, {"key": "b", "to": "main", "say": "still here"})
  law(sum("kept" in one for one in got) == 2 and any("seen" in one for one in got), "a message with an unknown field, a look with one and a message give", got)

@case
def unsaid(s):
  """A command that failed ended `furb say` as one that held, and one whose agent ended or went back left who gave it waiting for ever."""
  cli = lambda *words: subprocess.Popen([FURB, *words], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  def end(one):
    try: out, err = one.communicate(timeout=20)
    except subprocess.TimeoutExpired: one.kill(); law(False, one.args, "waits for ever")
    return one.returncode, out.strip(), err.strip()
  def begun(kind, text):
    return s.until(text, 20, lambda: s.rows(f"select row from entry where kind = '{kind}' and cause = 0 and undone is null and said like '%{text}%'"))[-1][0]
  law(end(cli("say", "/run 40 + 2")) == (0, "42", ""), "a command that holds")
  got = end(cli("say", "/run 1 / 0"))
  law(got[:2] == (1, "") and "ZeroDivisionError" in got[2], "a command that fails gives", got)
  one = cli("say", "/run await asyncio.sleep(61)"); s.send({"key": "stop", "to": "main", "stop": f"command{begun('command', 'sleep(61)')}"})
  law(end(one)[0] == 1, "a command that is stopped ends well")
  one = cli("say", "/run await asyncio.sleep(62)")
  got = end(cli("say", f"/rewind {begun('command', 'sleep(62)')}"))
  law(got[0] == 0 and "Rewound to before" in got[1], "going back gives", got)
  got = end(one)
  law(got[0] == 1 and "went back" in got[2], "a command that the agent left gives", got)
  (s.folder / "h/kits/scripted/words").write_text("await asyncio.sleep(64)")
  one = cli("ask", "work of an hour"); s.send({"key": "stop ask", "to": "main", "stop": f"ask{begun('ask', 'work of an hour')}"})
  got = end(one)
  law(got[0] == 1 and "told to stop" in got[2], "furb ask whose question is stopped gives", got)
  (s.folder / "h/kits/scripted/words").write_text("pass")
  s.answer(s.ask("a", "answer(await start_agent('kid'))"))
  s.until("creation of kid", 20, lambda: s.created("kid")); s.rest()
  link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(20)
  link.sendall(b'{"key": "c", "to": "kid", "command": "/run await asyncio.sleep(63)"}\n')
  s.until("command of kid", 20, lambda: s.said("command", "kid", calls=False))
  s.send({"key": "end", "to": "kid", "end": "keep"})
  got = b""
  while b'"ended":"c"' not in got and (more := link.recv(1 << 16)): got += more
  law(b"has ended" in got, "a command to an agent that ended gives", got)

@case
def misspelled(s):
  """A line whose words nobody knows got no answer, so who wrote it took it for heard."""
  [got] = s.send({"key": "k", "to": "main", "sya": "hi"}, most=5)
  law(got.get("refused") == "k" and "sya" in got["why"], "the line gives", got)
  law("kept" in s.send({"key": "k", "to": "main", "say": "hi"})[0], "its key is taken after that")

@case
def deaf(s):
  """A client that asked again and again and read nothing filled the memory of the daemon."""
  s.answer(s.ask("a", "for n in range(8): await bash(f\"head -c 900000 /dev/zero | tr '\\\\0' {n}\")\nanswer(1)"), most=60); s.rest()
  size = lambda: int(subprocess.run(["ps", "-o", "rss=", "-p", str(s.daemon.pid)], capture_output=True, text=True, check=True).stdout) / 1024
  was, link = size(), socket.socket(socket.AF_UNIX)
  link.connect(str(s.place / "socket")); link.settimeout(30)
  link.sendall(b'{"view": "main", "before": null, "most": 4000}\n' * 400)
  for n in range(5): s.send({"key": f"n{n}", "to": "main", "say": "still here"}); time.sleep(0.3)
  law(size() < was + 100, "the daemon takes", size(), "MB, and took", was)
  came = (one for one in link.makefile("rb") if one.startswith(b'{"past"'))
  for _ in range(400): next(came)
  link.close()

@case
def private(s):
  """Each user of the machine could read what people and models said."""
  law((s.place.parent.stat().st_mode & 0o077) == 0, "the folder of all sessions has the mode", oct(s.place.parent.stat().st_mode))

@case
def waiting(s):
  """Reads of a pipe that nobody wrote to waited for ever, and took the place of all other work."""
  os.mkfifo(s.work / "pipe")
  got = s.answer(s.ask("a", "answer({str(x) for x in await asyncio.gather(*[read('pipe') for _ in range(300)], return_exceptions=True)} and [str(x) for x in await asyncio.gather(read('pipe'), write('pipe', 'x'), return_exceptions=True)])"), most=60)  # the fault waits for ever, and 300 reads took 15 s on a busy machine
  law(all("a pipe" in x for x in got), "a read of a pipe and a write of one give", got)

@case
def moved(s):
  """The folder of a session was moved away under its daemon, which went on to say that it kept what stood nowhere, and its commands ran on."""
  s.ask("a", "await bash('echo $$ > pid; sleep 60')")
  pid = int(s.until("command", 20, lambda: s.file("pid")))
  link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(20)
  away = s.place.with_name("away"); s.place.rename(away)
  link.sendall(b'{"key": "k", "to": "main", "say": "precious"}\n')
  got = b""
  with contextlib.suppress(OSError):
    while more := link.recv(65536): got += more
  law(b"kept" not in got, "of a folder that is gone the session says", got)
  s.daemon.wait(10)
  law("moved, deleted or replaced" in (s.folder / "daemon.log").read_text(), "the daemon says", s.told())
  end = time.monotonic() + 10
  while time.monotonic() < end and not subprocess.run(["ps", "-p", str(pid)], capture_output=True).returncode: time.sleep(0.1)
  law(subprocess.run(["ps", "-p", str(pid)], capture_output=True).returncode, "its command runs on")
  law(not s.place.exists(), "the folder came back with", [*s.place.rglob("*")] if s.place.exists() else None)
  away.rename(s.place); s.begin_again()
  law("kept" in s.send({"key": "k", "to": "main", "say": "precious"})[0], "the message is not taken by the next daemon")

@case
def full(s):
  """A command filled the disk, and that ended the daemon and lost how the command ended."""
  if not shutil.which("hdiutil"): return  # only macOS makes a small disk with no right of an administrator
  for one in plistlib.loads(subprocess.run(["hdiutil", "info", "-plist"], capture_output=True, check=True).stdout)["images"]:
    left = re.search(r"/furb-breaks/(\d+)/full/disk\.dmg$", one["image-path"])  # a play that was killed leaves its disk mounted
    if left and subprocess.run(["ps", "-p", left[1]], capture_output=True).returncode:
      subprocess.run(["hdiutil", "detach", "-quiet", "-force", one["system-entities"][0]["dev-entry"]])
  s.end(); disk, file, own = s.folder / "d", s.folder / "disk.dmg", (s.env, s.place)
  subprocess.run(["hdiutil", "create", "-quiet", "-size", "400m", "-fs", "APFS", "-volname", "furb-full", str(file)], check=True)
  subprocess.run(["hdiutil", "attach", "-quiet", "-nobrowse", "-mountpoint", str(disk), str(file)], check=True)
  try:
    shutil.copytree(s.folder / "h/kits", disk / "h/kits"); shutil.copy(s.folder / "h/furb.toml", disk / "h")
    s.env = {**s.env, "FURB_HOME": str(disk / "h")}; s.place = disk / "h/sessions" / s.place.name
    s.begin()
    got = s.answer(s.ask("a", "try: await bash('yes'); got = 'ended'\nexcept Refused as why: got = str(why)\nanswer([got[:200], len(got)])"), most=60)
    law("no room" in got[0], "a command that fills the disk gives", got)
    told = lambda: sum("so make room" in said for said, in s.rows("select said from entry where kind = 'message'"))
    s.until("word of a disk that is nearly full", 20, told); s.again()
    law(told() == 1, "of a disk that is nearly full people were told so many times:", told())
    s.rest(); free = lambda: shutil.disk_usage(disk).free >> 20
    law(free() > 150, "after it the disk has", free(), "MB")
    link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(20); link.sendall(b'{}\n')
    with open(disk / "filler", "wb") as filler:
      while free() > 40: filler.write(bytes(4 << 20)); filler.flush()
    time.sleep(1); link.sendall(b'{"key": "early", "to": "main", "say": "hi"}\n')  # furb rests, so it takes this word before it looks at the disk again
    try: got = link.recv(65536)
    except TimeoutError: got = b"nothing"
    link.close(); law(b"less than 64 MB" in got, "a word that comes just before furb sees the full disk is answered with", got)
    s.until("word of the full disk", 10, lambda: "less than 64 MB" in json.dumps(s.send({"key": f"x{time.monotonic()}", "to": "main", "say": "hi"})))
    got = s.send({"key": "late", "to": "late", "begin": {"model": "", "given": {}}})
    law("less than 64 MB" in json.dumps(got) and s.agents() == ["main"], "an agent that begins on a full disk is answered with", got, "and there stand", s.agents())
    asked = subprocess.run([FURB, "say", "hi"], cwd=s.work, env=s.env, capture_output=True, text=True, timeout=60)
    law(asked.returncode and "MB left" in asked.stderr, "furb says", asked)
    law(s.daemon.poll() is None, "the daemon ended", s.told())
    (disk / "filler").unlink()
    s.until("room", 20, lambda: "kept" in s.send({"key": "later", "to": "main", "say": "hi"})[0])
    law(s.answer(s.ask("b", "answer(1)")) == 1, "the session goes on", s.said("answer"))
  finally:
    over(s); subprocess.run(["hdiutil", "detach", "-quiet", "-force", str(disk)])
  s.env, s.place = own; s.begin_again()

@case
def leftovers(s):
  """The folder of each job stayed for ever, and that of a reply held its whole conversation: 64 of the 118 MB of a session of 80 minutes."""
  (s.folder / "h/kits/scripted/words").write_text("\n---\n".join(['await bash("true")'] * 6 + ['answer("done")']))
  [got] = s.send({"key": "r", "to": "main", "ask": "r"})
  law(s.answer(f"ask{got['row']}", most=60) == "done", "six replies give", s.said("answer"))
  law(s.answer(s.ask("a", "await bash('sleep 300 & echo $! > pid')\nfor _ in range(70): await bash('true')\nanswer('done')"), most=120) == "done", "the commands give", s.said("answer"))
  s.rest(); stand = lambda kind: sorted(int(p.name.removeprefix(kind)) for p in s.jobs.iterdir() if p.name.startswith(kind))
  goes = time.monotonic() + 20  # a folder goes beside the work of the session, so one can still stand as it comes to rest
  while (len(stand("bash")), len(stand("reply"))) != (65, 4) and time.monotonic() < goes: time.sleep(0.05)
  left = [p for p in s.jobs.iterdir() if "sleep 300" in (p / "job.json").read_text()]
  law(len(stand("bash")) == 65 and left and len(stand("reply")) == 4, "after 77 commands, of which one still runs in part, and 7 replies there stand", stand("bash"), left, stand("reply"))
  os.kill(int(pid := s.file("pid").strip()), signal.SIGKILL); s.again()
  if subprocess.run(["ps", "-o", "stat=", "-p", pid], capture_output=True, text=True).stdout[:1] == "Z": return print("  leftovers: nobody takes the ended command away on this system, so what follows its end is not judged here")
  law(s.answer(s.ask("b", "await bash('true')\nanswer('done')")) == "done", "the next command gives", s.said("answer")); s.rest()
  goes = time.monotonic() + 20
  while (len(stand("bash")) != 64 or left[0].exists()) and time.monotonic() < goes: time.sleep(0.05)
  law(len(stand("bash")) == 64 and not left[0].exists(), "once nothing of it runs there stand", stand("bash"))

@case
def look(s):
  """A look of a client wrote into the folder of a person, or took a lock of his git."""
  git = lambda *words: subprocess.run(["git", *words], cwd=s.work, capture_output=True, check=True)
  git("init", "-q"); (s.work / "seen.txt").write_text("text\n"); git("add", "seen.txt")
  state = lambda: {str(p.relative_to(s.work)): (p.stat().st_mtime_ns, p.stat().st_size) for p in s.work.rglob("*") if p.is_file()}
  was = state()
  got = s.send({"look": "1", "files": ["*.txt"], "most": 10}, {"look": "2", "paths": "seen"})
  law("text" in json.dumps(got) and state() == was and s.quiet(), "after two looks the folder is", state(), "and was", was, got)

@case
def drawn(s):
  """A look for the bytes of an image waited for ever on a pipe, or sent again what the window has."""
  import base64, hashlib
  raw = bytes(range(256)); sha = hashlib.sha256(raw).hexdigest()
  (s.work / "a.png").write_bytes(raw); os.mkfifo(s.work / "pipe")
  with open(s.work / "big", "wb") as f: f.truncate((4 << 20) + 1)
  asked = [("a.png", ""), ("a.png", sha), ("pipe", ""), ("big", ""), ("none", ""), (".", "")]
  got = s.send(*[{"look": str(n), "bytes": path, "known": known} for n, (path, known) in enumerate(asked)])
  seen = {row["seen"]: row["bytes"] for row in got if "seen" in row}
  law(seen.get("0") == {"sha": sha, "data": base64.b64encode(raw).decode()} and seen.get("1") == {"sha": sha}, "an image, new and known, is", seen)
  law(all(list(seen.get(str(n), {})) == ["why"] for n in range(2, 6)), "a pipe, 4 MiB and a byte, no file and a folder say", {n: seen.get(n) for n in "2345"})
  s.allow("bob", "speak")
  got = s.send({"look": "6", "bytes": "a.png"}, {"look": "7", "bytes": "none"}, who="bob")
  seen = {row["seen"]: row["bytes"] for row in got if "seen" in row}
  law(seen.get("6") == seen.get("7") == {"why": "you may see no file here"}, "a guest who may give no command learns of a file", seen)

@case
def pipe(s):
  """A command whose first part failed told that all went well."""
  code = "got = []\nfor c in 'false | true', 'exit 3', 'yes | head -1':\n  try: await bash(c); got.append('well')\n  except Refused as why: got.append(str(why)[:6])\nanswer(got)"
  got = s.answer(s.ask("a", code))
  law(got == ["exit 1", "exit 3", "well"], "a pipe whose first part fails, a plain failure, and a pipe whose end has enough, end as", got)

@case
def records(s):
  """The record of a real session, with what a person said in it, stood among the tests."""
  held = [ROOT / name for name in subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0") if name]
  bad = [str(p) for p in held if p.is_file() and p not in (ROOT / "xtask/bench/runs.jsonl", ROOT / "xtask/bench/chain.jsonl") and (  # the lines of these two are measures alone
    p.suffix in (".jsonl", ".sqlite", ".db") or p.read_bytes()[:15] == b"SQLite format 3")]
  law(len(held) > 40 and not bad, "of", len(held), "files these are records", bad)

@case
def cut(s):
  """A command wrote more than 1 MB, and its program took the two ends of it for all that it wrote."""
  id = s.ask("a", """few = await bash("seq 3")
out = await bash("seq 300000")
ends = await bash(f"tail -1 '{getattr(out, 'kept_at', '')}'; wc -l < '{getattr(out, 'kept_at', '')}'", ok=range(256))
answer([getattr(few, 'kept_at', None), len(out.lines) < 300000, str(ends).split()])""")
  law(s.answer(id) == ["", True, ["300000", "300000"]], "the program knows", s.said("answer"))
  s.rest()
  law(s.answer(s.ask("b", "answer(sum('Over 1 MB' + ': your program has' in t[1] for t in history))")) == 1, "the agent does not read that the output was cut")

@case
def recalled(s):
  """An ask was stopped, and a kill came before the agent that it asked had heard so: that agent went on with the work."""
  s.answer(s.ask("a", "answer(await start_agent('kid'))"))
  id = s.ask("b", """a = ask(str, 'work', 'kid', first_programs=["await bash('touch up; while ! test -f go; do sleep 0.01; done')\\nawait bash('echo ran > late')"])
await bash('while ! test -f halt; do sleep 0.01; done')
stop(a.id)
answer(1)""")
  s.until("work of the agent", 40, lambda: s.file("up") is not None)
  link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket"))  # long steps wait in line there, and the stop comes after them
  link.sendall("".join(json.dumps(line) + "\n" for line in [{"key": f"busy{n}", "to": "kid", "command": "/run sum(i * i for i in range(4_000_000))"} for n in range(8)]).encode())
  s.until("busy agent", 40, lambda: s.rows("select 1 from log where kind = 'command'", "kid"))
  (s.work / "halt").touch(); s.until("stop", 20, lambda: s.said("stop"))
  s.end()
  law(not s.said("stop", "kid", calls=False), "the agent heard the stop before the kill, so this proves nothing")
  s.begin_again(); (s.work / "go").touch()
  law(s.answer(id) == 1, "who stopped it says", s.said("answer")); s.rest(60)
  law(s.file("late") is None, "the work of a stopped ask went on")

@case
def unheard(s):
  """A write replaced a text of another person that a read had brought, and that its agent had not heard yet."""
  (s.work / "x").write_text("v1")
  s.answer(s.ask("a", "await read('x')\nanswer(1)"))
  (s.work / "x").write_text("v2")
  s.send({"key": "b", "to": "main", "command": "/run bg = read('x')"}, {"key": "c", "to": "main", "command": "/run sum(i * i for i in range(4_000_000)); await write('x', 'stale')"}, most=60)
  s.rest(60)
  rows = {kind: max(row for row, said in s.rows(f"select row, said from entry where kind = '{kind}' and cause {how} 0") if call in said) for kind, how, call in (("write", ">", "stale"), ("done", "=", '"read'))}
  law(rows["write"] < rows["done"], "the read was heard before the write, so this proves nothing", rows)
  law(s.file("x") == "v2", "the file holds", s.file("x"))
  s.answer(s.ask("d", "await read('x')\nawait write('x', 'mine')\nanswer(1)"))
  law(s.file("x") == "mine", "after a read a write leaves", s.file("x"))
  (s.work / "y").write_text("theirs")
  got = s.answer(s.ask("e", "try: await write('y', 'stale'); got = 'written'\nexcept Refused as why: got = str(why)\nanswer(got)"))
  law("never read it" in got and s.file("y") == "theirs", "a write over a file that nobody read is", got, "and leaves", s.file("y"))

@case
def shown(s):
  """A pattern as a show raised a TypeError, and a change of a text that is not there did not say where it may be meant."""
  (s.work / "d/sub").mkdir(parents=True); (s.work / "d/a.md").write_text("# One\ntext\n## Two\nmore\n")
  got = s.answer(s.ask("a", """t = await read('d/a.md', 'te.t')
await bash('echo one; echo two', show='two')
try: t.replace('mores', 'x')
except Refused as why: got = str(why)
answer([str(await read('d')), chr(10).join(text for _, text in inbox), sorted(defined('Two')(t.lines)), got])"""))
  want = ["a.md\nsub/", "d/a.md, 1 of 4 lines\n@2\ntext\n$ echo one; echo two, 1 of 2 lines\n@2\ntwo", [3, 4], "d/a.md: this stands there 0 times: 'mores'. The nearest is line 4: 'more'"]
  law(got == want, "the agent read", got)

@case
def gone(s):
  """A change of a file that was moved away brought the old file back."""
  (s.work / "draft").write_text("one\ntwo\n")
  got = s.answer(s.ask("a", """t = await read('draft')
await bash('mv draft archived')
try: await write(t.replace('one', '1')); got = 'written'
except Refused as why: got = str(why)
answer(got)"""))
  law("is gone" in got and s.file("draft") is None, "the write is", got, "and there stands", s.file("draft"))
  s.answer(s.ask("b", "await write('draft', str(t))\nanswer(1)"))
  law(s.file("draft") == "one\ntwo\n", "a write by its path leaves", s.file("draft"))

@case
def race(s):
  """Two sessions wrote one file from one text, and the change of one of them was lost."""
  two = {"one": s, "two": Play("race2")}
  try:
    for n in range(20):
      (s.work / "f").write_text("AB")
      asked = {who: at.ask(f"r{n}", f"""import pathlib
at = {str(s.work)!r}
async def change(path, make):
  try: await make(); return 'written'
  except Refused as why: return str(why)
t = await read(at + '/f')
await bash(f"touch {{at}}/{who}{n}; while ! test -f {{at}}/go{n}; do sleep 0.002; done")
answer(await asyncio.gather(change('f', lambda: write(t.replace('AB', '{who}'))), change('g', lambda: write(at + '/g{n}', '{who}'))))""") for who, at in two.items()}
      s.until("both at the start", 30, lambda: all(s.file(f"{who}{n}") is not None for who in two))
      (s.work / f"go{n}").touch()
      got = {who: at.answer(asked[who]) for who, at in two.items()}
      for k, name in enumerate(("f", f"g{n}")):
        won = [who for who in two if got[who][k] == "written"]
        law(len(won) == 1 and s.file(name) == won[0], "of two sessions there wrote", won, "and", name, "holds", s.file(name), got)
    law(not [p.name for p in s.work.iterdir() if p.name.endswith(".new")], "beside the files there stay", [p.name for p in s.work.iterdir()])
  finally: over(two["two"])

@case
def unbegun(s):
  """A supervisor was killed before it began its command, and who asked for it was not told that it may never have run."""
  id = s.ask("a", "try: await bash('echo ran >> ran; sleep 60'); got = 'ended'\nexcept Refused as why: got = str(why)\nanswer(got)")
  s.until("command", 20, lambda: s.file("ran"))
  [job] = [p for p in s.jobs.iterdir() if ">> ran" in (p / "job.json").read_text()]
  supervisor, group = struct.unpack_from("<II", (job / "claim").read_bytes())
  s.end(); os.kill(supervisor, signal.SIGKILL); os.killpg(group, signal.SIGKILL)
  (s.work / "ran").unlink(); (job / "out").write_bytes(b""); (job / "claim").write_bytes(struct.pack("<II", supervisor, 0))  # as that moment leaves it
  s.begin_again()
  law("never have begun" in s.answer(id) and s.file("ran") is None, "who asked reads", s.said("answer"), "and the command wrote", s.file("ran"))

@case
def foreign(s):
  """A file that furb did not make stood where furb keeps one of its own, and furb took it for a new or a torn one and wrote over it."""
  id = s.ask("a", "answer(str(await bash('echo kept')))")
  s.answer(id); s.rest(); s.end()
  shutil.rmtree(s.place / "main/spares")  # with a spare the session goes on, as the case spare shows
  log, beside, own, bad = s.place / "main/log", [s.place / "main/log-wal", s.place / "main/log-shm"], {}, []
  for one in (log, *beside): own[one] = one.read_bytes() if one.exists() else None
  def put(all_):
    for one, text in all_.items(): one.unlink(missing_ok=True) if text is None else one.write_bytes(text)
  def refused(what, place, text):
    s.start()
    try: s.daemon.wait(20)
    except subprocess.TimeoutExpired: s.daemon.kill(); s.daemon.wait(); bad.append(f"{what} at {place.name}: furb served a session on it")
    if (place.read_bytes() if place.exists() else None) != text: bad.append(f"{what} at {place.name}: furb changed it")
    elif str(place) not in s.told().splitlines()[-1]: bad.append(f"{what} at {place.name}: furb does not name it, and says {s.told()[-200:]}")
  def other(number):
    path = s.folder / f"other{number}"
    db = sqlite3.connect(path); db.execute(f"pragma application_id = {number}"); db.execute("create table notes(text)"); db.commit(); db.close()
    return path.read_bytes()
  for what, text in {"a text": b"the state of a window\n" * 9000, "an empty file": b"", "a database": other(0), "a database of another program": other(42)}.items():
    put({**dict.fromkeys(beside), log: text})
    refused(what, log, text)
  put(own)
  (s.place / "socket").unlink(missing_ok=True); (s.place / "socket").write_text("no socket")
  refused("a text", s.place / "socket", b"no socket")
  (s.place / "socket").unlink(missing_ok=True)
  law(not bad, *bad)
  [base] = [p for p in (s.folder / "h/snapshots").iterdir() if p.suffix != ".json"]
  whole = base.read_bytes()
  for text in b"of another program", whole[:len(whole) // 2]:
    base.write_bytes(text)
    s.begin_again()
    law(s.answer(id) == "kept\n", "the session holds", s.said("answer"))
    law(text in [p.read_bytes() for p in base.parent.iterdir()], "a snapshot that furb cannot read is gone")
    s.end()
  s.begin_again()
  law(s.answer(s.ask("b", "answer(1)")) == 1, "the session does not go on")

def spared(s, agent):
  """Lose the log of an agent in each way, and see it go on from its last spare: it knows its past, hears once what was lost, and takes no name again."""
  home = s.place / agent; log, spares = home / "log", home / "spares"
  if agent != "main": s.answer(s.ask("begin", f"answer(await start_agent('{agent}'))"), most=40)
  s.answer(s.ask("a", "x = 41\nwide = str(await bash('head -c 200000 /dev/zero | tr \"\\\\0\" x'))\nanswer(x)", to=agent), agent, 40); s.rest()
  proven, pokes = lambda: sorted((p for p in spares.glob("*") if p.name.isdigit()), key=lambda p: int(p.name)), iter(range(10**6))
  def poke(): s.send({"key": f"poke{next(pokes)}", "to": agent, "stop": "none"}); time.sleep(0.2)
  def aged():
    """Let ten minutes pass for the spares: each one that stands gets a time from an hour before."""
    s.daemon.kill(); s.daemon.wait()
    for p in proven(): p.rename(spares / str(int(p.name) - 3600))
    s.begin_again()
  def fresh():
    aged()
    def came(): poke(); return [p for p in proven() if int(p.name) > time.time() - 1800]
    s.until("spare", 60, came); s.rest()
  def told(): return [text for _, who, *_, text in s.said("message", agent, calls=False) if who == "@furb"]
  def broken(keeps):
    """Leave of the log what `keeps` gives. Its last writes go into it first, or they could heal it."""
    db = sqlite3.connect(log); db.execute("pragma wal_checkpoint(truncate)").fetchall(); db.close()
    whole = log.read_bytes(); log.write_bytes(keeps(whole))
  def middle(whole):
    at = whole.index(b"x" * 4000) // 4096 * 4096  # a page of a long text holds nothing else but the number of the next one
    return whole[:at] + b"?" * 4096 + whole[at + 4096:]
  def gone():
    for p in home.glob("log*"):
      if ".lost" not in p.name: p.unlink()
  def twice(): gone(); last = proven()[-1]; last.write_bytes(last.read_bytes()[:6000])
  def half(): log.rename(home / "log.damaged")
  harms = {
    "gone with its newest spare": twice, "written over": lambda: broken(lambda _: b"the state of a window\n" * 9000), "empty": lambda: broken(lambda _: b""), "cut": lambda: broken(lambda whole: whole[:9000]),
    "damaged": lambda: broken(lambda whole: whole[:4096] + b"?" * (len(whole) - 4096)), "damaged in the middle": lambda: broken(middle), "gone": gone, "set aside just before a kill": half,
  }
  for n, (how, harm) in enumerate(harms.items(), 1):
    fresh(); s.until("two spares", 20, lambda: len(proven()) == 2)
    if how == "gone with its newest spare": fresh()
    lost = s.ask(f"lost{n}", f"await bash('echo {n}')\nanswer({n})", to=agent); s.answer(lost, agent); s.rest(); s.daemon.kill(); s.daemon.wait()
    harm()
    was = log.read_bytes() if log.exists() else None
    def goes():
      """Start until the agent answers and has heard of its loss. A daemon that meets the damage as it runs ends, and the next one goes on."""
      for turn in range(6):
        with contextlib.suppress(TimeoutError, OSError, Broken, sqlite3.DatabaseError):
          s.begin_again()
          if turn == 0: s.daemon.kill(); s.daemon.wait(); continue  # a kill just after the spare took the place of the log
          id = s.ask(f"b{n}", "answer(x + 1)", to=agent)
          got = s.answer(id, agent, 40)
          if len(told()) == n: return id, got
          aged()  # nothing has read the damage yet, so the next spare finds it
          for _ in range(50): poke()
        s.daemon.kill(); s.daemon.wait()
      law(False, "with a log that is", how, "the agent does not go on:", s.told())
    id, got = goes()
    law(got == 42, "with a log that is", how, "the agent says", s.said("answer", agent))
    law(int(id[3:]) > int(lost[3:]), "with a log that is", how, "the name", id, "can be that of a lost call, after", lost)
    heard = told()
    law(len(heard) == n and str(home / "log.lost") in heard[-1], "with a log that is", how, "the agent hears", heard)
    law(was is None or how in ("cut", "damaged", "damaged in the middle") or was in [p.read_bytes() for p in home.glob("log.lost*")], "with a log that is", how, "what stood in its place is gone")
    law(f'lost{n}"' in (home / "words.jsonl").read_text(), "what a person said after the spare stands nowhere")
    s.again(); s.answer(s.ask(f"c{n}", "answer(1)", to=agent), agent); law(len(told()) == n, "one more start tells it again", told())

@case
def spare(s):
  """A log that was written over, lost or damaged was the end of its session, since no copy of it stood anywhere."""
  spared(s, "main")

@case
def spare_kid(s):
  """The same for an agent that is not the first one: a session began without it and said nothing."""
  spared(s, "kid")

@case
def deleted(s):
  """An agent that was deleted could stand there in part, and its spares would bring it back. A new one got its name, and with it its keys."""
  s.answer(s.ask("a", "answer(await start_agent('kid'))"), most=40)
  s.answer(s.ask("b", "await bash('mkdir -p $TMPDIR/keeps && touch $TMPDIR/keeps/one')\nanswer(1)", to="kid"), "kid", 40)
  s.until("spare of kid", 40, lambda: [p for p in (s.place / "kid/spares").glob("*") if p.name.isdigit()])
  [one] = s.place.glob("kid/tmp/keeps/one")
  os.chflags(one, stat.UF_IMMUTABLE) if hasattr(os, "chflags") else None
  try:
    s.answer(s.ask("c", "await retire('kid', delete=True)\nanswer(1)"), most=40)
    s.until("end of the folder", 20, lambda: not (s.place / "kid").is_dir())
    law(s.answer(s.ask("d", "answer(await start_agent('kid'))"), most=40) == "kid2", "a new agent of that name", s.said("answer"))
    s.answer(s.ask("e", "await retire('kid2', delete=True)\nanswer(1)"), most=40); s.until("end of the second folder", 20, lambda: not (s.place / "kid2").is_dir())
    s.again()
    law(s.agents() == ["main"], "after a restart there stand", s.agents())
    law(s.answer(s.ask("f", "answer(await start_agent('kid'))"), most=40) == "kid3", "after it a new agent of that name", s.said("answer"))
  finally:
    for left in s.place.glob(".gone/*/tmp/keeps/one"): os.chflags(left, 0)
  s.again()
  s.until("end of what could go now", 20, lambda: not [*s.place.glob(".gone/*")])

@case
def reader(s):
  """A copy of an agent closed a second handle on its log, and the system then took each lock from the log. SQLite calls that a way to corrupt it."""
  look = "import fcntl, os, sys\ntry: fcntl.lockf(os.open(sys.argv[1], os.O_RDWR), fcntl.LOCK_EX | fcntl.LOCK_NB, 510, 0x40000002)\nexcept OSError: print('held')"
  def held(): return subprocess.run([sys.executable, "-c", look, s.place / "main/log"], check=True, capture_output=True, text=True, timeout=60).stdout == "held\n"
  law(held(), "the check itself finds no lock on a log that is open")
  s.answer(s.ask("a", "answer(await fork('twin'))"), most=40); s.rest()
  law(held(), "after a copy nobody holds the log")

def over(s):
  """End a session and each command that it left."""
  s.daemon.kill(); s.daemon.wait()
  for claim in s.place.glob("*/jobs/*/claim"):
    if (claim.parent / "end").exists() or claim.stat().st_size < 8: continue  # a kill can come before its supervisor wrote it
    supervisor, group = struct.unpack_from("<II", claim.read_bytes())
    for end, which in (os.kill, supervisor), (os.killpg, group):
      with contextlib.suppress(ProcessLookupError, PermissionError): which and end(which, signal.SIGKILL)

def ends(place):
  """The last rows of a session that broke, without the ticks of its clock, so nobody has to ask its log by hand."""
  look = ROOT / "xtask/check/log.py"
  if not look.exists(): return f"its log stands in {place}"
  rows = subprocess.run([sys.executable, "-B", str(look), str(place), "--last", "400"], capture_output=True, text=True).stdout.splitlines()
  return "\n".join("  " + row[:300] for row in [row for row in rows if '["tick"]' not in row and " tick" not in row][-24:])

@case
def no_json(s):
  """A value that JSON cannot hold, such as NaN or a date in a list, undid the whole step, and a list that changed after an answer went out as it was later."""
  got = s.answer(s.ask("a", """told = []
begun = bash("echo ran >> effect")
for bad in float("nan"), [1, datetime.date(2026, 1, 2)], {(1, 2): 3}, "half \\ud800":
  try: answer(bad)
  except Refused as why: told.append(str(why))
await begun
answer(told)"""))
  law(len(got) == 4 and all(sign in one for sign, one in zip(("nan", "date", "tuple", "ud800"), got)), "the lines that gave them read", got)
  law(s.file("effect") == "ran\n" and not s.rows("select 1 from entry where undone is not null"), "the step was undone, and the command left", s.file("effect"))
  got = s.answer(s.ask("b", "whole = [1, '\\ud83d\\ude00']\nanswer(whole)\nwhole.append(2)"))
  law(got == [1, "\U0001f600"], "an answer went out as", got)

@case
def signed_out(s):
  """A person with no login read one fault three times in 48 seconds, under notes for who repairs furb, before he was told what to do."""
  script = s.folder / "h/kits/scripted/script.py"; was = script.read_text()
  why = "Claude is signed out: run `claude /login` in a terminal"
  script.write_text(f"#!{sys.executable}\nimport sys\nsys.exit('note: Fault: of no use to him\\nneeds a person: {why}')\n")
  s.send({"key": "hi", "to": "main", "say": "hi"})
  s.question(f"main cannot go on: {why}")
  law(len(s.said("reply")) == 1, "a model was asked", len(s.said("reply")), "times before he read it")
  [how] = s.said("ask")[-1][-1]
  script.write_text(was); (script.parent / "words").write_text("say('here again')")
  s.send({"key": "on", "to": "main", "command": how["wake"]})
  s.until("a reply after his sign-in", 20, lambda: any(said[4] == "here again" for said in s.said("say")))

@case
def asked_again(s):
  """A provider lost a reply in the middle and asked again. The agent ran the first text, then the rest of another one, as one program."""
  script = s.folder / "h/kits/scripted/script.py"
  script.write_text(f"""#!{sys.executable}
import json, pathlib, time
def tell(**one): print(json.dumps(one), flush=True)
n = sum(name.startswith("reply") for name, _ in json.loads(pathlib.Path("ask.json").read_text())["history"])
if n < 2:
  first = f"await write('first{{n}}', 'ran')\\n"
  tell(text=first)
  while not (pathlib.Path({str(s.work)!r}) / f"first{{n}}").exists(): time.sleep(0.01)
  tell(again=True)
  tell(text=[first, "# It says another thing now, and more of it.\\n"][n] + f"await write('rest{{n}}', 'ran')\\nsay('whole {{n}}')\\n")
else: tell(text="say('goes on')\\n")
tell(done={{"used": 1000, "usd": 0.5, "plan": True}})
""")
  heard = lambda text: any(said[4] == text for said in s.said("say"))
  lost = lambda: [said for said, in s.rows("select said from entry where kind = 'done' and said like '%this reply was lost in the middle%'")]
  s.send({"key": "same", "to": "main", "say": "hi"})
  s.until("the reply whose text came again", 60, lambda: heard("whole 0")); s.rest(60)
  halted = {said[2] for said in s.said("stop")}  # a first write into a folder waits for its notes: a kit stops it and puts its own in its place
  ran = [row for row, said in s.rows("select row, said from entry where kind = 'write' and undone is null and cause > 0") if json.loads(said)[1] == "room" and f"write{row}" not in halted]
  law(s.file("rest0") == "ran" and len(ran) == 2 and not lost(), "the same text again did not go on once", s.said("write"), lost())
  s.send({"key": "other", "to": "main", "say": "hi"})
  s.until("a reply after the one that was lost", 60, lambda: heard("goes on")); s.rest(60)
  law(s.file("first1") == "ran" and s.file("rest1") is None and len(lost()) == 1, "another text ran after the first one", s.said("write"), lost())

# On a busy machine a program begins before the files are kept, and that moment then has none, as the scene "a repository is slow to read" holds. These cases go back to one that has them.
KEPT = "for a in [*calls.values()]:\n  if 'furb keeps the files' in str(a.what): await a\n"

def repository(s):
  """Make the folder of a session a repository of git with two files."""
  (s.work / "a").write_text("one\n"); (s.work / "own").write_text("mine\n")
  subprocess.run("git init -q && git add -A && git -c user.name=ada -c user.email=ada@example.com commit -qm first", shell=True, cwd=s.work, check=True, capture_output=True)

def goes(s, key, line, to="main"):
  """Send an agent back, and give what it says to who asked."""
  was = len(s.said("back", to, calls=False))
  s.send({"key": key, "to": to, "command": f"/rewind {line}"})
  s.until("going back", 30, lambda: len(s.said("back", to, calls=False)) > was); s.rest()
  return s.said("say", to)[-1][4]

@case
def back(s):
  """An agent that went back kept what it had done since, erased what another hand had changed, or had no way to where it had been."""
  repository(s)
  s.answer(s.ask("a", "x = 1\nanswer(1)")); s.rest()
  here = s.ask("b", "x = 2\n" + KEPT + "await bash('echo two > a; echo new > made; mkdir -p deep/er; echo d > deep/er/f')\nanswer(2)")
  s.answer(here); s.rest()
  time.sleep(0.1)  # a person who writes right after a command: a clock of whole seconds would take his change for that of the command
  (s.work / "own").write_text("changed\n")
  time.sleep(0.1)
  s.answer(s.ask("c", "x = 3\nleft = bash('echo $$ > ../left; sleep 600')\nanswer(3)"))
  left = int(s.until("command that is left", 20, lambda: s.file("../left")))
  files = lambda: [s.file(name) for name in ("a", "made", "deep/er/f", "own")]
  told = goes(s, "back", here[3:])
  law(files() == ["one\n", None, None, "changed\n"] and not (s.work / "deep").exists(), "after the going back the files are", files(), told)
  law("own" in told.split("These stay")[-1], "who asked reads", told)
  law(s.answer(s.ask("d", "answer(x)")) == 1, "x is", s.said("answer")[-1])
  copied = s.answer(s.ask("e", f"answer(await rewind('{here[3:]}', copy='old'))"))
  law(s.answer(s.ask("f", "answer([me.name, x])", to=copied), copied) == ["old", 1], "the copy of that moment is", s.said("answer", copied))
  s.rest(); s.again()
  law(s.answer(s.ask("g", "answer(x)")) == 1, "after a start x is", s.said("answer")[-1])
  s.rest()
  way = s.answer(s.ask("way", "answer(re.findall(r'rewind\\((\\d+)\\) undoes', str(history)))")); s.rest()
  law(len(way) == 1, "the agent reads of a way back", way)
  told = goes(s, "undo", way[0])
  law(files() == ["two\n", "new\n", "d\n", "changed\n"], "after the undo the files are", files(), told)
  law(s.answer(s.ask("h", "answer(x)")) == 3, "after the undo x is", s.said("answer")[-1])
  goes(s, "stay", here[3:] + " files=no")
  reads = s.answer(s.ask("i", "answer(''.join(text for name, text in history if name == 'back'))"))
  law(files() == ["two\n", "new\n", "d\n", "changed\n"], "the files should stay, and they are", files(), reads)
  law(all(one in reads for one in ("Changed in", "a, deep/er/f (new), made (new), own", "this work is done")), "an agent whose files stay reads", reads)
  s.dies(left)
  law(not s.rows("select 1 from log where undone is not null"), "steps were cut", s.rows("select kind, undone from log where undone is not null"))

@case
def itself_back(s):
  """An agent that takes itself back goes on with its note, and a kill on the way neither loses the going back nor does it twice."""
  repository(s)
  first = s.ask("a", KEPT + """told = [t[1] for t in history if t[0] == 'back']
if told: answer([globals().get('way'), told])
else:
  await bash('echo two > a')
  slow = bash('trap "" TERM; echo runs > runs; sleep 2')
  await bash('while ! test -f runs; do sleep 0.01; done')
  way = 2
  await rewind(program.get(), 'the note')""")
  s.until("way back", 20, lambda: any(name.startswith("back") for _, name in s.calls()))
  s.end()
  law(not s.said("back", calls=False), "it was there before the kill, so this proves nothing")
  s.begin_again()
  way, told = s.answer(first, most=30)
  s.rest()
  law(way is None and any("the note" in text for text in told), "the agent that came back has", way, "and reads", told)
  law(s.file("a") == "one\n" and s.file("runs") is None and len(s.said("back", calls=False)) == 1, "the files are", s.file("a"), s.file("runs"), "after", s.said("back", calls=False))

@case
def asked_back(s):
  """An agent went back to before a question of another one, which waited for its answer for ever."""
  s.answer(s.ask("a", "answer(await start_agent('kid'))"))
  s.answer(here := s.ask("b", "answer(1)", to="kid"), "kid")
  id = s.ask("c", "try: got = await ask(str, 'Q', 'kid', first_programs=['await asyncio.sleep(90)'])\nexcept Refused as why: got = f'refused: {why}'\nanswer(got)")
  s.until("sleep", 20, lambda: "clock" in str(s.rows("select waits from life", "kid")))
  s.send({"key": "back", "to": "kid", "command": f"/rewind {here[3:]}"})
  law(str(s.answer(id, most=20)).startswith("refused: "), "the asker got", s.said("answer"))
  (s.folder / "h/kits/scripted/words").write_text("await bash('sleep 60')")
  asked = subprocess.Popen([FURB, "ask", "who"], cwd=s.work, env=s.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  s.until("the work of furb ask", 20, lambda: any(agent == "main" and name.startswith("bash") for agent, name in s.calls()))
  [[row]] = s.rows("select max(row) from entry where kind = 'ask' and cause = 0")
  s.send({"key": "again", "to": "main", "command": f"/rewind {row}"})
  law("went back to before this task" in asked.communicate(timeout=30)[1] and asked.returncode, "furb ask ends with", asked.returncode)

for path in sorted((ROOT / "xtask/check/cases").glob("*.py")):  # each one is a fault that a session met and xtask/check/repair.py repaired
  exec(compile(path.read_text(), str(path), "exec"), found := {"law": law, "json": json, "os": os, "time": time})
  case(found[path.stem])
  NEEDS[path.stem] = found.get("NEEDS", [])

def play(name):
  began, s = time.monotonic(), None
  try:
    s = Play(name)
    CASES[name](s)
    fault = s.daemon.poll() is not None and f"the daemon ended by itself, or the case ended it and began none after that: {s.told()}"
    s.asks()
  except Exception as why: fault = f"{type(why).__name__}: {why}"
  finally:
    if s: over(s)
  if s and fault: fault += "\n" + ends(s.place)
  if s and not fault: shutil.rmtree(s.folder, ignore_errors=True)  # the folder of a case that breaks stays
  return name, fault, time.monotonic() - began

def old_build(revision):
  """The furb of an older revision, as its short name and its folder. It is built once, and the folder stays."""
  at = subprocess.run(["git", "rev-parse", "--short", revision], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
  old = TMP / f"furb-v2-at-{at}"
  if not (old / "target/debug/furb").exists():
    old.mkdir(parents=True, exist_ok=True)
    if (ROOT / "target").exists() and not (old / "target").exists(): subprocess.run(["cp", "-Rc" if sys.platform == "darwin" else "-R", str(ROOT / "target"), str(old / "target")], check=True)
    # The texts come after the copy of target and with the time of now, or cargo takes the build of this folder for that of the revision.
    subprocess.run(f"git archive {at} | tar -x -m -C '{old}'", shell=True, cwd=ROOT, check=True)
    (old / "target/debug/furb").unlink(missing_ok=True)
    subprocess.run(["nice", "-n", "10", "cargo", "+1.100.1", "build", "-q", "-j", "4", "-p", "furb"], cwd=old, check=True)
  return at, old

def broke(revision, names):
  """Play cases on an older build, with the session of the checks of its time."""
  at, old = old_build(revision)
  shutil.copy(__file__, old / "xtask/check/breaks.py"); shutil.copytree(ROOT / "xtask/check/cases", old / "xtask/check/cases", dirs_exist_ok=True)
  (old / ".git").write_text("gitdir: " + subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
  env = {k: v for k, v in os.environ.items() if k not in ("FURB", "FURB_ROOT")}
  out = subprocess.run([sys.executable, "-B", str(old / "xtask/check/breaks.py"), *names], env=env, capture_output=True, text=True)
  held = [name for name in names if f"\n{name}: " not in "\n" + out.stdout]
  print(out.stdout + out.stderr + (f"on {at} these hold too, so they prove no repair: {held}" if held else f"each of them breaks on {at}"))
  return bool(held)

def main():
  names = sys.argv[1:]
  if names[:1] == ["--broke"]: return broke(names[1], names[2:] or [*CASES])
  names, planted = names or share(CASES), {}
  for _ in range(2): case(main, planted)
  try: planted["main"](None); sys.exit("two cases of one name are not seen, so this proves nothing")
  except Broken: pass
  if set(names) - CASES.keys(): sys.exit(f"no case {sorted(set(names) - CASES.keys())}: the names are {[*CASES]}")
  with concurrent.futures.ThreadPoolExecutor(4) as pool: told = [*pool.map(play, names)]
  with contextlib.suppress(OSError): (TMP / f"furb-breaks/{os.getpid()}").rmdir()
  broken = [(name, fault) for name, fault, _ in told if fault]
  for name, fault in broken: print(f"{name}: {inspect.getdoc(CASES[name])}\n  {fault}\n  what it did: python3 xtask/check/log.py {TMP / f'furb-breaks/{os.getpid()}/{name}'}")
  slow = sorted(told, key=lambda one: -one[2])[:5]
  print(f"{len(names)} cases, {len(broken)} break, and these took longest: {', '.join(f'{name} {took:.1f} s' for name, _, took in slow)}")
  # The rows of the log above fill what a tail keeps, so the reason stands once more at the end.
  for name, fault in broken: print(f"  {name}: {str(fault).splitlines()[0][:400]}")
  return bool(broken)

if __name__ == "__main__": sys.exit(main())
