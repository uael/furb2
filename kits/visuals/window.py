"""visuals, in the window: a chart, a table that a person sorts, and buttons, each written by an agent as plain text in its answer. So they read well where nothing draws them."""
import hashlib

own = state("visuals", sorts={})  # the column by which he sorted a table, and whether the largest stands first
bodies = {}  # what stands behind each name on the page, from its last draw
INKS = "call", "number", "keyword", "string"
NUMBER = re.compile(r"([-+−]?)[$€£]?\s?(\d[\d,_]*(?:\.\d+)?|\.\d+)\s?([kKMB]?)(?:%|[A-Za-z/]{0,8})")

def named(body):
  key = hashlib.sha256(body.encode()).hexdigest()[:10]
  bodies[key] = body
  return key

def number(said):
  """What a cell counts, such as `1,204`, `$3.20`, `41 %` or `12k`, or None."""
  m = NUMBER.fullmatch(said.strip())
  return m and float(re.sub("[,_]", "", m[2])) * {"k": 1e3, "K": 1e3, "M": 1e6, "B": 1e9}.get(m[3], 1) * (-1 if m[1] in ("-", "−") and m[1] else 1)

def cells(line):
  """The cells of a row between `|`, or else between tabs, commas or colons, or a word and the number behind it."""
  if "|" in line: return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
  for parts in "\t", r",\s+", r":\s+":
    if len(made := re.split(parts, line.strip())) > 1: return made
  made = line.strip().rsplit(None, 1)
  return made if len(made) == 2 and number(made[1]) is not None else [line.strip()]

def size(said): return len(said) + len(WIDE.findall(said))
def filled_to(said, w): return short(said, w) + " " * (w - size(short(said, w)))
def room_of(wide): return max(12, (wide or READS) if wide and wide < me.width else min(READS, me.width - 2 * edge() - 4))

