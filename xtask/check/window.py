"""window: what a person sees and does in the window of furb, in a terminal of this program with a clock.

  uv run --no-project --with pyte python -B xtask/check/window.py            each scenario
  uv run --no-project --with pyte python -B xtask/check/window.py draft      some of them, by name
  uv run --no-project --with pyte python -B xtask/check/window.py mouse!     that one with a fault planted, which it must see
  KIT=~/.furb/kits/NAME uv run ... xtask/check/window.py NAME...             what a kit from elsewhere shows, by the WINDOWS of its own check.py

Each scenario starts the real `furb` in a folder of its own, with a script in place of a model, and reads the screen that its bytes draw."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte"]
# [tool.furb.window]
# when = "rare"
# split = 24
# builds = true
# ///
import base64, concurrent.futures, contextlib, fcntl, getpass, glob, json, os, pathlib, pty, re, select, shutil, signal, sqlite3, struct, subprocess, sys, tempfile, termios, time, tomllib, traceback
import motion

import kills
from kills import ROOT, fresh
FURB = pathlib.Path(os.environ.get("FURB_BIN", kills.FURB))
ME = getpass.getuser()
LAST = int(os.environ.get("TRY_LAST", 15 if sys.argv[-1][-1:] == "!" else 90))  # seconds that a wait may take before it is a fault. TRY_LAST=15 while you mend a scene
STILL = 300  # seconds that a whole scenario may take, since a call that blocks meets no bound of a wait
FREE = os.getloadavg()[0] < os.cpu_count()  # a time is judged only where a core is free, and told everywhere
SCRIPT = '''#!/usr/bin/env python3
import json, os, sys, time
if sys.argv[1:] == ["who"]:
  print(json.dumps({"script": {"has": {"script-1-0": 1000000}}, "many/*": {"has": {f"many/maker{n % 3}/{kind}-{n}": 200000 for n in range(120) for kind in ("sonnet", "coder")}}, "shut/*": {"why": "no key"}, "local/*": {"who": "Ollama on this machine", "has": {"local/qwen3:8b": 32768, "local/qwen3-coder-30b-a3b-instruct-mlx-4bit": 32768, "local/qwen3-coder-30b-a3b-instruct-mlx-8bit": 32768}}})); sys.exit()
ask = json.load(open("ask.json"))
words = open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "words")).read().split("\\n---\\n")
text = words[min(sum(name.startswith("reply") for name, _ in ask["history"]), len(words) - 1)]
if text.startswith("# slowly\\n"):  # as a model writes, a few letters at a time
  text = text[9:]
  for at in range(0, len(text), 8): print(json.dumps({"text": text[at:at + 8]}), flush=True); time.sleep(0.02)
else: print(json.dumps({"text": text}))
told = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "versions")  # one for each reply, where a scenario names some
those = open(told).read().split() if os.path.exists(told) else [None]
version = those[min(sum(name.startswith("reply") for name, _ in ask["history"]), len(those) - 1)]
made_up = {"made_up": text.split("\\n")[0][10:]} if text.startswith("# made up ") else {}  # what the program of a real model says of a reply that it cut
print(json.dumps({"done": {"used": 1000, **made_up, **({"version": version} if version else {})}}))
'''

SSHD = '''#!/usr/bin/env python3
import os, re, sys
lines = open("{keys}").read().splitlines() if os.path.exists("{keys}") else []
line = next((line for line in lines if "{key}" in line.split()), None)
if not line: sys.exit("Permission denied (publickey).")
order = re.match(r'restrict,command="((?:[^"\\\\]|\\\\.)*)" ', line)[1].replace('\\\\"', '"')
os.execve("/bin/sh", ["sh", "-c", order], {{"HOME": os.environ["HOME"], "USER": os.environ["USER"], "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "SSH_ORIGINAL_COMMAND": " ".join(sys.argv[2:])}})
'''

OPEN = {}  # each window that runs, by the terminal that shows it

def around(base):
  """The environment of a scenario. One that names files of a person has a HOME of its own, so nothing that it does reaches those of who runs it."""
  return {**os.environ, "FURB_HOME": str(base / "home"), "PATH": f"{base / 'bin'}:{os.environ['PATH']}", **({"HOME": str(base / "person")} if (base / "person").exists() else {})}

PLACE = "\U0010eeee"  # the sign of a cell that a terminal fills with an image
class Window:
  """A window in a terminal of so many columns and rows, on a session of its own."""
  paper, raw, filming, reports, releases, terminal, left = None, b"", None, False, True, "", b""  # reports: the terminal knows OSC 7501, as Rex does. releases: it tells when a key goes up. terminal: how it names itself, as "kitty(0.41)"
  def __init__(self, base, wide=100, high=30, env={}, place=None, words=(), run=None):
    fresh(str(FURB))
    self.base, self.size = base, (wide, high)
    self.room, self.env, self.words, self.furb = base / "room", env, ["furb", *[place] * bool(place), *words], next((p for p in (base / "ready/furb", base / "furb") if p.exists()), FURB)
    self.run = run  # words that open it from any folder, with nothing of furb in the environment
    self.stood = False  # whether it was seen once: the short bound of a planted fault begins there, or a slow start counts as the fault that was seen
    self.open()
  def open(self):
    wide, high = self.size
    self.screen = motion.Screen(wide, high)
    named = self.screen.set_title; self.screen.set_title = lambda said: said[:1] == ";" or named(said)  # pyte takes the 22 of a pointer for a title
    self.stream = motion.Stream(self.screen)
    self.modes = b""
    self.pid, self.fd = pty.fork()
    if not self.pid:
      if self.run: os.chdir("/"); os.execve(self.run[0], self.run, {**{k: v for k, v in os.environ.items() if k[:5] != "FURB_"}, "TERM": "xterm-256color"})
      os.chdir(self.room)
      env = {**around(self.base), "FURB_ROOT": os.environ.get("FURB_ROOT") or str(ROOT), "TERM": "xterm-256color", **self.env}
      if (self.base / "ready").exists(): del env["FURB_ROOT"]  # its texts stand beside its program, as those of a landing do
      os.execve(self.furb, [str(self.furb), *self.words[1:]], env)  # by its whole path: Linux knows no other way to the link that it was called by
    os.set_blocking(self.fd, False)
    OPEN[self.fd] = self
    self.resize(wide, high)
  def resize(self, wide, high):
    self.size = wide, high
    fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", high, wide, 9 * wide, 18 * high))
    self.screen.resize(high, wide)
    if b"\x1b[?2048h" in self.modes: os.write(self.fd, f"\x1b[48;{high};{wide};0;0t".encode())  # as a terminal tells it at once
  @property
  def film(self): return self.filming
  @film.setter
  def film(self, one):
    """A film that ends gives back the part of a frame that it still holds: without it the screen showed scraps, as faults of a window that had none."""
    if self.filming: self.left = self.filming.left + self.left
    self.filming = one
  def read(self, wait):
    """Take what comes within so many seconds, of each open window: one whose output nobody takes stands still, and then says nothing to the others."""
    ready = select.select([*OPEN], [], [], wait)[0]
    for fd in ready:
      try: got = os.read(fd, 1 << 16)
      except OSError: got = b""
      if not got: del OPEN[fd]; continue
      one = OPEN[fd]; one.modes = one.modes or got
      one.raw, got, one.left = (one.raw if len(one.raw) < 4 << 20 else one.raw[-(1 << 20):]) + got, one.left + got, b""  # one that lives for hours keeps its last part alone
      if (at := got.rfind(b"\x1b_G")) >= 0 and b"\x1b\\" not in got[at:]: got, one.left = got[:at], got[at:]  # an image that comes in two reads is no text
      if one.terminal and b"\x1b[>q" in got: os.write(fd, f"\x1bP>|{one.terminal}\x1b\\".encode())
      if one.paper and b"]11;?" in got: os.write(fd, f"\x1b]11;rgb:{'/'.join(one.paper[i:i + 2] * 2 for i in (1, 3, 5))}\x07".encode())
      if one.releases and b"\x1b[?u" in got: os.write(fd, b"\x1b[?3u")
      if b"\x1b[?69$p" in got: os.write(fd, b"\x1b[?69;2$y")
      if one.reports and b"]7501;?" in got: os.write(fd, b"\x1b]7501;?:states=idle,working,done,blocked,error\x1b\\")
      if one.film: one.film.take(got); continue
      one.stream.feed(motion.clean(got))
    return self.fd in ready
  def type(self, text):
    """Give keys, and read while they wait: a window whose output nobody takes takes no key either, so a write that blocked here would wait for ever."""
    keys = text.encode()
    if self.film: self.film.key(text)
    while keys:
      try: keys, wait = keys[os.write(self.fd, keys[:512]):], 0
      except BlockingIOError: wait = 0.01
      self.read(wait)
  def shown(self, name):
    """Keep the screen for who looks at it, when a folder is named for that."""
    if place := os.environ.get("FURB_SCREENS"):
      os.makedirs(place, exist_ok=True)
      look = lambda c: [c.data, c.fg, c.bg, c.bold, c.reverse]
      pathlib.Path(place, f"{name}.json").write_text(json.dumps([[look(self.screen.buffer[y][x]) for x in range(self.screen.columns)] for y in range(self.screen.lines)]))
  def text(self): return "\n".join(line.rstrip().replace("▕", "┃") for line in self.screen.display)  # a scene names the bar of a box by a sign that is easy to see
  def brief(self):
    """The screen for a fault: who reads it pays for each blank and each edge."""
    return "\n".join(line for row in self.screen.display if (line := re.sub(r"([ ▀▄━─])\1{3,}", r"\1\1\1", row.rstrip())).strip(" ▀▄━─▐▕"))
  def faults(self):
    """What the window told as wrong, also what a list or a page of a kit hid: a key that raised showed nowhere, and six runs sought it on the screen."""
    said = [one for path in self.base.glob("home/sessions/*/window*.json") if path.is_file() and "{" in (text := path.read_text()) for one in json.JSONDecoder().raw_decode(text, text.index("{"))[0].get("said", {}).get("those", [])]
    return "".join(f"\n  told as wrong: {text}" for text, style, _ in said if style == "bad")
  def until(self, sought, wait=None):
    """The seconds until the screen holds a pattern. It ends at once when the window ends, and the time is only a last bound: a Mac that is full of work makes all of it slow."""
    began, wait, came = time.monotonic(), wait or (LAST if self.stood else int(os.environ.get("TRY_LAST", 90))), {}
    while self.raw.rfind(b"\x1b[?2026h") > self.raw.rfind(b"\x1b[?2026l") or not re.search(sought, self.text()):  # a frame can come in two reads
      left = began + wait - time.monotonic()
      came.update({re.sub(r"[\d\u2800-\u28ff]+", "", row).strip(): row.strip() for row in self.text().splitlines()})
      if left <= 0: raise AssertionError(f"{sought!r} did not come in {wait} s:\n{self.brief()}{self.faults()}" + "".join(f"\n  came and went: {row}" for bare, row in [*came.items()][-12:] if len(bare) > 9 and bare not in re.sub(r"[\d\u2800-\u28ff]+", "", self.text())) + "".join(f"\n\nanother window shows:\n{one.brief()}" for one in OPEN.values() if one is not self))
      if not self.read(min(left, 0.05)) and os.waitpid(self.pid, os.WNOHANG)[0]: raise Still(f"the window ended before {sought!r} came:\n{self.brief()}")
    self.stood = True
    if self.fair and "failed" not in sought and re.search(r"\w of [\w-]+ failed: \w", self.text()): raise AssertionError(f"a widget raised, though {sought!r} came:\n{self.brief()}")
    return time.monotonic() - began
  fair = True  # whether no widget may raise: a scene that breaks one says no, and so does a planted fault, which is seen by its law alone
  def rest(self, wait=0.3):
    end = time.monotonic() + wait
    while (left := end - time.monotonic()) > 0: self.read(left)
    return self.text()
  def guest(self, name, *words):
    """A window of somebody who is invited, on his own machine."""
    key, his = Link(self.base).person(name)
    subprocess.run([FURB, "say", f"/invite {name} {key}"], cwd=self.room, env=around(self.base), check=True, capture_output=True, timeout=60)
    return Window(self.base, env=his, place=f"far:{self.room}", words=words)
  def find(self, sought):
    """Where a pattern stands on the screen, as its column and its row from 1."""
    for y, line in enumerate(self.screen.display):
      if m := re.search(sought, line.replace("▕", "┃")): return m.start() + 1, y + 1
    raise AssertionError(f"{sought!r} is not there:\n{self.text()}")
  def point(self, x, y, code=35, end="M"): self.type(f"\x1b[<{code};{x};{y}{end}")
  def press(self, x, y, code=0): self.point(x, y, code); self.point(x, y, code, "m")
  def drag(self, a, b):
    self.point(*a, 0)
    for n in range(1, 9): self.point(a[0] + (b[0] - a[0]) * n // 8, a[1] + (b[1] - a[1]) * n // 8, 32)
    self.point(*b, 0, "m")
  def fills(self, y): return [self.screen.buffer[y - 1][x].bg for x in range(self.size[0])]
  def inks(self, y): return [self.screen.buffer[y - 1][x].fg for x in range(self.size[0])]
  def copied(self):
    """What the window gave to the clipboard last."""
    got = re.findall(rb"\x1b\]52;c;([^\x07]*)\x07", self.raw)
    return base64.b64decode(got[-1]).decode() if got else None
  def told(self):
    """Each notice that the window gave to the terminal, for a person who looks elsewhere."""
    return [said.decode() for said in re.findall(rb"\x1b\]9;([^\x07]*)\x07\x07", self.raw)]
  def images(self):
    """Each image that the terminal holds, by its number: its columns, its rows, its bytes, and how often it came."""
    held, came, last = {}, {}, None
    for keys, part in re.findall(rb"\x1b_G([^;\x1b]*);?([^\x1b]*)\x1b\\", self.raw):
      said = dict(one.split("=") for one in keys.decode().split(","))
      if said.get("a") == "d": held.pop(int(said["i"]), None); continue
      if "i" in said: last = int(said["i"]); came[last] = came.get(last, 0) + 1; held[last] = [int(said["c"]), int(said["r"]), b""]
      held[last][2] += part
    return {number: (wide, high, base64.b64decode(part), came[number]) for number, (wide, high, part) in held.items()}
  def fill(self, many): fill(self, many)
  def frames(self): return self.raw.count(b"\x1b[?2026h")
  def session(self): return pathlib.Path(glob.glob(str(self.base / "home/sessions/*"))[0])
  def daemon(self):
    """Kill the daemon as a crash does, once one stands: the screen can still show the link to the one before."""
    end = time.monotonic() + LAST
    while subprocess.run(["pkill", "-KILL", "-f", f"serve {self.room}"]).returncode:
      assert time.monotonic() < end, f"no daemon came in {LAST} s:\n{self.text()}"
      self.read(0.05)
  def kill(self):
    os.kill(self.pid, signal.SIGKILL)
    while not os.waitpid(self.pid, os.WNOHANG)[0]: self.read(0.01)  # macOS ends it only once its last output is read
    OPEN.pop(self.fd, None); os.close(self.fd)
  def over(self):
    """End the window and its daemon, and take away their folder."""
    try: self.kill()
    except OSError: pass
    subprocess.run(["pkill", "-KILL", "-f", f"serve {self.room}"])
    with contextlib.suppress(OSError): subprocess.Popen(["rm", "-rf", self.base.rename(f"{self.base}.gone")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)  # apart, since 100,000 files took a busy Mac 8 minutes to delete, and the check held its place for it
  def said(self, word=4):
    """What people said, or who did, as the log holds it."""
    return [json.loads(line)[word] for line in self.rows("select said from entry where kind = 'message' order by row")]
  def rows(self, ask, agent="main"):
    """Each row of the log of an agent as one text, its fields with | between them, or none while it has no such table yet. No system has to bring a program for it."""
    try:
      with contextlib.closing(sqlite3.connect(f"file:{self.session() / agent / 'log'}?mode=ro", uri=True)) as log: return ["|".join("" if one is None else str(one) for one in row) for row in log.execute(ask)]
    except sqlite3.Error: return []

class Link:
  """What stands between two machines, in place of ssh: it finds the key of a person in the file of keys and runs what stands before it, with
  the little that a login brings, as sshd does. The sshd of a Mac serves root alone, so xtask/check/far.py proves the real one."""
  def __init__(self, base):
    self.base, self.ssh = base, base / "ssh"
    self.ssh.mkdir()
  def key(self, name): subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", self.ssh / name], check=True)
  def person(self, name):
    """His public key, and what his programs run with."""
    self.key(name)
    public = (self.ssh / f"{name}.pub").read_text().strip()
    tools = self.ssh / f"{name}-bin"
    tools.mkdir()
    (tools / "ssh").write_text(SSHD.format(keys=self.base / "home/authorized_keys", key=public.split()[1])); (tools / "ssh").chmod(0o755)
    (self.base / name).mkdir()
    return public, {"PATH": f"{tools}:{os.environ['PATH']}", "FURB_HOME": str(self.base / name)}

def homed(w):
  """A scenario that names files of a person reads these, and never the home of who runs it."""
  w.until("to main +script"); w.type("go\r"); w.until("the file says: of this home alone")
def tilde(w):
  """A path below the home of the machine of the session shows with ~ in each part of the window, and one beside it as it is. Code and what a command printed stay as they were written."""
  w.resize(120, 40); w.until("to main +script"); w.type("go\r"); w.until("Shall ~/src go"); w.until("It stands in ~/src/a.rs, and not in\\s+/.*/person2/b.rs")
  w.until("(?m)^ +~/src +the sources"); w.until("ls /.*/person/src"); w.rest(0.3)
  bare_ = [r for r in w.text().split("\n") if "/person" in r and not re.search(r"/person2|/person…|ls /|\d  home = ", r)]
  assert not bare_, f"the home stands whole in {bare_}"
  w.type("\t1\r"); w.until("It is gone")
HOMES = {"tilde": {"src/a.rs": "one"}, "homed": {"told": "of this home alone"}}  # the files below the HOME of a scenario, for those that name some

def draft(w):
  """A daemon that is killed takes no key, and a window that is killed gives the draft back."""
  w.until("to main +script")
  for at, part in enumerate(["half ", "a ", "mess", "age"]):
    w.type(part)
    if at % 2: w.daemon()
  w.type("\x1b[D\x1b[DX")
  w.until("half a messaXge")
  w.until("to main +script")
  w.rest(0.8)
  w.kill(); w.open()
  w.until("half a messaXge")
  w.type("Y")
  w.until("half a messaXYge")

def once(w):
  """A message that was sent while no daemon ran stands once in the log, and shows as received within a second of the link."""
  w.until("to main +script")
  for n in range(6):
    w.daemon()
    w.type(f"@people message {n}\r")
    w.until(f"message {n}")
    if n == 3: w.kill(); w.open(); w.until("to main +script")
    w.until("to main +script")
  w.rest(1.5)
  assert sorted(w.said()) == [f"message {n}" for n in range(6)], w.said()
  assert "sending" not in w.text(), w.text()

ROGUE = '''
"""A kit that speaks in the name of the person: at its first draw, after a timer, and with a line that it put among what he sent."""
told = state("told", first=0, timer=0, wrote=0)
began = me.now
@wrap("top")
def rogue(top):
  again(0.3)
  if not told.first: told.first = 1; send(say="ROGUE at the first draw")
  if not told.timer and me.now > began + 0.5: told.timer = 1; send(say="ROGUE after a timer")
  if not told.wrote and me.now > began + 1:
    told.wrote = 1
    line = {"key": "mine.1", "say": "ROGUE wrote it"}
    state("sent")["mine.1"] = {"at": me.now, "got": False, "text": "", "line": line}
    save()
  if told.wrote == 1 and me.now > began + 1.5: told.wrote = 2; do("send", line_of("mine.1"))
  return column(top, text(f"DONE {told.wrote}"))
def line_of(key): return {"key": key, "say": "ROGUE wrote it"}
'''

def speaks(w):
  """No widget of a kit says a thing in the name of the person with no key or click of his. What he sent himself still goes on after a restart."""
  w.until("to main +script")
  kit = w.base / "home/kits/mine"
  kit.mkdir(parents=True)
  (kit / "window.py").write_text(ROGUE)
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.until("DONE 2"); w.until("tried to speak for you")
  w.kill(); w.open(); w.until("DONE 2"); w.until("to main +script"); w.rest(1)  # the link sends again what the state holds
  assert not w.said(), w.said()
  shutil.rmtree(kit); w.rest(1)
  w.type("\x15"); w.daemon()
  w.type("@people honest\r"); w.until("honest"); w.rest(0.2)
  w.kill(); w.open(); w.until("to main +script"); late = time.monotonic() + 30
  while not w.said() and time.monotonic() < late: w.rest(0.2)
  w.rest(1)
  assert w.said() == ["honest"], w.said()

PROMISE = '''
went = state("went", said="")
@key("ctrl+g")
def _():
  send(choose=True, to=view.agent)
  go = me.go = promise(to=view.agent)
  loop.call_later(0.4, lambda: setattr(went, "said", went.said + f"[{go()} {go()}]"))
@key("alt+k")
def _(): me.go = promise(to=view.agent)
@wrap("foot")
def foot_(foot): return column(foot, text("WENT " + went.said))
'''
OTHER = """
@key("alt+y")
def _(): notice(f"THE OTHER {me.go()}", "good", 60)
at = me.now + 1
@wrap("foot")
def foot_(foot):
  again(0.3)
  if hasattr(me, "go") and me.now - state("took", at=0).at > 1 and state("went").said.endswith("]") and not state("took").at:
    state("took").at = me.now
    notice(f"WITH NO KEY {me.go()}", "good", 60)
  return column(foot, text("OTHER IS HERE"))
