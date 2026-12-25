"""What a command colored keeps its parts when a person opens it: each color of a terminal becomes the nearest ink of furb, which can be read on each paper."""
import colorsys

HUES = "faint", "rose", "string", "number", "call", "keyword", "call", ""  # for black, red, green, yellow, blue, magenta, cyan and white
AROUND = "rose", "number", "string", "call", "call", "keyword"  # around the circle of the hues, from red on
SIGNS = re.compile(r"\x1b\[([\d;:]*)m")
MOST = 200_000, 500  # of a long text its last signs, and of these the last lines: the page shows no more


def near(r, g, b):
  """The ink that is nearest to a color of a program. A grey says how much it matters."""
  if max(r, g, b) - min(r, g, b) < 40: return "faint" if max(r, g, b) < 120 else "dim" if max(r, g, b) < 200 else ""
  return AROUND[round(colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)[0] * 6) % 6]


def numbered(n):
  """One of the 256 colors of a terminal: 16 with a name, a cube with six steps on each side, and greys."""
  if n < 16: return HUES[n % 8]
  if n > 231: return near(*[8 + 10 * (n - 232)] * 3)
  return near(*((0, 95, 135, 175, 215, 255)[(n - 16) // k % 6] for k in (36, 6, 1)))


def turned(hue, bold, codes):
  """The look after one sign of a program. Grounds, lines and all else are left out."""
  while codes:
    match codes.pop(0):
      case 0: hue, bold = "dim", False
      case 1: hue, bold = "" if hue == "dim" else hue, True
      case 2: hue = "faint"
      case 22: hue, bold = "dim" if hue in ("", "faint") else hue, False
      case 39: hue = "" if bold else "dim"
      case 90: hue = "faint"
      case c if 30 <= c <= 37 or 91 <= c <= 97: hue = HUES[c % 10]
      case 38 | 48 | 58 as c:
        those = codes[1:4] if codes[:1] == [2] else codes[1:2]
        del codes[:len(those) + 1]
        if c == 38 and those: hue = near(*those) if len(those) == 3 else numbered(those[0])
  return hue, bold


@lasting
def colored(a):
  """Each line that the program colored, by its plain words, as the pieces that show."""
  flow = live.get((a.agent, a.name))
  raw = (str(a.value[1]) if a.value else flow.text if flow else "")[-MOST[0]:]
  made, look = {}, ("dim", False)
  if "\x1b[" not in raw: return made
  for line in raw.rstrip().split("\n")[-MOST[1]:]:
    line, row, at = line.rstrip("\r").rpartition("\r")[2], [], 0
    def put(to):
      if said := plain(line[at:to]): row.append([said, " ".join(filter(None, (look[0], "bold" * look[1])))])
    for m in SIGNS.finditer(line): put(m.start()); look, at = turned(*look, [int(x or 0) for x in re.split("[;:]", m[1])]), m.end()
    put(len(line))
    if any(style != "dim" for _, style in row): made["".join(said for said, _ in row).rstrip()] = row
  return made


@widget("tinted")
def tinted(a, rows):
  """These rows of what a command wrote as pieces, or None when it colored none of them."""
  if not (known := colored(a)) or not any(r.rstrip() in known for r in rows): return None
  made = []
  for r in rows: made += [["\n", "dim"]] * bool(made) + (known.get(r.rstrip()) or [[r, "dim"]])
  return made
