"""An image is what the person sees and what the model gets: he drops it, it stands small above his words, and it leaves with them."""
import re, struct, zlib

def looks(texts, Walk):
  """What see() wrote stands in the next turn, for the program that asks the model finds the image by that line. The path is one word, and the verb gives the path that it was asked for."""
  w = Walk(texts, ["sight"]); w.step("kit", "sight", texts["sight"], {"folder": "/kits/sight"})
  w.step("ask", "ask99", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["t = await see('a b;c.png', '8x6+0+2'); print('it is', t.path)", 100])
  name, command = next((n, a[2][0]) for n, a in w.open.items() if a[0] == "bash")
  if not command.endswith("/kits/sight/see.py 'a b;c.png' 8x6+0+2"): return f"it runs {command}"
  line = f"[image {'0' * 64}.png]"
  w.give(name, [0, "8x6\n" + line + "\n"])
  told = [t[1] for t in w.furb.history + w.furb.inbox]
  if not any(line in one.split("\n") for one in told): return f"no turn holds the line of the image: {told[-2:]}"
  if not any("it is a b;c.png" in one for one in told): return "the image does not know its path"

SCENES = {"an image is looked at": looks}
PLANTS = [
  ("the image stands in no turn", ", show=span())", ")"),
  ("a path can say a command", "{_shlex.quote(path)}", "{path}"),
  ("the image is named by its command", "Text(path, made(got))", "Text('', made(got))"),
]
PROGRAMS = ["await see('a.png')", "see('a.png', '8x6+0+0')"]
LINES = {"/see my shot.png": {"path": "my shot.png"}}

def drawn(wide, high):
  """A PNG of one color."""
  part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
  return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress((b"\0" + b"\xff\x80\x10" * wide) * high)) + part(b"IEND", b"")

def drops(w):
  """He drops a file: it stands at its place as one thing, outlives a kill of the window, and the model gets the image between his words. One delete takes it, and what is no image says so and leaves his words."""
  shot = w.base / "a shot [1].png"; shot.write_bytes(drawn(40, 20)); (w.base / "bad.png").write_bytes(b"no image")
  drop = lambda path: w.type("\x1b[200~" + re.sub(r"([ \[\]])", r"\\\1", str(path)) + "\x1b[201~")
  w.until("to main +script"); w.type("look at this"); drop(shot)
  w.until("look at this ▣.image-1.png"); w.rest(3)
  w.kill(); w.open(); w.until("look at this ▣.image-1.png")
  drop(shot); w.until("image-1.png ▣.image-2.png"); w.type("\x7f\x7f"); w.until(r"image-1.png *\n")
  drop(w.base / "bad.png"); w.until("no image: "); w.until("bad.png"); w.type("\x7f" * (len(str(w.base / "bad.png")) + 1))
  w.type(" and say its color\r"); w.until("it came as 1 image between look at this and and say its color"); w.until("Say what comes next")

WINDOWS = {"drops": ("""said = [t[1] for t in history if t[0][0] == "@"][-1] if any(t[0][0] == "@" for t in history) else ""
parts = re.split(r"!\\[[^\\]]*/a shot 1\\.png\\]\\(/[^)]*/furb/images/[0-9a-f]{64}\\.png\\)", said)
say(f"it came as {len(parts) - 1} image between {parts[0].strip()} and {parts[-1].strip()}")""", drops, {"note.txt": "his home"})}
WINDOW_PLANTS = {"drops": ('if here: chips.held = {**chips.held, label: ["picture", got["path"]]}', 'pass')}
