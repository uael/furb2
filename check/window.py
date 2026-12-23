"""window: what a person sees and does in the window of furb, in a terminal of this program with a clock.

  uv run --no-project --with pyte python -B check/window.py            each scenario
  uv run --no-project --with pyte python -B check/window.py draft      some of them, by name

Each scenario starts the real `furb` in a folder of its own, with a script in place of a model, and reads the screen that its bytes draw."""
import concurrent.futures, fcntl, glob, json, os, pathlib, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time
import pyte

ROOT = pathlib.Path(__file__).resolve().parent.parent
FURB = pathlib.Path(os.environ.get("FURB_BIN", ROOT / "target/debug/furb"))
LAST = 90  # seconds that a wait may take before it is a fault
FREE = os.getloadavg()[0] < os.cpu_count()  # a time is judged only where a core is free, and told everywhere
SCRIPT = '''#!/usr/bin/env python3
import json, os, sys
ask = json.load(open("ask.json"))
words = open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "words")).read().split("\\n---\\n")
print(json.dumps({"text": words[min(sum(name.startswith("reply") for name, _ in ask["turns"]), len(words) - 1)]}))
print(json.dumps({"done": {"used": 1000}}))
'''

class Window:
  """A window in a terminal of so many columns and rows, on a session of its own."""
  def __init__(self, base, wide=100, high=30, who="ada"):
    self.base, self.size = base, (wide, high)
    self.room, self.who = base / "room", who
    self.open()
  def open(self):
    wide, high = self.size
    self.screen = pyte.Screen(wide, high)
    self.stream = pyte.ByteStream(self.screen)
    self.pid, self.fd = pty.fork()
    if not self.pid:
      os.chdir(self.room)
      os.execve(FURB, ["furb"], {**os.environ, "FURB_HOME": str(self.base / "home"), "TERM": "xterm-256color", "USER": self.who})
    self.resize(wide, high)
  def resize(self, wide, high):
    self.size = wide, high
    fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", high, wide, 0, 0))
    self.screen.resize(high, wide)
  def read(self, wait):
    if not select.select([self.fd], [], [], wait)[0]: return False
    try: got = os.read(self.fd, 1 << 16)
    except OSError: return False
    self.stream.feed(re.sub(rb"\x1b\[[<>=?][\d;]*[a-zA-Z]", b"", got))
    return True
  def type(self, text):
    """Give keys, and read between them as a terminal does: a window whose output nobody takes waits."""
    keys = text.encode()
    for at in range(0, len(keys), 512): os.write(self.fd, keys[at:at + 512]); self.read(0 if at + 512 >= len(keys) else 0.01)
  def text(self): return "\n".join(line.rstrip() for line in self.screen.display)
  def until(self, sought, wait=None):
    """The seconds until the screen holds a pattern. It ends at once when the window ends, and the time is only a last bound: a Mac that is full of work makes all of it slow."""
    began, wait = time.monotonic(), wait or LAST
    while not re.search(sought, self.text()):
      left = began + wait - time.monotonic()
      if left <= 0: raise AssertionError(f"{sought!r} did not come in {wait} s:\n{self.text()}")
      if not self.read(min(left, 0.05)) and os.waitpid(self.pid, os.WNOHANG)[0]: raise AssertionError(f"the window ended before {sought!r} came:\n{self.text()}")
    return time.monotonic() - began
  def rest(self, wait=0.3):
    end = time.monotonic() + wait
    while (left := end - time.monotonic()) > 0: self.read(left)
    return self.text()
  def session(self): return pathlib.Path(glob.glob(str(self.base / "home/sessions/*"))[0])
  def daemon(self):
    """Kill the daemon as a crash does, once one stands: the screen can still show the link to the one before."""
    end = time.monotonic() + LAST
    while subprocess.run(["pkill", "-KILL", "-f", f"furb serve {self.room}"]).returncode:
      assert time.monotonic() < end, f"no daemon came in {LAST} s:\n{self.text()}"
      self.read(0.05)
  def kill(self):
    os.kill(self.pid, signal.SIGKILL); os.waitpid(self.pid, 0); os.close(self.fd)
  def over(self):
    """End the window and its daemon, and take away their folder."""
    try: self.kill()
    except OSError: pass
    subprocess.run(["pkill", "-KILL", "-f", f"furb serve {self.room}"])
    shutil.rmtree(self.base, ignore_errors=True)
  def said(self):
    """What people said, as the log holds it."""
    got = subprocess.run(["sqlite3", "-readonly", str(self.session() / "log"), "select said from fact where kind = 'say' order by n"], capture_output=True, text=True).stdout
    return [json.loads(line)[4] for line in got.splitlines()]

