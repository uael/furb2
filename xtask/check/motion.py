"""motion: what moves in the window, judged on each frame that the program drew. window.py plays these scenarios beside its own.

Between two good images a block can jump, a line can flash and a key can wait. So a `Film` keeps each frame whole, with its time and with each key before it, and three laws count:

  jump   rows of text that change their place, where the scenario lets none move that way
  flash  cells that change and come back within 0.3 s with no key between
  late   the time from a key, a turn of the wheel, a move of the pointer or a new size to the frame that shows it

A fault planted for each scenario names the law that must see it."""
# /// script
# dependencies = ["pyte"]
# [tool.furb]
# ///
import collections, os, random, re, time
import pyte

END = b"\x1b[?2026l"
SPIN = set("⣇⡏⠟⠻⢹⣸⣴⣦⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏")  # what shows that work goes on is made to change
BACK = 0.3  # seconds within which a cell that comes back was a flash
NEAR = 4  # rows below the last one that went up: a message that gets its time as the page goes up is no longer the same text, and its lower edge stands four rows below what is
CELLS = 12  # the fewest cells of a flash: a word that goes to the next row as the text grows is shorter
LATE = 0.05  # seconds from an input to its frame, three frames of a display
Frame = collections.namedtuple("Frame", "at size rows texts caret")
pyte.graphics.TEXT[2] = "+blink"  # pyte knows no faint text, and nothing here blinks

def look(screen, y):
  """The cells of a row: sign, ink, paper, bold, reverse, italic, underlined, struck, faint. The second half of a wide sign is empty."""
  row = screen.buffer[y]
  return tuple((c.data, c.fg, c.bg, c.bold, c.reverse, c.italics, c.underscore, c.strikethrough, c.blink) for c in (row[x] for x in range(screen.columns)))
OTHER = re.compile(rb"\x1b\[(?!\?25[hl])[<>=?][\d;:]*[ $]?[a-zA-Z]|\x1b\[[\d;:]*[tu]|\x1b[P_^X][^\x1b]*(?:\x1b\\|\x07)|\x1b\[[\d;]*[ '$\"][a-zA-Z]")
def clean(got):
  """The bytes of a program without what pyte would draw as text: modes, keys, images, and lines that are curled or have a color of their own."""
  got = re.sub(rb"(\x1b\[[\d;:]*?)4:\d", rb"\g<1>4", OTHER.sub(b"", got))
  return re.sub(rb";?58(?:;2;\d+;\d+;\d+|:2:\d*:\d+:\d+:\d+|[;:]5[;:]\d+)(?=[;m])", b"", got)

def boxes(rows):
  """Each box with a colored bar on a screen of cells: its first and its last row, the column of the bar, and where the box ends."""
  signs, got = ["".join((c[0] or " ")[0] for c in row) for row in rows], []
  for y, line in enumerate(signs):
    x = line.find("▕")
    if x < 0 or line[:x].strip() or x + 1 >= len(line): continue
    if got and got[-1][1] == y - 1 and got[-1][2] == x: got[-1][1] = y; continue
    ground = rows[y][x + 1][2]
    got.append([y, y, x, next((k for k in range(x + 1, len(line)) if rows[y][k][2] != ground), len(line))])
  return got

class Screen(pyte.Screen):
  """One that moves a part of its page, as Rex does: the rows between its margins, and of them the columns that `CSI s` names."""
  sides = None
  def set_margins(self, *x, **o): super().set_margins(*x, **o); self.sides = None
  def between(self, left=1, right=0, *_): self.sides = max(left, 1) - 1, right or self.columns
  def rolls_up(self, many=1, *_): self.rolls(many or 1)
  def rolls_down(self, many=1, *_): self.rolls(-(many or 1))
  def rolls(self, by):
    (top, bottom), (left, right) = self.margins or (0, self.lines - 1), self.sides or (0, self.columns)
    was = {y: [self.buffer[y][x] for x in range(left, right)] for y in range(top, bottom + 1)}
    for y in was: self.buffer[y].update(zip(range(left, right), was.get(y + by) or [self.cursor.attrs._replace(data=" ")] * (right - left)))
    self.dirty.update(was)
class Stream(pyte.ByteStream):
  csi = {**pyte.ByteStream.csi, "S": "rolls_up", "T": "rolls_down", "s": "between"}; events = pyte.ByteStream.events | {"rolls_up", "rolls_down", "between"}

