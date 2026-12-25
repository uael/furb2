"""The logo of each project as an image of one row, for the sign before its name. It only reads. It runs on the python3 of the machine, 3.9 on macOS."""
import base64, concurrent.futures, hashlib, itertools, os, pathlib, re, shutil, struct, subprocess, tempfile, zlib

FOLDERS = ".furb", ".", "assets", "docs", "public"  # looked at in any case, and behind them what git holds deeper
NAMES = "logo", "icon", "appicon", "ic_launcher-playstore", "apple-touch-icon", "apple-icon", "logomark", "mark", "favicon"
KINDS = ".png", ".svg", ".ico", ".jpg", ".jpeg", ".webp", ".icns"
OTHERS = re.compile(r"(^|/)(\.(?!github/)|tests?/|fixtures?/|vendor/|third[-_]party/|node_modules/|examples?/|skills/|plugins/)", re.I)  # what stands there is the logo of something else
WIDE, PART = 72, 56  # pixels of the image and of the logo in it: what is left at its right parts it from the name
LARGE = 8 << 20

def ranked(name):
  """How likely a file is the logo by its name, the lowest first, or None."""
  stem, kind = os.path.splitext(name.lower())
  stem = re.sub(r"-\d+x\d+$", "", stem).replace("app-icon", "appicon").replace("logo-mark", "logomark")
  return NAMES.index(stem) * len(KINDS) + KINDS.index(kind) if stem in NAMES and kind in KINDS else None

def found(folder):
  """The files that can be its logo, the likeliest first. `.furb/logo.png` is one that somebody put there for this."""
  for where in FOLDERS:
    try: here = [one.path for one in os.scandir(os.path.join(folder, where)) if ranked(one.name) is not None and one.is_file() and 0 < one.stat().st_size < LARGE]
    except OSError: continue
    yield from sorted(here, key=lambda path: ranked(os.path.basename(path)))
  try: names = subprocess.run(["git", "ls-files", "-z"], cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5).stdout.decode(errors="replace").split("\0")
  except (OSError, subprocess.SubprocessError): return
  deep = [name for name in names if ranked(name.rpartition("/")[2]) is not None and 1 < name.count("/") < 6 and not OTHERS.search(name)]
  yield from (os.path.join(folder, name) for name in sorted(deep, key=lambda name: (name.count("/"), ranked(name.rpartition("/")[2]), name)))

def chunk(kind, data): return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
def png(rows, wide): return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, len(rows), 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(row) for row in rows), 9)) + chunk(b"IEND", b"")