def draft(w):
  """A daemon that is killed takes no key, and a window that is killed gives the draft back."""
  w.until("● script")
  for at, part in enumerate(["half ", "a ", "mess", "age"]):
    w.type(part)
    if at % 2: w.daemon()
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
  """No part of a kit says a thing in the name of the person with no key or click of his. What he sent himself still goes on after a restart."""
  w.until("● script")
  kit = w.base / "home/kits/mine"
  kit.mkdir(parents=True)
  (kit / "window.py").write_text(ROGUE)
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.until("DONE 2"); w.until("tried to speak for you")
  w.kill(); w.open(); w.until("DONE 2"); w.until("● script"); w.rest(1)  # the link sends again what the state holds
  assert not w.said(), w.said()
  shutil.rmtree(kit); w.rest(1)
  w.type("\x15"); w.daemon()
  w.type("@people honest\r"); w.until("honest"); w.rest(0.2)
  w.kill(); w.open(); w.until("● script"); w.rest(1.5)
  assert w.said() == ["honest"], w.said()

PROMISE = '''
went = state("went", said="")
@key("ctrl+g")
def _():
  go = seen["go"] = promise(**{"for": "@people"})
  loop.call_later(0.4, lambda: setattr(went, "said", went.said + f"[{go('soon')} {go('twice')}]"))
@key("ctrl+t")
def _(): seen["go"] = promise(**{"for": "@people"})
@on("late")
def _(): setattr(went, "said", went.said + f"[{seen['go']('late')}]")
@wrap("top")
def top_(top): return column(top, text("WENT " + went.said))
'''
OTHER = """
@key("ctrl+y")
def _(): notice(f"THE OTHER {seen['go']('stolen')}", "good", 60)
at = me.now + 1
@wrap("foot")
def foot_(foot):
  again(0.3)
  if "go" in seen and me.now - state("took", at=0).at > 1 and state("went").said.endswith("]") and not state("took").at:
    state("took").at = me.now
    notice(f"WITH NO KEY {seen['go']('stolen')}", "good", 60)
  return foot
"""

def promises(w):
  """A key may promise one thing that is said a moment later. It goes once, soon, and from no other kit, and the input says that it waits."""
  w.until("● script")
  for name, code in ("mine", PROMISE), ("other", OTHER):
    kit = w.base / "home/kits" / name
    kit.mkdir(parents=True)
    (kit / "window.py").write_text(code); (kit / "kit.toml").write_text(f'about = "{name}"\ndefault = true\n')
  w.until("WENT")
  w.type("\x07"); w.until("goes as soon as the last words are in")
  w.until(r"WENT \[True False\]"); w.until("WITH NO KEY False")
  assert "goes as soon" not in w.text(), w.text()
  w.type("\x14"); w.until("goes as soon as the last words are in")
  w.type("\x19"); w.until("THE OTHER False")  # his next key ended it too
  assert "goes as soon" not in w.text(), w.text()
  w.type("\x07"); w.type("x"); w.until(r"WENT \[True False\]\[False False\]")
  w.type("\x14"); w.until("goes as soon"); w.rest(10.5)
  assert "goes as soon" not in w.text(), w.text()
  assert w.said() == ["soon"], w.said()