class Film:
  """Each frame that a window draws from now on. The screen changes only with a whole frame, as in a terminal that knows synchronized updates."""
  def __init__(self, w):
    self.w, self.left, self.frames, self.keys, self.loose, self.whole = w, b"", [], [], 0, False
    w.film = self
    self.keep()
  def keep(self):
    """The text of a row leaves out the bar beside the room, whose place changes while the row stays the same."""
    screen = self.w.screen
    last = self.frames[-1] if self.frames and self.frames[-1].size == (screen.columns, screen.lines) else None
    rows = [last.rows[y] if last and y not in screen.dirty else look(screen, y) for y in range(screen.lines)]
    screen.dirty.clear()
    caret = None if screen.cursor.hidden else (screen.cursor.x, screen.cursor.y)
    self.frames.append(Frame(time.monotonic(), (screen.columns, screen.lines), rows, [last.texts[y] if last and last.rows[y] is row else "".join(c[0] for c in row).rstrip(" ▐") for y, row in enumerate(rows)], caret))
  def take(self, got):
    if not self.whole and b"\x1b[?2026h" not in got:  # a program that does not say where a frame ends: each read is one
      self.loose += got.count(b"\x1b[2J"); self.w.stream.feed(clean(got)); return self.keep()
    self.whole, self.left = True, self.left + got
    while (end := self.left.find(END)) >= 0:
      one, self.left = self.left[:end + len(END)], self.left[end + len(END):]
      self.loose += one.count(b"\x1b[2J")  # a screen that is emptied shows nothing until all of it is drawn again
      self.w.stream.feed(clean(one))
      self.keep()
  def key(self, text): self.keys.append((time.monotonic(), text))
  def cut(self):
    """What was filmed until now, and a new film from here on."""
    self.frames, self.keys, frames, keys = self.frames[-1:], [], self.frames, self.keys
    return frames, keys

def pointers(keys):
  """Where the pointer was after each input, as (seconds, column, row, whether a button is down)."""
  made, down = [], False
  for at, text in keys:
    for code, x, y, end in re.findall(r"\x1b\[<(\d+);(\d+);(\d+)([Mm])", text):
      if int(code) & 64 == 0: down = end == "M" and int(code) & 3 != 3
      made.append((at, int(x) - 1, int(y) - 1, down))
  return made

SIGNS = {"\r": "enter", "\t": "tab", "\x1b": "esc", "\x7f": "backspace", " ": "space"}
WAYS = dict(A="up", B="down", C="right", D="left", H="home", F="end", Z="shift+tab", P="f1", Q="f2", R="f3", S="f4") | {"2~": "insert"}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../crates/furb-tui/src/term.rs")) as file: WAYS |= {f"{n}~": name for n, name in re.findall(r"\(b'~', (\d+), \"(\w+)\"\)", file.read())}  # as the window reads them: a list of our own knew no f7
def said(text):
  """What a person did, from the bytes that his terminal sent for it, or nothing for a key that goes up."""
  made = []
  for m in re.finditer(r"\x1b\[200~(.*?)\x1b\[201~|\x1b\[<(\d+);(\d+);(\d+)([Mm])|\x1b\[(\d*)(?:;(\d+))?(:\d)?([A-Zu~])|(\x1b[\[\]][^\x07\x1bRt]*[\x07\x1bRtn])|([^\x1b]|\x1b)", text, re.S):
    pasted, code, x, y, end, n, mods, up, last, _, sign = m.groups()
    if pasted is not None: made.append(f"paste {pasted[:20]!r}{' …' * (len(pasted) > 20)}")
    elif code:
      code, at = int(code), f"{x},{y}"
      if code & 64: made.append("wheel up" if code & 1 == 0 else "wheel down")
      elif code & 32: made.append(("point " if code & 3 == 3 else "drag ") + at)
      elif end == "M": made.append(("second press " if code & 3 == 2 else "press ") + at)
    elif last and up != ":3":
      n, held = int(n or 1), int(mods or 1) - 1
      name = WAYS.get(last) or WAYS.get(f"{n}~") or SIGNS.get(chr(n), chr(n))
      made.append("".join(word for bit, word in ((4, "ctrl+"), (2, "alt+"), (1, "shift+"), (8, "super+")) if held & bit) + name)
    elif sign: made.append(SIGNS.get(sign) or (f"ctrl+{chr(ord(sign) + 96)}" if sign < " " else sign))
  joined = []
  for one in made:  # letters that came together are one word, and moves of one gesture one move
    if joined and (len(one) == 1 and joined[-1][:1] == "‘" or one == "space" and joined[-1][:1] == "‘"): joined[-1] += " " if one == "space" else one
    elif len(one) == 1: joined.append("‘" + one)
    elif joined and joined[-1].split()[0] == one.split()[0] in ("wheel", "point", "drag"): joined[-1] = one
    else: joined.append(one)
  return ", ".join(one + "’" * (one[:1] == "‘") for one in joined)

