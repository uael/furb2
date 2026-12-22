"""window: what a person sees and does in the window of furb, in a terminal of this program with a clock.

  uv run --no-project --with pyte python -B check/window.py            each scenario
  uv run --no-project --with pyte python -B check/window.py draft      some of them, by name

Each scenario starts the real `furb` in a folder of its own, with a script in place of a model, and reads the screen that its bytes draw."""
import fcntl, glob, json, os, pathlib, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time
import pyte

ROOT = pathlib.Path(__file__).resolve().parent.parent
FURB = pathlib.Path(os.environ.get("FURB_BIN", ROOT / "target/debug/furb"))
SCRIPT = '''#!/usr/bin/env python3
import json, os, sys
ask = json.load(open("ask.json"))
words = open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "words")).read().split("\\n---\\n")
print(json.dumps({"text": words[min(sum(name.startswith("reply") for name, _ in ask["turns"]), len(words) - 1)]}))
print(json.dumps({"done": {"used": 1000}}))
'''

class Window:
  """A window in a terminal of so many columns and rows, on a session of its own."""
  def __init__(self, base, wide=100, high=30):
    self.base, self.size = base, (wide, high)
    self.room = base / "room"
    self.open()
  def open(self):
    wide, high = self.size
    self.screen = pyte.Screen(wide, high)
    self.stream = pyte.ByteStream(self.screen)
    self.pid, self.fd = pty.fork()
    if not self.pid:
      os.chdir(self.room)
      os.execve(FURB, ["furb"], {**os.environ, "FURB_HOME": str(self.base / "home"), "TERM": "xterm-256color", "USER": "ada"})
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
  def type(self, text): os.write(self.fd, text.encode())
  def text(self): return "\n".join(line.rstrip() for line in self.screen.display)
  def until(self, sought, wait=10):
    """The seconds until the screen holds a pattern."""
    began = time.monotonic()
    while not re.search(sought, self.text()):
      left = began + wait - time.monotonic()
      if left <= 0: raise AssertionError(f"{sought!r} did not come in {wait} s:\n{self.text()}")
      self.read(min(left, 0.05))
    return time.monotonic() - began
  def rest(self, wait=0.3):
    end = time.monotonic() + wait
    while (left := end - time.monotonic()) > 0: self.read(left)
    return self.text()
  def session(self): return pathlib.Path(glob.glob(str(self.base / "home/sessions/*"))[0])
  def daemon(self, must=True):
    """Kill the daemon as a crash does."""
    done = subprocess.run(["pkill", "-KILL", "-f", f"furb serve {self.room}"])
    assert not must or not done.returncode, "no daemon ran"
  def kill(self):
    os.kill(self.pid, signal.SIGKILL); os.waitpid(self.pid, 0); os.close(self.fd)
  def said(self):
    """What people said, as the log holds it."""
    got = subprocess.run(["sqlite3", "-readonly", str(self.session() / "log"), "select said from fact where kind = 'say' order by n"], capture_output=True, text=True).stdout
    return [json.loads(line)[4] for line in got.splitlines()]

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
  back = os.getcwd(); os.chdir(w.session()); link.connect("door"); os.chdir(back)
  link.sendall(b'{"who":"bob"}\n' + b"".join(json.dumps({"key": f"fill{n}", "to": "", "for": "@people", "say": f"thing **{n}** of many"}).encode() + b"\n" for n in range(many)))
  got = b""
  while got.count(b'"kept"') < many: got += link.recv(1 << 16)

def part(w):
  """A part of a kit shows in the open window soon after its file, a fault of it stays its own, and the draft and the caret stay."""
  w.until("● script")
  w.type("a draft\x1b[D\x1b[D")
  w.until("a draft")
  kit = w.base / "home/kits/mine"
  kit.mkdir(parents=True)
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return column(top, text("MY OWN ROW", style="accent"))\n')
  (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  took = w.until("MY OWN ROW", 3)
  print(f"    a new part shows after {took * 1000:.0f} ms")
  assert took < 0.5, took
  (kit / "window.py").write_text('@wrap("top")\ndef mine(top): return 1 / 0\n')
  w.until("top of mine failed: ZeroDivisionError", 3)
  assert "furb" in w.text() and "a draft" in w.text(), w.text()
  (kit / "window.py").write_text('@part("foot")\ndef mine(:\n')
  w.until("does not run, so the one before stays", 3)
  (kit / "window.py").write_text('@part("foot")\ndef mine():\n  while True: pass\n')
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

SCENARIOS = {f.__name__: f for f in (draft, once, keys, part, sizes)}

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
    kit = base / "home/kits/script"
    kit.mkdir(parents=True)
    (base / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\n')
    (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
    (kit / "script.py").write_text(SCRIPT); (kit / "script.py").chmod(0o755)
    (kit / "words").write_text('tell("heard")')
    began, w = time.monotonic(), Window(base)
    try: SCENARIOS[name](w); print(f"{name}: holds ({time.monotonic() - began:.1f} s)", flush=True)
    except AssertionError as why: bad += 1; print(f"{name}: FAULT {str(why)[:3000]}", flush=True)
    finally:
      try: w.kill()
      except OSError: pass
      subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"])
      shutil.rmtree(base, ignore_errors=True)
  return bad > 0

if __name__ == "__main__": sys.exit(main())
