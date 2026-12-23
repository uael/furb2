"""breaks: each order of events that once made a session lose work, do it twice or stand still, played on the real program.

  python3 check/breaks.py                each case
  python3 check/breaks.py stop keeper    some of them, by name

FURB names another program and FURB_ROOT the folder of its texts, so the same cases show that an older build breaks. It prints each case
that breaks with what it saw, and exits 1. A case waits for what the log or a file says, never for a time alone."""
import concurrent.futures, contextlib, getpass, hashlib, inspect, json, os, shutil, signal, socket, struct, sys, time
from kills import TMP, Session

CASES, ME = {}, getpass.getuser()
def case(f):
  CASES[f.__name__] = f
  return f

class Broken(Exception): pass

def law(holds, *seen):
  if not holds: raise Broken(" ".join(map(str, seen))[:900])

class Play(Session):
  """A session whose model never has anything to say: each prompt brings its own first programs."""
  words = "pass"
  def __init__(self, name):
    super().__init__(TMP / f"furb-breaks/{os.getpid()}/{name}", 1)
    (self.folder / "h/kits/scripted/words").write_text(self.words)
    self.begin()

  def begin(self):
    self.start()
    self.until("door", 120, self.open)
    self.until("birth", 60, lambda: self.rows("select 1 from log where key = 'born'") and self.quiet())

  def again(self):
    self.end(); self.begin_again()

  def begin_again(self):
    self.start(); self.until("door", 60, self.open)

  def open(self):
    door = socket.socket(socket.AF_UNIX)
    try: door.connect(str(self.place / "door"))
    except OSError: return door.close()
    door.close()
    return True

  def send(self, *lines, who=None, most=20):
    """Say lines, and give what the door says to each key, in the order in which it answers. `who` is a guest, whom his login names."""
    door, got, rest = socket.socket(socket.AF_UNIX), [], b""
    lines = ({"login": who},) * bool(who) + lines
    door.connect(str(self.place / "door")); door.settimeout(most)
    door.sendall("".join(json.dumps(line) + "\n" for line in lines).encode())
    while len(got) < len(lines):
      try: more = door.recv(65536)
      except TimeoutError: break
      if not more: break
      rest += more
      *whole, rest = rest.split(b"\n")
      got += [json.loads(line) for line in whole]
    door.close()
    law(len(got) == len(lines), "the door answers", got, "to", lines)
    return got[bool(who):]

  def invite(self, who, may="speak"):
    """Let a guest in, with a key of his own that nobody holds."""
    [got] = self.send({"key": f"invite {who} {may}", "invite": f"{who} ssh-ed25519 {hashlib.sha256(who.encode()).hexdigest()}", "may": may})
    law("kept" in got, got)
    return got["text"]

  def allow(self, who, may):
    [got] = self.send({"key": f"allow {who} {may} {time.monotonic()}", "allow": who, "may": may})
    law("kept" in got, got)

  def ask(self, key, *craft, to="main", shape="typing.Any"):
    """Ask a mind with its programs, and give the name of the prompt."""
    [got] = self.send({"key": key, "to": to, "prompt": key, "shape": shape, "craft": [*craft]})
    law("kept" in got, got)
    return f"prompt{got['row']}"

  def said(self, kind, mind="main", acts=True):
    return [json.loads(said) for said, in self.rows(f"select said from fact where kind = '{kind}' and mind = '{mind}' and cut is null and cause {'>' if acts else '='} 0 order by n")]

  def answer(self, id, mind="main", most=20):
    """The value with which a mind closed a prompt."""
    return self.until(f"answer of {id}", most, lambda: [said[3:] for said in self.said("close", mind) if said[2] == id])[0][0]

  def acts(self): return self.rows("select mind, name from act")
  def quiet(self): return not self.acts()
  def rest(self, most=20): self.until("rest", most, self.quiet)
  def file(self, name):
    path = self.work / name
    return path.read_text() if path.exists() else None

  def question(self, text):
    """The name of the act that asks people this."""
    return self.until(f"question {text}", 20, lambda: [f"prompt{row}" for row, said in self.rows("select row, said from fact where kind = 'prompt' and cause > 0") if json.loads(said)[4] == text])[0]