def pixels(data):
  """The rows of a PNG, four bytes a pixel, or None for a kind that is not read here."""
  if data[:8] != b"\x89PNG\r\n\x1a\n": return None
  wide, high, depth, kind, _, _, woven = struct.unpack(">IIBBBBB", data[16:29])
  if depth != 8 or woven or kind not in (0, 2, 3, 4, 6) or wide * high > 1 << 18: return None
  at, parts, colors, clear = 8, [], b"", b""
  while at < len(data):
    long, name = struct.unpack(">I4s", data[at:at + 8]); body = data[at + 8:at + 8 + long]; at += long + 12
    if name == b"IDAT": parts.append(body)
    elif name == b"PLTE": colors = body
    elif name == b"tRNS": clear = body
  each, raw, before, rows = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[kind], zlib.decompress(b"".join(parts)), None, []
  before = bytearray(wide * each)
  for y in range(high):
    how, row = raw[y * (wide * each + 1)], bytearray(raw[y * (wide * each + 1) + 1:(y + 1) * (wide * each + 1)])
    for x in range(len(row)) if how else ():
      a, b, c = row[x - each] if x >= each else 0, before[x], before[x - each] if x >= each else 0
      p = a + b - c
      row[x] = row[x] + (a if how == 1 else b if how == 2 else (a + b) // 2 if how == 3 else a if abs(p - a) <= abs(p - b) and abs(p - a) <= abs(p - c) else b if abs(p - b) <= abs(p - c) else c) & 255
    before = row
    if kind == 6: rows.append(row); continue
    made = bytearray()
    for x in range(0, len(row), each):
      one = row[x]
      made += row[x:x + 3] + b"\xff" if kind == 2 else colors[3 * one:3 * one + 3] + (clear[one:one + 1] or b"\xff") if kind == 3 else bytes((one, one, one, row[x + 1] if kind == 4 else 255))
    rows.append(made)
  return rows

def small(rows):
  """At most PART on each side: each pixel is the mean of those in its place."""
  high, wide = len(rows), len(rows[0]) // 4
  part = min(1, PART / max(high, wide))
  if part == 1: return rows
  made = []
  for y in range(max(1, round(high * part))):
    own = rows[int(y / part):max(int(y / part) + 1, min(high, int((y + 1) / part)))]
    line = bytearray()
    for x in range(max(1, round(wide * part))):
      those = [row[at:at + 4] for row in own for at in range(4 * int(x / part), 4 * max(int(x / part) + 1, min(wide, int((x + 1) / part))), 4)]
      seen = sum(one[3] for one in those)
      line += bytes([*(sum(one[n] * one[3] for one in those) // max(seen, 1) for n in range(3)), seen // max(len(those), 1)])
    made.append(line)
  return made

def lighter(path):
  """The file as a small PNG, by what the machine has for that, or as it stands."""
  with tempfile.TemporaryDirectory() as folder:
    to = os.path.join(folder, "logo.png")
    tools = {"sips": ["-s", "format", "png", "-Z", str(2 * PART), path, "--out", to], "rsvg-convert": ["-a", "-w", str(2 * PART), "-h", str(2 * PART), "-o", to, path], "magick": ["-background", "none", path + "[0]", "-resize", f"{2 * PART}x{2 * PART}", "PNG32:" + to], "convert": ["-background", "none", path + "[0]", "-resize", f"{2 * PART}x{2 * PART}", "PNG32:" + to]}
    for name, words in tools.items():
      if not shutil.which(name) or name == "rsvg-convert" and not path.lower().endswith(".svg"): continue
      try: subprocess.run([name, *words], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
      except (OSError, subprocess.SubprocessError): continue
      if os.path.exists(to): return pathlib.Path(to).read_bytes()
  return pathlib.Path(path).read_bytes()

def laid(rows):
  """The logo at the left of a clear square, in the middle of its height. A dark one on no ground of its own would not be seen, so it gets a light one."""
  high, wide = len(rows), len(rows[0]) // 4
  seen = [(sum(row[x:x + 3]) / 3, row[x + 3]) for row in rows for x in range(0, len(row), 4)]
  much = sum(a for _, a in seen)
  if not much: return None
  if much < 230 * len(seen) and sum(light * a for light, a in seen) / much < 80:
    rows = [bytearray(b"".join(bytes([*((c * row[x + 3] + 236 * (255 - row[x + 3])) // 255 for c in row[x:x + 3]), 255]) for x in range(0, len(row), 4))) for row in rows]
  above, left = (WIDE - high) // 2, (PART - wide) // 2
  blank = bytearray(4 * WIDE)
  return [blank] * above + [bytearray(4 * left) + row + bytearray(4 * (WIDE - wide - left)) for row in rows] + [blank] * (WIDE - high - above)

def logo(folder):
  """[a name of six digits, the PNG in base64] or None. One that is far from square would be a line, so the next is taken."""
  for path in itertools.islice(found(folder), 6):
    try: rows = pixels(lighter(path))
    except (OSError, ValueError, IndexError, struct.error, zlib.error): continue
    if not rows or not 0.6 < len(rows) / (len(rows[0]) / 4) < 1.7 or not (made := laid(small(rows))): continue
    data = png(made, WIDE)
    return [hashlib.sha256(data).hexdigest()[:6], base64.b64encode(data).decode()]

def logos(folders):
  with concurrent.futures.ThreadPoolExecutor(8) as many: return {folder: one for folder, one in zip(folders, many.map(logo, folders)) if one}
