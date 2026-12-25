"""paint: the screen of a terminal as an image, drawn as a real terminal draws it: its font with its ligatures, and its own strokes for boxes, blocks and dots.

eye.py and flows.py call it, and it draws what a scene kept by `w.shown(name)` where FURB_SCREENS=FOLDER was set:
  uv run -q --no-project xtask/check/paint.py FOLDER        each screen there, as NAME.png beside its NAME.json
  uv run -q --no-project xtask/check/paint.py --control     each kind of sign is drawn, and a planted fault of each kind is seen

Each image is drawn in JetBrains Mono, which terminals bring along: the first image brings it into a folder of the cache, and installs nothing. Where no network gives it, it says so and takes the first of FONTS that this machine has. FURB_FONT names another one, a .ttf whose other weights stand beside it.
What an image cannot tell: how a font looks at the size and on the glass of a person. An image that a program gives to the terminal shows where images holds it."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb.paint]
# when = "change"
# on = "mac"
# reads = ["crates/furb-client/widgets", "kits/*/window.py"]
# args = ["--control"]
# ///
import ast, functools, glob, hashlib, io, json, os, pathlib, re, sys, unicodedata, urllib.request
import freetype, pyte, uharfbuzz
from PIL import Image, ImageDraw, ImageFont
import motion

HOME, ROOT = os.path.expanduser("~"), pathlib.Path(__file__).resolve().parents[2]
MENLO = "/System/Library/Fonts/Menlo.ttc"
FONTS = [f"{HOME}/Library/Fonts/JetBrainsMono-Regular.ttf", MENLO, "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
COMMON = "https://github.com/JetBrains/JetBrainsMono/raw/v2.304/fonts/ttf/JetBrainsMono-"
SUMS = {"Regular": "a0bf60ef0f83c5ed4d7a75d45838548b1f6873372dfac88f71804491898d138f", "Bold": "5590990c82e097397517f275f430af4546e1c45cff408bde4255dad142479dcb", "Italic": "9d0a1f7a708e6af183f1193b7e81d40da294f5c67682c085d8401c60aac8ded4"}
REST = [*sorted(glob.glob("/Applications/*.app/Contents/Resources/*hostty*/**/*Symbols*-Regular.ttf", recursive=True), reverse=True), *[f"/System/Library/Fonts/{name}" for name in ("Apple Symbols.ttf", "Apple Braille.ttf", "Hiragino Sans GB.ttc", "Supplemental/Arial Unicode.ttf", "Supplemental/STIXTwoMath.otf")], *glob.glob("/usr/share/fonts/**/*CJK*Regular*", recursive=True)]
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"
PAPER = {False: "#14191f", True: "#f4f4f4"}  # the ground and the ink of a dark and of a light terminal
INK = {False: "#c9d4de", True: "#1a1a1a"}
NAMED = dict(zip("black red green brown blue magenta cyan white brightblack brightred brightgreen brightbrown brightblue brightmagenta brightcyan brightwhite".split(),
  "17202a d9707c 7fb88a d8b174 6da3cf a58cc7 6fb5b8 aebccb 4f6272 e88a95 99cfa3 e8c88f 8abde4 bda6dd 8cced0 e6eef5".split()))

def rgb(name): return tuple(int(name[-6:][i:i + 2], 16) for i in (0, 2, 4))
def look(screen):
  """The cells of a screen, by rows, as motion.look gives them."""
  return [motion.look(screen, y) for y in range(screen.lines)]

# Signs of a font.

def common():
  """The path of JetBrains Mono in the cache, brought once, or none with a line that says why: a window judged in the font of one machine looks wrong to all others."""
  folder = pathlib.Path(HOME, ".cache/furb-v2/fonts")
  try:
    for weight, sum_ in SUMS.items():
      if (path := folder / f"JetBrainsMono-{weight}.ttf").exists(): continue
      with urllib.request.urlopen(f"{COMMON}{weight}.ttf", timeout=10) as got: data = got.read()
      if hashlib.sha256(data).hexdigest() != sum_: raise OSError(f"{path.name} has another content than it should")
      folder.mkdir(parents=True, exist_ok=True)
      (new := folder / f"{path.name}.{os.getpid()}").write_bytes(data); new.replace(path)
    return str(folder / "JetBrainsMono-Regular.ttf")
  except OSError as why: print(f"JetBrains Mono did not come, so this image has another font: {why}", file=sys.stderr)

@functools.cache
def faces():
  """Each font as its three weights: plain, bold, italic. One that has no italic leans, as a terminal makes it."""
  made = []
  for path in [os.environ.get("FURB_FONT") or common() or next((p for p in FONTS if os.path.exists(p)), None), *REST]:
    if not path: continue
    bold = path.replace("-Regular", "-Bold")
    italic = path.replace("-Regular", "-Italic")
    menlo = path.endswith("Menlo.ttc")
    one = [(path, 0), (bold, 1 if menlo else 0) if menlo or bold != path and os.path.exists(bold) else (path, 0), (italic, 2 if menlo else 0) if menlo or italic != path and os.path.exists(italic) else (path, 0)]
    try: made.append([freetype.Face(p, index=n) for p, n in one] + [uharfbuzz.Font(uharfbuzz.Face(uharfbuzz.Blob.from_file_path(p), n)) for p, n in one] + [one[2] == one[0]])
    except (freetype.FT_Exception, OSError): pass
  if not made: sys.exit("no font of FONTS is on this machine: name one in FURB_FONT")
  return made

def colored(sign): return os.path.exists(EMOJI) and (ord(sign[0]) >= 0x1F300 or "\ufe0f" in sign)
@functools.cache
def has(sign):
  """Which font has a sign, or none."""
  return None if colored(sign) else next((n for n, one in enumerate(faces()) if one[0].get_char_index(ord(sign[0]))), None)

ALONE = "‖"  # Menlo lacks it and macOS draws it in one cell from another font. No sign that both have says that something is paused
def sources(): return {str(p.relative_to(ROOT)): p.read_text() for p in [*ROOT.glob("crates/furb-client/widgets/*.py"), *ROOT.glob("kits/*/window.py")]}
def strange():
  """The signs in the code of the window that JetBrains Mono or Menlo lacks, with their places. A terminal takes such a one from another font, where it is wider than its cell or stands askew. What a terminal draws itself, emojis and the signs of a script are none."""
  fonts, found = [faces()[0][0], *([freetype.Face(MENLO)] if os.path.exists(MENLO) else [])], []
  for path, code in sources().items():
    tree = ast.parse(code)
    told = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and isinstance(n.body[0], ast.Expr)}
    for n in ast.walk(tree):
      if not isinstance(n, ast.Constant) or not isinstance(n.value, str) or id(n) in told: continue
      for sign, after in zip(n.value, n.value[1:] + " "):
        if ord(sign) < 127 or sign in ALONE or after == "\ufe0f" or unicodedata.category(sign)[0] not in "SP" or unicodedata.east_asian_width(sign) in "WF" or colored(sign) or strokes(sign): continue
        found += [f"{path}:{n.lineno} shows {sign}, which {font.family_name.decode()} lacks" for font in fonts if not font.get_char_index(ord(sign))]
  return [*dict.fromkeys(found)]

@functools.lru_cache(4000)
def shaped(text, font, weight):
  """The glyphs of a run, each with the column where it stands and how far it is moved, in 1000 parts of an em."""
  _, _, _, *fonts, _ = faces()[font]
  words = uharfbuzz.Buffer(); words.add_str(text); words.guess_segment_properties()
  uharfbuzz.shape(fonts[weight], words, {"calt": True, "liga": True})
  em = fonts[weight].face.upem
  return [(i.codepoint, i.cluster, p.x_offset * 1000 // em) for i, p in zip(words.glyph_infos, words.glyph_positions)]

@functools.lru_cache(8000)
def glyph(font, weight, code, size):
  """The mask of a glyph, with where it stands."""
  *all_, leans = faces()[font]
  face = all_[weight]
  face.set_pixel_sizes(0, size)
  face.set_transform(freetype.Matrix(0x10000, 0x3800 if weight == 2 and leans else 0, 0, 0x10000), freetype.Vector(0, 0))
  face.load_glyph(code, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
  at = face.glyph
  bits, wide, high = at.bitmap, at.bitmap.width, at.bitmap.rows
  if not wide or not high: return None
  return Image.frombuffer("L", (wide, high), bytes(bits.buffer), "raw", "L", bits.pitch, 1).copy(), at.bitmap_left, at.bitmap_top

@functools.lru_cache(200)
def picture(sign, wide):
  """A sign in colors, such as a face, so many pixels wide. Its font holds images alone."""
  font = ImageFont.truetype(EMOJI, 160)
  made = Image.new("RGBA", (200, 200))
  ImageDraw.Draw(made).text((0, 0), sign, font=font, embedded_color=True)
  made = made.crop(made.getbbox())
  return made.resize((wide, max(1, made.height * wide // made.width)), Image.LANCZOS)

# Signs that a terminal draws itself, so that they meet from cell to cell.

ARMS = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}
@functools.cache
def strokes(sign):
  """How a sign of a box, a block or dots is made, or None for one of a font: ("arms", ...), ("round", ...), ("part", x, y, x, y in eighths, share) or ("dots", bits)."""
  code, name = ord(sign[0]), unicodedata.name(sign[0], "")
  if 0x2800 <= code <= 0x28FF: return "dots", code - 0x2800
  if 0x2500 <= code <= 0x257F and "DIAGONAL" not in name:
    words = name.replace("VERTICAL", "UP AND DOWN").replace("HORIZONTAL", "LEFT AND RIGHT").split()
    arms = [w for w in words if w in ARMS]
    if "ARC" in words: return "round", arms
    dashes = 3 if "TRIPLE" in words else 4 if "QUADRUPLE" in words else 2 if "DASH" in words else 1
    return "arms", arms, "HEAVY" in words, "DOUBLE" in words, dashes
  if 0x2581 <= code <= 0x2588: return "part", [(0, 8 - (code - 0x2580), 8, 8)], 1
  if 0x2589 <= code <= 0x258F: return "part", [(0, 0, 0x2590 - code, 8)], 1
  if 0x2591 <= code <= 0x2593: return "part", [(0, 0, 8, 8)], (code - 0x2590) / 4
  quarters = {"UPPER LEFT": (0, 0, 4, 4), "UPPER RIGHT": (4, 0, 8, 4), "LOWER LEFT": (0, 4, 4, 8), "LOWER RIGHT": (4, 4, 8, 8)}
  if 0x2596 <= code <= 0x259F: return "part", [part for words, part in quarters.items() if words in name], 1
  return {"▀": ("part", [(0, 0, 8, 4)], 1), "▐": ("part", [(4, 0, 8, 8)], 1), "▔": ("part", [(0, 0, 8, 1)], 1), "▕": ("part", [(7, 0, 8, 8)], 1)}.get(sign[0])

def stroke(draw, how, x, y, wide, high, ink, back):
  thick = max(1, round(high / 45))
  mx, my = x + (wide - thick) // 2, y + (high - thick) // 2
  match how:
    case "part", parts, share:
      ink = ink if share == 1 else mixed(back, ink, share)
      for a, b, c, d in parts: draw.rectangle([x + round(wide * a / 8), y + round(high * b / 8), max(x + round(wide * a / 8), x + round(wide * c / 8) - 1), y + round(high * d / 8) - 1], fill=ink)
    case "dots", bits:
      for n, (a, b) in enumerate([(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3)]):
        if bits >> n & 1: r = max(1, wide / 9); cx, cy = x + wide * (0.27 + 0.46 * a), y + high * (0.17 + 0.22 * b); draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    case "round", arms:
      right, down = "RIGHT" in arms, "DOWN" in arms
      r = min(wide, high) // 2
      cx, cy = mx + (r if right else -r), my + (r if down else -r)
      draw.arc([cx - r, cy - r, cx + r + thick - 1, cy + r + thick - 1], *{(1, 1): (180, 270), (0, 1): (270, 360), (1, 0): (90, 180), (0, 0): (0, 90)}[right, down], fill=ink, width=thick)
      draw.rectangle([mx, cy if down else y, mx + thick - 1, y + high - 1 if down else cy], fill=ink)
      if (cx < x + wide if right else cx > x): draw.rectangle([cx if right else x, my, x + wide - 1 if right else cx, my + thick - 1], fill=ink)
    case "arms", arms, heavy, double, dashes:
      thick *= 1 + heavy
      for arm in arms:
        dx, dy = ARMS[arm]
        for off in (-thick, thick) if double else (0,):
          if dx: draw.rectangle([x if dx < 0 else mx, my + off, mx + thick - 1 if dx < 0 else x + wide - 1, my + off + thick - 1], fill=ink)
          else: draw.rectangle([mx + off, y if dy < 0 else my, mx + off + thick - 1, my + thick - 1 if dy < 0 else y + high - 1], fill=ink)
      for n in range(dashes if dashes > 1 else 0):
        if ARMS[arms[0]][0]: draw.rectangle([x + wide * (n + 1) // dashes - max(1, wide // 5), y, x + wide * (n + 1) // dashes - 1, y + high - 1], fill=back)
        else: draw.rectangle([x, y + high * (n + 1) // dashes - max(1, high // 8), x + wide - 1, y + high * (n + 1) // dashes - 1], fill=back)

def mixed(one, two, share): return tuple(round(a + (b - a) * share) for a, b in zip(one, two))

# A screen, and what stands around it.

PLACE, images = "\U0010eeee", {}  # the sign of a cell that an image fills, and each image by its number: its columns, its rows and its bytes
@functools.cache
def turns():
  """The marks that count the rows and the columns of an image: each one above a letter that is no part of a letter with a sign of its own, as the protocol of Kitty orders them."""
  parts = {one for n in range(0xA0, 0x2300) for one in unicodedata.normalize("NFD", chr(n))[1:]}
  return {one: at for at, one in enumerate(one for one in map(chr, range(0x300, 0x2300)) if unicodedata.combining(one) == 230 and not unicodedata.decomposition(one) and one not in parts)}
@functools.lru_cache(20)
def filled(bytes_, wide, high, cell):
  """An image as large as its cells, in their middle, as a terminal draws it."""
  one = Image.open(io.BytesIO(bytes_)).convert("RGBA")
  scale = min(wide * cell[0] / one.width, high * cell[1] / one.height)
  one = one.resize((max(1, round(one.width * scale)), max(1, round(one.height * scale))), Image.LANCZOS)
  made = Image.new("RGBA", (wide * cell[0], high * cell[1]))
  made.paste(one, ((made.width - one.width) // 2, (made.height - one.height) // 2))
  return made

def image(rows, light=False, size=15, area=None, caret=None, paper=None, ink=None):
  """The image of rows of cells, or of an area of them: its first column and row, and the ones after its last. size is the height of an em in pixels: 24 gives the pixels of a screen of twice the density at 12 points."""
  x0, y0, x1, y1 = area or (0, 0, len(rows[0]), len(rows))
  base = faces()[0][0]; base.set_pixel_sizes(0, size)
  em = base.units_per_EM
  up, down = base.ascender * size / em, -base.descender * size / em
  wide, high = round(base.get_advance(base.get_char_index("M"), freetype.FT_LOAD_NO_SCALE) * size / em), round(up + down)
  paper, ink = rgb(paper or PAPER[light]), rgb(ink or INK[light])
  color = lambda name, other: other if name == "default" else rgb(NAMED.get(name, name)) if name in NAMED or re.fullmatch("[0-9a-f]{6}", name) else other
  made = Image.new("RGB", ((x1 - x0) * wide, (y1 - y0) * high), paper)
  draw = ImageDraw.Draw(made)
  for y in range(y0, y1):
    row, ay, runs, last = rows[y], (y - y0) * high, [], None
    for x in range(x0, x1):
      sign, fg, bg, bold, reverse, italic, under, struck, faint = row[x]
      if not sign: last = None; continue
      many = 2 if x + 1 < len(row) and not row[x + 1][0] else 1
      fore, back = color(fg, ink), color(bg, paper)
      if reverse: fore, back = back, fore
      if faint: fore = mixed(back, fore, 0.5)
      ax = (x - x0) * wide
      if back != paper: draw.rectangle([ax, ay, ax + many * wide - 1, ay + high - 1], fill=back)
      if under: draw.rectangle([ax, ay + round(up + high / 15), ax + many * wide - 1, ay + round(up + high / 15) + high // 24], fill=fore)
      if struck: draw.rectangle([ax, ay + high * 11 // 20, ax + many * wide - 1, ay + high * 11 // 20 + high // 24], fill=fore)
      if not sign.strip(): last = None; continue
      if sign[0] == PLACE and (held := images.get(int(fg, 16) if re.fullmatch("[0-9a-f]{6}", fg) else 0)):
        whole, dy, dx = filled(held[2], *held[:2], (wide, high)), *(turns()[one] for one in sign[1:3])
        part = whole.crop((dx * wide, dy * high, (dx + 1) * wide, (dy + 1) * high)); made.paste(part, (ax, ay), part); last = None; continue
      if how := strokes(sign): stroke(draw, how, ax, ay, wide, high, fore, back); last = None; continue
      key = has(sign), 2 if italic else 1 if bold else 0, fore
      if last and last[0] == key and many == 1 and len(sign) == 1: last[2].append(sign)
      else: last = [key, ax, [sign], many]; runs.append(last)
      if many == 2 or len(sign) > 1: last = None
    for (font, weight, fore), ax, signs, many in runs:
      if font is None:  # one in colors, or one that no font has, which a terminal shows as a box too
        if colored(signs[0]): one = picture(signs[0], many * wide - 2); made.paste(one, (ax + 1, ay + (high - one.height) // 2), one)
        else: draw.rectangle([ax + 1, ay + 2, ax + many * wide - 2, ay + high - 3], outline=fore)
        continue
      for code, at, moved in shaped("".join(signs), font, weight):
        if not (one := glyph(font, weight, code, size)): continue
        mask, left, top = one
        gx = ax + at * wide + left + moved * size // 1000
        if font: gx = ax + max(0, (many * wide - mask.width) // 2) if many == 2 or mask.width > wide else gx  # a sign of another font stands in the middle of its cells
        if font and mask.width > many * wide: mask = mask.resize((many * wide, max(1, mask.height * many * wide // mask.width))); top = round(up) - (high - mask.height) // 2
        made.paste(fore, (gx, ay + round(up) - top), mask)
  if caret and x0 <= caret[0] < x1 and y0 <= caret[1] < y1: ax, ay = (caret[0] - x0) * wide, (caret[1] - y0) * high; draw.rectangle([ax, ay, ax + max(1, wide // 6), ay + high - 1], fill=ink)
  made.info["cell"] = wide, high
  return made

def kept(grids, area):
  """The rows of an area that say something in one of these screens: of empty rows that stand together one stays."""
  bare = [all(not "".join(c[0] for c in rows[y]).strip() for rows in grids) for y in range(area[3])]
  return [y for y in range(area[1], area[3]) if not (bare[y] and y > area[1] and bare[y - 1])]

def view(rows, light=False, size=15, area=None, caret=None, pointer=None, keep=None):
  """An image of an area with no empty stretch, and with the pointer where a person has it, as (column, row, whether it is down) from 0."""
  area = area or (0, 0, len(rows[0]), len(rows))
  keep = keep or kept([rows], area)
  there = lambda y: sum(k < y for k in keep)
  own = area[0], 0, area[2], len(keep)
  made = image([rows[y] for y in keep], light, size, own, caret and caret[1] in keep and (caret[0], there(caret[1])) or None)
  if pointer and area[0] <= pointer[0] < area[2]: pointed(made, (pointer[0], there(pointer[1])), own, pointer[2])
  return made

FULL, EDGE = 9, 1568  # the pixels of the width of a cell in which each detail shows, and the longest side that no reader scales down
small = False  # whether one overview is asked for, in place of images at full size

def em(least=10): return least if small else 15
def saved(made, out):
  """Keep an image, and say its path and what it costs a model to look at it: a token for each 28 pixels square, 4,784 at most. One in which details are lost says so."""
  made.save(out)
  cell = made.info.get("cell", (FULL, 0))[0] * min(1, EDGE / max(made.size))
  return f"{out} ({made.width}x{made.height}, about {min(4784, -(-made.width // 28) * -(-made.height // 28)):,} tokens" + (f", OVERVIEW: a cell has {cell:.0f} of {FULL} pixels where a side is held to {EDGE:,}" if cell < FULL - 0.5 else "") + ")"

def pages(tiles, out, groups=None):
  """These images on as few pages as hold them at full size, or on one overview. groups keeps some together, as one thing in two programs. It gives a line for each page, with what is on it."""
  groups = groups or [[tile] for tile in tiles]
  if small: return ["LOOK " + saved(sheet([], rows=groups) if tiles is None else sheet(tiles, 2200), out)]
  made, page = [], []
  for group in groups:
    if page and max(sheet(page + group, EDGE).size) > EDGE: made.append(page); page = []
    for tile in group:
      if page and max(sheet([*page, tile], EDGE).size) > EDGE: made.append(page); page = []
      page.append(tile)
  made.append(page)
  names = [out if n == 0 else re.sub(r"(\.\w+)$", rf"-{n + 1}\1", str(out)) for n in range(len(made))]
  return [f"LOOK {saved(sheet(page, EDGE), name)}" + f": {'; '.join(tile.info.get('title', '')[:40] for tile in page)[:200]}" * (len(made) > 1) for page, name in zip(made, names)]

def words(draw, at, text, ink, size=13):
  """A text of our own on an image, as a caption."""
  x, y = at
  face = faces()[0][0]
  wide = round(face.get_advance(face.get_char_index("M"), freetype.FT_LOAD_NO_SCALE) * size / face.units_per_EM)
  for n, sign in enumerate(text):
    if (font := has(sign)) is not None and (one := glyph(font, 0, faces()[font][0].get_char_index(ord(sign)), size)) and one[1] is not None: draw._image.paste(ink, (x + n * wide + one[1], y + size - one[2]), one[0])

def captioned(tile, text, tone=(255, 190, 90)):
  """An image under a line of text."""
  made = Image.new("RGB", (tile.width, tile.height + 20), (60, 60, 66))
  made.paste(tile, (0, 20)); words(ImageDraw.Draw(made), (6, 2), text[:tile.width // 8], tone)
  made.info.update(tile.info, title=text)
  return made

def sheet(tiles, most=1800, rows=None):
  """Images side by side, in as many rows as they need: no wider than most. rows gives them by rows of its own."""
  gap = 6
  if not rows:
    rows = [[]]
    for one in tiles:
      if rows[-1] and sum(t.width + gap for t in rows[-1]) + one.width > most: rows.append([])
      rows[-1].append(one)
  made = Image.new("RGB", (max(sum(t.width + gap for t in row) - gap for row in rows), sum(max(t.height for t in row) + gap for row in rows) - gap), (90, 90, 96))
  y = 0
  for row in rows:
    x = 0
    for one in row: made.paste(one, (x, y)); x += one.width + gap
    y += max(t.height for t in row) + gap
  made.info["cell"] = min((t.info["cell"] for row in rows for t in row if "cell" in t.info), default=(FULL, 0))
  return made

def parts(a, b):
  """Where two screens of one size differ, as areas: cells that change within two columns and one row of each other are one."""
  found = []
  for y, (old, new) in enumerate(zip(a, b)):
    row = []
    for x in [x for x, (one, two) in enumerate(zip(old, new)) if one != two] if old != new else ():
      if row and x - row[-1][2] <= 2: row[-1][2] = x + 1
      else: row.append([x, y, x + 1, y + 1])
    for x0, _, x1, _ in row:
      near = [one for one in found if one[3] >= y and one[0] <= x1 + 2 and one[2] >= x0 - 2]
      for one in near: found.remove(one); x0, x1 = min(x0, one[0]), max(x1, one[2])
      found.append([x0, min([y, *(one[1] for one in near)]), x1, y + 1])
  return found

def around(areas, wide, high, least=(48, 10), air=(4, 2)):
  """One area that holds all of these with some air, and no less than a part that a person can read."""
  if not areas: return 0, 0, wide, high
  x0, y0, x1, y1 = min(a[0] for a in areas) - air[0], min(a[1] for a in areas) - air[1], max(a[2] for a in areas) + air[0], max(a[3] for a in areas) + air[1]
  dx, dy = max(0, least[0] - (x1 - x0)), max(0, least[1] - (y1 - y0))
  x0, y0 = max(0, min(x0 - dx // 2, wide - least[0])), max(0, min(y0 - dy // 2, high - least[1]))
  return x0, y0, min(wide, max(x1, x0 + least[0])), min(high, max(y1, y0 + least[1]))

def boxed(tile, areas, area, tone=(255, 60, 200)):
  """An image of an area with a frame around each of these parts."""
  wide, high = tile.info["cell"]
  draw = ImageDraw.Draw(tile)
  for x0, y0, x1, y1 in areas: draw.rectangle([(x0 - area[0]) * wide - 2, (y0 - area[1]) * high - 1, (x1 - area[0]) * wide + 1, (y1 - area[1]) * high], outline=tone)
  return tile

def pointed(tile, at, area, down=False):
  """An image of an area with the pointer on it, filled while its button is down."""
  wide, high = tile.info["cell"]
  x, y = (at[0] - area[0]) * wide + wide // 2, (at[1] - area[1]) * high + high // 2
  s = high * 0.9
  shape = [(x + a * s, y + b * s) for a, b in ((0, 0), (0, 1), (0.24, 0.78), (0.42, 1.15), (0.58, 1.07), (0.41, 0.72), (0.74, 0.7))]
  ImageDraw.Draw(tile).polygon(shape, fill=(255, 60, 200) if down else (255, 255, 255), outline=(0, 0, 0))
  return tile

def control():
  """Each kind of sign leaves its own ink where a terminal has it, and each planted fault is seen."""
  def drawn(text, bytes_=""):
    screen = pyte.Screen(12, 1); pyte.Stream(screen).feed(bytes_ + text)
    return image(look(screen), size=30)
  def inked(tile, x0, y0, x1, y1):
    part = tile.crop((x0, y0, x1, y1)).convert("RGB"); return sum(n for n, c in part.getcolors(1 << 20) if c != rgb(PAPER[False])) / max(1, part.width * part.height)
  wide, high = drawn("").info["cell"]
  mx, my = (wide - 1) // 2, (high - 1) // 2
  two = Image.new("RGB", (2 * wide, high), (0, 0, 255)); two.paste((255, 0, 0), (0, 0, wide, high)); two.save(red := io.BytesIO(), "PNG"); red = red.getvalue()
  laws = {
    "two halves of a box meet": lambda: inked(drawn("──"), 0, my, 2 * wide, my + 1) == 1,
    "a frame closes at its corner": lambda: inked(drawn("╭─"), wide - 1, my, wide + 1, my + 1) == 1 and inked(drawn("╭"), mx, high - 1, mx + 1, high) == 1,
    "a half block fills its half": lambda: inked(drawn("▄"), 0, round(high / 2), wide, high) == 1 and inked(drawn("▄"), 0, 0, wide, round(high / 2)) == 0,
    "a wide sign takes two cells": lambda: inked(drawn("日"), wide + 2, 0, 2 * wide, high) > 0.05,
    "bold is heavier": lambda: inked(drawn("nnn", "\x1b[1m"), 0, 0, 3 * wide, high) > 1.05 * inked(drawn("nnn"), 0, 0, 3 * wide, high),
    "a color of 24 bits is that color": lambda: drawn("█", "\x1b[38;2;10;200;30m").getpixel((3, 3)) == (10, 200, 30),
    "a faint text is fainter": lambda: max(drawn("█", "\x1b[2m").getpixel((3, 3))) < max(drawn("█").getpixel((3, 3))),
    "an underline stands under the text": lambda: inked(drawn("   ", "\x1b[4m"), 0, 0, 3 * wide, high) > 0,
    "an image fills its place": lambda: images.update({7: (2, 1, red, 1)}) or [drawn("".join(PLACE + "\u0305" + one for one in "\u0305\u030d") + "x", "\x1b[38;2;0;0;7m").getpixel((x, high // 2)) for x in (1, 2 * wide - 2)] == [(255, 0, 0), (0, 0, 255)],
    "each sign of the window is in the fonts of terminals": lambda: not strange(),
    "a difference is found": lambda: (lambda a, b: parts(look(a), look(b)) == [[3, 0, 4, 1]])(*[(lambda s, t: (pyte.Stream(s).feed(t), s)[1])(pyte.Screen(12, 1), t) for t in ("abcdef", "abcXef")]),
  }
  plants = {"two halves of a box meet": ("strokes", lambda s: ("part", [], 1)), "a frame closes at its corner": ("strokes", lambda s: ("part", [], 1)), "a half block fills its half": ("strokes", lambda s: ("part", [], 1)), "a wide sign takes two cells": ("has", lambda s: 0),
    "bold is heavier": ("shaped", lambda t, f, w, was=shaped: was(t, f, 0)), "a color of 24 bits is that color": ("rgb", lambda n: (1, 1, 1)), "a faint text is fainter": ("mixed", lambda a, b, s: b), "an underline stands under the text": ("look", lambda s: [tuple(c[:6] + (False,) + c[7:] for c in row) for row in LOOK(s)]), "an image fills its place": ("turns", lambda: dict.fromkeys("\u0305\u030d", 0)), "each sign of the window is in the fonts of terminals": ("sources", lambda: {"planted.py": 'a = "⇄"'}), "a difference is found": ("parts", lambda a, b: [])}
  bad = [name for name, law in laws.items() if not law()] + strange()
  for name, (what, how) in plants.items():
    was, globals()[what] = globals()[what], how
    glyphs, globals()["glyph"] = glyph, (lambda f, w, c, s, was=glyph: was(f, 0, c, s)) if name == "bold is heavier" else glyph
    if laws[name](): bad.append(f"NOT SEEN: {name}")
    globals()[what], globals()["glyph"] = was, glyphs
  print("\n".join(f"FAULT {b}" for b in bad) or f"{len(laws)} laws hold, and each planted fault is seen. The font is {faces()[0][0].family_name.decode()}")
  return bool(bad)
LOOK = look

def kept_screens(folder):
  """Draw each screen that a scene kept in a folder."""
  those = sorted(glob.glob(f"{glob.escape(folder)}/*.json"))
  for path in those:
    rows = json.load(open(path)); screen = pyte.Screen(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
      for x, (data, fg, bg, bold, reverse) in enumerate(row): screen.buffer[y][x] = screen.default_char._replace(data=data, fg=fg, bg=bg, bold=bold, reverse=reverse)
    image(look(screen)).save(path[:-5] + ".png"); print(path[:-5] + ".png")
  return not those and f"no scene kept a screen in {folder}"

if __name__ == "__main__": sys.exit(control() if sys.argv[1:] == ["--control"] else kept_screens(sys.argv[1]) if os.path.isdir(" ".join(sys.argv[1:])) else __doc__)