@case
def copy(s):
  """A copy ran the cleanup of the programs of its source, and what woke in it went on."""
  id = s.ask("a", """q = asyncio.Queue()
async def waits():
  try: await q.get()
  finally: await bash(f"echo {me.name} task >> effect")
t = asyncio.create_task(waits())
try: child = await chain("twin", source=me.name)
finally: await bash(f"echo {me.name} word >> effect")
q.put_nowait(1)
await t
close(child)""")
  law(s.answer(id) == "twin", "the copy has another name")
  got = s.ask("b", """import gc
q.put_nowait(2)
t.cancel()
await asyncio.sleep(0)
del t, q
gc.collect()
await bash("echo twin own >> effect")
close("done")""", to="twin")
  s.answer(got, "twin"); s.rest()
  law(sorted(s.file("effect").splitlines()) == ["main task", "main word", "twin own"], "the effects are", s.file("effect").splitlines())

@case
def young(s):
  """A copy of a mind that computes at that moment was that mind as it had been long before."""
  s.answer(s.ask("a", "close(await chain('kid'))"))
  kid = s.ask("b", "await bash('while ! test -f go; do sleep 0.01; done')\nclose(await chain('late', source='main'))", to="kid")
  main = s.ask("c", "x = 41\nawait bash('touch go')\nn = 0\nfor i in range(12_000_000): n += i\nclose(n)")
  law(s.answer(kid, "kid", 60) == "late", "the copy has another name")
  law(not [1 for said in s.said("close") if said[2] == main], "main was not computing any more, so this proves nothing")
  law(s.answer(s.ask("d", "close(globals().get('x', 'x is not there'))", to="late"), "late", 60) == 41, "the copy lacks what its source did:", s.said("close", "late"))

@case
def stop(s):
  """A command that was stopped before its job had a folder still ran, and one that is stopped ends although the daemon is killed."""
  s.answer(s.ask("a", "a = bash('echo ran > early'); stop(a.id); close(1)")); s.rest()
  time.sleep(0.5)
  law(s.file("early") is None, "the command ran after its stop had settled")
  s.ask("b", "a = bash('echo begun > begun; sleep 1; echo ran > late')\nawait bash('while ! test -f begun; do sleep 0.01; done')\nstop(a.id)\nclose(2)")
  s.until("stop", 20, lambda: len(s.said("stop")) == 2)
  s.again(); s.rest()
  time.sleep(1.2)
  law(s.file("late") is None, "the command went on after its stop")

@case
def alarm(s):
  """After a checkpoint with no event since, a timer woke nobody."""
  count = lambda: s.rows("select count(*) from log where cause = 0")[0][0]
  while count() < 29: s.send({"key": f"n{count()}", "to": "main", "stop": "none"})
  id = s.ask("a", "await asyncio.sleep(1.5); close('awake')")
  while s.rows("select saved < (select max(row) from log) from mind")[0][0]: s.send({"key": f"m{count()}", "to": "main", "stop": "none"})
  law(not s.said("close"), "the timer was due before the checkpoint, so this proves nothing")
  s.end(); time.sleep(1.6); s.begin_again()
  law(s.answer(id, most=10) == "awake", "another answer")

@case
def cancel(s):
  """Who stopped a prompt that another mind asked left the asker waiting for ever."""
  word = "try: got = await prompt(str, 'Q', {to}, craft=[\"await asyncio.sleep(60); close('A')\"])\nexcept Refused as why: got = f'refused: {{why}}'\nclose(got)"
  for key, to, mind, kill in ("a", "await chain('kid')", "kid", True), ("b", "''", "main", False):
    id = s.ask(key, word.format(to=to))
    name = s.until("sleep", 20, lambda: [name for said, in s.rows(f"select said from waits where mind = '{mind}'") for name, names in json.loads(said).items() if names == ["clock"] and name != id])[0]
    s.send({"key": f"stop {key}", "to": mind, "stop": name})
    if kill: s.again()
    law(str(s.answer(id, most=10)).startswith("refused: "), "the asker got", s.said("close"))

