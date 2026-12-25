# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz", "pyobjc-framework-Quartz"]
# ///
"""duo: the same moments of furb and of furb-land in a real terminal, at the size in which a person works, for judges who look at both.

  uv run -q --no-project xtask/bench/duo.py text furb|furb-land SCENE    the words of each moment, with no window: to write a scene. ASKED=1 adds what furb-land asked its model
  uv run -q --no-project xtask/bench/duo.py switch N [furb]              how long both take to go to another session, N times each in turn, or furb alone
  uv run -q --no-project xtask/bench/duo.py shoot OUT SCENE...           OUT/MOMENT-furb.png and OUT/MOMENT-furb-land.png, from a Ghostty of its own beside that of xtask/check/real.py
  uv run -q --no-project xtask/bench/duo.py blind OUT TO MOMENT...       TO/Q-MOMENT.png of furb and TO/W-MOMENT.png of furb-land for judges, with the name of furb covered in its first row

It plays the scenes of xtask/bench/scenes.py, where `elsewhere` names the folder and the first words of each other session of furb that stands already. One of furb-land begins by its own keys, since its window lists none that `furb prompt` made. A pattern of point= and press= is a regular expression. SIZE=66x55 is the usual one. FURB_BIN, FURB and FURB_ROOT name the build of furb, always all three: with no FURB_ROOT the widgets of the tree run in the program of the build,
and a probe then missed a row that stands there. furb-land stands in PATH.
A moment that furb loses at a heavy load is no fault of the scene until the log of furb says what it waited for: three that it lost so were a first request that left 10 s late since that day. So keep `wait=N`, and never write `until=` in its place to make a moment stand.
Three scenes take about a minute, so give each call few of them. Its window begins only when nobody touched the machine for five minutes.

`look` and `motion` of xtask/check/better.toml are what two judges said of such images, and each lasts a week. The number is at how many moments both take furb: one on which they differ is nobody's.
1. `text furb SCENE` first, to see that the screen holds what the scene is about. A repair can hold and miss it: /model told the size of the context of each model that it knew, the one model
   of the scene had none, and both judges still took furb-land. A stand-in says the same tokens in both, and how much its model reads: with 1,000 beside 21,900 two contexts were compared and not two windows.
   A way back goes on to the step that ends it. Look yourself at the image of each step that presses, with a word that stands only there: a press that unfolded a row, where the scene is about the page
   of an agent, gave two moments to furb-land that no window had lost. A moment to which a press leads is lost together with the one before it: `sessions-other` begins by enter on the
   list of `sessions-find`, so with no row of that session there it shows another page and says nothing of its own.
2. `shoot`, then `blind`, with TO outside of this repository and no word of furb in its path: each judge had guessed by the name in the first row whose is whose.
3. Two agents that begin bare, with `me.cwd` at TO, look at them, each in the other order, and say for each moment which one they would take, and each point with its place. One that began here
   got the files of this folder with its task, and knew whose is whose.
4. The motion comes from xtask/check/real.py with a film for each step: a sheet of twelve frames for each, all frames as files, and what a count says of them, such as the first change and the longest gap.
Read what a judge doubts beside his verdict, and look at that image: of two such doubts a missing row was a fault of the scene, and an empty page was one of furb, which stood there for two seconds.
Between two rounds play the moments that were lost alone, with two new judges: of ten three had turned by work on other things.
One page was taken by two judges and refused by two others within the hour, so a moment that no build changed can turn too: repair what all of them name, also where the moment is won.
A photo takes seconds at a load of 200, so a key that must follow another one soon, as the second esc, comes in one step with the first one, after the photo: else the hint ran out, and two judges blamed furb.
In a program of furb-land the work of an agent is `prompt(str, "..", on=chain("name"))`: with `to=` it waits for an actor that is not there, and says nothing."""
import hashlib, http.server, json, os, pathlib, pty, re, shutil, statistics, subprocess, sys, tempfile, threading, time
sys.path[:0] = [os.getcwd() + "/xtask/check", os.path.dirname(os.path.abspath(__file__))]; sys.dont_write_bytecode = True
import beside, eye, real
from scenes import SCENES
SIZE = tuple(map(int, os.environ.get("SIZE", "66x55").split("x")))
SLOW = float(os.environ.get("SLOW", "0.01"))
LAND, LOG = [], []
OURS_SCRIPT = '#!/usr/bin/env python3\nimport json, os, re, sys, time\nif sys.argv[1:] == ["who"]:\n  print(json.dumps({"script": {"has": {"script-1-0": 200000}}})); sys.exit()\nask = json.load(open("ask.json"))\nwords = open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "words")).read()\nsaid = str(ask["history"])\nif words.startswith("# agents\\n"):\n  parts = re.split(r"(?m)^=== (.*)$\\n", words)[1:]\n  words = next(text for key, text in zip(parts[::2], parts[1::2]) if key in said)\nwords = words.strip("\\n").split("\\n---\\n")\ntext = words[min(sum(name.startswith("reply") for name, _ in ask["history"]), len(words) - 1)]\nif text.startswith("# waits "):\n  print(json.dumps({"waits": text[8:], "until": time.time() + 640}), flush=True); time.sleep(100)\nfor at in range(0, len(text), 8): print(json.dumps({"text": text[at:at + 8]}), flush=True); time.sleep(0.01)\nprint(json.dumps({"done": {"used": 22250, "read": 0, "written": 21900, "new": 0, "out": 350, "window": 200000}}))\n'
eye.windows().SCRIPT = OURS_SCRIPT

