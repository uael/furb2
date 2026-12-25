"""An image is what the person sees and what the model gets: he drops it, it stands small above his words, and it leaves with them."""
import os, re, struct, time, zlib

def looks(texts, Walk):
  """What view_image() wrote stands in the next turn, for the program that asks the model finds the image by that line. The path is one word, and the verb gives the path that it was asked for."""
  w = Walk(texts, ["sight"]); w.step("kit", "sight", texts["sight"], {"folder": "/kits/sight"})
  w.step("ask", "ask99", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["t = await view_image('a b;c.png', '8x6+0+2'); print('it is', t.path)", 100])
  name, command = next((n, a[2][0]) for n, a in w.open.items() if a[0] == "bash")
  if not command.endswith("/kits/sight/see.py 'a b;c.png' 8x6+0+2"): return f"it runs {command}"
  line = f"[image {'0' * 64}.png]"
  w.give(name, [0, "8x6\n" + line + "\n"])
  told = [t[1] for t in w.furb.history + w.furb.inbox]
  if not any(line in one.split("\n") for one in told): return f"no turn holds the line of the image: {told[-2:]}"
  if not any("it is a b;c.png" in one for one in told): return "the image does not know its path"

def named(texts, Walk):
  """He names the image as he names a file in a message, with @ in front and quotes around a name with a blank. The agent gets it once."""
  for line, path in ('/view_image @shot.png', "shot.png"), ('/view_image @"my shot.png"', "'my shot.png'"), ('/view_image path=@shot.png 8x6+0+2', "shot.png"), ('/see @"my shot.png"', "'my shot.png'"):
    w = Walk(texts, ["sight"]); w.step("kit", "sight", texts["sight"], {"folder": "/kits/sight"}); w.command(line)
    name, command = next((n, a[2][0]) for n, a in w.open.items() if a[0] == "bash")
    if f"/see.py {path} " not in command: return f"{line} runs {command}"
    image = f"[image {'0' * 64}.png]"; w.give(name, [0, "8x6\n" + image + "\n"])
    if (n := sum(t[1].count(image) for t in w.furb.history + w.furb.inbox)) != 1: return f"after {line} the image stands {n} times in what the agent reads"

def waits(texts, Walk):
  """He sends his message before its image is there: the reply waits for it, and when none comes the agent reads why. A message with no such image waits for nothing."""
  w = Walk(texts, ["sight"]); w.step("kit", "sight", texts["sight"], {"folder": "/kits/sight"})
  open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
  says = lambda words: w.step("message", "@ada", "", "", words)
  image = f"![image-1.png](~/.local/state/furb/images/{'ab' * 32}.jpeg.png)"
  says("hello"); first = open_("reply")
  if not first or open_("bash"): return f"a message with no image waits: {w.open}"
  w.give(first[0], ["say('yes')", 100])
  for out, told in ([0, ""], 0), ([0, "no his window closed\n"], 1), ([1, "his window closed twice\n"], 2):
    says(f"see {image} here")
    if open_("reply") or len(open_("bash")) != 1: return f"the reply does not wait for the image: {w.open}"
    if "ab" * 32 not in w.open[open_("bash")[0]][2][0]: return "it waits for another image"
    w.give(open_("bash")[0], out)
    if len(open_("reply")) != 1: return f"no reply is asked once the wait is over: {w.open}"
    if sum("his window closed" in t[1] for t in w.furb.history + w.furb.inbox) != told: return f"it is told wrong what came of the image: {w.furb.history[-3:]}"
    w.give(open_("reply")[0], ["say('yes')", 100])

def late(texts, Walk):
  """The image is not there after half a minute, as from a window on a busy machine: the agent answers, never reads that it is lost, and wakes with it once it came."""
  for out in [124, ""], [0, f"late {'ab' * 32}\n"]:
    if why := _late(Walk(texts, ["sight"]), texts, out): return why