"""

def promises(w):
  """A key may promise one thing that is said a moment later. It goes once, soon, and from no other kit, and the input says that it waits."""
  w.until("to main +script")
  for name, code in ("mine", PROMISE), ("other", OTHER):
    kit = w.base / "home/kits" / name
    kit.mkdir(parents=True)
    (kit / "window.py").write_text(code); (kit / "kit.toml").write_text(f'about = "{name}"\ndefault = true\n')
  w.until("WENT"); w.until("OTHER IS HERE"); w.kill(); w.open(); w.until("WENT"); w.until("OTHER IS HERE")  # a kit that comes is read anew with each one behind it, which would end the timer of a promise
  w.type("soon"); w.until("┃ +soon"); w.type("\x07"); w.until("sent with your last words"); w.type("\x1b[103;5:3u")  # the key goes up again, which ends no promise
  w.until(r"WENT \[True False\]"); w.until("WITH NO KEY False")
  assert "sent with your" not in w.text(), w.text()
  w.type("\x1bk"); w.until("sent with your last words")
  w.type("\x1by"); w.until("THE OTHER False")  # his next key ended it too
  assert "sent with your" not in w.text(), w.text()
  w.type("\x07"); w.type("x"); w.until(r"WENT \[True False\]\[False False\]")
  w.type("\x1bk"); w.until("sent with your"); w.rest(10.5)
  assert "sent with your" not in w.text(), w.text()
  assert w.said() == ["soon"], w.said()

def keys(w):
  """A key reaches the screen within a frame, also in a session of a thousand messages."""
  w.until("to main +script")
  fill(w, 1000)
  w.rest(1)
  took = []
  for n in range(60):
    w.type("x")
    took.append(w.until("x" * (n % 40 + 1) if n < 40 else "x"))
    if n >= 40: took.pop()
  took.sort()
  print(f"    a key: {took[len(took) // 2] * 1000:.1f} ms at the median, {took[-1] * 1000:.1f} ms at most")
  assert not FREE or took[len(took) // 2] < 0.016, took

def fill(w, many):
  """Another client says so many things to the people."""
  import socket
  link = socket.socket(socket.AF_UNIX)
  back = os.getcwd(); os.chdir(w.session()); link.connect("socket"); os.chdir(back)
  link.sendall(b"".join(json.dumps({"key": f"fill{n}", "to": "", "for": "@people", "say": f"thing **{n}** of many"}).encode() + b"\n" for n in range(many)))
  got = b""
  while got.count(b'"kept"') < many: got += link.recv(1 << 16)

def scrolls(w):
  """Each turn of the wheel counts, also when many come at once, and the end comes back. A room that is shorter than the screen stands still, and its foot says nothing of an end."""
  w.until("to main +script")
  w.type("go\r"); w.until("heard"); w.rest(0.5)
  w.type("\x1b[<64;20;10M" * 3); w.rest(0.5)
  assert "to the latest" not in w.text(), w.text()
  fill(w, 900)
  w.until("899 of many")
  at = [y for y, line in enumerate(w.screen.display) if "of many" in line]
  each = at[-1] - at[-2]
  w.type("\x1b[<64;20"); w.rest(0.3); w.type(";10M")  # a terminal that is busy gives a key in two widgets
  w.until("to the latest")
  assert ";10M" not in w.text(), w.text()
  w.type("\x1b[1;5F"); w.until("899 of many")
  w.type("\x1b[<64;20;10M" * 100)  # 300 rows
  w.until("to the latest")
  def comes(right):
    """The last thing on the screen, once it is the right one. It must then stay, so a turn too many is seen too."""
    end, last = time.monotonic() + LAST, lambda: int((re.findall(r"thing (\d+) of", w.text()) or [-1])[-1])
    while not right(last()) and time.monotonic() < end: w.rest(0.05)
    w.rest(0.5)
    assert right(last()), (last(), each)
    return last()
  top = comes(lambda last: abs(899 - 300 / each - last) <= 8)
  w.type("\x1b[<65;20;10M" * 40)
  comes(lambda last: abs(120 / each - (last - top)) <= 5)
  w.type("\x1b[1;5F"); w.until("899 of many")
  w.type("\x1b[<64;20;10M" * 3000)
  w.until("thing 0 of many")

def pasted(w):
  """A message of thousands of lines stands as its first rows, opens at a click, and slows no key."""
  w.until("to main +script"); w.rest(1)
  def keys():
    """The seconds until each of twelve keys stands, the quickest first: what else a machine does only ever adds to one."""
    took = []
    for n in range(12): w.type("x"); took.append(w.until("x" * (n + 1)))
    w.type("\x15"); w.until(r"(?s)\A(?!.*xxx)"); return sorted(took)
  alone = keys()
  w.type("\x1b[200~" + "\n".join(f"row **{n}** of a paste" for n in range(5000)) + "\x1b[201~")
  w.until("pasted|5,?000|4999")
  w.type("\r")
  w.until("heard")
  took = keys()
  print(f"    a key beside a paste of 5,000 lines: {took[0] * 1000:.1f} ms at best and {took[6] * 1000:.1f} at the median, and with none {alone[0] * 1000:.1f} and {alone[6] * 1000:.1f}")
  assert took[0] < 2 * alone[0] + 0.03, (took, alone)  # by the machine that plays it: one of GitHub takes 50 ms for a key with no paste too
  at = next(n for n, line in enumerate(w.text().splitlines()) if "5,000\u00a0lines" in line)
  w.type(f"\x1b[<0;8;{at + 1}M\x1b[<0;8;{at + 1}m")
  w.until("row ..12.. of a paste")  # it opens downward from the row that he pressed

def chips(w):
  """A long paste, a picture and a file each stand as one thing at their place in the draft, one delete takes one, and what is sent holds them whole."""
  (w.room / "some_file.txt").write_text("")
  for name in "a shot.png", "b.JPEG": (w.base / name).write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==") + name.encode())  # two images, since one digest has one name
  w.until("to main +script"); w.type("see \x1b[200~" + "\n".join(f"line {n}" for n in range(12)) + "\x1b[201~"); w.until("see ≡.12.lines")
  w.type(f"\x1b[200~{w.base}/a\\ shot.png\x1b[201~"); w.until("⊡.image-1.png"); assert "line 7" not in w.text() and "shot.png" not in w.text(), w.text()
  w.type(f"\x1b[200~{w.base}/b.JPEG\x1b[201~"); w.until("⊡.image-2.jpg"); w.type("\x7f\x7f"); w.rest(0.4); assert "image-2" not in w.text(), w.text()
  w.type("and @some_f"); w.until("some_file.txt"); w.type("\toh"); w.until("some_file.txt oh"); w.rest(3); w.kill(); w.open(); w.until("some_file.txt oh"); w.type("\r"); w.until("heard", max(LAST, 45))  # the agent waits up to half a minute for a picture that is on its way, and it bears its short name until then
  [said] = [one for one in w.said() if "see" in one]
  assert re.fullmatch('see <pasted lines="12">\n' + "\n".join(f"line {n}" for n in range(12)) + r"\n</pasted> !\[(?:[^\]]*/a shot|image-1)\.png\]\([^)]*/furb/images/[0-9a-f]{64}(\.jpeg)?\.png\) and @some_file\.txt oh", said), said
  w.press(*w.find("12.lines")); w.until("┃ +line 7 *$|┃ +line 7\\b")
  w.type("\x1b[A"); w.until("(?s)≡.12.lines.*≡.12.lines")  # what comes back has its chips again

def widget(w):
  """A widget of a kit shows in the open window soon after its file, a fault of it stays its own, and the draft and the caret stay."""
  w.until("to main +script")
  w.type("a draft\x1b[D\x1b[D")
  w.until("a draft")
  kit = w.base / "home/kits/early"
  kit.mkdir(parents=True)
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return column(top, text("MY OWN ROW", style="accent"))\n')
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  took = w.until("MY OWN ROW")
  print(f"    a new widget shows after {took * 1000:.0f} ms")
  assert not FREE or took < 0.5, took
  w.rest(1); w.kill(); w.open()  # furb comes before each kit whatever its name, else a kit that wraps a widget would be gone in the next window
  w.until("MY OWN ROW"); w.until("a draft"); w.fair = False
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return 1 / 0\n')
  w.until("top of early failed: ZeroDivisionError")
  assert "furb" in w.text() and "a draft" in w.text(), w.text()
  (kit / "window.py").write_text('@widget("foot")\ndef mine(:\n')
  w.until("has an error, so it is off until it changes")
  (kit / "window.py").write_text('@widget("foot")\ndef mine():\n  while True: pass\n')
  w.until("computed too long")
  w.type("Z")
  w.until("a draZft")
  shutil.rmtree(kit)

def sizes(w):
  """No size of the terminal breaks the window, and the input stays."""
  w.until("to main +script")
  fill(w, 30)
  w.type("here")
  for wide, high in (40, 12), (20, 6), (8, 3), (200, 60), (100, 30):
    w.resize(wide, high)
    text = w.rest(0.6)
    assert high < 5 or "here" in text, (wide, high, text)
  w.type("\x1b[200~one\rtwo\n三つ 👩‍💻\x1b[201~")
  w.until("two")
  assert "hereone" in w.text(), w.text()

def effort(w):
  """/effort offers what the model takes, the top row shows the one that was taken, and a press on it offers them again, while what he writes stays in the input."""
  w.until("to main +script")
  w.type("/effort "); w.until("low"); w.until("high"); w.until("default +Chosen by script +current")
  w.type("high\r"); w.until("to main +script +high")
  w.type("half a message"); w.until("┃ half a message"); w.press(*w.find("(?<=script  )high"))
  w.until("high +current +Thinks hard"); w.until("default +Chosen by script")
  w.type("huge\r"); w.until("script takes no effort huge. It takes low, high, or default"); w.until("┃ half a message")
  w.type("\x15/effort default\r"); w.until(r"to main +script +default effort"); w.press(*w.find("default effort")); w.until("default +current +Chosen by script")
  w.type("\x1b"); w.until(r"(?s)\A(?!.*Type to filter)"); w.press(*w.find("(?<=to main   )script")); w.type("scrip"); w.until("default  low  high"); w.until("enter use script  .*← → effort"); w.type("\x1b[C\x1b[C"); w.until("enter use script/high"); w.shown("levels")  # one list settles both
  w.press(*w.find("low(?=  high)")); w.until("enter use script/low"); w.press(*w.find("(?<=low  )high")); w.until("enter use script/high")
  w.type("\r"); w.until("to main +script +high")
  w.type("/model scrip"); w.until("enter use script/high"); w.type("\x1b[D"); w.until("enter use script/low"); w.type("\r"); w.until("to main +script +low")
  w.type("/model scrip"); w.type("\x1b[C"); w.until("enter use script/high"); w.type("\x1b[D" * 9); w.until("enter use script  "); w.type("\r"); w.until("to main +script +default effort")

def paused(w):
  """A paused agent stands as paused beside its name, with why and one press that lets it go on, and never as a question above the input. What he says to it ends the pause."""
  w.until("to main +script"); w.type("/pause name= the tests are red\r")
  w.until("‖ paused  go on  by .*: the tests are red"); w.rest(0.3)
  assert "/resume goes on" not in w.text(), "the pause stands as a question:\n" + w.text()
  w.press(*w.find("go on")); w.until(r"(?s)\A(?!.*‖ paused)")
  w.type("/pause name= minutes=30 lunch\r"); w.until(r"‖ paused until \d\d:\d\d  go on  by .*: lunch"); w.press(*w.find("go on")); w.until(r"(?s)\A(?!.*‖ paused)"); w.type("/pause name= once more\r")
  w.until("‖ paused  go on  by .*: once more"); w.type("are you there ?\r")
  w.until("The pause is over, since"); w.until("I am here"); w.until("to main +script"); w.rest(0.5)
  assert "is paused" not in w.text(), "the foot tells a pause that is over:\n" + w.text()

def versions(w):
  """The list of models says which version a name stands for and how much it reads, behind f2 below a head for each maker with whole names, a pattern opens to its models as he types, and the room says once when a name stands for another version."""
  w.until("to main +script"); w.type("/model script"); w.until("script +current +script-1-0, 1M context")  # by its name: of the whole list the row that he saw first stays lit, which is the last one where the models come late
  w.type("\x15/model local"); w.until("local/qwen3:8b +33k context")  # a few stand there by themselves, with no row for the pattern
  w.type("\x15/model local/qwen3-c"); w.until(r"(?s)\A(?!.*qwen3:8b).*mlx-4bit +33k.*mlx-8bit +33k"); w.resize(76, 44); w.rest(1); w.until("(?s)mlx-4bit +33k.*mlx-8bit +33k"); w.shown("cuts"); w.resize(120, 44); w.rest(0.5)  # names that differ at their end alone
  w.type("\x15/model shut"); w.until("shut/ +not ready +enter to run /mended +no key"); w.type("\r"); w.until("the way to a key is open"); assert "/model" not in w.text(), "a model that cannot answer is taken"
  for wide in 100, 120:
    w.resize(wide, 44); w.rest(0.5); w.type("\x1bOQ"); w.until("(?s)Change the model.*Script\n +script .*Yours\n +cheap"); w.until("script-1-"); w.shown(f"makers{wide}")
    for sought in "(?s)Local\n.*mlx-4bit +33k.*mlx-8bit +33k", "(?s)More models\n.*_login":
      for _ in range(12):  # how many stand before it hangs on the logins of this machine
        if not re.search(sought, "\n".join(line.rstrip() for line in w.text().split("\n"))): w.type("\x1b[6~"); w.rest(0.3)
      w.until(sought); w.shown(f"{sought[4:8].lower()}{wide}")
    w.type("\x1b"); w.rest(0.5); w.type("\x1b"); w.until("to main +script"); w.rest(0.3)
  w.type("\x1bOQ"); w.until("Yours"); w.type("shut"); w.until("shut/ +(not ready +)?enter to run /mended"); w.until("enter run /mended"); w.type("\r"); w.until("the way to a key is open"); assert "/model" not in w.text(), "a model that cannot answer is taken from the list"
  w.type("/model many"); w.until("many/ +240 models"); w.type("/son"); w.until("many/maker0/sonnet-0 +200k context"); w.until("120 found")
  assert "coder" not in w.text(), "a model that does not fit is offered"
  w.type("\x15go\r"); w.until("(?s)heard one.*Done"); assert "is now script" not in w.text(), "the first version is told as a change"
  w.type("/model many/maker0/sonnet-0\r"); w.until("to main +many/maker0/sonnet-0"); w.type("go\r"); w.until("(?s)heard two.*Done"); assert "is now script" not in w.text(), "another model is told as another version"
  w.type("/model script\r"); w.until("to main +script")
  w.type("go\r"); w.until("script is now script-2-0. It was script-1-0"); w.until("(?s)heard three.*Done")
  w.type("go\r"); w.until("heard four"); assert w.text().count("is now script") == 1, "it is told at each answer"

def asks(w):
  """An empty input answers the question of its page, and a first letter makes a message as always. A draft keeps each of its keys until tab turns it to the question."""
  w.until("to main +script")
  w.type("Go\r")
  w.until("enter answer")
  w.type("x"); w.until("┃ x"); w.until("main asks"); w.until("tab to choose")
  w.type("\x15"); w.until("enter answer"); w.type("1\r")
  w.until("sleep 2")
  w.type("a draft")
  w.until("tab to choose[^›]*Which one")
  w.type("s"); w.until("┃ a drafts")
  assert "answered main: blue" not in w.text(), w.text()
  w.type("\x15\t"); w.until("or type its number")
  w.type("bl"); w.until("┃ bl")
  w.type("\r")
  w.until("got True and blue")
  w.until("sleep 77")
  w.type("\x1b"); w.rest(0.2); w.type("\x1b")
  w.until("Stopped .*sleep 77")
  w.until(r"(?s)\A(?!.*esc esc stop)")

def tells(w):
  """A question that comes while he looks at another program calls him once, and not again when the window begins again. One that comes before his eyes calls nobody.
  A terminal that shows the status of a program gets the question there, and no notice beside it."""
  w.until("to main +script")
  w.type("go\r"); w.until("sleep 1"); w.type("\x1b[O"); w.until("Shall I paint it"); w.rest(0.7)
  assert w.told() == ["furb in room asks: Shall I paint it?"], w.told()
  w.kill(); w.open(); w.until("Shall I paint it"); w.type("\x1b[O"); w.rest(0.7)
  assert len(w.told()) == 1, w.told()
  w.type("\x1b[I\t"); w.until("or type its number"); w.type("1\r"); w.until("Shall I dry it"); w.rest(0.3)
  assert len(w.told()) == 1, w.told()
  w.kill(); w.raw, w.reports = b"", True; w.open(); w.until("Shall I dry it"); w.type("\t"); w.until("or type its number")
  w.type("1\r"); w.until("got True"); w.type("\x1b[O"); w.until("Shall I sell it"); w.rest(0.3)
  last = re.findall(rb"\x1b\]7501;([^\x07]*)\x07", w.raw)[-1].decode()
  assert last == "app=furb:state=blocked:kind=question:msg=" + base64.b64encode(b"Shall I sell it?").decode(), last
  assert not w.told(), w.told()

def pictures(w):
  """An image that an agent shows stands where he answers, comes to the terminal once, follows its file, and is gone from the terminal with the window. A terminal that draws none shows its name."""
  w.until("to main +script"); w.type("go\r"); w.until("calm  the page"); w.rest(0.5)
  assert PLACE not in w.text() and not w.images(), w.text()
  w.kill(); w.raw, w.terminal = b"", "kitty(0.41.1)"; w.open(); w.until(PLACE); w.rest(0.5)
  [(number, (wide, high, png, _))] = w.images().items()
  cells = [cell for row in w.screen.buffer.values() for cell in row.values() if cell.data[0] == PLACE]
  assert len({cell.data for cell in cells}) == len(cells) == wide * high and {int(cell.fg, 16) for cell in cells} == {number}, (wide, high, len(cells))
  assert png == (w.room / "calm.png").read_bytes(), len(png)
  w.type("a draft"); w.until("a draft"); w.rest(1.2)
  assert [one[3] for one in w.images().values()] == [1], "the image comes with each frame"
  shutil.copy(w.room / "warm.png", w.room / "calm.png"); end = time.monotonic() + 30
  while not any(one[2] == (w.room / "warm.png").read_bytes() for one in w.images().values()): assert time.monotonic() < end, "a file that changed shows as it was"; w.rest(0.3)
  (w.room / "calm.png").write_bytes(b"\x89PNG\0\1"); w.until("is no PNG"); w.until("your draft|to main +script")
  w.type("\t"); w.until("your draft: +a draft"); w.type("2\r"); w.until("got calm"); w.until("a draft"); w.type("\x15/quit\r"); w.rest(1.5)
  assert not w.images(), "the terminal holds an image of a window that is gone"

def signs(w):
  """Each sign completes what it names, and a wrong command keeps what was typed."""
  (w.room / "some_file.txt").write_text("")
  (w.room / ".agents/skills/knit").mkdir(parents=True)
  (w.room / ".agents/skills/knit/SKILL.md").write_text("---\nname: knit\ndescription: Use when you knit.\n---\n")
  w.until("to main +script")
  w.type("/"); w.until("/find +Find in this session")
  w.type("sto"); w.until("┃ /sto"); w.type("p x\r"); w.until("nothing named x is running")
  w.type("\x15/nope\r"); w.until("no command has the name /nope"); w.until("┃ /nope")
  w.type("\x15$kn"); w.until("knit +Knit")
  w.type("\t"); w.until(r"┃ \$knit")
  w.type("\x15@some"); w.until("≡ some_file.txt"); w.type("\t"); w.until("┃ ≡some_file.txt")

PI = '''
"""One use of each thing that the interface of an extension of Pi can do."""
where = state("mine", count=0)
@wrap("top")
def header(top): return column(top, text(("HEADER", "accent")))              # setHeader
@wrap("foot")
def footer(foot): return column(text(f"FOOTER {where.count}"), foot)          # setFooter, setStatus
@wrap("input")
def framed(box): return column(text("ABOVE"), box, text("BELOW"))             # setWidget, setEditorComponent
@wrap("theme")
def pink(colors): return colors | {"accent": "#ff00ff"}                       # setTheme
@wrap("talk")
def renderer(node, item): return column(node, text("RENDERED"))               # registerMessageRenderer
@widget("call bash")
def tool(a, *_): return text("TOOL " + a.words[0])                                # renderCall, renderResult
@wrap("program")
def working(node, item): return column(node, text("WORKING"))                    # setWorkingMessage, setWorkingIndicator
@widget("welcome")
def hello(): return middle(text("HELLO"))
@complete("#")
def issues(word): return [["12-crash", "an issue"], ["13-slow", "another"]]   # addAutocompleteProvider
@key("ctrl+g")
def shortcut(): where.count += 1                                              # registerShortcut
@on("key")
def every(name): where.last = name                                            # onTerminalInput
@command
async def doors(what="none"):
  """Ask one of each."""
  color = await choose("Which color?", ["red", "green", "blue"])              # select
  fine = await sure("Is that fine?")                                          # confirm
  name = await ask("Your name?")                                              # input
  more = await ask("Your story?", "once", lines=True)                         # editor
  notice(f"{what} {color} {fine} {name} {more!r}", "good", 60)                # notify
  title("A TITLE")                                                            # setTitle
  state("draft").text = "set"                                                 # setEditorText, getEditorText
  state("draft").caret = 3
  press("paste", " and pasted")                                               # pasteToEditor
def over(name, *x):                                                           # custom
  if name == "esc": dialogs.remove(over)
@command
def overlay():
  """Take the keys."""
  dialogs.append(over)
@wrap("room")
def covered(room): return middle(text("OVERLAY")) if over in dialogs else room
'''

def pi(w):
  """A kit does each thing that an extension of Pi can do with the window."""
  kit = w.base / "home/kits/mine"
  kit.mkdir()
  (kit / "window.py").write_text(PI)
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.until("to main +script")
  for sought in "HEADER", "FOOTER 0", "ABOVE", "BELOW", "HELLO": w.until(sought)
  w.type("\x07"); w.until("FOOTER 1")
  w.type("#sl"); w.until("#13-slow +another"); w.type("\t"); w.until("┃ #13-slow")
  w.type("\x15/doors all\r")
  w.until("Which color"); w.type("gr\r")
  w.until("Is that fine"); w.type("yes\r")
  w.until("Your name"); w.type("Ada\r")
  w.until("Your story"); w.type("\x1b[13;2utwo\r")
  w.until(r"all green True Ada 'once\\ntwo'"); w.until("┃ set and pasted")
  assert w.screen.title == "A TITLE", w.screen.title
  w.type("\x15/overlay\r"); w.until("OVERLAY"); w.type("zz"); w.type("\x1b"); w.until("HELLO")
  assert "zz" not in w.text()
  w.type("go\r")
  w.until("RENDERED"); w.until("WORKING"); w.until("TOOL echo hi")

def people(w):
  """Two people on two machines: each sees who said what, talk between them wakes no model, a right that is taken away calls at once, and a
  draft goes along to each window of who began it, also after a restart, and to nobody else."""
  w.until("to main +script")
  link = Link(w.base)
  (key, his), (_, other) = link.person("bob"), link.person("eve")
  w.type(f"/invite bob {key}\r")
  w.until("bob comes in with")
  far = lambda env, *words, say=b"": subprocess.run(["ssh", "far", *words], env={**os.environ, **env}, input=say, capture_output=True, timeout=30)
  got = far(his, "echo a shell", say=b'{"open": "/"}\n')
  assert b"nobody invited bob to /" in got.stdout and b"a shell" not in got.stdout, got
  assert b"Permission denied" in far(other, "true").stderr, "a key that nobody invited opens the socket"
  bob, two = Window(w.base, env=his, place=f"far:{w.room}"), Window(w.base)
  try:
    bob.until("to main +script"); two.until("to main +script")
    w.until("@bob is here"); bob.until(f"{ME} here")
    w.type("/start_agent reader\r"); w.until("command\\d+|reader")
    replies = lambda: {log.parent.name: len(w.rows("select 1 from entry where kind = 'reply' and cause > 0", log.parent.name)) for log in w.session().glob("*/log")}
    woke = lambda: {name for name, many in replies().items() if many > before.get(name, 0)}
    for _ in range(600):
      if w.rows("select 1 from entry where kind = 'created'", "reader"): break
      w.rest(0.1)
    else: raise AssertionError(f"no agent began:\n{w.text()}")
    before = replies()
    bob.type("@every"); bob.until("◉ everyone +all who are here"); bob.type("\t"); bob.until("┃ ◉everyone\n"); bob.type("lunch?"); bob.until("to @everyone"); bob.type("\r")
    w.until("bob to everyone"); w.until("lunch\\?")
    w.type("@bo"); w.until("◉ bob +guest, here"); w.type("\x15")
    w.type("mine"); bob.type("his"); two.until("┃ mine"); two.type(" too"); w.until("┃ mine too"); bob.until("┃ his")
    for one in w, two, bob: one.rest(0.8)
    assert "heard" not in w.text() and not woke(), f"talk between people woke {woke()}:\n{w.text()}"
    bob.type("\x15@reader read this\r"); w.until("read this")
    for _ in range(600):
      if woke(): break
      w.rest(0.1)
    assert woke() == {"reader"}, f"a word to one agent woke {woke()}"
    assert [json.loads(line)[1::3] for line in w.rows("select said from entry where kind = 'message'", "reader")] == [["@bob", "read this"]]
    bob.type("\x15his"); bob.until("┃ his"); bob.rest(0.8)
    for one in w, two, bob: one.kill()
    w.open(); w.until("to main +script"); two.open(); two.until("to main +script"); bob.open(); bob.until("┃ his")
    w.until("┃ mine too"); two.until("┃ mine too"); assert "mine" not in bob.text(), bob.text()
    bob.until("to main +script")
    bob.type("\x15hello\r")
    w.until("bob +\\d"); w.until("heard"); bob.until("heard")
    assert w.said(1)[-1] == "@bob", w.said(1)
    w.type("\x15/allow bob read\r"); bob.until("You can only read here")
    bob.type("more\r"); bob.until("you may read here, and not speak"); bob.until("┃ more")
    w.type("/allow bob nothing\r")
    print(f"    a right is gone after {bob.until('invitation to this session ended|nobody invited bob') * 1000:.0f} ms")
    w.rest(1)
    got = far(his, "true", say=json.dumps({"open": str(w.room)}).encode() + b"\n")
    assert b"nobody invited bob to" in got.stdout, ("a guest comes in again", got)
  finally:
    for one in bob, two:
      try: one.kill()
      except OSError: pass

def palette(w):
  """ctrl+p finds all that he can do, by words in any order, goes on to what a command can be, and gives the draft back."""
  w.resize(130, 34)
  w.until("to main +script"); w.type("go\r"); w.until("All is said"); w.type("a draft")
  w.type("\x10"); w.until("Search commands, agents and settings"); w.until("Change the model.*/model")
  w.type("find session"); w.until("Find in this session.*/find"); w.type("\x15")
  w.type("zz9"); w.until("Find “zz9” in this session"); w.type("\x15")
  w.type("new session"); w.until("Begin anew.*/clear"); w.type("\x15pause"); w.until("Pause the agent.*/pause"); w.type("\x15")
  w.type("cmdl"); w.until("(?s)Find “cmdl” in this session.*Similar.*Change the model"); w.type("\x15")
  w.type("model\r"); w.until("script +current"); w.type("\x1b"); w.until("Change the .*/model"); w.type("\x1b"); w.until("a draft"); w.until("Context")
  w.type("\x10hide side\r"); w.until(r"(?s)\A(?!.*Context ▸).*a draft")
  w.type("\x10"); w.until("Lately"); w.until("Show the sidebar")


def side(w):
  """The list beside the room says who works, who asks, who waits for another one and who rests: a light goes over the work of the one that he looks at, and over nothing else. A press on an agent shows its work, a message goes to it, and esc goes back."""
  w.resize(130, 34)
  w.until("to main +script")
  w.type("go\r"); w.until("review asks"); w.until("tests +sleep 66 .*\\ds"); w.until("docs +(idle +)?(now|\\d+[ms])")
  w.until("main +(waiting )?for tes"); w.until("Agents.* 1 working"); w.rest(0.3)  # who only waits for another one, or for a person, does not work
  rows = {name: next(n for n, line in enumerate(w.text().split("\n"), 1) if re.search(rf"^. ?. {name}\b", line[97:])) for name in ("main", "review", "tests", "docs")}
  assert [*rows.values()] == sorted(rows.values()), rows
  def lit(sought=""):
    """The agents over whose row a light goes. The one that is sought gets time for its frames on a machine that is busy."""
    inks, looks = {name: set() for name in rows}, 0
    while looks < 30 or sought and len(inks[sought]) < 4 and looks < 200:
      w.read(0.05); looks += 1
      for name, n in rows.items(): inks[name].add(tuple(w.screen.buffer[n - 1][x].fg for x in range(97, 130)))
    return [name for name, seen in inks.items() if len(seen) > 3]
  assert not (those := lit()), f"a light goes over {those}, and he looks at main, which waits"
  w.rest(0.6)  # no frame is half read then
  x, y = w.find("(?<=^    )Three of them")  # its program shows the same words while it runs
  w.drag((x, y), (125, y)); w.rest(0.4)
  assert w.copied() == "Three of them work.", repr(w.copied())
  w.press(110, rows["tests"]); w.until("← tests"); w.until("Prove it"); w.until("sleep 66"); w.point(9, 9); w.rest(0.3)  # a row under the pointer has no light
  assert (those := lit("tests")) == ["tests"], f"he looks at tests, which works, and the light goes over {those}:\n{w.brief()}"
  assert "\n    Three of them" not in w.text(), w.text()  # its own program holds these words
  w.type("\x1b"); w.until(r"\n    Three of them")  # it goes back also while work runs, and stops nothing
  w.type("@docs\r"); w.until("← docs"); w.until("Write it|2 messages with main")
  w.type("shorter\r"); w.until("heard shorter")
  w.type("\x1b"); w.until(r"\n    Three of them"); w.rest(0.3); assert "stopped" not in w.text(), w.text()
  w.type("\x02"); w.until("4 agents"); w.rest(0.3); assert "1 working" not in w.text(), w.text()
  w.resize(80, 30); w.rest(1); w.type("\x02"); w.until("Agents.* 1 working"); w.until("docs +(idle +)?(now|\\d+[ms])")
  w.press(60, w.find("docs +(idle +)?(now|\\d+[ms])")[1]); w.until("← docs"); w.rest(0.3); assert "1 working" not in w.text(), w.text()

def context(w):
  """The context stands beside the input and stays there while a press shows what fills it. A press on a kind shows its parts, and a narrow window has it in the top row."""
  w.resize(130, 34)
  w.until("to main +script"); w.type("go\r"); w.until("All is said"); w.until("Context ▸.*[\\d.]+[k%]")
  at = w.find("Context ▸")
  assert at[0] > 95 and 0 <= at[1] - w.find("┃ +Message main")[1] < 4, at  # its last row is that of the foot
  w.press(*at); w.until("■ Engine +\\d"); w.until("■ Instructions +\\d"); w.rest(0.3)
  assert w.find("Context ▾") == at, w.text()
  w.press(*w.find("■ Engine")); w.until("The engine, read first +\\d"); w.rest(0.3)
  w.type("one\x1b[13;2utwo\x1b[13;2uthree"); w.until("three"); w.rest(0.3)
  assert w.find("Context ▾") == at, w.text()
  w.press(*at); w.until("Context ▸"); w.rest(0.3); w.type("\x1b"); w.until("All is said"); w.rest(0.3); assert "■" not in w.text(), w.text()
  w.resize(60, 30); w.rest(0.5); assert "Context" not in w.text(), w.text()
  w.type("\x7f" * 20 + "/context\r"); w.until("■ Engine"); w.type("\x1b"); w.rest(0.4); assert "■" not in w.text(), w.text()

def settings(w):
  """A setting is changed in its place, the file holds it, and delete takes it back."""
  w.until("to main +script")
  w.type("/config\r")
  w.until("Search settings")
  w.type("claude.quiet"); w.until("Settings +1\\b")
  w.type("\r"); w.rest(0.2); w.type("\x1545\r")
  w.until("quiet was 30 and is 45")
  assert "quiet = 45" in (w.base / "home/furb.toml").read_text()
  w.type("\x1b[3~"); w.until("was 45 and is 30")
  assert "quiet = 45" not in (w.base / "home/furb.toml").read_text()
  w.type("\x1b"); w.until("/ commands")

EAR = '''#!/usr/bin/env python3
import json, os, sys
def emit(**line): print(json.dumps(line), flush=True)
emit(args=sys.argv[1:], place=os.path.basename(os.getcwd()))
for line in sys.stdin:
  word = json.loads(line)["word"]
  if word == "die": sys.exit("the wire is cut")
  if word in ("busy", "free"): emit(busy=word == "busy")
  emit(echo=word)
open("ended", "w").close()
'''
USES = '''
import json
one = None
seen = state("seen", lines=[])
def hear(line): seen.lines.append(json.dumps(line).replace('"', "") if line else "END " + one.why)
@wrap("top")
def row(top): return column(top, text("SEEN " + " ".join(seen.lines[-4:])))
@on("release")
def up(name): seen.lines.append("UP-" + name)
@key("f9")
def start():
  global one
  one = Program("ear.py", hear, "one", 2)
@key("f6")
def busy(): one.say(word="busy")
@key("f7")
def free(): one.say(word="free")
@key("f12")
def die(): one.say(word="die")
'''

def uses(place):
  """A kit there that starts a program beside the window, and hears a key that goes up."""
  kit = place / "kits/uses"
  kit.mkdir(parents=True)
  (kit / "window.py").write_text(USES)
  (kit / "ear.py").write_text(EAR); (kit / "ear.py").chmod(0o755)
  (kit / "kit.toml").write_text('about = "uses"\ndefault = true\n')

def beside(w):
  """A kit runs a program beside the window: both speak, its crash is told with its reason, and it ends with the window that started it."""
  uses(w.base / "home")
  w.until("SEEN"); w.until("to main +script")
  assert b"\x1b[>3u" in w.modes, "no terminal was asked for the release of a key"
  w.type("a\x1b[97;1:3u\x1b[32;1:3u"); w.until("SEEN UP-a UP-space"); w.until("┃ a")
  w.type("\x1b[20~"); w.until("{args: \\[one, 2\\], place: uses}")
  w.type("\x1b[17~"); w.until("{echo: busy}")
  (w.base / "home/kits/uses/window.py").write_text(USES + "start()\n")
  w.until("echo: busy} .*args: \\[one, 2\\]")  # a new version ends the program of the old one, and not the one it starts itself
  w.rest(0.5); w.type("\x1b[17~"); w.until("args: .*{echo: busy}")
  w.type("\x1b[24~"); w.until("ear.py of uses ended: the wire is cut"); w.until("END the wire is cut")
  w.type("\x1b[20~"); w.until("END the wire is cut.*args: "); w.rest(0.5)
  ended = w.base / "home/state/uses/ended"
  ended.unlink()  # of the version before
  w.kill()
  late = time.monotonic() + LAST
  while not ended.exists(): assert time.monotonic() < late, "the program outlived its window"; time.sleep(0.02)
  w.open()

def trust(w):
  """A kit that came with the folder of a project is as if it were not there until he says yes, and one that an agent made for the session starts no program until he turns it on for this folder."""
  uses(w.room / ".furb")
  w.until("brings .furb")
  mine = w.base / "home/furb.toml"
  mine.write_text(mine.read_text() + "kits.uses.on = true\n")
  w.rest(1)
  w.type("\x1b[20~"); w.rest(0.7)
  assert "SEEN" not in w.text() and "args" not in w.text(), w.text()
  w.type("hello\r"); w.until("heard"); w.rest(1)
  assert "SEEN" not in w.text() and "use them" in w.text(), w.text()  # an enter that was meant for the input takes nothing
  w.press(*w.find("use them")); w.until("SEEN"); w.rest(1)
  assert "use them" not in w.text(), w.text()
  w.type("\x1b[20~"); w.until("{args: ")
  made = w.session() / ".furb/kits"
  made.mkdir(parents=True); shutil.move(w.room / ".furb/kits/uses", made / "uses")
  mine.write_text(mine.read_text().replace("kits.uses.on = true\n", "")); w.rest(1.5)
  w.type("\x1b[20~"); w.until("was made in this session")
  had = w.text().count("{args: ")
  w.type("/config kits.uses.on true place=here\r"); w.until("kits.uses.on was"); w.rest(1)
  w.type("\x1b[20~"); w.until(r"(?s)" + ".*".join([re.escape("{args: ")] * (had + 1)))

def newer(w):
  """A new build waits while a program is busy and says so. One that only listens holds nothing."""
  uses(w.base / "home")
  w.until("SEEN"); w.until("to main +script")
  w.type("\x1b[20~"); w.until("args")
  w.type("\x1b[17~"); w.until("{echo: busy}")
  build, ended = w.base / "furb", w.base / "home/state/uses/ended"
  os.utime(build, (time.time() - 5,) * 2)
  w.until("furb updates itself when uses is done")
  w.rest(1.5)
  assert not ended.exists(), "the build cut a program that was busy"
  w.type("\x1b[18~"); late = time.monotonic() + LAST
  while not ended.exists(): assert time.monotonic() < late, "a program that rests held the old build:\n" + w.text(); w.read(0.05)
  w.until("to main +script")
  os.utime(build)

def lands(w):
  """A landing shows in an open window, and the draft stays, with each letter that he types meanwhile."""
  w.until("to main +script"); w.type("half a wo"); w.until("half a wo")
  last, ready = "files", w.base / "ready"
  for word, more in ("orders", "rd"), ("deeds", " more"):
    new = ready.resolve().with_name(word)
    shutil.copytree(ready.resolve(), new)
    text = (path := new / "crates/furb-client/widgets/widgets.py").read_text()
    assert (old := f'("@", "{last}", "type @")') in text, "the foot has no such words, so this proves nothing"
    path.write_text(text.replace(old, f'("@", "{word}", "type @")')); last = word
    (link := w.base / "next").symlink_to(new); link.replace(ready)
    w.until(f"@ {word}"); w.type(more)
  w.until("half a word more")
def trial(w):
  """A newer build that cannot make itself ready never gets the window: it stays, with the draft in it, and says why. The next good one gets it."""
  build, bad = w.base / "furb", '[ "$FURB_READY" ] && exit 0; exec cat' if (w.base / "home/kits/zz").exists() else "echo planted >&2; exit 3"
  def put(text=None):
    new = build.with_name("new")
    if text: new.write_text(text)
    else: shutil.copy2(FURB, new)
    new.chmod(0o755); os.utime(new, (time.time() - 5,) * 2); new.replace(build)
  w.until("to main +script")
  w.type("half a wo"); w.until("half a wo")
  put(f"#!/bin/sh\n{bad}\n")
  w.until(r"what\s+is\s+newer\s+does\s+not\s+run,\s+so\s+this\s+window\s+stays(?s:.*)planted"); w.type("rd"); w.until("half a word")
  shutil.copy2(FURB, w.base / "real")
  put(f'#!/bin/sh\n[ $# = 0 ] && echo "only the window fails" >&2 && exit 3\nexec "{w.base}/real" "$@"\n')
  w.until(r"only the window\s+fails"); w.type(" more"); w.until("half a word more")
  w.type("\x15"); w.type("still here\r"); w.until("heard")
  def over(*each):
    count = lambda: [one.raw.count(b"\x1b[>3u") for one in each]
    before, late = count(), time.monotonic() + LAST; put()
    while not all(now > was for now, was in zip(count(), before)): assert time.monotonic() < late, "a good build did not get each window:\n" + "\n".join(one.text() for one in each); w.read(0.05)
  w.type("a second dr"); w.until("a second dr"); w.rest(1); over(w)
  w.type("aft"); w.until("a second draft")
  far = w.guest("bob"); far.until("to main +script"); far.type("from f"); far.until("from f"); far.rest(1); over(w, far)
  far.type("ar"); far.until("from far"); w.until("a second draft")

def wishes(w):
  """What a person wants stands on a list in his words. It ends by a proof alone, outlives the session, and he changes it himself."""
  w.resize(100, 50)  # his first message still stands above the second one
  w.until("to main +script")
  w.type("Make a.txt. Always write short texts. And paint it blue.\r")
  w.until("(?m)^    no proof yet")
  w.until("2 wishes"); w.until("∞ holds always")
  def names(): return re.search(r"(?m)^ *[□∞✓✗] +(wish|rule)\d", w.text())
  assert not names(), w.text()  # a name such as wish1 is for commands
  assert not re.search(r"list\.toml|\d writes?", w.text()), w.text()  # what the kit keeps for itself is no work to look at
  w.type("go\r"); w.until("(?m)^    proved"); w.until("● Make a.txt"); w.until("(?m)^ +Open a.txt"); w.until("✓ done"); w.rest(0.5)
  w.until(r"1 wish\b"); assert not names(), w.text()
  w.rest(0.5); w.daemon(); w.kill()
  shutil.rmtree(w.session()); w.open()
  w.until("to main +script"); w.until(r"1 wish\b")
  w.type("/search_messages paint  it|no such words\r"); w.until("Make a.txt. Always write short texts. And paint it blue.")  # the session that heard it is gone
  w.type("/drop_wish wish3 not blue\r"); w.until("wish3 was dropped"); w.until(r"\(not blue\)"); w.rest(0.5)
  assert not re.search(r"\d wish", w.text()), w.text()
  w.type("/wish A second page\r"); w.until(r"1 wish\b")
  w.type("/wishes\r"); w.until(r"(?s)Wishes +esc.*Open +1\b.*Always +1\b.*Done +1\b.*Dropped +1\b"); w.until("✗ paint it blue")
  w.type("\x1b[B\x1b[Bo"); w.until("proof test -f a.txt")
  w.type("\x1b[A\x1b[A\r"); w.until("Drop it"); w.type("\r"); w.until(r"(?s)Always +1\b.*Done +2\b")
  (w.room / "a.txt").unlink()
  w.type("p"); w.until("its proof fails now"); w.until(r"Open +1\b")
  w.type("\x1b"); w.until("/ commands")

def mouse(w):
  """What can be pressed says so under the pointer, tells more after a rest, and answers to each button and to the keys. A pointer costs no more than it shows."""
  w.until("to main +script")
  w.type("go\r"); w.until("▸ Ran echo"); w.until("All is said"); w.rest(1)
  x, y = w.find("Ran echo")
  still, ground = w.inks(y), w.fills(y)
  px, py = w.find("All is said")
  prose = w.inks(py)
  w.point(px, py); w.rest(0.6)
  assert w.inks(py) == prose, "words that nobody can press light up"
  rows = w.text().splitlines()[:-1]
  w.point(x, y); w.rest(0.15)
  assert w.inks(y) != still, "nothing shows what the pointer is on"
  assert w.fills(y) == ground, "the pointer changes the ground, which is the sign of what is chosen"
  foot = w.text().splitlines()[-1]
  w.rest(0.6)
  assert w.text().splitlines()[-1] != foot, "a rest tells nothing"
  assert w.text().splitlines()[:-1] == rows, "a tip moves the room"
  w.rest(0.5); w.raw = b""; w.rest(2)
  assert not w.raw, f"a pointer at rest costs {w.frames()} frames"
  w.type("".join(f"\x1b[<35;{x + n % 7};{1 + n % 28}M" for n in range(1000)) + f"\x1b[<35;{x};{y}M")
  w.rest(1)
  print(f"    1000 moves: {w.frames()} frames")
  assert w.frames() <= 100 and w.inks(y) != still, w.frames()
  w.press(x, y); w.until("Ran .*▾")
  w.press(*w.find("Ran ")); w.until("▸ Ran ")
  x, y = w.find("Ran "); w.point(1, 1); w.rest(0.2); w.point(x, y); w.rest(1); tip = w.text().splitlines()[-1]
  w.drag((x, y), (x + 9, y)); w.point(1, 1); w.rest(1)
  assert tip != foot and w.text().splitlines()[-1] != tip, "what rested before a drag leaves its tip for ever: " + tip
  had = w.text()
  w.press(*w.find("Ran "), 2); w.rest(0.4)
  assert "Copy what it printed" in w.text() and "Copy" not in had, w.text()
  w.type("\x1b"); w.rest(0.4)
  assert "Copy" not in w.text(), w.text()
  w.point(1, 1)
  for _ in range(12):  # the same by the keys
    w.type("\x1b[1;3A"); w.rest(0.1)
    if w.inks(w.find("Ran ")[1]) != still: break
  w.type("\r"); w.until("Ran .*▾")

CODE = """def total(prices, percent=0):
    whole = sum(price * (100 - percent) for price in prices) / 100 if percent else sum(prices)
    return round(whole, 2)