class Land(http.server.BaseHTTPRequestHandler):
  protocol_version = "HTTP/1.0"
  def log_message(self, *_): pass
  def do_GET(self): self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(b'{"data": [{"id": "stand"}]}')
  def do_POST(self):
    asked = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
    turns = asked.get("messages", [])
    last = str(turns[-1]["content"]) if turns else ""
    LOG.append(last[-600:])
    word = next((LAND.pop(n)[1] for n, (pattern, _) in enumerate(LAND) if re.search(pattern, last)), None)
    if word is None: word = "close('%s')" % (re.findall(r"title.{0,80}", last) and "Repair the sum" or "Done.")
    if word.startswith("HTTP "):
      self.send_response(int(word[5:8])); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(json.dumps({"error": {"message": word[9:], "type": "server_error"}}).encode()); return
    self.send_response(200); self.send_header("content-type", "text/event-stream"); self.end_headers()
    def piece(delta, end=None, **more): self.wfile.write(("data: " + json.dumps({"id": "c", "object": "chat.completion.chunk", "created": 1, "model": "stand", "choices": [{"index": 0, "delta": delta, "finish_reason": end}], **more}) + "\n\n").encode()); self.wfile.flush()
    try:
      piece({"role": "assistant", "content": ""})
      for at in range(0, len(word), 8): piece({"content": word[at:at + 8]}); time.sleep(SLOW)
      piece({}, "stop"); self.wfile.write(("data: " + json.dumps({"id": "c", "object": "chat.completion.chunk", "created": 1, "model": "stand", "choices": [], "usage": {"prompt_tokens": 21900, "completion_tokens": 350, "total_tokens": 22250}}) + "\n\ndata: [DONE]\n\n").encode())
    except OSError: pass

def opened(side, scene, size):
  if side == "furb":
    w = eye.staged((scene["ours"], False), size, outside=("projects", *scene.get("outside", ())))  # what a person sees of his other sessions is all of that kit
    furb = lambda *words: subprocess.run([w.furb, *map(str, words)], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
    for folder, words in scene.get("elsewhere", []):
      (at := w.base / folder).mkdir(exist_ok=True); other = furb("sessions", "new", at); furb("--in", other, "say", words)
      furb("sessions", "rename", "--made", other, words)  # as a model names it in a real session, where a stand-in gives none
    return w, "to main"
  base = pathlib.Path(tempfile.mkdtemp(prefix="beside-", dir="/tmp")).resolve(); (base / "home").mkdir(); (base / "room").mkdir()
  for path, text in scene.get("files", {}).items(): (base / "room" / path).parent.mkdir(parents=True, exist_ok=True); (base / "room" / path).write_text(text)
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Land); threading.Thread(target=server.serve_forever, daemon=True).start()
  start, env, ready = beside.furb_land(base / "home", base / "room", f"http://127.0.0.1:{server.server_port}")
  LAND[:] = scene["theirs"]; LOG.clear()
  return beside.terminal()(start, base / "room", env, size), ready