@case
def wrong(s):
  """A client answered for a mind, and with a value of another shape."""
  s.answer(s.ask("a", "close(await chain('kid'))"))
  id = s.ask("b", "close(await prompt(str, 'Q', 'kid', craft=[\"await asyncio.sleep(1); close('kid')\"]))")
  got = s.send({"key": "x", "to": "main", "answer": s.question("Q"), "value": "ada"})
  law("refused" in got[0] and s.answer(id) == "kid", "a person answered for a mind:", got, s.said("close"))
  s.invite("ada"); s.invite("bob")
  id = s.ask("c", "close([await prompt(int, 'P', '@people'), await prompt(str, 'R', '@ada')])")
  name = s.question("P")
  got = s.send({"key": "y", "to": "main", "answer": name, "value": "nine"})
  law("refused" in got[0] and "'nine' is no int" in got[0]["why"], "a value of another shape:", got)
  got = s.send({"key": "y", "to": "main", "answer": name, "value": 9})
  law("kept" in got[0], "the right value after the wrong one:", got)
  name = s.question("R")
  got = s.send({"key": "z", "to": "main", "answer": name, "value": "bob"}, who="bob")
  law("refused" in got[0], "bob answered for ada:", got)
  s.send({"key": "z", "to": "main", "answer": name, "value": "mine"}, who="ada")
  law(s.answer(id) == [9, "mine"], "the answers are", s.said("close"))

@case
def twice(s):
  """Of two answers at once both read that they were kept."""
  id = s.ask("a", "close(await prompt(str, 'Q', '@people'))"); name = s.question("Q")
  got = s.send(*({"key": k, "to": "main", "answer": name, "value": k} for k in "xy"))
  law([[*one][0] for one in got] == ["kept", "refused"] or [[*one][0] for one in got] == ["refused", "kept"], "two answers at once:", got)
  law(s.answer(id) == next(one["kept"] for one in got if "kept" in one), "the kept answer is another one:", got, s.said("close"))

@case
def keeper(s):
  """When the keeper of a job was killed, its command went on past its limit, and the log said that it had ended."""
  word = "try: got = str(await bash('echo ready > {n}; sleep {long}; echo late > {n}.late'{more}))\nexcept Refused as why: got = str(why)\nclose([got, (await bash('cat {n}.late', ok=(0, 1))).code])"
  def killed(key, long, more):
    id = s.ask(key, word.format(n=key, long=long, more=more))
    s.until("command", 20, lambda: s.file(key))
    job = next(p for p in (s.place / "jobs").iterdir() if f"> {key};" in (p / "job.json").read_text())
    keeper, group = struct.unpack("<II", (job / "claim").read_bytes())
    law(group, "the claim names no group")
    os.kill(keeper, signal.SIGKILL)
    return id, group
  id, group = killed("a", 3, ", timeout=1")
  why, code = s.answer(id)
  law("longer than its limit" in why and code == 1, "past its limit the mind reads", why)
  time.sleep(2.5)
  law(s.file("a.late") is None, "the command went on past its limit")
  id, group = killed("b", 1, "")
  why, code = s.answer(id)
  law(code == 0 and "killed from outside" in why, "the end was told before the command ended:", why, code)

@case
def message(s):
  """A placeholder was replaced in the text of any message."""
  for n, text in enumerate(["prompt?", '["prompt",null,"int"]']):
    [got] = s.send({"key": f"s{n}", "to": "main", "say": text})
    law(got.get("row"), "the place is", got)
    law(s.said("say", acts=False)[-1][4] == text, "the message is", s.said("say", acts=False)[-1])