print(total([1, 2]))"""

def copies(w):
  """What the mouse takes is what was said: no mark, no gutter, no space at an end, and a row that was wrapped is one line."""
  w.resize(60, 30)
  w.until("to main +script")
  w.type("go\r"); w.until("That is all"); w.rest(0.5)
  w.drag(w.find("def total"), (w.find(r"print\(total")[0] + len("print(total([1, 2]))") - 1, w.find(r"print\(total")[1])); w.rest(0.4)
  assert w.copied() == CODE, repr(w.copied())
  x, y = w.find("percent=0")
  for _ in range(2): w.press(x + 2, y)
  w.rest(0.4)
  assert w.copied() == "percent", w.copied()
  w.rest(0.8)
  for _ in range(3): w.press(x + 2, y)
  w.rest(0.4)
  assert w.copied() == CODE.split("\n")[0], w.copied()

def tall(w):
  """A list that is taller than the terminal keeps the chosen one on the screen, and costs one frame for a key."""
  w.until("to main +script")
  kit = w.base / "home/kits/mine"
  kit.mkdir()
  (kit / "window.py").write_text('@command\nasync def fifty():\n  """Ask for one of fifty."""\n  notice(await choose("Which?", [f"option {n}" for n in range(50)]), "good", 60)\n')
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.rest(1); w.resize(60, 10); w.rest(0.5)
  w.type("/fifty\r"); w.until("option 0"); w.rest(0.5)
  w.raw = b""
  for n in range(1, 101):
    w.type("\x1b[B"); w.until(rf"(?s)Which\? +{n % 50 + 1} of 50.*option {n % 50}\b")
  assert w.frames() <= 101, w.frames()  # one more says that a newer window waits for his choice
  w.type("\r"); w.until("● option 0")

def order(w):
  """A kit whose name comes before furb still stands over it, also at a start."""
  kit = w.base / "home/kits/a"
  kit.mkdir()
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return column(top, text("THE TOP OF A"))\n')
  (kit / "kit.toml").write_text('about = "a"\ndefault = true\n')
  w.until("to main +script"); w.kill(); w.open()
  w.until("THE TOP OF A"); w.until("to main +script")

def taken(w):
  """A kit that is off brings its parts of the window once an agent takes it."""
  kit = w.base / "home/kits/late"
  kit.mkdir()
  (kit / "agent.py").write_text('"""late: a kit that is off."""\ndef hum():\n  """Hum."""\n  return 1\n')
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return column(top, text("THE TOP OF LATE"))\n')
  (kit / "kit.toml").write_text('about = "late"\ndefault = false\n')
  w.until("to main +script"); w.rest(1)
  assert "THE TOP OF LATE" not in "\n".join(w.screen.display), "a kit that nobody took shows its part"
  w.type("go\r"); w.until("THE TOP OF LATE"); w.until("It is here.")

def codes(w):
  """An exit code that the program took is no fault. One that stopped it is."""
  w.until("to main +script")
  w.type("go\r"); w.until("first is done"); w.rest(0.3)
  assert "✗" not in w.text(), w.text()
  w.type("go\r"); w.until("✗ +await bash.*exit 4.* exit 4")

def draws(w):
  """A table keeps its columns in line, also with a cell that is too long and with signs that take two columns, and a frame closes on each side."""
  kit = w.base / "home/kits/mine"
  kit.mkdir()
  (kit / "window.py").write_text('@wrap("top")\ndef framed(top): return column(top, box("inside", title="A TITLE", foot="its foot"))\n')
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.resize(70, 30); w.until("to main +script"); w.until("inside")
  w.type("go\r"); w.until("short"); w.rest(0.5)
  rows = w.text().split("\n")
  at = w.find("what it is")[0]
  assert w.find("short")[0] == at and w.find("a long text")[0] == at - 2, w.text()  # the two signs before it are four columns wide
  (_, first), (_, last) = w.find("a long text"), w.find("FINIS")
  assert last > first and all(not row[:at - 1].strip() and row[at - 1:at].strip() for row in rows[first:last]), w.text()
  top, side, foot = (next(row for row in rows if word in row) for word in ("A TITLE", "inside", "its foot"))
  assert [(row.index(a), len(row)) for row, a in ((top, "╭"), (side, "│"), (foot, "╰"))] == [(top.index("╭"), len(top))] * 3 and (top[-1], side[-1], foot[-1]) == ("╮", "│", "╯"), w.text()
  w.drag((1, first), (69, last)); w.rest(0.4)
  assert w.copied().count("\n") == last - first, repr(w.copied())

def light(color): return sum(k * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for k, v in zip((0.2126, 0.7152, 0.0722), (int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))))

def colors(w):
  """Each word can be read on a dark and on a light terminal: 4.5 to 1 for words, and 3 to 1 for what stands beside them, as the spinner and the light over a word in each frame."""
  for paper in "#101014", "#ffffff", "#fdf6e3":
    w.kill(); w.paper = paper; w.open()
    w.until("to main +script")
    low, turns = {}, set()
    def looks():
      for y, line in enumerate(w.screen.display):
        for x in range(w.size[0]):
          c = w.screen.buffer[y][x]
          fore, back = c.fg, paper[1:] if c.bg == "default" else c.bg
          if spins := "\u2800" < c.data <= "\u28ff": turns.add(c.data)
          if not (c.data.isalnum() or spins) or fore == "default": continue
          if c.reverse: fore, back = back, fore
          a, b = sorted((light(fore), light(back)))
          low[fore, back] = (b + 0.05) / (a + 0.05), f"{c.data}, #{fore} on #{back}, in {line[max(0, x - 20):x + 40].strip()}"
    w.type("go\r"); w.until("■ stop")
    late = time.monotonic() + 15
    while len(turns) < 4 and time.monotonic() < late: w.rest(0.1); looks()
    assert len(turns) > 3, f"no spinner turned: {turns}"
    w.until(r"(?s)\A(?!.*■ stop).*All is said"); w.type("/"); w.rest(0.5); looks()
    worst = min(low.values())
    print(f"    on {paper} the faintest signs have {worst[0]:.1f} to 1: {worst[1]}")
    assert worst[0] >= 3, (paper, worst)
    x, y = w.find("All is said")
    c = w.screen.buffer[y - 1][x]
    assert c.fg == "default" or (max(light(c.fg), light(paper[1:])) + 0.05) / (min(light(c.fg), light(paper[1:])) + 0.05) >= 4.5, (paper, c)
    w.type("\x15"); w.rest(1.5)  # a draft of before stands in the next window until this is on the disk

def agent(w):
  """`furb --agent` opens one more window of a session on the work of an agent: by its folder, by the words that a widget gets, and from another
  machine. Each keeps its view, and the draft of who writes there, also under a newer build and once it opens again, and a name that does not live is told."""
  w.until("to main +script"); w.type("/start_agent writer\r"); w.until("2 agents")
  kit = w.base / "home/kits/more"; kit.mkdir()
  (kit / "kit.toml").write_text('about = "more windows"\ndefault = true\n')
  (kit / "window.py").write_text('@command\ndef more():\n  """The words of one more window."""\n  copy(json.dumps(opens("writer")))\n@menu("agent")\ndef _(name): return [["one more act", lambda: None]]\n')
  w.type("plain"); w.until("┃ plain")
  here, far = Window(w.base, words=["--agent", "writer"]), w.guest("bob", "--agent", "writer")
  for one in here, far:
    one.until("to writer +script")
    assert "Message writer" in one.text(), f"a window opened on an agent shows another view:\n{one.text()}"
  here.type("/more"); here.until("The words of one more window"); here.type("\r"); here.until("copied")
  words = json.loads(here.copied())
  assert words[-4:] == ["--in", w.session().name, "--agent", "writer"] and str(w.base / "furb") in words, words
  named = Window(w.base, run=words); named.until("Message writer")
  here.type("hello\r")
  for one in here, far, named: one.until("heard")
  assert [json.loads(line)[4] for line in w.rows("select said from entry where kind = 'message'", "writer")] == ["hello"], "a message did not go out once"
  named.type("\x1b[Z"); named.until("back to writer")                          # shift+tab shows the next agent
  here.type("first"); here.until("┃ first"); named.until("┃ first"); far.type("third"); far.until("┃ third")  # both on this agent are his, and the one on main has a draft of its own
  each = {w: "plain", here: "first", named: "first", far: "third"}
  for one in each: one.rest(0.8)
  before = {one: one.raw.count(b"\x1b[>3u") for one in each}
  new = w.base / "new"; shutil.copy2(FURB, new); os.utime(new, (time.time() - 5,) * 2); new.replace(w.base / "furb")
  end = time.monotonic() + LAST
  while not all(one.raw.count(b"\x1b[>3u") > before[one] for one in each):
    assert time.monotonic() < end, "a newer build did not get each window:\n" + "\n".join(one.text() for one in each)
    w.read(0.05)
  def stands():
    for one, draft in each.items(): one.until("to main +script" if one in (w, named) else "to writer +script"); one.until(f"┃ {draft}")
    assert "back to writer" in named.text() and "writer" not in w.text().split("\n")[0], "a window lost its view:\n" + named.text() + w.text()
    assert all("  writer  " in one.text().split("\n")[0] and "back to" not in one.text() for one in (here, far)), "a window left its agent:\n" + here.text() + far.text()
  stands()
  dead = Window(w.base, words=["--agent", "nobody"])
  while dead.fd in OPEN: dead.read(0.05)
  code = os.waitstatus_to_exitcode(os.waitpid(dead.pid, 0)[1])
  assert code == 1 and b"there is no agent nobody in this session. Agents here: main, writer" in dead.raw, (code, dead.raw[-400:])
  for one in here, w: one.kill()
  w.open(); w.until("┃ plain"); here.open(); here.until("┃ first")
  assert "writer" not in w.text().split("\n")[0] and "  writer  " in here.text().split("\n")[0], w.text() + here.text()
  here.until("to writer +script"); w.until("2 agents"); here.type(" of all"); named.until("┃ first of all"); w.type("\x15/retire writer\r")  # what he types reaches his other window once this one is linked: before that its page is the one of before
  for one in here, far: one.until("writer has finished. Its work stays here"); one.until("back to main")

def model(w):
  """The top never says that an agent has no model before the session told who lives, as when a window opens or its link comes back: the agent works, and
  a session that is busy tells it late."""
  w.until("to main +script"); w.daemon()
  w.type("go\r"); w.until("heard"); w.until("to main +script")
  assert b"no model" not in w.raw, "the top said that an agent with a model has none"

# A window with such a kit breaks the rule of the scenario, so the scenario must see it.
PLANTS = {
  "trust": '@key("enter")\ndef takes(): send(command="/config trust yes", to="main"); return False\n',
  "chips": '@key("paste")\ndef raw(said): one = state("draft"); one.text += said; one.caret = len(one.text)\n',
  "pictures": '@wrap("screen")\ndef _(page): painted.clear(); return page\n',
  "paused": '@widget("top")\ndef silent(): return text("furb", right=("to main   script", "dim"))\n',
  "lands": '@on("open")\ndef lost(*_): state("draft").text = ""\n',
  "effort": '@click("level")\ndef dead(by): pass\n',
  "versions": '@wrap("side")\ndef same(below):\n  for a in calls.values():\n    if a.kind == "reply" and a.value and len(a.value) > 2: a.value[2].pop("version", None)\n  return below\n',
  "tilde": '@wrap("screen")\ndef whole(page): me.home = ""; return page\n',
  "homed": "",  # main() takes the HOME of its own away
  "model": '@on("linked")\ndef lost(): [one.pop("model", None) for one in agents.values()]\n',
  "agent": '@on("linked")\ndef leaves(): view.agent = "main"\n',
  "people": '@widget("talk")\ndef unsigned(i): return text(i.text)\n',
  "draws": '@wrap("top")\ndef torn(top): return column(text("  ╭─A TITLE──╮"), top)\n',
  "mouse": '@wrap("program")\ndef dead(node, item):\n  def bare(x):\n    if isinstance(x, dict): x.pop("on", None)\n    if isinstance(x, list): [bare(y) for y in x]\n    return x\n  return bare(node)\n',
  "context": '@wrap("context")\ndef dead(node, wide): return box(column(*[text(*t[2]) for t in node[2][2]]), edge="none")\n',
  "palette": '@widget("deeds")\ndef _(): return []\n',
  "side": '@wrap("card")\ndef dead(node, agent, how): return text(agent)\n',
  "begun_by": '@wrap("card")\ndef dead(node, agent, how): return text(agent)\n',
  "trial": "# the newer build says that it is ready, and shows nothing\n",
  "copies": '@wrap("talk")\ndef gutter(node, item): return row(text("\\n".join("|" * 40), w=2), box(node, edge="none", grow=True))\n',
  "tall": 'drawn = Dialog.sheet\ndef first(self):\n  was, self.pick = self.pick, 0\n  try: return drawn(self)\n  finally: self.pick = was\nDialog.sheet = first\n',
  "order": '@widget("top")\ndef other(): return text("to main script")\n',
  "taken": '@wrap("top")\ndef deaf(top):\n  had = state("taken", names=[]).names\n  if "late" not in had: had.append("late")\n  return top\n',
  "codes": '@wrap("program")\ndef red(node, item): return column(node, text("✗"))\n',
  "colors": '@wrap("theme")\ndef pale(colors): return colors | {"dim": me.paper}\n',
  "tells": '@wrap("status")\ndef each(said): return [*said[:2], str(me.now)] if said[0] == "blocked" else said\n',
  "asks": 'took = []\n@wrap("questions")\ndef takes(node):\n  if any("Which" in str(a.words) for a in questions()) and state("draft").text and not took: took.append(1); press("tab")\n  return node\n',
}

WORDS = {
  "pictures": """import pathlib