def played(side, name, kept):
  scene = SCENES[name]
  w, ready = opened(side, scene, SIZE); hand, step = eye.Hand(w), "its start"; hand.most = 60
  try:
    w.until(ready, 40); hand.rest(0.3, 2)
    for one in scene["us" if side == "furb" else "them"]:
      step, name_ = (one.rsplit("::", 1) + [""])[:2] if "::" in one else (one, "")
      if step.startswith("point="):
        x, y = w.find(step[6:]); w.point(x, y); hand.rest(0.6, 2)
      elif step.startswith("press2="):
        x, y = w.find(step[7:]); w.press(x, y, 2); hand.rest(0.3, 2)
      elif step != "wait=0": hand.play([step])
      if name_: kept(w, side, name_)
    print(f"{side} {name}: holds", flush=True)
  except (AssertionError, ValueError, OSError, LookupError) as why: print(f"{side} {name}: failed at {step}: {str(why)[:200]}", flush=True); kept(w, side, f"{name}-FAILED")
  finally:
    if side != "furb" and os.environ.get("ASKED"): print(*[f"--- {x[-300:]}" for x in LOG], sep="\n")
    w.over()

if sys.argv[1] == "blind":
  from PIL import Image, ImageDraw
  at, to = map(pathlib.Path, sys.argv[2:4]); to.mkdir(parents=True, exist_ok=True)
  for name in sys.argv[4:]:  # an opened part of the context has the way back where the name stands else, and a judge took the cover for a fault
    for letter, side in ("Q", "furb"), ("W", "furb-land"):
      image = Image.open(at / f"{name}-{side}.png").convert("RGB"); wide, high = image.width / SIZE[0], image.height / SIZE[1]
      if letter == "Q" and name not in ("context-turns", "context-engine"): ImageDraw.Draw(image).rectangle((1.6 * wide, 0, 6.6 * wide, high), fill=image.getpixel((int(wide), int(1.5 * high))))
      image.save(to / f"{letter}-{name}.png")
elif sys.argv[1] == "switch":
  took_ = os.read
  os.read = lambda fd, n: took_(fd, n).replace(b"\x1b[?1049l", b"\x1b[H\x1b[2J")  # pyte knows no second screen: it told no empty page where a person saw one for 0.8 s
  def gone(side):
    """Seconds from enter on another session until it stands, and for how long the page was empty meanwhile."""
    scene, words = SCENES["switch"], ""; w, ready = opened(side, scene, SIZE); hand = eye.Hand(w); hand.most = 60
    try:
      w.until(ready, 40); hand.rest(0.3, 2); steps = [one.split("::")[0] for one in scene["us" if side == "furb" else "them"]]; at = steps.index("wait=1.5")
      hand.play(steps[:at]); w.until("Paint the door", 20); hand.rest(0.3, 2); hand.play([steps[at + 1].replace("<enter>", "")]) if "<down>" in steps[at + 1] else None
      w.type("\r"); began = seen = time.monotonic(); empty = 0
      while not ("Paint the door" in words and "Two rows" not in words and "Go to" not in words):
        w.read(0.01); now = time.monotonic(); words = w.text(); empty += (now - seen) * (not words.strip()); seen = now
        if now - began > 25: raise SystemExit(f"{side}: the other session did not come in 25 s:\n{words}")
      return seen - began, empty
    finally: w.over()
  took = {side: [] for side in sys.argv[3:] or ("furb", "furb-land")}
  for n in range(int(sys.argv[2])):
    for side in [*took][::1 if n % 2 else -1]: took[side].append(gone(side))
  for side, those in took.items(): print(f"{side}: another session stands {statistics.median(a for a, _ in those):.2f} s after enter, and the page is empty for {statistics.median(b for _, b in those):.2f} s of it ({', '.join(f'{a:.2f}' for a, _ in those)}, load {os.getloadavg()[0]:.0f})")