@case
def people(s):
  """One key answered two questions, and an answer that came again after a kill was refused."""
  one = s.ask("a", "close(await prompt(str, 'Q', '@people'))")
  said = {"key": "ans", "to": "main", "answer": s.question("Q"), "value": "alpha"}
  first = s.send(said)
  law(s.answer(one) == "alpha", s.said("close"))
  s.again()
  law(s.send(said) == first, "the same answer again:", s.send(said), "and first", first)
  two = s.ask("b", "close(await prompt(str, 'Q2', '@people'))")
  got = s.send({**said, "answer": s.question("Q2")})
  law("refused" in got[0], "the same key answers another question:", got)
  s.send({**said, "answer": s.question("Q2"), "key": "other", "value": "beta"})
  law(s.answer(two) == "beta", s.said("close"))
  got = s.send({"key": "same", "to": "main", "say": "one"}, {"key": "same", "to": "main", "say": "two"}, {"key": "same", "to": "main", "say": "one"})
  law(sorted([*one][0] for one in got) == ["kept", "kept", "refused"], "one key for two messages:", got)
  law("kept" in s.send({"key": "born", "to": "main", "say": "mine"})[0], "a key of furb stands in the way of a person")

@case
def unknown(s):
  """A client that waits for a request which this furb does not know waits for ever, unless it is refused by its name."""
  [got] = s.send({"key": "x", "cancel": "reply1", "to": "main"}, most=5)
  law(got.get("refused") == "x" and "cancel" in got["why"], "the door says", got)

@case
def rights(s):
  """Each right lets a person do what it names and nothing more, and no line of a guest gives him another name."""
  wants = {"say": 1, "prompt": 1, "command": 2, "stop": 1, "invite": 2, "allow": 2}
  words = {"say": "x", "prompt": "x", "command": "/config order", "stop": "none", "invite": "eve", "allow": "eve"}
  for level, may in enumerate(("read", "speak", "command")):
    s.invite("bob", may) if not level else s.allow("bob", may)
    for kind, needs in wants.items():
      [got] = s.send({"key": f"{may} {kind}", "to": "main", kind: words[kind], "may": "read"}, who="bob")
      why = got.get("why", "")
      law(("you may " in why) == (level < needs), f"with the right {may}, {kind} gives", got)
  law({said[1] for said in s.said("say", acts=False)} == {"@bob"}, "the authors are", s.said("say", acts=False))
  got = s.send({"login": ME}, {"key": "forged", "to": "main", "say": "as the owner"}, who="bob")
  law("only a login" in got[0].get("why", "") and s.said("say", acts=False)[-1][1] == "@bob", "a guest took a name:", got)
  for name in "eve", ME, "people", "a b":
    [got] = s.send({"login": name})
    law("why" in got, f"the login {name} gives", got)
  asks = lambda call: s.answer(s.ask(call, f"try: got = await {call}\nexcept Refused as why: got = str(why)\nclose(got)"))
  law("may read now" in asks("allow('bob', 'read')"), "a mind takes no right")
  for call in "allow('bob', 'command')", "invite('bob', may='speak')": law("only a person gives a right" in asks(call), "a mind gave a right:", call)
  law("may command now" in s.send({"key": "back", "allow": "bob", "may": "command"})[0].get("text", ""), "the owner gives it back")
  [got] = s.send({"key": "o", "allow": ME, "may": "read"})
  law("refused" in got, "the owner lost a right:", got)
  s.again()
  law("kept" in s.send({"key": "later", "to": "main", "say": "y"}, who="bob")[0], "a right is gone after a kill")

@case
def revoked(s):
  """A right that is taken away acts at once: on an open connection, on a command that runs, and on a question that waits for him."""
  s.invite("bob", "command")
  s.send({"key": "run", "to": "main", "command": "/bash echo begun > begun; sleep 5; echo late > late"}, who="bob")
  id = s.ask("a", "try: got = await prompt(str, 'Q', '@bob')\nexcept Refused as why: got = str(why)\nclose(got)"); s.question("Q")
  s.until("command", 20, lambda: s.file("begun"))
  door = socket.socket(socket.AF_UNIX); door.connect(str(s.place / "door")); door.settimeout(5)
  door.sendall(b'{"login": "bob"}\n{"facts": 0, "window": true}\n')
  s.until("window", 20, lambda: s.rows("select 1 from log where mind = '' and kind = 'came'"))
  began = time.monotonic()
  s.allow("bob", "nothing")
  got = b""
  while more := door.recv(1 << 16): got += more
  law(b"your invitation to this session ended" in got.splitlines()[-1] and time.monotonic() - began < 1, "his window heard", got[-300:], time.monotonic() - began)
  law("may not answer any more" in s.answer(id), "the question gave", s.answer(id))
  s.rest(); time.sleep(5)
  law(s.file("late") is None, "his command went on")
  law("why" in s.send({"login": "bob"})[0], "he came in again")
  law("furb:bob" not in (s.folder / "h/authorized_keys").read_text(), "his key stays")

