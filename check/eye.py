"""eye.py: a window that stays open on the widgets of this tree, and its image a second after each save of window/*.py or kits/*/window.py. No build.

  run="uv run -q --no-project -p 3.14 --with pyte --with pillow --with fonttools python -B check/eye.py"
  $run bed NAME SESSION ROOM    copy a real session (a folder of $FURB_HOME/sessions) and the folder that it worked in. No account goes along.
  $run words NAME PROGRAMS.py   a new session in which this file answers in place of a model: --- parts two replies, and "# slowly" streams one.
  $run up NAME [120x40]         open it and keep it open. FURB_BIN names the program, else target/ready/furb of the main folder.
  $run shot NAME OUT.png [size=200x57] [keys='go\\r'] [press=REGEX] [until=REGEX] [wait=0.3] [light=1] [text=1]
                                once the last save shows, do that and draw. It says how many seconds the image took.
  $run down NAME                end it with its daemon, and take it away.
A bed stands in $FURB_EYES, or in /tmp/furb-eyes. Look at each image with your own eyes: a dump of text shows no color, no air and no plate."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "fonttools"]
# [tool.furb]  # no check: who changes the window calls it
# ///
import ast, functools, json, os, pathlib, re, shutil, signal, socket, sqlite3, subprocess, sys, time, unicodedata
ROOT = pathlib.Path(__file__).resolve().parents[1]
if len(sys.argv) < 3: sys.exit(__doc__)
what, name, *rest = sys.argv[1:]
MAIN = pathlib.Path(subprocess.run(["git", "-C", ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True).stdout.strip()).parent
os.environ.setdefault("FURB_BIN", str(MAIN / "target/ready/furb"))
BEDS = pathlib.Path(os.environ.get("FURB_EYES", "/tmp/furb-eyes")).resolve()
bed, door = BEDS / name, BEDS / f"{name}.sock"
FONTS = [("/System/Library/Fonts/Menlo.ttc", 0, 1, 2, 3), *[(f"/System/Library/Fonts/{f}.ttf", 0, 0, 0, 0) for f in ("Apple Symbols", "Apple Braille", "Supplemental/Arial Unicode")]]
BLOCKS = {"▎": (0, 0, 2, 8), "▏": (0, 0, 1, 8), "▌": (0, 0, 4, 8), "▍": (0, 0, 3, 8), "▋": (0, 0, 5, 8), "█": (0, 0, 8, 8), "▐": (4, 0, 8, 8), "▀": (0, 0, 8, 4), "▄": (0, 4, 8, 8)}  # in eighths of a cell
LINES = {"│": "ud", "─": "lr", "├": "udr", "┤": "udl", "┬": "lrd", "┴": "lru", "┼": "udlr", "╭": "rd", "╮": "ld", "╰": "ru", "╯": "lu", "└": "ru"}

@functools.cache
def fonts(size=15):
  from PIL import ImageFont
  from fontTools.ttLib import TTFont
  return [([ImageFont.truetype(path, size, index=n) for n in faces], set(TTFont(path, fontNumber=0).getBestCmap())) for path, *faces in FONTS if pathlib.Path(path).exists()]

def paint(screen, out, light, pad=8):
  from PIL import Image, ImageDraw
  paper, ink = ((255, 255, 255), (26, 26, 26)) if light else ((20, 20, 20), (228, 228, 228))
  color = lambda c: None if c == "default" else tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if len(c) == 6 else (200, 80, 80)
  face = fonts()[0][0][0]
  wide, up = round(face.getlength("M")), face.getmetrics()[0]
  high = sum(face.getmetrics())
  image = Image.new("RGB", (screen.columns * wide + 2 * pad, screen.lines * high + 2 * pad), paper)
  draw = ImageDraw.Draw(image)
  for y in range(screen.lines):
    for x in range(screen.columns):
      cell = screen.buffer[y][x]
      sign, fore, back = cell.data, color(cell.fg) or ink, color(cell.bg)
      if cell.reverse: fore, back = back or paper, fore
      ax, ay, many = pad + x * wide, pad + y * high, 2 if sign and unicodedata.east_asian_width(sign[0]) in "WF" else 1
      if back and sign: draw.rectangle([ax, ay, ax + many * wide - 1, ay + high - 1], fill=back)
      if not sign.strip(): continue
      if sign in BLOCKS:
        a, b, c, d = BLOCKS[sign]
        draw.rectangle([ax + wide * a // 8, ay + high * b // 8, ax + max(1, wide * c // 8) - 1, ay + high * d // 8 - 1], fill=fore)
      elif sign in LINES:
        mx, my = ax + wide // 2, ay + high // 2
        for way in LINES[sign]: draw.line([mx, my, *{"u": (mx, ay), "d": (mx, ay + high), "l": (ax, my), "r": (ax + wide, my)}[way]], fill=fore)
      else:
        faces = next((faces for faces, has in fonts() if ord(sign[0]) in has), fonts()[0][0])
        draw.text((ax, ay + up), sign, font=faces[bool(cell.bold) + 2 * bool(cell.italics)], fill=fore, anchor="ls")
      if cell.underscore: draw.line([ax, ay + up + 2, ax + many * wide, ay + up + 2], fill=fore)
  image.save(out)

def saved(): return max(p.stat().st_mtime for p in [*ROOT.glob("window/*.py"), *ROOT.glob("kits/*/window.py")])
def ends(): subprocess.run(["pkill", "-KILL", "-f", f"furb serve {bed}/room"])
def windows():
  sys.argv = ["eye"]
  import window
  return window

def make(session, room):
  """The log of a session names no folder, so its copy works in another one."""
  window, session, room = windows(), pathlib.Path(session).expanduser(), pathlib.Path(room).expanduser()
  subprocess.run(["cp", "-R", str(room), str(bed / "room")], check=True)
  (bed / "home/furb.toml").write_text('model = "sonnet"\n')
  w = window.Window(bed, 120, 40)
  w.until("enter send")
  own = w.session(); w.kill(); ends(); time.sleep(0.3)
  for part in [p for p in session.iterdir() if (p / "log").exists()]:
    shutil.rmtree(own / part.name, ignore_errors=True); (own / part.name).mkdir()
    if (part / "jobs").exists(): subprocess.run(["cp", "-R", str(part / "jobs"), str(own / part.name / "jobs")])
    old, new = sqlite3.connect(f"file:{part / 'log'}?mode=ro", uri=True), sqlite3.connect(own / part.name / "log")
    old.backup(new); new.close(); old.close()

def scripted(program):
  window, kit = windows(), bed / "home/kits/script"
  kit.mkdir(parents=True); (bed / "room").mkdir()
  (bed / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\n')
  (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
  (kit / "script.py").write_text(window.SCRIPT); (kit / "script.py").chmod(0o755)
  (kit / "words").write_text(pathlib.Path(program).read_text())

def does(w, ask, told, state):
  if (new := saved()) > state["seen"]:
    frames, end, state["seen"] = w.frames(), time.monotonic() + 4, new
    while w.frames() == frames and time.monotonic() < end: w.read(0.02)
    told.append("the save shows" if w.frames() > frames else "the save changed nothing on the screen in 4 s")
  if (size := ask.get("size")) and (size := tuple(map(int, size.split("x")))) != w.size: w.resize(*size)
  if "light" in ask: state["light"] = ask["light"] == "1"; w.type("\x1b]11;rgb:" + ("ffff/ffff/ffff" if state["light"] else "1414/1414/1414") + "\x07")
  if keys := ask.get("keys"): w.type(ast.literal_eval('"' + keys.replace('"', '\\"') + '"'))
  if sought := ask.get("press"): w.rest(0.2); w.press(*w.find(sought))
  if sought := ask.get("until"): w.until(sought, 60)
  w.rest(float(ask.get("wait", 0.15)))
  if out := ask.get("out"): paint(w.screen, out, state["light"])
  if ask.get("text"): told += [row.rstrip() for row in w.screen.display]

def serve(size="120x40"):
  window = windows()
  w, ear, state = window.Window(bed, *map(int, size.split("x"))), socket.socket(socket.AF_UNIX), {"seen": saved(), "light": False}
  ear.bind(str(door)); ear.listen(); ear.settimeout(0)
  signal.signal(signal.SIGTERM, lambda *_: sys.exit())
  try:
    while w.fd in window.OPEN:
      w.read(0.03)
      try: line, _ = ear.accept()
      except (BlockingIOError, TimeoutError): continue
      line.setblocking(True)
      ask, began, told = json.loads(line.makefile().readline()), time.time(), []
      if ask.get("down"): line.sendall(b"it is gone\n"); break
      try: does(w, ask, told, state); told.append(f"{time.time() - began:.1f} s")
      except (AssertionError, ValueError, SyntaxError) as why: told.append(f"it did not do that: {why}")
      line.sendall(("\n".join(told) + "\n").encode()); line.close()
  finally: door.unlink(missing_ok=True); w.kill(); ends()

def ask(**words):
  if not door.exists(): sys.exit(f"{name} is not open: eye.py up {name}")
  one = socket.socket(socket.AF_UNIX); one.settimeout(90); one.connect(str(door)); one.sendall((json.dumps(words) + "\n").encode())
  return one.makefile().read()

match what:
  case "bed" | "words":
    if bed.exists(): sys.exit(f"{bed} stands already: eye.py down {name}")
    (bed / "home").mkdir(parents=True)
    make(*rest) if what == "bed" else scripted(*rest)
    print(f"made. Now: eye.py up {name}")
  case "serve": serve(*rest)
  case "up":
    if door.exists(): sys.exit(f"{name} is open already")
    log = BEDS / f"{name}.log"
    with open(log, "w") as to: subprocess.Popen([sys.executable, "-B", __file__, "serve", name, *rest], start_new_session=True, stdin=subprocess.DEVNULL, stdout=to, stderr=to)
    end = time.monotonic() + 30
    while not door.exists() and time.monotonic() < end and not log.read_text(): time.sleep(0.05)
    print("open" if door.exists() else log.read_text() or "it did not open in 30 s")
  case "shot":
    named = dict(r.split("=", 1) for r in rest if "=" in r)
    print(ask(**named, **{"out": str(pathlib.Path(r).resolve()) for r in rest if "=" not in r}), end="")
  case "down":
    if door.exists(): print(ask(down=1), end="")
    time.sleep(0.3); ends(); shutil.rmtree(bed, ignore_errors=True); (BEDS / f"{name}.log").unlink(missing_ok=True)
  case _: sys.exit(__doc__)
