"""Look at the window of furb: plays steps of check/play.py on the real program, in a home of its own, and prints the screen at each `look` and at the end. `png /tmp/a.png` keeps it as an image too, as a person sees it: look at that before you call a view good.

uv run -q --no-project -p 3.14 --with pyte --with pillow python -B check/look.py [KIT] 'open 70x28' 'wait 1' look 'type /branches' 'key enter' 'png /tmp/a.png' past
KIT is a folder with a kit.toml, wherever it lies: it is on beside the kits of furb. `past` prints what the model read last. The steps stand at the top of check/play.py, and the model says "heard: .." unless a step `model` gives its program, or FURB_ACCOUNTS names the furb.toml of a real one."""
import functools, os, pathlib, sys, time
import play

FONTS = "~/.cache/furb-v2/fonts/JetBrainsMono-{}.ttf ~/Library/Fonts/JetBrainsMono-{}.ttf /Library/Fonts/JetBrainsMono-{}.ttf /System/Library/Fonts/Menlo.ttc /usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf".split()
REST = ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Apple Symbols.ttf", "/System/Library/Fonts/Hiragino Sans GB.ttc", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"]
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"
NAMED = dict(zip("black red green brown blue magenta cyan white".split(), "1d1f21 cc6666 b5bd68 f0c674 81a2be b294bb 8abeb7 c5c8c6".split()))

@functools.cache
def font(at, size=50, weight=0):
  """The first font of the machine for at=0, and those that lend it a sign after it. 50 gives JetBrains Mono cells of whole pixels, so its boxes meet."""
  from PIL import ImageFont
  if at: return ImageFont.truetype(REST[at - 1], size)
  path = next(one for one in (os.path.expanduser(one).format(("Regular", "Bold", "Italic")[weight]) for one in FONTS) if os.path.exists(one))
  return ImageFont.truetype(path, size, index=weight if path.endswith("ttc") else 0)

@functools.cache
def lent(sign):
  """Which font has a sign: -1 for one in colors, None for one that none has."""
  has = lambda at: any(mask := bytes(font(at).getmask(sign))) and mask != bytes(font(at).getmask("\U0010ffff"))
  return -1 if ord(sign[0]) in range(0x1f300, 0x1fb00) and os.path.exists(EMOJI) else next((at for at in range(len(REST) + 1) if (not at or os.path.exists(REST[at - 1])) and has(at)), None)

def drawn(face, path):
  """Keeps the screen of a window as an image, drawn twice as large and then halved. A sign that no font has is an empty box, and so is the cell of an image."""
  from PIL import Image, ImageDraw, ImageFont
  screen, wide, (up, down) = face.screen, round(font(0).getlength("M")), font(0).getmetrics()
  high, color = up + down, lambda name, other: "#" + (NAMED.get(name.removeprefix("bright"), name) if name != "default" else other)
  made = Image.new("RGB", (screen.columns * wide, screen.lines * high), "#" + face.paper)
  draw, signs = ImageDraw.Draw(made), []
  for y in range(screen.lines):
    for x in range(screen.columns):
      cell, many = screen.buffer[y][x], 1 + (x + 1 < screen.columns and not screen.buffer[y][x + 1].data)
      ink, paper = (color(cell.fg, face.ink), color(cell.bg, face.paper))[::-1 if cell.reverse else 1]
      box = [x * wide, y * high, (x + many) * wide - 1, (y + 1) * high - 1]
      if cell.data and paper != "#" + face.paper: draw.rectangle(box, fill=paper)
      if cell.underscore: draw.rectangle([box[0], box[1] + up + 6, box[2], box[1] + up + 8], fill=ink)
      if cell.strikethrough: draw.rectangle([box[0], box[1] + up - 18, box[2], box[1] + up - 16], fill=ink)
      if cell.data.strip(): signs.append((cell, ink, box))
  for cell, ink, (x, y, right, low) in signs:
    room, at = right - x + 1, lent(cell.data)
    if at is None: draw.rectangle([x + 3, y + 3, right - 3, low - 3], outline=ink)
    elif at < 0:
      one = Image.new("RGBA", (220, 220))
      ImageDraw.Draw(one).text((10, 10), cell.data, font=ImageFont.truetype(EMOJI, 160), embedded_color=True)
      one = one.crop(one.getbbox() or (0, 0, 1, 1)).resize((room - 4, room - 4))
      made.paste(one, (x + 2, y + (high - room) // 2 + 2), one)
    elif at: draw.text((x + room / 2, y + up), cell.data, fill=ink, anchor="ms", font=font(at, min(50, int(50 * room / max(1, font(at).getlength(cell.data))))))
    else: draw.text((x, y + up), cell.data, fill=ink, anchor="ls", font=font(0, 50, 1 if cell.bold else 2 if cell.italics else 0))
  if not screen.cursor.hidden: draw.rectangle([screen.cursor.x * wide, screen.cursor.y * high, screen.cursor.x * wide + 4, (screen.cursor.y + 1) * high - 1], fill="#" + face.ink)
  made.resize((made.width // 2, made.height // 2), Image.BOX).save(pathlib.Path(path).expanduser())

def shown(world): return "\n".join(f"{n:>3} {row}" for n, row in enumerate(world.face.text().split("\n"), 1)) if world.face else "No window is open: begin with the step open"

def main(steps):
  kits = [one for one in steps[:1] if (pathlib.Path(one).expanduser() / "kit.toml").exists()]
  world, bad = play.World("model" * ("FURB_ACCOUNTS" in os.environ), kits), False
  try:
    for step in [*steps[len(kits):], "wait 0.3", "look"]:
      begun = time.monotonic()
      try: drawn(world.face, step[4:]) if step[:4] == "png " else step in ("look", "past") or world.step(step)
      except (play.Red, OSError) as why: bad = f"RED at `{step}`: {why}"
      print(bad or f"-- {step}" + f", {1000 * (time.monotonic() - begun):.0f} ms" * (step not in ("look", "past")))
      if step == "past": print(world.given())
      if step == "look" or bad: print(shown(world))
      if bad: break
    faults = world.home / "faults"
    if faults.exists() and faults.stat().st_size: print("-- the daemon says\n" + faults.read_text()[-3000:])
    print(*(f"-- {one}" for one in world.told[-5:]), *(f"-- the window ended with {code}: {one.wrote[-300:]!r}" for one in world.windows if (code := one.process.poll()) is not None), sep="\n")
  finally: world.end()
  return bool(bad)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