def steps(frames, keys):
  """Each frame as (seconds, milliseconds since the one before, cells that changed, rows that moved, what a person did since, milliseconds from that to this frame)."""
  made, left = [], [(at, words) for at, text in keys if (words := said(text))]
  for a, b in zip(frames, frames[1:]):
    did = [one for one in left if one[0] <= b.at]; left = left[len(did):]
    cells = sum(one != two for old, new in zip(a.rows, b.rows) if old is not new for one, two in zip(old, new)) if a.size == b.size else b.size[0] * b.size[1]
    made.append((b.at - frames[0].at, (b.at - a.at) * 1000, cells, sum(map(len, moves(a, b).values())), ", ".join(words for _, words in did), (b.at - did[0][0]) * 1000 if did else None))
  return made

def moves(a, b):
  """Which rows of a frame stand in another place in the next one, as {how far down: [their text]}. A row counts by its text when it stands once in each."""
  if a.size != b.size: return {}
  old, new, made = collections.Counter(a.texts), {}, collections.defaultdict(list)
  for y, text in enumerate(b.texts): new.setdefault(text, []).append(y)
  for y, text in enumerate(a.texts):
    if len(re.findall(r"\w", text)) > 9 and old[text] == 1 and len(new.get(text, ())) == 1 and new[text][0] != y: made[new[text][0] - y].append(text)
  return made

def jumps(frames, may=lambda down: False):
  """The rows that moved in a way that nobody asked for, as (seconds, how far down, how many rows, one of them)."""
  return [(round(b.at - frames[0].at, 2), down, len(rows), rows[0].strip()[:40]) for a, b in zip(frames, frames[1:]) for down, rows in moves(a, b).items() if not may(down)]

def soft(one, two):
  """Whether the ink of a letter goes a small step, as under a light that passes over a word. A flash is a leap."""
  if one[0] != two[0] or one[2:] != two[2:] or not all(re.fullmatch("[0-9a-f]{6}", cell[1]) for cell in (one, two)): return False
  return max(abs(int(one[1][i:i + 2], 16) - int(two[1][i:i + 2], 16)) for i in (0, 2, 4)) <= 96

def flashes(frames, keys):
  """The cells that changed and came back with no key between, as (seconds, how many cells, the row where most of them stand)."""
  made, was = [], {}  # a cell to each value that it left a moment ago, with when that was
  for a, b in zip(frames, frames[1:]):
    if a.size != b.size: was.clear(); continue
    head = next((y for y, text in enumerate(a.texts) if "Writing code" in text), None)
    if head is not None and "Writing code" not in b.texts[head] and b.texts[head].strip(): was.clear()  # what a program does takes the place of its source, in one frame
    if moved := [y for text in sum(moves(a, b).values(), []) for y in (a.texts.index(text), b.texts.index(text))]:  # rows that scroll pass other rows by, which is no flash
      was = {at: had for at, had in was.items() if at[0] > max(moved) + NEAR}
    back = collections.Counter()
    for y, (old, new) in enumerate(zip(a.rows, b.rows)):
      if old is new or old == new: continue
      for x, (one, two) in enumerate(zip(old, new)):
        if one == two or one[0] in SPIN or two[0] in SPIN or soft(one, two): continue
        left = [(had, at) for had, at in was.get((y, x), ()) if b.at - at < BACK] + [(one, b.at)]
        # one that came back over several others was gone for a moment too, unless a key began it, but a light that goes over a word changes its ink alone
        if any(had == two and (n == len(left) - 2 or any((other[0], other[2]) != (two[0], two[2]) for other, _ in left[n + 1:])) and not any(at - LATE * (n < len(left) - 2) <= t <= b.at for t, _ in keys) for n, (had, at) in enumerate(left[:-1])): back[y] += 1
        if not moved or y > max(moved) + NEAR: was[y, x] = left
    if back.total() >= CELLS: y = back.most_common(1)[0][0]; made.append((round(b.at - frames[0].at, 2), back.total(), (b.texts[y].strip() or f"{a.texts[y].strip()} which was empty before and after")[:80]))
  return made