@case
def presence(s):
  """Who has a window open is here, a link that comes back at once is no news, and the log says since when somebody is gone, also after a kill."""
  s.invite("bob")
  def window():
    door = socket.socket(socket.AF_UNIX); door.connect(str(s.place / "door"))
    door.sendall(b'{"login": "bob"}\n{"facts": 0, "window": true}\n')
    return door
  news = lambda: [kind for kind, in s.rows("select kind from log where mind = '' and kind != 'right' order by n")]
  door = window(); s.until("arrival", 20, lambda: news() == ["came"])
  door.close(); time.sleep(1); door = window(); time.sleep(11)
  law(news() == ["came"], "a short loss of the link is told:", news())
  s.end(); left = time.time(); door.close(); time.sleep(2); s.begin_again()
  said, = s.until("departure", 20, lambda: s.rows("select said from fact where mind = '' and kind = 'gone'"))[0]
  law(abs(json.loads(said)[2] - left) < 5, "he is gone since", said, "and the daemon ended at", left)
  law("model" not in "".join(news()) and not s.said("reply"), "a model was asked")

@case
def bad(s):
  """An act with words of another type ended the session for ever, or emptied a file."""
  (s.work / "kept").write_text("keep")
  id = s.ask("a", """got = []
await read("kept")
for one in files("some.txt"), act("write", "kept", None, "."), act("bash", 1), act("nothing"):
  try: got.append(await one)
  except Refused as why: got.append("refused")
close(got)""")
  got = s.answer(id)
  law(got == ["refused"] * 4 and s.file("kept") == "keep", "the mind reads", got, "and the file holds", repr(s.file("kept")))

@case
def again(s):
  """A question from the command line printed the answer to the same question before it."""
  import subprocess
  from kills import FURB
  (s.folder / "h/kits/scripted/words").write_text("import re\nn = len([t for t in turns if t[0].startswith('prompt') and 'repeat' in t[1]])\nclose(f'answer {n}')")
  got = [subprocess.run([FURB, "ask", "repeat"], cwd=s.work, env=s.env, capture_output=True, text=True, timeout=30).stdout.strip() for _ in range(2)]
  law(got == ["answer 1", "answer 2"], "the answers are", got)

def play(name):
  began, s = time.monotonic(), None
  try:
    s = Play(name)
    CASES[name](s)
    fault = s.daemon.poll() is not None and f"the daemon ended by itself: {s.told()}"
  except Exception as why: fault = f"{type(why).__name__}: {why}"
  finally:
    if s: s.daemon.kill(); s.daemon.wait()
  if s and not fault: shutil.rmtree(s.folder, ignore_errors=True)  # the folder of a case that breaks stays
  return name, fault, time.monotonic() - began

def main():
  names = sys.argv[1:] or [*CASES]
  if set(names) - CASES.keys(): sys.exit(f"no case {sorted(set(names) - CASES.keys())}: the names are {[*CASES]}")
  with concurrent.futures.ThreadPoolExecutor(4) as pool: told = [*pool.map(play, names)]
  with contextlib.suppress(OSError): (TMP / f"furb-breaks/{os.getpid()}").rmdir()
  broken = [(name, fault) for name, fault, _ in told if fault]
  for name, fault in broken: print(f"{name}: {inspect.getdoc(CASES[name])}\n  {fault}")
  print(f"{len(names)} cases, {len(broken)} break, the longest took {max(took for *_, took in told):.1f} s")
  return bool(broken)

if __name__ == "__main__": sys.exit(main())