@functools.lru_cache(100)
def charted(body, wide):
  """Bars for some rows, one for each number in them, and a curve for more. None when no row holds a number."""
  title, head, rows = [], [], []
  for one in filter(None, map(cells, (line for line in body.split("\n") if line.strip(" |:-")))):
    if one[1:] and all(number(c) is not None for c in one[1:]): rows.append(one)
    elif not rows and one[1:]: head = one
    elif not rows: title.append(one[0])
  if not rows: return None
  above = [text((line, "bold")) for line in title]
  if len(rows) > 16 and all(len(one) == 2 for one in rows): return column(*above, *curve(rows, wide))
  most = max(map(len, rows)) - 1
  if most > 1 and head: above.append(text(*[piece for n, name in enumerate(head[1:]) for piece in (icon("swatch", INKS[n % len(INKS)]), (name + "   ", "dim"))]))
  names, says = min(max(size(one[0]) for one in rows), wide // 3), max(size(c) for one in rows for c in one[1:])
  every_ = [number(c) for one in rows for c in one[1:]]
  low, high = min(0, *every_), max(0, *every_)
  free = max(4, min(70, wide - names - says - 4))
  zero = round(-low / ((high - low) or 1) * free)
  made = []
  for one in rows:
    for n, said in enumerate(one[1:]):
      part = abs(number(said)) / ((high - low) or 1) * free
      part = max(1, round(part)) if part else 0
      bar = " " * (zero - part) + "▆" * part if number(said) < 0 else " " * zero + "▆" * part
      made.append(text((bar, INKS[n % len(INKS)]), (f" {said}", ""), lead=(filled_to("" if n else one[0], names) + "  ", "dim"), cut=True))
    if most > 1 and one is not rows[-1]: made.append("")
  return column(*above, *made)

def curve(rows, wide):
  """One number in many rows, as they moved: a column for each, six rows high, and the pointer tells which one it is."""
  key, those = named("\n".join(" | ".join(one) for one in rows)), [number(one[1]) for one in rows]
  top = max(rows, key=lambda one: number(one[1]))[1]
  free = wide - size(top) - 2
  each = max(1, min(2, free // len(those)))
  spans = [(n * len(those) // min(len(those), free), (n + 1) * len(those) // min(len(those), free)) for n in range(min(len(those), free))]  # more rows than columns share one, by their middle
  low, high = min(0, *those), max(0, *those)
  heights_ = [(sum(those[a:b]) / (b - a) - low) / ((high - low) or 1) * 48 for a, b in spans]
  for y in range(5, -1, -1):
    said = top if y == 5 else (f"{low:g}" if y == 0 else "")
    yield text(*[(" ▁▂▃▄▅▆▇█"[max(0, min(8, round(h - 8 * y)))] * each, INKS[0], f"point {key} {a}") for h, (a, _) in zip(heights_, spans)], lead=(said.rjust(size(top)) + "  ", "dim aside"), cut=True)
  first, last, over_ = rows[0][0], rows[-1][0], len(spans) * each
  yield text((first + " " * max(2, over_ - size(first) - size(last)) + last, "dim"), lead=" " * (size(top) + 2), cut=True)

@tip("point")
def _(which):
  key, n = which.split(" ")
  name, _, said = bodies.get(key, "").split("\n")[int(n)].partition(" | ")
  return [(name, ""), (f"  {said}", "dim")]

@widget("fence chart")
def chart(body, wide=0): return charted(body, room_of(wide))

def order_of(rows, at, down):
  """The rows by one column: as numbers when all are, else as words, and an empty cell last."""
  full, empty = [r for r in rows if r[at].strip(" –—-")], [r for r in rows if not r[at].strip(" –—-")]
  counted = all(number(r[at].replace("*", "").replace("`", "")) is not None for r in full)
  return sorted(full, key=lambda r: number(r[at].replace("*", "").replace("`", "")) if counted else r[at].lower(), reverse=down) + empty

@functools.lru_cache(200)
def read_in(body):
  """The head, the rows and the sides of a table."""
  rows = [cells(line) for line in body.split("\n") if line.strip()]
  ends = next(([("middle" if c[0] == ":" else "right") if c[-1:] == ":" else "" for c in r] for r in rows[1:2] if all(re.fullmatch(":?-+:?", c) for c in r)), [])
  rows = [r for r in rows if not all(re.fullmatch(":?-*:?", c) for c in r)]
  most = max(map(len, rows), default=0)
  rows = [r + [""] * (most - len(r)) for r in rows]
  if not any(ends) and rows: ends = ["right" if n and rows[1:] and all(number(r[n]) is not None for r in rows[1:]) else "" for n in range(most)]
  return rows[:1], rows[1:], ends

@functools.lru_cache(200)
def grid(body, picks, by, took):
  key, (head, rows, ends) = named(body), read_in(body)
  if not rows: return None
  names = [[*inline(c), *([icon(" falls" if by[1] else " rises")] if by and by[0] == n else [])] for n, c in enumerate(head[0])]
  if len(rows) > 2: names = [[[p[0], p[1], f"sorts {key} {n}"] for p in cell] for n, cell in enumerate(names)]
  those = order_of(rows, *by) if by else rows
  made = table([names, *[[inline(c) for c in r] for r in those]], ends)
  if not picks: return made
  rule, left = made[2][1], iter(those)
  def one(node):
    r = next(left)
    return box(node, edge="none", pad=1, fill="mark" if answer_of(r, rows) == took else "quiet", on=f"takes {key} {rows.index(r)}")
  return column(box(made[2][0], edge="none", pad=1), *[one(node) for node in made[2][2:] if node is not rule])

def answer_of(r, rows):
  """The words by which a row comes back: its first cell when no other row has it, else all of them."""
  bare = [re.sub(r"[`*]+", "", c) for c in r]
  return bare[0] if bare[0] and sum(one[0] == r[0] for one in rows) == 1 else ", ".join(filter(None, bare))

def sorted_by(body): return tuple(own.sorts.get(named(body), ())) or None

@widget("fence rows")
def rows_(body, wide=0): return grid(body, False, sorted_by(body), None)
@widget("fence table")
def table_(body, wide=0): return grid(body, True, sorted_by(body), taken_of(body, tuple(answer_of(r, read_in(body)[1]) for r in read_in(body)[1])))

@click("sorts")
def _(which):
  """First the largest number or the first word, then the other way round, then as the agent wrote it."""
  key, n = which.split(" ")
  at, was, rows = int(n), own.sorts.get(key), read_in(bodies[key])[1]
  first = all(number(r[at]) is not None for r in rows if r[at])
  new = [at, first] if not was or was[0] != at else [at, not first] if was[1] == first else None
  own.sorts = {**dict([*own.sorts.items()][-60:]), key: new} if new else {k: v for k, v in own.sorts.items() if k != key}
@tip("sorts")
def _(which): return [("press sorts by this column", "faint")]

def options(body):
  """Each button as its name and the words that the agent gets."""
  those = [re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", line).strip() for line in body.split("\n") if line.strip()]
  return [(name.strip(), said.strip() or name.strip()) for name, _, said in (one.partition("|") for one in those)]

@widget("fence buttons")
def buttons(body, wide=0):
  key, those, free = named(body), options(body), room_of(wide)
  took, lines, used = taken_of(body, tuple(said for _, said in those)), [[]], 0
  for n, (name, said) in enumerate(those):
    chosen = said == took
    mark = [icon("done", "bold")] * chosen
    name = short(name, free - 4 - 2 * chosen)
    if used and used + size(name) + 6 > free: lines.append([]); used = 0
    lines[-1] += [text("  ", *mark, (f"{name}  ", "bold" if chosen or not took else "dim"), w=size(name) + 4 + 2 * chosen, fill="mark" if chosen else "fill" if not took else "", on="" if took else f"gives {key} {n}"), text("", w=2)]
    used += size(name) + 6 + 2 * chosen
  return column(*[x for n, one in enumerate(lines) for x in ([""] * bool(n) + [row(*one, text("", grow=True))])])

told = types.SimpleNamespace(key=None, got={})
def message_of(body):
  """The place on this page of the newest message that holds it, or None."""
  line = max((one.strip() for one in body.split("\n")), key=len)
  return next((n for n in range(len(items) - 1, -1, -1) if items[n].sort == "talk" and items[n].who[:1] != "@" and line in items[n].text), None)
def taken_of(body, those):
  """What a person answered of these since that message, in whichever window. So nothing has to keep it."""
  key = view.agent, len(items), len(state("sent"))
  if told.key != key: told.key, told.got = key, {}
  if body not in told.got:
    at = message_of(body)
    said = [p["text"] for p in state("sent").values()] + [i.text for i in items[at + 1:][::-1] if i.sort == "talk" and (not i.who or i.who[:1] == "@")] if at is not None else []
    told.got[body] = next((one for one in said if one in those), None)
  return told.got[body]

def answers_(body, said):
  at = message_of(body)
  send(say=said, to=items[at].who if at is not None and items[at].who else view.agent)
@click("gives")
def _(which):
  key, n = which.split(" ")
  answers_(bodies[key], options(bodies[key])[int(n)][1])
@tip("gives")
def _(which):
  key, n = which.split(" ")
  name, said = options(bodies[key])[int(n)]
  return [("press answers", "faint"), (f"  {short(said)}", "")]
@click("takes")
def _(which):
  key, n = which.split(" ")
  rows = read_in(bodies[key])[1]
  answers_(bodies[key], answer_of(rows[int(n)], rows))
@tip("takes")
def _(which):
  key, n = which.split(" ")
  rows = read_in(bodies[key])[1]
  return [("press answers", "faint"), (f"  {answer_of(rows[int(n)], rows)}", "")]