def _late(w, texts, out):
  w.step("kit", "sight", texts["sight"], {"folder": "/kits/sight"})
  open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
  read_ = lambda: "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
  name = "ab" * 32
  w.step("message", "@ada", "", "", f"see ![image-1.png](~/.local/state/furb/images/{name}.jpeg.png) here")
  w.give(open_("bash")[0], out)
  if "is not there" in read_() or "still on its way" not in read_(): return f"a late image is told wrong: {w.furb.history[-3:]}"
  if not open_("reply") or not open_("bash"): return f"the reply waits on, or nobody waits for the image: {w.open}"
  w.give(open_("reply")[0], ["say('I wait for it')", 100])
  w.give(open_("bash")[0], [0, ""]); w.give(open_("bash")[0], [0, "/state/furb/images"])
  if f"![image](/state/furb/images/{name}.jpeg.png)" not in read_(): return f"the image that came late stands in no turn: {w.furb.inbox}"
  if not open_("reply"): return "the agent does not wake with the image"

SCENES = {"an image comes late": late, "an image is looked at": looks, "an image is named with @": named, "a message waits for its image": waits}
PLANTS = [
  ("a wait that its time ended says that the image is lost", "== 124: return names", "== 999: return names"),
  ("a late image is told as lost", "still on its way from his window. It is not lost, so say no such thing", "is not there"),
  ("nobody wakes the agent with it", '  asks["room"].unread = True\n', ""),
  ("the sign @ goes into the path", 'WORDS = {"view_image": {"path": "file"}}', "WORDS = {}"),
  ("the reply does not wait for the image", "a.before_reply = True", "pass"),
  ("an image that never came is not told", 'if row[:3] == "no "]: to_inbox(', 'if row[:3] == "no "]: (lambda *_: 0)('),
  ("the image stands in no turn", ", show=span())", ")"),
  ("a path can say a command", "{_shlex.quote(path)}", "{path}"),
  ("the image is named by its command", "Text(path, made(got))", "Text('', made(got))"),
]
PROGRAMS = ["await view_image('a.png')", "view_image('a.png', '8x6+0+0')"]
LINES = {"/view_image my shot.png": {"path": "my shot.png"}}

def drawn(wide, high):
  """A PNG of one color."""
  part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
  return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress((b"\0" + b"\xff\x80\x10" * wide) * high)) + part(b"IEND", b"")

def drops(w):
  """He drops a file: it stands at its place as one thing, outlives a kill of the window, and the model gets the image between his words. One delete takes it, and what is no image says so and leaves his words.
  A picture of his phone took 1.4 s and enter sent nothing until then: it stands at once, as it is, and his message leaves at once, also while the program that makes it smaller hangs."""
  shot = w.base / "a shot [1].png"; shot.write_bytes(drawn(40, 20)); (w.base / "bad.png").write_bytes(b"no image")
  drop = lambda path: w.type("\x1b[200~" + re.sub(r"([ \[\]])", r"\\\1", str(path)) + "\x1b[201~")
  w.until("to main +script"); w.type("look at this"); drop(shot)
  w.until("look at this ▣.image-1.png"); w.rest(3)
  w.kill(); w.open(); w.until("look at this ▣.image-1.png")
  drop(shot); w.until("image-1.png ▣.image-2.png"); w.type("\x7f\x7f"); w.until(r"image-1.png *\n")
  (w.base / "room/assets").mkdir(exist_ok=True); (w.base / "room/assets/logo.png").write_bytes(drawn(40, 20))
  drop("assets/logo.png"); w.until("image-1.png ▣.image-\\d.png"); w.type("\x7f\x7f"); w.until(r"image-1.png *\n")  # the path of git status
  drop(w.base / "bad.png"); w.until("no image: "); w.until("bad.png"); w.type("\x7f" * (len(str(w.base / "bad.png")) + 1))
  w.type(" and say its color\r"); w.until("it came as 1 image between look at this and and say its color"); w.until("Message main")
  phone, go, bin_ = w.base / "phone.png", w.base / "go", w.base / "bin"; phone.write_bytes(drawn(1179, 2556)); (w.base / "light.png").write_bytes(drawn(720, 1560)); bin_.mkdir(exist_ok=True)
  for name in "sips", "magick", "convert":
    (bin_ / name).write_text(f'#!/bin/sh\nfor last; do :; done\nuntil [ -e "{go}" ] || [ ! -d "{w.base}" ]; do sleep 0.3; done\ncp "{w.base}/light.png" "$last"\n'); (bin_ / name).chmod(0o755)
  w.kill(); w.env, w.size, w.raw, w.terminal = {**w.env, "PATH": f"{bin_}:{os.environ['PATH']}"}, (100, 44), b"", "kitty(0.41.1)"; w.open(); w.until("to main +script")
  w.type("name it "); drop(phone); w.until("name it ▣.image-\\d.png"); end = time.monotonic() + 60
  while not any(one[2] == phone.read_bytes() for one in w.images().values()): assert time.monotonic() < end, "the picture does not stand before it is made smaller"; w.rest(0.1)
  w.type("for me\r"); w.until("(?s)name it.*for me.*Message main"); w.rest(1)
  assert "between name it" not in w.text(), "the model was asked before the image was there"
  w.rest(1.5); w.kill(); w.open(); w.until("to main +script"); assert "between name it" not in w.text(), w.text()  # a window that comes back takes it again
  go.touch(); w.until("it came as 1 image between name it and for me, 720 wide")

