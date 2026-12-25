"""reader in the window: a press on a link to a text, such as Markdown, code or a log, opens it whole over the page, at the line that the link names. All else goes on to its own program."""
own = state("reader", paths=[], line=0, first=None, wide=0, part=0, was=[])  # paths: where the text can stand, the likeliest first. was: the texts that he came from, by a link in one of them
cache = types.SimpleNamespace(key=None, code=[], text=None, raw=None, parts=[], starts=[0], of={}, here=None, last=0, high=1, at="")  # only for speed, so a reload may lose it
MOST = 400_000
TEXTS = {*LANGUAGES, *"txt text log csv tsv ini cfg conf properties env lock xml sql rst adoc org tex gitignore".split()}
NAMES = {"makefile", "dockerfile", "justfile", "license", "readme", "changelog", "notice", "authors"}
PLACE = re.compile(r"(?:file://)?(?P<path>.*?)(?:(?::|#L)(?P<line>\d+)(?:[:-]L?\d+)*|#[^/]*)?")

def is_text(path):
  name = path.rpartition("/")[2].lower()
  return name.rpartition(".")[2] in TEXTS if "." in name else name in NAMES

@widget("opens")
def opens(where):
  """Whether this kit takes what he pressed: a text of the machine of the session, by its name alone, so nothing has to be read before."""
  m = PLACE.fullmatch(where)
  path = m["path"].replace("%20", " ") if m else ""
  if "://" in path or not is_text(path): return False
  before = Reader.shown()
  own.was = [*own.was, [own.paths, own.line, own.first]] if before else []
  beside = [f"{cache.at.rpartition('/')[0]}/{path}"] if before and "/" in cache.at and path[0] not in "/~" else []  # a link in a text counts from the folder of that text
  own.paths, own.line, own.first = [*beside, path], int(m["line"] or 0), None
  cache.here = None
  Reader.open(); dialogs.lift(Reader.shown())
  return True

def text_of(paths):
  """The text at the first of these places that holds one, as (its path, the text), or None, and whether the session answered."""
  got = look(files=paths, most=MOST)
  return next(iter(got), None), "came" in seen[json.dumps({"files": paths, "most": MOST})]

whys = {}  # why a text did not come, by its path, and when that was asked
def why_not(path):
  """What the session says of a path that gave no text: it is gone, too large, no file, or it holds no text."""
  one = whys.setdefault(path, types.SimpleNamespace(asked=0, said=""))
  if me.linked and me.now - one.asked > 10: one.asked = me.now; do("send", {"look": f"why {path}", "bytes": path, "known": ""})
  return one.said
@on("line")
def hears(said):
  if str(said.get("seen", ""))[:4] == "why " and "bytes" in said and (one := whys.get(said["seen"][4:])): one.said = said["bytes"].get("why") or "holds no text. o opens it in its own program"

EMPTY = text()
def spread(those):
  """The parts of a Markdown text with one empty row where the text has any, and one around each block, as of code."""
  made, gap = [], False
  for one in those:
    if one[0] == "t" and not (one[2] or one[1].get("lead") or one[1].get("rest")): gap = True; continue
    if made and (gap or one[0] != "t" or made[-1][0] != "t"): made.append(EMPTY)
    made.append(one); gap = False
  return made

def laid(path, said, wide):
  """The parts of a text one below the other, with the row at which each begins and, last, how many there are: Markdown as an agent says it, and all else a line for a line."""
  lang = path.rpartition(".")[2].lower()
  if (key := (path, wide)) != cache.key or said != cache.text:
    cache.key, cache.text, cache.of, cache.here, cache.raw = key, said, {}, None, None
    cache.code = [] if LANGUAGES.get(lang) == "markdown" else fenced(plain(said).rstrip("\n").expandtabs(4), lang)[2]
  raw = cache.code or markdown(plain(said), wide)[2]
  if raw == cache.raw: return cache.parts, cache.starts
  cache.raw, cache.parts = raw, cache.code or spread(raw)
  parts = cache.parts
  fresh = [one for one in parts if id(one) not in cache.of]  # what an image, a fold or a sort of a table changed is a new part
  for one, rows in zip(fresh, show("heights", fresh, wide) or [1 for _ in fresh]): cache.of[id(one)] = one, rows
  cache.starts = starts = [0]
  for one in parts: starts.append(starts[-1] + cache.of[id(one)][1])
  return parts, starts

