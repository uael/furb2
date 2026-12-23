"""motion: what moves in the window, judged on each frame that the program drew. window.py plays these scenarios beside its own.

Between two good images a block can jump, a line can flash and a key can wait. So a `Film` keeps each frame whole, with its time and with each key before it, and three laws count:

  jump   rows of text that change their place, where the scenario lets none move that way
  flash  cells that change and come back within 0.3 s with no key between
  late   the time from a key, a turn of the wheel, a move of the pointer or a new size to the frame that shows it

A fault planted for each scenario names the law that must see it."""
# /// script
# [tool.furb]
# ///
import collections, os, random, re, time

END = b"\x1b[?2026l"
SPIN = set("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏")  # what shows that work goes on is made to change
BACK = 0.3  # seconds within which a cell that comes back was a flash
CELLS = 12  # the fewest cells of a flash: a word that goes to the next row as the text grows is shorter
LATE = 0.05  # seconds from an input to its frame, three frames of a display
Frame = collections.namedtuple("Frame", "at size rows texts")

class Film:
  """Each frame that a window draws from now on. The screen changes only with a whole frame, as in a terminal that knows synchronized updates."""
  def __init__(self, w):
    self.w, self.left, self.frames, self.keys, self.loose = w, b"", [], [], 0
    w.film = self
    self.keep()
  def keep(self):
    screen = self.w.screen
    last = self.frames[-1] if self.frames and self.frames[-1].size == (screen.columns, screen.lines) else None
    rows = [last.rows[y] if last and y not in screen.dirty else tuple((c.data, c.fg, c.bg, c.bold, c.reverse) for c in (screen.buffer[y][x] for x in range(screen.columns))) for y in range(screen.lines)]
    screen.dirty.clear()
    self.frames.append(Frame(time.monotonic(), (screen.columns, screen.lines), rows, [last.texts[y] if last and last.rows[y] is row else "".join(c[0] for c in row).rstrip() for y, row in enumerate(rows)]))
  def take(self, got):
    self.left += got
    while (end := self.left.find(END)) >= 0:
      one, self.left = self.left[:end + len(END)], self.left[end + len(END):]
      self.loose += one.count(b"\x1b[2J")  # a screen that is emptied shows nothing until all of it is drawn again
      self.w.stream.feed(re.sub(rb"\x1b\[[<>=?][\d;]*[a-zA-Z]", b"", one))
      self.keep()
  def key(self, text): self.keys.append((time.monotonic(), text))
  def cut(self):
    """What was filmed until now, and a new film from here on."""
    self.frames, self.keys, frames, keys = self.frames[-1:], [], self.frames, self.keys
    return frames, keys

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

def flashes(frames, keys):
  """The cells that changed and came back with no key between, as (seconds, how many cells, the row where most of them stand)."""
  made, was = [], {}  # a cell to its value before the last change, and when that was
  for a, b in zip(frames, frames[1:]):
    if a.size != b.size: was.clear(); continue
    if any("writes a program" in text for text in a.texts) and not any("writes a program" in text for text in b.texts): was.clear()  # its last line stood for a moment, and what it does now stands in its place
    if moved := [y for text in sum(moves(a, b).values(), []) for y in (a.texts.index(text), b.texts.index(text))]:  # rows that scroll pass other rows by, which is no flash
      was = {at: had for at, had in was.items() if at[0] > max(moved) + 3}
    back = collections.Counter()
    for y, (old, new) in enumerate(zip(a.rows, b.rows)):
      if old is new or old == new: continue
      for x, (one, two) in enumerate(zip(old, new)):
        if one == two or one[0] in SPIN or two[0] in SPIN: continue
        before, at = was.get((y, x), (None, 0))
        if before == two and b.at - at < BACK and not any(at <= t <= b.at for t, _ in keys): back[y] += 1
        if not moved or y > max(moved) + 3: was[y, x] = one, b.at
    if back.total() >= CELLS: made.append((round(b.at - frames[0].at, 2), back.total(), b.texts[back.most_common(1)[0][0]].strip()[:40]))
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
  w.until("● script"); w.type("go\r"); w.until("Part 3 of"); w.rest(1)
  film = Film(w)
  w.type("tell me what is there\r")
  typed, n = [], 0
  end = time.monotonic() + 60
  while "Part 8 of the answer" not in w.text() or w.film.frames[-1].at > time.monotonic() - 0.6:
    assert time.monotonic() < end, w.text()
    w.rest(0.15)
    if n < 40: n += 1; typed.append((time.monotonic(), lambda f, n=n: any(line.startswith("  ▎ " + "z" * n) for line in f.texts))); w.type("z")
  frames, keys = film.cut()
  raw = [f.at - frames[0].at for f in frames if any("say(" in line for line in f.texts)]
  judged(w, "streams", free, frames, keys, waits(frames, typed), may=lambda down: down < 0,
    also=[f"late: for {raw[-1] - raw[0]:.1f} s an answer stood as the source of its program, and not as what it says"] if raw else [])

def resizes(w, free):
  """A new size shows in one step: what it drew first is what stands when all rests."""
  w.until("● script"); w.type("go\r"); w.until("All is said"); w.fill(6); w.until("5.* of many"); w.type("a draft"); w.rest(1.2)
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
  w.until("● script"); w.type("go\r"); w.until("Part 99 of"); w.rest(1)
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
  w.until("● script"); w.type("go\r"); w.until("All is said"); w.rest(1)
  film, moved = Film(w), []
  x, y = w.find("Ran 1 command")
  rest = tuple(c[2] for c in film.frames[-1].rows[y - 1])
  for n in range(20):
    lit = n % 2 == 0
    moved.append((time.monotonic(), lambda f, lit=lit: (tuple(c[2] for c in f.rows[y - 1]) != rest) == lit))
    w.point(x + n % 5, y if lit else 1); w.rest(0.12)
  w.point(x, y); w.rest(1.2)  # a rest shows a tip
  frames, keys = film.cut()
  judged(w, "hovers", free, frames, keys, waits(frames, moved))

SCENARIOS = {"streams": streams, "resizes": resizes, "wheels": wheels, "hovers": hovers}
WORDS = {"streams": STREAM, "wheels": f"say({parts(99)!r})", "resizes": 'got = await bash("echo one; echo two")\nsay("All is said, in a line that is long enough to take two rows once the window is narrow, as most lines of an answer do.")',
  "hovers": 'got = await bash("echo one; echo two")\nsay("All is said.")'}
# Each fault as a kit, and the law that must see it.
PLANTS = {
  "streams": ("jump", '@wrap("program")\ndef gone(node, i):\n  if i.call.end and me.now - i.call.end < 0.1: again(0.1); return None\n  return node\n'),  # a program that was written leaves before it runs
  "resizes": ("jump", 'seen = []\n@wrap("input")\ndef twice(box):\n  if not seen or seen[-1][0] != me.width: seen.append((me.width, me.now))\n  if me.now - seen[-1][1] < 0.15: again(0.05); return column(text("one row too many"), box)\n  return box\n'),
  "wheels": ("late", 'were = []\n@wrap("room")\ndef old(room):\n  were.append((me.now, room)); again(0.02)\n  while len(were) > 1 and were[1][0] <= me.now - 0.15: were.pop(0)\n  return were[0][1]\n'),
  "hovers": ("flash", '@wrap("foot")\ndef blinks(foot): again(0.05); return foot if int(me.now * 10) % 2 else text("")\n'),
}