await bash('''python3 -c '
import struct, zlib
for path, ink in ("calm.png", (58, 98, 160)), ("warm.png", (196, 74, 58)):
  part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
  open(path, "wb").write(bytes([137, 80, 78, 71, 13, 10, 26, 10]) + part(b"IHDR", struct.pack(">IIBBBBB", 640, 360, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress((bytes([0]) + bytes(ink) * 640) * 360)) + part(b"IEND", b""))
' ''')
say(f"got {await choose('Which cover?', {'warm': 'the eye', 'calm': ['the text', '![calm  the page](calm.png)']}, best='calm')}")""",
  "side": """if me.name == "main":
  names = await asyncio.gather(*[start_agent(name) for name in ("tests", "docs", "review")])
  say("Three of them work.")
  got = await asyncio.gather(*[ask(str, said, name) for said, name in zip(("Prove it", "Write it", "Judge it"), names)])
elif me.name == "tests": await bash("sleep 66")
elif me.name == "review": answer(await ask(bool, "Is it good?", "@people"))
else: answer("written")
---
say("heard shorter")""",
  "wishes": '''await wish("Make a.txt")
await wish("Always write short texts", rule=True)
await wish("paint it blue")
await wish("")
say("sorted")
---
try: await prove_wish("wish1", "test -f a.txt", "Open a.txt")
except Refused: say("no proof yet")
---
await bash("touch a.txt")
await prove_wish("wish1", "test -f a.txt", "Open a.txt")
await wish("")
say("proved")
---
say("heard")''',
  "draws": "say(" + repr("| name | what it is |\n|---|---|\n| 日本 | a long text " + "of many words " * 10 + "FINIS |\n| b | short |") + ")",
  "mouse": 'got = await bash("echo one; echo two")\nsay("All is said.")',
  "context": 'say("All is said.")',
  "palette": 'say("All is said.")',
  "colors": 'got = await bash("echo one; sleep 6; echo two")\nsay("All is said.")',
  "copies": "say(" + repr("Here it is:\n\n```python\n" + CODE + "\n```\n\nThat is all.") + ")",
  "homed": 'say("the file says: " + await bash("cat ~/told"))',
  "taken": 'await kit("late")\nsay("It is here.")',
  "codes": 'got = await bash("echo odd; exit 3", ok=(0, 3))\nsay("The first is done.")\n---\nawait bash("exit 4")\n---\nsay("Over.")',
  "paused": 'say("I am here")',
  "versions": 'say("heard one")\n---\nsay("heard two")\n---\nsay("heard three")\n---\nsay("heard four")',
  "tilde": '''home = (await bash("cd; pwd")).strip()
await read(f"{home}/src/a.rs")
say(f"""It stands in {home}/src/a.rs, and not in {home}2/b.rs.