elif sys.argv[1] == "text":
  played(sys.argv[2], sys.argv[3], lambda w, side, name: print(f"===== {side} {name}\n" + "\n".join(line.rstrip() for line in w.screen.display), flush=True))
else:
  if lacks := [f"{name}: no such scene" for name in sys.argv[3:] if name not in SCENES] + ["furb-land: no such program in PATH"] * (not shutil.which("furb-land")): sys.exit("\n".join(lacks))  # before a window opens, and in a line: nine calls once gave a traceback each
  out = pathlib.Path(sys.argv[2]).resolve(); out.mkdir(parents=True, exist_ok=True)
  real.AT, real.HOME = f"/tmp/furb-mirror-{SIZE[0]}.sock", pathlib.Path(f"/tmp/furb-mirror-{SIZE[0]}")
  title = f"furb-eyes-{SIZE[0]}x{SIZE[1]}"
  def window():
    import Quartz
    for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll, 0):
      at = w["kCGWindowBounds"]
      if w.get("kCGWindowOwnerName") == "Ghostty" and w.get("kCGWindowName") == title and at["Width"] > 300 and at["Height"] > 200: return w["kCGWindowNumber"]
  real.window, real.idle = window, lambda: 300  # its start gives the folder at once and leaves the front alone, as 40 looks at it showed, so it waits for no rest of the person
  run_ = subprocess.run
  def run(words, *a, **k):
    if words[:3] == ["/usr/bin/open", "-g", "-n"]: words = [words[0], "-g", "-n", "-a", "Ghostty", str(real.HOME), *words[words.index("--args"):]]
    elif words[:3] == ["/usr/bin/open", "-g", "-a"]: return None
    return run_([w.replace("--title=furb-eyes", f"--title={title}") if isinstance(w, str) else w for w in words], *a, **k)
  real.subprocess = type("P", (), {"run": staticmethod(run), "Popen": subprocess.Popen, "PIPE": subprocess.PIPE, "DEVNULL": subprocess.DEVNULL})
  to, size = real.mirror(SIZE)
  print("size", size, "window", window())
  SIZE = size
  mine, fork, take = set(), pty.fork, os.read
  def forked():
    pid, fd = fork()
    if pid: mine.add(fd)
    return pid, fd
  def taken(fd, n):
    got = take(fd, n)
    if fd in mine: to.sendall(got)
    return got
  pty.fork, os.read = forked, taken
  def kept(w, side, name):
    for _ in range(20):  # macOS refused every photo for some minutes at a load of 220, and the scenes of that time were lost
      time.sleep(0.25)
      if not subprocess.run(["screencapture", "-x", "-o", "-l", str(window()), str(out / f"{name}-{side}.png")]).returncode: return
      time.sleep(1)
    print(f"{side} {name}: failed, since macOS gives no photo", flush=True)
  def shelf(name):
    """Where the photos of furb-land in this scene stay, since that program never changes and they took half of a round. Another script, size or program gives another folder."""
    given = [SCENES[name].get(k) for k in ("them", "theirs", "files")], SIZE, os.stat(shutil.which("furb-land")).st_mtime
    return out.parent / "furb-land" / hashlib.sha256(repr(given).encode()).hexdigest()[:12]
  for name in sys.argv[3:]:
    for side in ("furb", "furb-land"):
      if "us" in SCENES[name] and (side == "furb" or "them" in SCENES[name]):
        photos = [step.rsplit("::", 1)[1] + "-furb-land.png" for step in SCENES[name]["them"] if "::" in step] if side == "furb-land" else []
        if photos and all((shelf(name) / p).exists() for p in photos):
          for p in photos: shutil.copy(shelf(name) / p, out / p)
          print(f"{side} {name}: stands from before", flush=True); continue
        for p in photos: (out / p).unlink(missing_ok=True)
        mine.clear(); to.sendall(b"\x1b[<u\x1b[?1049l\x1bc"); played(side, name, kept)
        if photos and all((out / p).exists() for p in photos):
          shelf(name).mkdir(parents=True, exist_ok=True)
          for p in photos: shutil.copy(out / p, shelf(name) / p)