def named(line, said, parts, starts, wide):
  """The part that holds a line of the file."""
  if cache.code: return min(line, len(parts)) - 1
  before = spread(markdown("\n".join(plain(said).split("\n")[:line - 1]), wide)[2])
  at = bisect.bisect_right(starts, sum(show("heights", before, wide) or [1 for _ in before])) - 1
  while at + 1 < len(parts) and parts[at][0] == "t" and not parts[at][2]: at += 1
  return min(at, len(parts) - 1)

class Reader(View):
  """A text over the page. What he has written and where he was in the talk stay as they are below it."""
  def room(self):
    side = edge() + 2  # his talk stands on this column too
    exact = not (me.shown.get("questions") or me.shown.get("runs"))  # middle("") keeps rows free, which only such a one below needs
    wide, high = me.width - 2 * side, max(3, me.height - (6 if exact else 9) - bool(state("draft").text))  # what the top, the head, the row of his draft, the foot and an empty row leave
    if not own.paths: return middle("")
    got, came = text_of(own.paths)
    cache.at = at = got[0] if got else own.paths[-1]
    folder, _, name = homed(at).rpartition("/")
    if not got:
      if not came: return middle(text(f"Reading {name}" if me.linked else f"{name} comes once the session is back"))
      cache.last = 0
      return middle(column(text((name, "bold"), f" {why_not(at)}"), "", text((homed(at), "dim"))))
    parts, starts = laid(at, got[1], wide)
    if longer := len(got[1]) == MOST: high -= 1
    cache.high, cache.last = high, max(0, starts[-1] - high)
    if own.line and parts and cache.here is None: cache.here = named(own.line, got[1], parts, starts, wide)
    here = cache.here
    if own.first is None: own.first = max(0, starts[here] - high // 4) if here is not None else 0
    elif own.wide != wide and own.wide: own.first = starts[min(own.part, len(parts))] if parts else 0  # the same part stays at the top of a window of another width
    first = max(0, min(own.first, cache.last))
    lo, hi = bisect.bisect_right(starts, first) - 1, bisect.bisect_left(starts, first + high)
    own.wide, own.part = wide, lo
    shown = []
    for n in range(lo, min(hi, len(parts))):
      one, top, end = parts[n], starts[n], starts[n + 1]
      if n == here and one[0] == "t": one = ["t", {**one[1], "fill": "mark"}, *one[2:]]
      shown.append(one if first <= top and end <= first + high else show("part of", one, wide, first - top, first + high - top) or one)
    count = "" if not cache.last else f"  {lo + 1} to {min(hi, len(parts))} of {len(parts)}" if cache.code else f"  {100 * first // cache.last}%"  # the rows of Markdown have no number that he finds again
    way = [("      esc", "faint", "key esc"), (*icon(" close"), "key esc")]
    title = [(name, "bold"), (f"  {folder}" if folder else "", "dim"), (count, "faint")]
    if measured([*title, *way]) > wide: del title[1]
    more = text((f"It is longer than its first {MOST:,} signs, which stand here. o opens all of it in its own program", "warn"), cut=True) if longer else None
    on_page = lambda x: box(x, edge="none", left=side, inset=side)
    return column(on_page(column(text(*title, right=way, cut=True), more, "")), on_page(column(*shown, most=high)), *[EMPTY] * (high - starts[-1] + first) if exact else [middle("")])
  def move(self, by): own.first = max(0, min((own.first or 0) + (by if abs(by) < 5 else (cache.high - 2) * (1 if by > 0 else -1)), cache.last))
  def keys(self): return [("o", "open outside", lambda: do("open", cache.at)), *[("pagedown", "read on", lambda: self.move(5))] * ((own.first or 0) < cache.last)]
  def __call__(self, name, *x):
    if name in ("home", "ctrl+home"): own.first = 0
    elif name in ("end", "ctrl+end"): own.first = cache.last
    elif name in ("wheelup", "wheeldown"): self.move(3 if name == "wheeldown" else -3)
    else: return super().__call__("pagedown" if name == "type" and x[0][:1] == " " else name, *x)
  @property
  def back(self): return "back" if own.was else "close"
  def end(self):
    """esc goes back to the text whose link he pressed, and from the first one to where he was."""
    if own.was: *own.was, (own.paths, own.line, own.first) = own.was; cache.here = None
    else: super().end()