def many(w):
  """He drops twenty-four pictures at once: each of them reaches the model."""
  for n in range(24): (w.base / f"p{n}.png").write_bytes(drawn(40, 20 + n))
  w.until("to main +script"); w.type("\x1b[200~" + " ".join(str(w.base / f"p{n}.png") for n in range(24)) + "\x1b[201~"); w.until("▣.image-24.png")
  w.type(" all\r"); w.until("24 of 24 pictures stand", 60)

def sees(w):
  """He names an image by @ behind the command: the list of files opens there, and the agent has the image once in its next turn."""
  (w.base / "room/shot.png").write_bytes(drawn(40, 20))
  w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +I got 0 images[.]"); w.type("/view_image @sho"); w.until("shot[.]png"); w.type("\t"); w.until("/view_image @shot[.]png"); w.type("\r"); w.until("40x20")
  w.type("/image sho"); w.until("shot[.]png"); w.type("\t\r"); w.until("▣.image-1.png"); w.type("\x15")  # that of the window offers them too
  w.type("look\r"); w.until("(?m)^ +I got 1 image[.]")

def looked(w):
  """The agent looks at a screenshot and at a photo that is made smaller: both stand small below its program once he opens it."""
  import shutil
  large = (1179, 2556) if any(map(shutil.which, ("sips", "magick", "convert"))) else (590, 1278)  # with none of them furb says that it cannot make one smaller
  for name, wide, high in ("shot.png", 40, 20), ("photo.png", *large): (w.base / "room" / name).write_bytes(drawn(wide, high))
  w.until("to main +script"); w.rest(1); w.daemon(); w.kill(); w.size, w.raw, w.terminal, w.env = (100, 44), b"", "kitty(0.41.1)", {**w.env, "XDG_STATE_HOME": str(w.base / "state")}; w.open(); w.until("to main +script")  # the images stand where the machine of the session says
  w.type("go\r"); w.until("(?m)^ +I saw both[.]"); w.rest(1); assert not re.search(r"(?m)^ +photo[.]png", w.text()), "a folded program shows its pictures"
  w.press(*w.find("▸ ")); w.until(r"(?m)^ +photo[.]png *$"); w.until("(?m)^ +shot[.]png "); end = time.monotonic() + 60
  while len(w.images()) < 2: assert time.monotonic() < end, f"{len(w.images())} of 2 pictures stand below the program:\n{w.text()}"; w.rest(0.1)
  assert any(one[2] == drawn(40, 20) for one in w.images().values()), "the screenshot is another one"