def waits(frames, inputs):
  """The seconds from each input to the first frame that shows it, where inputs is [(seconds, what a frame must show)]."""
  return [next((f.at - at for f in frames if f.at >= at and shows(f)), 99) for at, shows in inputs]

def judged(w, name, free, frames, keys, took, may=lambda down: False, also=()):
  """Hold the three laws on a film, say what they counted, and tell each one that broke."""
  assert len(frames) > 5, f"{name} proves nothing: it drew {len(frames)} frames"
  jumped, flashed, took = jumps(frames, may), flashes(frames, keys), sorted(took)
  rows, half, most = sum(n for _, _, n, _ in jumped), took[len(took) // 2] * 1000, took[-1] * 1000
  print(f"    {name}: {len(frames)} frames, {rows} rows jump, {sum(n for _, n, _ in flashed)} cells flash, {len(took)} inputs show after {half:.1f} ms at the median and {most:.1f} ms at most")
  broken, free = [*also], free and os.getloadavg()[0] < os.cpu_count()
  most_ = LATE if free else 4 * LATE  # a busy machine is late by itself
  if jumped: broken.append(f"jump: {rows} rows moved where none may, as (seconds, rows down, how many, one of them): {jumped[:6]}")
  if jumped:  # the page before and after the first one, since a time and a row name no cause
    a, b = next((a, b) for a, b in zip(frames, frames[1:]) if any(not may(down) for down in moves(a, b)))
    broken.append("\n".join(["it was", *filter(str.strip, a.texts), "it became", *filter(str.strip, b.texts)]))
  if flashed or w.film.loose: broken.append(f"flash: cells changed and came back, as (seconds, how many, their row): {flashed[:6]}, and the screen was emptied {w.film.loose} times")
  if half >= most_ * 1000 or free and sum(t > 2 * LATE for t in took) > len(took) // 20: broken.append(f"late: {half:.0f} ms at the median, and the slowest {[round(t * 1000) for t in took[-5:]]} ms")
  assert not broken, "\n".join(broken)

SOME = "amber basin cedar delta ember fjord grove harbor island jasper kettle lantern meadow nickel orchard pepper quarry ribbon saddle timber umber valley willow yarrow zephyr anchor bridge candle dagger engine feather garnet hammer indigo jungle".split()
def parts(many, of="answer"):
  """Paragraphs of which no two rows are alike, since rows that repeat look as if they moved."""
  some = random.Random(of)
  return "\n\n".join(f"Part {n} of the {of} tells of " + ", ".join(some.choice(SOME) + " " + some.choice(SOME) for _ in range(12)) + "." for n in range(1, many + 1))
STREAM = f'''say({parts(3, "start")!r})
---
# slowly
# Look at what stands here before the answer
one = await bash("sleep 0.4; echo the first command of the program is done")
# Then look once more
two = await bash("sleep 0.4; echo the second command of the program is done")
print(one, two)
---
# slowly
say(''' + repr(parts(8)) + ")"

def streams(w, free):
  """While an answer streams, text goes up alone, nothing flashes, and what is typed shows at once: from the message through a program that is written and runs to the last word."""
  w.until("to main +script"); w.type("go\r"); w.until("Part 3 of"); w.until("Done"); w.rest(0.5)  # the foot says it a second later
  film = Film(w)
  w.type("tell me what is there\r")
  typed, n = [], 0
  end = time.monotonic() + 60
  while "Part 8 of the answer" not in w.text() or w.film.frames[-1].at > time.monotonic() - 0.6:
    assert time.monotonic() < end, w.text()
    w.rest(0.15)
    if n < 40: n += 1; typed.append((time.monotonic(), lambda f, n=n: any(line.startswith("  ▕ " + "z" * n) for line in f.texts))); w.type("z")
  frames, keys = film.cut()
  raw = [f.at - frames[0].at for f in frames if any("say(" in line for line in f.texts)]
  judged(w, "streams", free, frames, keys, waits(frames, typed), may=lambda down: down < 0,
    also=[f"late: for {raw[-1] - raw[0]:.1f} s an answer stood as the source of its program, and not as what it says"] if raw else [])

def resizes(w, free):
  """A new size shows in one step: what it drew first is what stands when all rests."""
  w.until("to main +script"); w.type("go\r"); w.until("All is said"); w.fill(6); w.until("5.* of many"); w.type("a draft"); w.rest(1.2)
  film, took, all_, keys_ = Film(w), [], [], []
  bare = lambda f: [re.sub(r"\d+(\.\d+)?s\b", "", line) for line in f.texts]
  for wide, high in ((90, 30), (70, 30), (60, 24), (60, 16), (80, 20), (120, 40), (118, 40), (116, 38), (114, 36), (100, 30)):
    at = time.monotonic(); w.resize(wide, high); w.rest(0.7)
    frames, keys = film.cut()
    those = [f for f in frames if f.size == (wide, high) and f.at >= at]
    assert those, f"late: nothing was drawn for {wide} by {high}"
    last = bare(those[-1])
    took += waits(those, [(at, lambda f: bare(f) == last)])
    all_ += those; keys_ += keys
  judged(w, "resizes", free, all_, keys_, took)

def wheels(w, free):
  """The wheel moves the text its own way alone, three rows for a turn, and each turn shows at once. The input and the foot stay."""
  w.until("to main +script"); w.type("go\r"); w.until("Part 99 of"); w.rest(1)
  for code, way in (64, 1), (65, -1):
    film, turns, went, far = Film(w), [], {}, 0
    for n in range(1, 41):
      turns.append((time.monotonic(), lambda f, n=n: went[f.at] >= 3 * n))  # its own three rows, and not those of a turn before it
      w.point(20, 10, code); w.rest(0.03)
    w.rest(0.5)
    frames, keys = film.cut()
    for a, b in zip(frames[:1] + frames, frames):
      if made := moves(a, b): far += way * max(made, key=lambda down: len(made[down]))
      went[b.at] = far
    judged(w, "wheels " + ("up" if way > 0 else "down"), free, frames, keys, waits(frames, turns), may=lambda down: down * way > 0 and down % 3 == 0)

def hovers(w, free):
  """The pointer lights what it is on at once, and moves nothing."""
  w.until("to main +script"); w.type("go\r"); w.until(r"(?m)^ +All is said"); w.until("Ran echo"); w.rest(1)  # the words stand in the program too, while it runs
  film, moved = Film(w), []
  x, y = w.find("Ran echo")
  rest = tuple(c[1] for c in film.frames[-1].rows[y - 1])
  for n in range(20):
    lit = n % 2 == 0
    moved.append((time.monotonic(), lambda f, lit=lit: (tuple(c[1] for c in f.rows[y - 1]) != rest) == lit))
    w.point(x + n % 5, y if lit else 1); w.rest(0.12)
  w.point(x, y); w.rest(1.2)  # a rest shows a tip
  frames, keys = film.cut()
  judged(w, "hovers", free, frames, keys, waits(frames, moved))

SCENARIOS = {"streams": streams, "resizes": resizes, "wheels": wheels, "hovers": hovers}
WORDS = {"streams": STREAM, "wheels": f"say({parts(99)!r})", "resizes": 'got = await bash("echo one; echo two")\nsay("All is said, in a line that is long enough to take two rows once the window is narrow, as most lines of an answer do.")',
  "hovers": 'got = await bash("echo one; echo two")\nsay("All is said.")'}
# Each fault as a kit, and the law that must see it.
PLANTS = {
  "streams": ("jump", '@wrap("top")\ndef grows(top): return column(top, text("one row more")) if running() and int(me.now * 2) % 2 else top\n'),  # a part above the room that comes and goes
  "resizes": ("jump", 'seen = []\n@wrap("top")\ndef twice(top):\n  if not seen or seen[-1][0] != me.width: seen.append((me.width, me.now))\n  if me.now - seen[-1][1] < 0.15: again(0.05); return column(top, text("one row too many"))\n  return top\n'),
  "wheels": ("late", 'were = []\n@wrap("room")\ndef old(room):\n  were.append((me.now, room)); again(0.02)\n  while len(were) > 1 and were[1][0] <= me.now - 0.15: were.pop(0)\n  return were[0][1]\n'),
  "hovers": ("flash", '@wrap("foot")\ndef blinks(foot):\n  again(0.1); n = int(me.now * 10) % 4\n  return text("") if n == 1 else text("something else that stands there for a moment") if n == 2 else foot\n'),
}
