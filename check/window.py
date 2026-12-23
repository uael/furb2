"""window: what a person sees and does in the window of furb, in a terminal of this program with a clock.

  uv run --no-project --with pyte python -B check/window.py            each scenario
  uv run --no-project --with pyte python -B check/window.py draft      some of them, by name

Each scenario starts the real `furb` in a folder of its own, with a script in place of a model, and reads the screen that its bytes draw."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte"]
# [tool.furb.window]
# when = "after"
# builds = true
# ///
import fcntl, getpass, glob, json, os, pathlib, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time
import pyte

ROOT = pathlib.Path(__file__).resolve().parent.parent
FURB = pathlib.Path(os.environ.get("FURB_BIN", ROOT / "target/debug/furb"))
ME = getpass.getuser()
SCRIPT = '''#!/usr/bin/env python3
import json, os, sys
ask = json.load(open("ask.json"))
words = open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "words")).read().split("\\n---\\n")
print(json.dumps({"text": words[min(sum(name.startswith("reply") for name, _ in ask["history"]), len(words) - 1)]}))
print(json.dumps({"done": {"used": 1000}}))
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

class Window:
  """A window in a terminal of so many columns and rows, on a session of its own."""
  def __init__(self, base, wide=100, high=30, env={}, place=None):
    self.base, self.size = base, (wide, high)
    self.room, self.env, self.words, self.furb = base / "room", env, ["furb", *[place] * bool(place)], base / "furb" if (base / "furb").exists() else FURB
    self.open()
  def open(self):
    wide, high = self.size
    self.screen = pyte.Screen(wide, high)
    self.stream = pyte.ByteStream(self.screen)
    self.modes = b""
    self.pid, self.fd = pty.fork()
    if not self.pid:
      os.chdir(self.room)
      os.execve(self.furb, self.words, {**os.environ, "FURB_ROOT": str(ROOT), "FURB_HOME": str(self.base / "home"), "TERM": "xterm-256color", **self.env})
    OPEN[self.fd] = self
    self.resize(wide, high)
  def resize(self, wide, high):
    self.size = wide, high
    fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", high, wide, 0, 0))
    self.screen.resize(high, wide)
  def read(self, wait):
    """Take what comes within so many seconds, of each open window: one whose output nobody takes stands still, and then says nothing to the others."""
    ready = select.select([*OPEN], [], [], wait)[0]
    for fd in ready:
      try: got = os.read(fd, 1 << 16)
      except OSError: del OPEN[fd]; continue
      one = OPEN[fd]; one.modes = one.modes or got
      one.stream.feed(re.sub(rb"\x1b\[[<>=?][\d;]*[a-zA-Z]", b"", got))
    return self.fd in ready
  def type(self, text):
    """Give keys, and read between them as a terminal does: a window whose output nobody takes waits."""
    keys = text.encode()
    for at in range(0, len(keys), 512): os.write(self.fd, keys[at:at + 512]); self.read(0 if at + 512 >= len(keys) else 0.01)
  def text(self): return "\n".join(line.rstrip() for line in self.screen.display)
  def until(self, sought, wait=0):
    """The seconds until the screen holds a pattern. It gives them all the time that a busy machine needs, so a bound of speed is a law on what it gives."""
    began, wait = time.monotonic(), max(wait, 60)
    while not re.search(sought, self.text()):
      left = began + wait - time.monotonic()
      if left <= 0: raise AssertionError(f"{sought!r} did not come in {wait} s:\n{self.text()}" + "".join(f"\n\nanother window shows:\n{one.text()}" for one in OPEN.values() if one is not self))
      self.read(min(left, 0.05))
    return time.monotonic() - began
  def rest(self, wait=0.3):
    end = time.monotonic() + wait
    while (left := end - time.monotonic()) > 0: self.read(left)
    return self.text()
  def guest(self, name):
    """A window of somebody who is invited, on his own machine."""
    key, his = Link(self.base).person(name)
    subprocess.run([FURB, "say", f"/invite {name} {key}"], cwd=self.room, env={**os.environ, "FURB_HOME": str(self.base / "home")}, check=True, capture_output=True, timeout=60)
    return Window(self.base, env=his, place=f"far:{self.room}")
  def session(self): return pathlib.Path(glob.glob(str(self.base / "home/sessions/*"))[0])
  def daemon(self, must=True):
    """Kill the daemon as a crash does."""
    done = subprocess.run(["pkill", "-KILL", "-f", f"furb serve {self.room}"])
    assert not must or not done.returncode, "no daemon ran"
  def kill(self):
    # A Mac lets no program end whose last output nobody took, and no terminal close before.
    OPEN.pop(self.fd, None)
    os.kill(self.pid, signal.SIGKILL)
    end = time.monotonic() + 10
    while not os.waitpid(self.pid, os.WNOHANG)[0]:
      if time.monotonic() > end: raise AssertionError(f"the window {self.pid} does not end")
      if select.select([self.fd], [], [], 0.02)[0]:
        try: os.read(self.fd, 1 << 16)
        except OSError: time.sleep(0.02)
    os.close(self.fd)
  def said(self, word=4):
    """What people said, or who did, as the log holds it."""
    got = subprocess.run(["sqlite3", "-readonly", str(self.session() / "log"), "select said from entry where kind = 'message' order by n"], capture_output=True, text=True).stdout
    return [json.loads(line)[word] for line in got.splitlines()]
  def rows(self, ask):
    return subprocess.run(["sqlite3", "-readonly", str(self.session() / "log"), ask], capture_output=True, text=True).stdout.splitlines()

class Link:
  """What stands between two machines, in place of ssh: it finds the key of a person in the file of keys and runs what stands before it, with
  the little that a login brings, as sshd does. The sshd of a Mac serves root alone, so check/far.py proves the real one."""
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

def draft(w):
  """A daemon that is killed takes no key, and a window that is killed gives the draft back."""
  w.until("● script")
  for at, part in enumerate(["half ", "a ", "mess", "age"]):
    w.type(part)
    if at % 2: w.daemon(must=at < 2)  # the second kill can meet a daemon that does not stand yet
  w.type("\x1b[D\x1b[DX")
  w.until("half a messaXge")
  w.until("● script")
  w.rest(0.8)
  w.kill(); w.open()
  w.until("half a messaXge")
  w.type("Y")
  w.until("half a messaXYge")

def once(w):
  """A message that was sent while no daemon ran stands once in the log, and shows as received within a second of the link."""
  w.until("● script")
  for n in range(6):
    w.daemon()
    w.type(f"@people message {n}\r")
    w.until(f"message {n}")
    if n == 3: w.kill(); w.open(); w.until("● script")
    w.until("● script")
  w.rest(1.5)
  assert sorted(w.said()) == [f"message {n}" for n in range(6)], w.said()
  assert "sending" not in w.text(), w.text()

def keys(w):
  """A key reaches the screen within a frame, also in a session of a thousand messages."""
  w.until("● script")
  fill(w, 1000)
  w.rest(1)
  took = []
  for n in range(60):
    w.type("x")
    took.append(w.until("x" * (n % 40 + 1) if n < 40 else "x", 2))
    if n >= 40: took.pop()
  took.sort()
  print(f"    a key: {took[len(took) // 2] * 1000:.1f} ms at the median, {took[-1] * 1000:.1f} ms at most")
  assert took[len(took) // 2] < 0.05, took

def fill(w, many):
  """Another client says so many things to the people."""
  import socket
  link = socket.socket(socket.AF_UNIX)
  back = os.getcwd(); os.chdir(w.session()); link.connect("socket"); os.chdir(back)
  link.sendall(b"".join(json.dumps({"key": f"fill{n}", "to": "", "for": "@people", "say": f"thing **{n}** of many"}).encode() + b"\n" for n in range(many)))
  got = b""
  while got.count(b'"kept"') < many: got += link.recv(1 << 16)

def scrolls(w):
  """Each turn of the wheel counts, also when many come at once, and the end comes back."""
  w.until("● script")
  fill(w, 900)
  w.until("thing 899 of many")
  w.type("\x1b[<64;20;10M" * 100)  # 300 rows, and each message takes 3
  w.until("more below")
  top = [int(n) for n in re.findall(r"thing (\d+) of", w.rest(0.5))]
  assert top and 780 <= top[-1] <= 805, top
  w.type("\x1b[<65;20;10M" * 40)
  low = [int(n) for n in re.findall(r"thing (\d+) of", w.rest(0.5))]
  assert low and 35 <= low[-1] - top[-1] <= 45, (top, low)
  w.type("\x1b[1;5F"); w.until("thing 899 of many")
  w.type("\x1b[<64;20;10M" * 3000)
  w.until("thing 0 of many", 10)

def pasted(w):
  """A message of thousands of lines stands as its first rows, opens at a click, and slows no key."""
  w.until("● script")
  w.type("\x1b[200~" + "\n".join(f"row **{n}** of a paste" for n in range(5000)) + "\x1b[201~")
  w.until("pasted|5,?000|4999", 10)
  w.type("\r")
  w.until("4,988 more lines", 10)
  w.until("heard", 10)
  took = []
  for n in range(12): w.type("x"); took.append(w.until("x" * (n + 1), 2))
  took.sort()
  print(f"    a key beside a paste of 5,000 lines: {took[6] * 1000:.1f} ms at the median, {took[-1] * 1000:.1f} ms at most")
  assert took[6] < 0.05, took
  at = next(n for n, line in enumerate(w.text().splitlines()) if "4,988 more lines" in line)
  w.type(f"\x1b[<0;12;{at + 1}M\x1b[<0;12;{at + 1}m")
  w.until("row 4999 of a paste", 10)

def widget(w):
  """A widget of a kit shows in the open window soon after its file, a fault of it stays its own, and the draft and the caret stay."""
  w.until("● script")
  w.type("a draft\x1b[D\x1b[D")
  w.until("a draft")
  kit = w.base / "home/kits/mine"
  kit.mkdir(parents=True)
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return column(top, text("MY OWN ROW", style="accent"))\n')
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  took = w.until("MY OWN ROW", 3)
  print(f"    a new widget shows after {took * 1000:.0f} ms")
  assert took < 0.5, took
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return 1 / 0\n')
  w.until("top of mine failed: ZeroDivisionError", 3)
  assert "furb" in w.text() and "a draft" in w.text(), w.text()
  (kit / "window.py").write_text('@widget("foot")\ndef mine(:\n')
  w.until("does not run, so the one before stays", 3)
  (kit / "window.py").write_text('@widget("foot")\ndef mine():\n  while True: pass\n')
  w.until("computed too long", 20)
  w.type("Z")
  w.until("a draZft", 5)
  shutil.rmtree(kit)

def sizes(w):
  """No size of the terminal breaks the window, and the input stays."""
  w.until("● script")
  fill(w, 30)
  w.type("here")
  for wide, high in (40, 12), (20, 6), (8, 3), (200, 60), (100, 30):
    w.resize(wide, high)
    text = w.rest(0.6)
    assert high < 5 or "here" in text, (wide, high, text)
  w.type("\x1b[200~one\rtwo\n三つ 👩‍💻\x1b[201~")
  w.until("two")
  assert "hereone" in w.text(), w.text()

def asks(w):
  """A question takes no key that is being typed. Tab turns the input to it, and its answer comes in the type that was asked for."""
  w.until("● script")
  w.type("Go\r")
  w.until("main asks[^▎]*▎ Shall I")  # the program that asks shows its words before the question stands
  w.type("y")
  w.until("│ y")
  assert "answered" not in w.text(), w.text()
  w.type("\x7f\t")
  w.until("answer main")
  w.type("\x1b[B\r")
  w.until("main asks[^▎]*▎ Which one")
  w.type("\t")
  w.until("answer main")
  w.type("bl")
  w.until("│ bl")
  w.type("\r")
  w.until("got False and blue")
  w.type("\x1b"); w.rest(0.2); w.type("\x1b")
  w.until("stopped .*sleep 77", 5)
  w.until("enter send")  # the agent is asked again at once, so its next reply may run for a while: only a command that still runs keeps this away

def signs(w):
  """Each sign completes what it names, and a wrong command keeps what was typed."""
  (w.room / "some_file.txt").write_text("")
  (w.room / ".agents/skills/knit").mkdir(parents=True)
  (w.room / ".agents/skills/knit/SKILL.md").write_text("---\nname: knit\ndescription: Use when you knit.\n---\n")
  w.until("● script")
  w.type("/"); w.until("/help +Say what each command does")
  w.type("sto"); w.until("│ /sto"); w.type("p x\r"); w.until("nothing named x runs")
  w.type("\x15/nope\r"); w.until("no command is named /nope"); w.until("│ /nope")
  w.type("\x15$kn"); w.until("knit +Use when you knit")
  w.type("\t"); w.until(r"│ \$knit ")
  w.type("\x15@some"); w.until("@some_file.txt"); w.type("\t"); w.until("│ @some_file.txt ")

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
def tool(a): return text("TOOL " + a.words[0])                                # renderCall, renderResult
@wrap("run")
def working(node, a): return column(node, text("WORKING"))                    # setWorkingMessage, setWorkingIndicator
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
  w.until("● script")
  for sought in "HEADER", "FOOTER 0", "ABOVE", "BELOW", "HELLO": w.until(sought, 3)
  w.type("\x07"); w.until("FOOTER 1", 2)
  w.type("#sl"); w.until("#13-slow +another"); w.type("\t"); w.until("│ #13-slow ")
  w.type("\x15/doors all\r")
  w.until("Which color"); w.type("gr\r")
  w.until("Is that fine"); w.type("\r")
  w.until("Your name"); w.type("Ada\r")
  w.until("Your story"); w.type("\x1b[13;2utwo\r")
  w.until(r"all green True Ada 'once\\ntwo'"); w.until("│ set and pasted")
  assert w.screen.title == "A TITLE", w.screen.title
  w.type("\x15/overlay\r"); w.until("OVERLAY"); w.type("zz"); w.type("\x1b"); w.until("HELLO")
  assert "zz" not in w.text()
  w.type("go\r")
  w.until("RENDERED"); w.until("WORKING"); w.until("TOOL echo hi", 10)

def people(w):
  """Two people on two machines: each sees who said what, talk between them wakes no model, a right that is taken away calls at once, and each
  window of a person keeps a draft of its own."""
  w.until("● script")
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
    bob.until("● script", 20); two.until("● script")
    w.until("@bob is here"); bob.until(f"● {ME}")
    w.type("/start_agent reader\r"); w.until("command\\d+|reader")
    replies = lambda: w.rows("select agent from entry where kind = 'reply' and cause > 0")
    for _ in range(600):
      if w.rows("select 1 from entry where agent = 'reader' and kind = 'created'"): break
      w.rest(0.1)
    else: raise AssertionError(f"no agent began:\n{w.text()}")
    before = replies()
    bob.type("@people lunch?\r")
    w.until(r"@bob to @people"); w.until("lunch\\?")
    w.type("mine"); two.type("second"); bob.type("his")
    w.until("│ mine"); two.until("│ second"); bob.until("│ his")
    for one in w, two, bob: one.rest(0.8)
    assert "heard" not in w.text() and replies() == before, f"talk between people woke {replies()[len(before):]}:\n{w.text()}"
    bob.type("\x15@reader read this\r"); w.until("read this")
    for _ in range(600):
      if len(replies()) > len(before): break
      w.rest(0.1)
    assert {*replies()[len(before):]} == {"reader"}, f"a word to one agent woke {replies()[len(before):]}"
    assert [json.loads(line)[1::3] for line in w.rows("select said from entry where agent = 'reader' and kind = 'message'")] == [["@bob", "read this"]]
    bob.type("\x15his"); bob.until("│ his"); bob.rest(0.8)
    for one in w, two, bob: one.kill()
    w.open(); w.until("● script"); two.open(); two.until("● script"); bob.open(); bob.until("│ his", 20)
    assert sorted(re.findall("│ (mine|second)", w.text() + two.text())) == ["mine", "second"], w.text() + two.text()
    bob.until("● script", 20)
    bob.type("\x15hello\r")
    w.until("@bob +\\d"); w.until("heard"); bob.until("heard")
    assert w.said(1)[-1] == "@bob", w.said(1)
    w.type("\x15/allow bob read\r"); bob.until("You read along here", 5)
    bob.type("more\r"); bob.until("you may read here, and not speak"); bob.until("│ more")
    w.type("/allow bob nothing\r")
    print(f"    a right is gone after {bob.until('invitation to this session ended|nobody invited bob', 5) * 1000:.0f} ms")
    w.rest(1)
    got = far(his, "true", say=json.dumps({"open": str(w.room)}).encode() + b"\n")
    assert b"nobody invited bob to" in got.stdout, ("a guest comes in again", got)
  finally:
    for one in bob, two:
      try: one.kill()
      except OSError: pass

def settings(w):
  """A setting is changed in its place, the file holds it, and delete takes it back."""
  w.until("● script")
  w.type("/config\r")
  w.until("Settings type to find one")
  w.type("claude.quiet"); w.until("1 of 1")
  w.type("\r"); w.rest(0.2); w.type("\x1545\r")
  w.until("quiet was 30 and is 45")
  assert "quiet = 45" in (w.base / "home/furb.toml").read_text()
  w.type("\x1b[3~"); w.until("is 30")
  assert "quiet = 45" not in (w.base / "home/furb.toml").read_text()
  w.type("\x1b"); w.until("enter send")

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
@key("f5")
def start():
  global one
  one = Program("ear.py", hear, "one", 2)
@key("f6")
def busy(): one.say(word="busy")
@key("f7")
def free(): one.say(word="free")
@key("f8")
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
  w.until("SEEN"); w.until("● script")
  assert b"\x1b[>3u" in w.modes, "no terminal was asked for the release of a key"
  w.type("a\x1b[97;1:3u\x1b[32;1:3u"); w.until("SEEN UP-a UP-space"); w.until("│ a")
  w.type("\x1b[15~"); w.until("{args: \\[one, 2\\], place: uses}", 5)
  w.type("\x1b[17~"); w.until("{echo: busy}", 5)
  (w.base / "home/kits/uses/window.py").write_text(USES + "start()\n")
  w.until("echo: busy} .*args: \\[one, 2\\]", 5)  # a new version ends the program of the old one, and not the one it starts itself
  w.rest(0.5); w.type("\x1b[17~"); w.until("args: .*{echo: busy}", 5)
  w.type("\x1b[19~"); w.until("ear.py of uses ended: the wire is cut", 5); w.until("END the wire is cut")
  w.type("\x1b[15~"); w.rest(0.5)
  ended = w.base / "home/state/uses/ended"
  ended.unlink()  # of the version before
  w.kill()
  late = time.monotonic() + 5
  while not ended.exists(): assert time.monotonic() < late, "the program outlived its window"; time.sleep(0.02)
  w.open()

def trust(w):
  """A kit that came with the folder of a project starts no program, also not when his settings turn on a kit of that name, until he turns it on for this folder."""
  uses(w.room / ".furb")
  w.until("SEEN"); w.until("● script")
  w.type("\x1b[15~"); w.until("came with this folder", 5)
  mine = w.base / "home/furb.toml"
  mine.write_text(mine.read_text() + "kits.uses.on = true\n")
  w.rest(1)
  w.type("\x1b[15~"); w.rest(0.7)
  assert "args" not in w.text(), w.text()
  w.type("/config kits.uses.on true place=here\r"); w.rest(1)
  w.type("\x1b[15~"); w.until("{args: ", 5)

def newer(w):
  """A new build waits while a program is busy and says so. One that only listens holds nothing."""
  uses(w.base / "home")
  w.until("SEEN"); w.until("● script")
  w.type("\x1b[15~"); w.until("args", 5)
  w.type("\x1b[17~"); w.until("{echo: busy}", 5)
  build, ended = w.base / "furb", w.base / "home/state/uses/ended"
  os.utime(build, (time.time() - 5,) * 2)
  w.until("a newer furb takes over as soon as uses is done", 5)
  w.rest(1.5)
  assert not ended.exists(), "the build cut a program that was busy"
  w.type("\x1b[18~"); late = time.monotonic() + 5
  while not ended.exists(): assert time.monotonic() < late, "a program that rests held the old build:\n" + w.text(); w.read(0.05)
  w.until("● script")
  os.utime(build)

def wishes(w):
  """What a person wants stands on a list in his words. It ends by a proof alone, outlives the session, and he changes it himself."""
  w.until("● script")
  w.type("Make a.txt. Always write short texts. And paint it blue.\r")
  w.until("▎ no proof yet")
  w.until("2 open +1 rule"); w.until("wish1 Make a.txt")
  assert not re.search(r"list\.toml|\d writes?", w.text()), w.text()  # what the kit keeps for itself is no work to look at
  w.type("go\r"); w.until("▎ proved"); w.until("1 open +1 rule +1 done")
  w.rest(0.5); w.daemon(); w.kill()
  shutil.rmtree(w.session()); w.open()
  w.until("● script"); w.until("1 open +1 rule +1 done")
  w.type("/drop wish3 not blue\r"); w.until("wish3 was dropped"); w.until("(?m)^ ∞ +1 rule +1 done")
  w.type("/wish A second page\r"); w.until("1 open +1 rule +1 done +A second page")
  w.type("/wishes\r"); w.until("Wishes +1 open +1 rule +1 done +1 dropped"); w.until("✗ paint it blue")
  w.type("\x1b[B\x1b[B"); w.until("proof test -f a.txt")
  w.type("\x1b[A\x1b[A\r"); w.until("Drop it"); w.type("\r"); w.until("1 rule +2 done")
  (w.room / "a.txt").unlink()
  w.type("p"); w.until("its proof fails now", 10); w.until("1 open")
  w.type("\x1b"); w.until("enter send")

WORDS = {
  "wishes": '''await wish("Make a.txt")
await wish("Always write short texts", rule=True)
await wish("paint it blue")
await wish("")
say("sorted")
---
try: await prove("wish1", "test -f a.txt")
except Refused: say("no proof yet")
---
await bash("touch a.txt")
await prove("wish1", "test -f a.txt")
await wish("")
say("proved")
---
say("heard")''',
  "asks": 'one = await ask(bool, "Shall I?", to="@people")\ntwo = await ask(typing.Literal["red", "blue"], "Which one?", to="@people")\nsay(f"got {one} and {two}")\nawait bash("sleep 77")',
  "pi": 'print(await bash("echo hi"))\nawait bash("sleep 2")\n---\nawait bash("sleep 1")',
}
SCENARIOS = {f.__name__: f for f in (draft, once, keys, scrolls, pasted, widget, sizes, asks, signs, people, settings, wishes, pi, beside, trust, newer)}
BARE = {"asks"}  # what the core shows with no kit, where one shows it in its own way
for path in sorted(ROOT.glob("kits/*/check.py")):  # what a kit shows is checked by its own
  exec(compile(path.read_text(), str(path), "exec"), kit := {})
  for name, (words, f) in kit.get("WINDOWS", {}).items(): WORDS[name], SCENARIOS[name] = words, f

def main():
  names = sys.argv[1:]
  if len(names) != 1:  # each in a process of its own, all at once
    each = [subprocess.Popen([sys.executable, "-B", __file__, name], stdout=subprocess.PIPE, text=True) for name in names or SCENARIOS]
    told = [one.communicate()[0] for one in each]
    print("".join(told), end="")
    print(f"{len(each)} scenarios, {sum(one.returncode != 0 for one in each)} faults")
    return any(one.returncode for one in each)
  bad = 0
  for name in names:
    base = pathlib.Path(tempfile.mkdtemp(prefix="furb-window-", dir="/tmp")).resolve()
    (base / "room").mkdir()
    if name == "newer": shutil.copy2(FURB, base / "furb")  # its time tells a newer build
    kit = base / "home/kits/script"
    kit.mkdir(parents=True)
    off = "".join(f"kits.{p.parent.name}.on = false\n" for p in ROOT.glob("kits/*/kit.toml")) if name in BARE else ""
    (base / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\n' + off)
    (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
    (kit / "script.py").write_text(SCRIPT); (kit / "script.py").chmod(0o755)
    (kit / "words").write_text(WORDS.get(name, 'say("heard")'))
    began, w = time.monotonic(), Window(base)
    try: SCENARIOS[name](w); print(f"{name}: holds ({time.monotonic() - began:.1f} s)", flush=True)
    except AssertionError as why: bad += 1; print(f"{name}: FAULT {str(why)[:9000]}", flush=True)
    finally:
      try: w.kill()
      except OSError: pass
      subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"])
      shutil.rmtree(base, ignore_errors=True)
  return bad > 0

if __name__ == "__main__": sys.exit(main())