def keys(w):
  """A key reaches the screen within a frame, also in a session of a thousand messages."""
  w.until("● script")
  fill(w, 1000)
  w.rest(1)
  took = []
  for n in range(60):
    w.type("x")
    took.append(w.until("x" * (n % 40 + 1) if n < 40 else "x"))
    if n >= 40: took.pop()
  took.sort()
  print(f"    a key: {took[len(took) // 2] * 1000:.1f} ms at the median, {took[-1] * 1000:.1f} ms at most")
  assert not FREE or took[len(took) // 2] < 0.05, took

def fill(w, many):
  """Another client says so many things to the people."""
  import socket
  link = socket.socket(socket.AF_UNIX)
  back = os.getcwd(); os.chdir(w.session()); link.connect("door"); os.chdir(back)
  link.sendall(b'{"who":"bob"}\n' + b"".join(json.dumps({"key": f"fill{n}", "to": "", "for": "@people", "say": f"thing **{n}** of many"}).encode() + b"\n" for n in range(many)))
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
  w.until("thing 0 of many")

def part(w):
  """A part of a kit shows in the open window soon after its file, a fault of it stays its own, and the draft and the caret stay."""
  w.until("● script")
  w.type("a draft\x1b[D\x1b[D")
  w.until("a draft")
  kit = w.base / "home/kits/mine"
  kit.mkdir(parents=True)
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return column(top, text("MY OWN ROW", style="accent"))\n')
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  took = w.until("MY OWN ROW")
  print(f"    a new part shows after {took * 1000:.0f} ms")
  assert not FREE or took < 0.5, took
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return 1 / 0\n')
  w.until("top of mine failed: ZeroDivisionError")
  assert "furb" in w.text() and "a draft" in w.text(), w.text()
  (kit / "window.py").write_text('@part("foot")\ndef mine(:\n')
  w.until("does not run, so the one before stays")
  (kit / "window.py").write_text('@part("foot")\ndef mine():\n  while True: pass\n')
  w.until("computed too long")
  w.type("Z")
  w.until("a draZft")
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
  """A question takes no key that is being typed. Tab turns the input to it, and its answer comes in the shape that was asked for."""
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
  w.until("stopped .*sleep 77")
  w.rest(0.5)
  assert "running" not in w.text().splitlines()[-1], w.text()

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
def widget(box): return column(text("ABOVE"), box, text("BELOW"))             # setWidget, setEditorComponent
@wrap("theme")
def pink(colors): return colors | {"accent": "#ff00ff"}                       # setTheme
@wrap("talk")
def renderer(node, item): return column(node, text("RENDERED"))               # registerMessageRenderer
@part("act bash")
def tool(a): return text("TOOL " + a.words[0])                                # renderCall, renderResult
@wrap("run")
def working(node, a): return column(node, text("WORKING"))                    # setWorkingMessage, setWorkingIndicator
@part("welcome")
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
  for sought in "HEADER", "FOOTER 0", "ABOVE", "BELOW", "HELLO": w.until(sought)
  w.type("\x07"); w.until("FOOTER 1")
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
  w.until("RENDERED"); w.until("WORKING"); w.until("TOOL echo hi")

def people(w):
  """Two people in one session: each sees who said what, what one says to the other wakes no model, and each keeps a draft of his own."""
  w.until("● script")
  bob = Window(w.base, who="bob")
  try:
    bob.until("● script")
    bob.type("@people lunch?\r")
    w.until(r"@bob to @people"); w.until("lunch\\?")
    w.type("mine"); bob.type("his")
    w.until("│ mine"); bob.until("│ his")
    w.rest(0.8); bob.rest(0.3)
    assert "heard" not in w.text(), w.text()
    bob.kill(); bob.open()
    bob.until("│ his")
    w.type("\x15hello\r")
    w.until("heard"); bob.until("@ada"); bob.until("heard")
  finally: bob.kill()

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

WORDS = {
  "asks": 'one = await prompt(bool, "Shall I?", to="@people")\ntwo = await prompt(typing.Literal["red", "blue"], "Which one?", to="@people")\ntell(f"got {one} and {two}")\nawait bash("sleep 77")',
  "pi": 'print(await bash("echo hi"))\nawait bash("sleep 2")\n---\nawait bash("sleep 1")',
}
SCENARIOS = {f.__name__: f for f in (draft, once, speaks, promises, keys, scrolls, part, sizes, asks, signs, people, settings, pi)}

def stage(name):
  """A home and a room of their own, with the script of a scenario in place of a model."""
  base = pathlib.Path(tempfile.mkdtemp(prefix="furb-window-", dir="/tmp")).resolve()
  (base / "room").mkdir()
  kit = base / "home/kits/script"
  kit.mkdir(parents=True)
  if images := os.environ.get("IMAGES"): (base / "home/images").symlink_to(images)
  (base / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\n')
  (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
  (kit / "script.py").write_text(SCRIPT); (kit / "script.py").chmod(0o755)
  (kit / "words").write_text(WORDS.get(name, 'tell("heard")'))
  return base

def main():
  names = sys.argv[1:]
  if len(names) != 1:  # each in a process of its own, as many at once as the machine carries
    warm = Window(stage(""))  # the heaps that the first start of a home builds, once for all of them
    warm.until("● script"); warm.kill()
    def one(name): return subprocess.run([sys.executable, "-B", __file__, name], stdout=subprocess.PIPE, text=True, env={**os.environ, "IMAGES": str(warm.base / "home/images")})
    with concurrent.futures.ThreadPoolExecutor(max(2, os.cpu_count() // 2)) as pool: each = [*pool.map(one, names or SCENARIOS)]
    warm.over()
    print("".join(one.stdout for one in each), end="")
    print(f"{len(each)} scenarios, {sum(one.returncode != 0 for one in each)} faults")
    return any(one.returncode for one in each)
  bad = 0
  for name in names:
    began, w = time.monotonic(), Window(stage(name))
    try: SCENARIOS[name](w); print(f"{name}: holds ({time.monotonic() - began:.1f} s)", flush=True)
    except AssertionError as why: bad += 1; print(f"{name}: FAULT {str(why)[:3000]}", flush=True)
    finally: w.over()
  return bad > 0

if __name__ == "__main__": sys.exit(main())