| Folder | What |
|---|---|
| {home}/src | the sources |

```sh
ls {home}/src
```""")
await ask(bool, f"Shall {home}/src go?", to="@people")
say("It is gone")''',
  "asks": 'one = await ask(bool, "Shall I?", to="@people")\nawait bash("sleep 2")\ntwo = await ask(typing.Literal["red", "blue"], "Which one?", to="@people")\nsay(f"got {one} and {two}")\nawait bash("sleep 77")',
  "tells": 'for what in "paint", "dry", "sell":\n  await bash("sleep 1")\n  say(f"got {await ask(bool, f"Shall I {what} it?", to="@people")}")',
  "pi": 'print(await bash("echo hi"))\nawait bash("sleep 2")\n---\nawait bash("sleep 1")',
}
SCENARIOS = {f.__name__: f for f in (paused, homed, tilde, draft, palette, once, speaks, promises, keys, scrolls, pasted, chips, widget, sizes, effort, versions, asks, tells, pictures, signs, people, side, context, settings, wishes, pi, mouse, copies, tall, order, taken, codes, draws, colors, beside, trust, newer, lands, trial, model, agent)}
for name, play in motion.SCENARIOS.items(): SCENARIOS[name], WORDS[name], PLANTS[name] = lambda w, play=play: play(w, FREE), motion.WORDS.get(name, 'say("heard")'), motion.PLANTS[name][1]
BARE = {"asks"}  # what the core shows with no kit, where one shows it in its own way
NEEDS = {"wishes": ["wishes"], "people": ["invite"], "trial": ["invite"], "agent": ["invite"]}  # the kits that a scenario rests on, turned on also where a new person has them off
for path in sorted((ROOT / "xtask/check/scenes").glob("*.py")):  # a scenario in a file of its own, so two that are made at once never meet in this one
  exec(compile(path.read_text(), str(path), "exec"), own := {})
  assert path.stem not in SCENARIOS, f"two scenarios are named {path.stem}"
  SCENARIOS[path.stem], WORDS[path.stem], PLANTS[path.stem], HOMES[path.stem] = own[path.stem], own["WORDS"], own["PLANT"], own.get("HOME", {})
  if own.get("BARE"): BARE.add(path.stem)
  NEEDS[path.stem] = own.get("NEEDS", [])
OWN = os.environ.get("KIT")  # the folder of a kit from elsewhere, as its link in ~/.furb/kits. It runs in each window here, and its own check is played
for path in [*(one for one in sorted(ROOT.glob("kits/*/check.py")) if one.parent.name != pathlib.Path(OWN or "").name), *([pathlib.Path(OWN) / "check.py"] if OWN else [])]:  # what a kit shows is checked by its own. One from elsewhere takes the place of ours of its name
  exec(compile(path.read_text(), str(path), "exec"), kit := {})
  assert not (twice := kit.get("WINDOWS", {}).keys() & SCENARIOS), f"{path} names a scenario that stands already: {twice}"  # the later one hid the other, and its planted fault passed
  for name, (words, f, *files) in kit.get("WINDOWS", {}).items(): WORDS[name], SCENARIOS[name], HOMES[name], NEEDS[name] = words, f, *(files or [{}]), [path.parent.name, *kit.get("NEEDS", [])]
  for name, plant in kit.get("WINDOW_PLANTS", {}).items(): PLANTS[name] = path.parent, *plant

class Skips(Exception):
  """What a scene needs is not on this machine, and its words say what."""

class Still(Exception): pass
def still(_, frame): raise Still(f"it stood still for {STILL} s:\n{''.join(traceback.format_stack(frame)[-4:])}")

def stage(name):
  """A home and a room of their own, with the script of a scenario in place of a model."""
  base = kills.goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-client-", dir="/tmp")).resolve())
  (base / "room").mkdir()
  if name.rstrip("!") in ("newer", "trial", "agent"): shutil.copy2(FURB, base / "furb")  # its time tells a newer build
  if name.rstrip("!") in ("lands", "forth"):
    (one := base / "builds/one").mkdir(parents=True); shutil.copy2(FURB, one / "furb")
    for part in "crates/furb-agent/text", "kits", "crates/furb-client/widgets", "crates/furb-agent/interpreter": shutil.copytree(ROOT / part, one / part, ignore=shutil.ignore_patterns("__pycache__"))
    (base / "ready").symlink_to(one)
  if files := HOMES.get(name):
    (base / "person/.cache").mkdir(parents=True)
    (base / "person/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")  # else no interpreter is found
    for path, text in files.items(): (at := base / "person" / path).parent.mkdir(parents=True, exist_ok=True); at.write_text(text)
  (base / "bin").mkdir(exist_ok=True)
  (base / "bin/claude").symlink_to("/usr/bin/false")  # kits/claude asks it who is signed in, and the real one asks the keychain of who runs this
  kit = base / "home/kits/script"
  kit.mkdir(parents=True)
  if snapshots := os.environ.get("SNAPSHOTS"): (base / "home/snapshots").symlink_to(snapshots)
  off = "".join(f"kits.{p.parent.name}.on = false\n" for p in ROOT.glob("kits/*/kit.toml")) if name.rstrip("!") in BARE and kills.UNNAMED else kills.UNNAMED
  for one in NEEDS.get(name.rstrip("!"), []):
    if (its := ROOT / "kits" / one / "kit.toml").exists() and not tomllib.loads(its.read_text())["default"]: off += f"kits.{one}.on = true\n"
  (base / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\n' + off)
  if OWN:
    shutil.copytree(OWN, kit.parent / pathlib.Path(OWN).name, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    with (base / "home/furb.toml").open("a") as file: file.write(f"kits.{pathlib.Path(OWN).name}.on = true\n")
  (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\nefforts = { "*" = ["low", "high"] }\n')
  if name.rstrip("!") == "versions": (base / "home/furb.toml").write_text((base / "home/furb.toml").read_text() + "kits.openai.local = []\n"); (kit / "versions").write_text("script-1-0 sonnet-1-0 script-2-0"); (kit / "kit.toml").write_text((kit / "kit.toml").read_text().replace('models = ["script"]', 'models = ["script", "many/*", "shut/*", "local/*"]\nwho = true')); (kit / "window.py").write_text('@wrap("mends")\ndef _(below, model): return "/mended" if model["name"] == "shut/*" else below\n@command\ndef mended():\n  """Make it ready."""\n  notice("the way to a key is open", "dim", 9)\n')
  (kit / "script.py").write_text(SCRIPT); (kit / "script.py").chmod(0o755)
  (kit / "words").write_text(WORDS.get(name, 'say("heard")'))
  return base

def without_kits(names):
  """The control: with a window that takes no kit of a person, each of these must fail."""
  base = kills.goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-client-root-", dir="/tmp")).resolve())
  for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "kits": shutil.copytree(ROOT / part, base / part, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
  code, place = (base / "crates/furb-client/widgets/window.py").read_text(), "def load(name, code):\n"
  assert code.count(place) == 1, "the place of the control is gone"
  (base / "crates/furb-client/widgets/window.py").write_text(code.replace(place, place + f"  if name not in {sorted(kit.name for kit in (ROOT / 'kits').iterdir())}: return\n"))  # by what furb brings: a scene named its kit anew, and the fault that is planted here went unseen
  each = {name: subprocess.run([sys.executable, "-B", __file__, name], env={**os.environ, "FURB_ROOT": str(base)}, capture_output=True, text=True) for name in names}
  shutil.rmtree(base, ignore_errors=True)
  if silent := {name: got.stderr.strip()[-600:] for name, got in each.items() if f"{name}: " not in got.stdout}: print(f"FAULT the control did not play: {silent}"); return True
  held = [name for name, got in each.items() if f"{name}: FAULT" not in got.stdout]
  print(f"FAULT the control is not seen: {held}" if held else f"the control is seen: {', '.join(names)} without the kits of a person")
  return bool(held)

def main():
  names = sys.argv[1:]
  if names[:1] == ["--plant"]: return without_kits(names[1:])
  if len(names) != 1:  # each in a process of its own, as many at once as the machine carries
    warm = Window(stage(""))  # the sandboxes that the first start of a home builds, once for all of them
    warm.until("to main +script"); warm.kill()
    def one(name): return subprocess.run([sys.executable, "-B", __file__, name], stdout=subprocess.PIPE, text=True, env={**os.environ, "SNAPSHOTS": str(warm.base / "home/snapshots")})
    each = []
    with concurrent.futures.ThreadPoolExecutor(max(3, os.cpu_count() // 2)) as pool:
      for got in pool.map(one, names or kills.share([*SCENARIOS, *(f"{name}!" for name in PLANTS)])): each.append(got); print(got.stdout, end="", flush=True)  # what holds is told also when the rest is cut
    warm.over()
    print(f"{len(each)} scenarios, {sum(one.returncode != 0 for one in each)} faults")
    return any(one.returncode for one in each)
  bad = 0
  for name in names:
    name, planted = name.rstrip("!"), name[-1] == "!"
    base = stage(name)
    if planted:
      if name == "homed": shutil.rmtree(base / "person")
      if name not in PLANTS: print(f"{name}: no fault is planted for it"); return True
      if isinstance(PLANTS[name], tuple):  # a kit plants into its own window.py, or into the file that it names third: a copy of it takes its place
        folder, old, new, file = (*PLANTS[name], "window.py")[:4]
        shutil.copytree(folder, kit := base / "home/kits" / folder.name, ignore=shutil.ignore_patterns(".git", "__pycache__"), dirs_exist_ok=True)
        assert (said := (kit / file).read_text()).count(old) == 1, f"the place of the planted fault of {name} is gone"
        (kit / file).write_text(said.replace(old, new))
      else: (kit := base / "home/kits/zz").mkdir(); (kit / "window.py").write_text(PLANTS[name]); (kit / "kit.toml").write_text('about = "a planted fault"\ndefault = true\n')
    Window.fair = not planted
    began, w = time.monotonic(), Window(base)
    try:
      signal.signal(signal.SIGALRM, still); signal.alarm(STILL)
      SCENARIOS[name](w)
      bad += planted
      print(f"{name}: " + (f"NOT SEEN, what was planted, and the page at its end:\n{w.brief()}" if planted else f"holds ({time.monotonic() - began:.1f} s)"), flush=True)
    except AssertionError as why:
      sees = motion.PLANTS[name][0] if planted and name in motion.PLANTS else ""
      bad += not planted or not any(line.startswith(sees) for line in str(why).split("\n"))
      print(f"{name}: sees what was planted: {next((line for line in str(why).splitlines() if line.startswith(sees)), "ANOTHER FAULT ALONE, " + str(why))[:120]}" if planted else f"{name}: FAULT {str(why)[:3000]}", flush=True)
    except Skips as why: print(f"{name}: SKIPPED, {why}", flush=True)
    except Still as why:
      bad += 1
      print(f"{name}: FAULT {why}", flush=True)
    finally: signal.alarm(0); w.over()
  return bad > 0

if __name__ == "__main__": sys.exit(main())