def plays(w):
  """An agent shows a film: a sign and its name stand in the talk, and where the terminal draws, the film moves there by itself, comes to rest, and moves again while the pointer is on it."""
  bin_ = w.base / "bin"; bin_.mkdir(exist_ok=True); (w.base / "room/clip.mp4").write_bytes(b"a film")
  for n in range(3): (bin_ / f"{n}.png").write_bytes(drawn(80, 40 + n))
  (bin_ / "ffmpeg").write_text(f'#!/bin/sh\nfor last; do :; done\necho "  Duration: 00:00:32.00, start: 0"\ncase "$last" in *.png) cp "{bin_}"/*.png "$(dirname "$last")/";; esac\n'); (bin_ / "ffmpeg").chmod(0o755)
  w.until("to main +script"); w.type("go\r"); w.until("▶ the door"); assert not w.images(); w.until("Done"); w.rest(1); w.daemon(); w.kill()
  w.size, w.raw, w.terminal, w.env = (100, 44), b"", "kitty(0.41.1)", {**w.env, "XDG_STATE_HOME": str(w.base / "state"), "PATH": f"{bin_}:{os.environ['PATH']}"}; w.open(); w.until("▶ the door")
  hues = lambda: {cell.fg for row in w.screen.buffer.values() for cell in row.values() if cell.data[0] == "\U0010eeee"}
  def moves(late):
    seen, end = set(), time.monotonic() + late
    while len(seen) < 3 and time.monotonic() < end: seen |= hues(); w.rest(0.04)
    return len(seen)
  assert moves(40) == 3, f"{len(w.images())} frames came, and the film stands still:\n{w.text()}"
  w.point(1, 1); w.rest(5); assert moves(1.5) == 1, "a film that nobody looks at goes on for ever"
  w.point(*w.find("the door")); assert moves(15) == 3, "it does not play below the pointer"; w.shown("plays")

WINDOWS = {"plays": ('say("Here it is:\\n\\n![the door](clip.mp4)")', plays), "droppedmany": ("""said = [t[1] for t in history if t[0][0] == "@"][-1]
those = re.findall(r"\\(([^)]*/furb/images/[0-9a-f]{64}\\.jpeg)\\.png\\)", said)
here = (await bash("ls " + " ".join(those) + " 2> /dev/null | wc -l", ok=None)).strip()
say(f"{here} of {len(those)} pictures" + " stand")""", many, {".keep": ""}), "looked": ("""if not in_history("shot.png"):
  await asyncio.gather(view_image("shot.png"), view_image("photo.png"))
  say("I saw both.")""", looked, {".keep": ""}), "sees": ("""n = sum(t[1].count("[im" "age ") for t in history)
say(f"I got {n} image" + "s" * (n != 1) + ".")""", sees), "drops": ("""said = [t[1] for t in history if t[0][0] == "@"][-1] if any(t[0][0] == "@" for t in history) else ""
parts = re.split(r"!\\[[^\\]]*\\.png\\]\\(([^)]*/furb/images/[0-9a-f]{64}\\.jpeg)\\.png\\)", said)
wide = (await bash(f"od -An -tu1 -j18 -N2 {parts[1]}")).split() if len(parts) > 1 else [0, 0]
say(f"it came as {len(parts) // 2} image between {parts[0].strip()} and {parts[-1].strip()}, {int(wide[0]) * 256 + int(wide[1])} wide")""", drops, {"note.txt": "his home"})}
WINDOW_PLANTS = {"plays": ("if plays else 0]", "if False else 0]"), "droppedmany": ("{k: was_ for k, was_ in own.those.items() if k in on_way or me.now - was_[\"at\"] < 60}", "dict([*own.those.items()][-20:])"), "looked": ("return column(below, row(text(", "return below or column(below, row(text("), "drops": ('"sent": one["sent"] or one["name"] in left', '"sent": False')}
