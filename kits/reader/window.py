"""reader in the window: what he reads of the work when he looks into it, such as a program, what a command wrote or a text behind a link, and where he left off."""
import colorsys

# What a command colored keeps its parts when he opens it: each color of a terminal becomes the nearest ink of furb, which can be read on each paper.

HUES = "faint", "rose", "string", "number", "call", "keyword", "call", ""  # for black, red, green, yellow, blue, magenta, cyan and white
AROUND = "rose", "number", "string", "call", "call", "keyword"  # around the circle of the hues, from red on
SIGNS = re.compile(r"\x1b\[([\d;:]*)m")
COLORED = 200_000, 500  # of a long text its last signs, and of these the last lines: the page shows no more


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
  raw = (str(a.value[1]) if a.value else flow.text if flow else "")[-COLORED[0]:]
  made, look = {}, ("dim", False)
  if "\x1b[" not in raw: return made
  for line in raw.rstrip().split("\n")[-COLORED[1]:]:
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


# The names in a program: the pointer on one says what it holds, and a press opens its parts, with the way to the line that bound it.

parted = state("bindings", open={})  # the line and the name that he opened, as AGENT PROGRAM LINE NAME, to the parts that stand open there

NAME = re.compile(r"[^\W\d]\w*")
HOLE = re.compile(r"(?<=(?<!\{)\{)[^\W\d]\w*")  # a name in an f-string
BINDS = re.compile(r"\s*+(?:(?:async )?(?:def|class) (\w+)|(?:async )?(?:for|with|import|from)\b(.*)|([\w, *()]+?)(?::[^=\n]+)?(?:[-+*/|&%@]|//|\*\*)?=(?!=)|(.*:=.*))")
DEFS = ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef
known = {}  # an agent to each name that its programs bound, with when that was first
bindings = types.SimpleNamespace(many=0, left=[], given=None, verbs={}, newest=0, turn=0)  # turn counts what came in older than the rest, which can bind a name of a line that was drawn


def roughly(code):
  """The names that a program can have bound, by its lines alone: a parse of each program of a long session takes seconds. bound() is exact."""
  made, inside = set(), None
  for line in code.split("\n"):
    at = len(line) - len(line.lstrip())
    if inside is not None and (at > inside or not line.strip()): continue
    inside = None
    if not (m := BINDS.match(line)): continue
    if m[1]: inside = at
    made.update(NAME.findall(next(filter(None, m.groups()), "")))
  return made


def learnt(agent):
  """What the programs of an agent bound. Those of a long past come some at each frame."""
  if len(every) != bindings.many:
    bindings.many = len(every)
    bindings.left = [i.call for i in every if i.sort == "program" and not hasattr(i.call, "bound")]
  now_, bindings.left = bindings.left[-60:], bindings.left[:-60]
  for a in now_:
    if not a.value: bindings.many = -1; continue  # it is still written
    a.bound, bindings.turn, bindings.newest = roughly(str(a.value[0])), bindings.turn + (a.at < bindings.newest), max(a.at, bindings.newest)
    mine = known.setdefault(a.agent, {})
    for name in a.bound: mine[name] = min(mine.get(name, a.at), a.at)
  if bindings.left: again(0.2)
  return known.get(agent, {})


@functools.lru_cache(400)
def binds(code):
  """What a program binds for all that follows, as (name, its line, the last line of its statement, how many signs of its line lead to the end of the name, the def), and the lines of each def with the names that are its own."""
  made, own, rows = [], [], code.split("\n")
  try: tree = ast.parse(code)
  except SyntaxError: return [], []
  def into(node, until):
    for s in ast.iter_child_nodes(node):
      if isinstance(s, DEFS):
        made.append((s.name, s.lineno, s.lineno, rows[s.lineno - 1].find(s.name, s.col_offset + 4) + len(s.name), s))
      elif isinstance(s, (ast.Import, ast.ImportFrom)):
        made.extend(((one.asname or one.name).split(".")[0], one.lineno, one.end_lineno, one.end_col_offset, None) for one in s.names)
      elif isinstance(s, ast.Name) and isinstance(s.ctx, ast.Store): made.append((s.id, s.lineno, until or s.lineno, len(rows[s.lineno - 1].encode()[:s.end_col_offset].decode()), None))
      elif not isinstance(s, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
        into(s, s.end_lineno if isinstance(s, ast.stmt) and not hasattr(s, "body") else until if isinstance(s, ast.expr) else None)
  into(tree, None)
  for s in ast.walk(tree):
    if not isinstance(s, (*DEFS, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)): continue
    names = {x.arg for x in ast.walk(s) if isinstance(x, ast.arg)} | {x.id for x in ast.walk(s) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)}
    own.append((s.lineno, s.end_lineno, names - {x for g in ast.walk(s) if isinstance(g, ast.Global) for x in g.names}, isinstance(s, DEFS)))
  return made, own


def held_by(a, n, name):
  """What bound a name for a line of its own program: the last before it, and for the body of a def also what follows. False says that the name is one of that def, or bound on that very line."""
  made, own = binds(str(a.value[0]))
  if any(lo <= n <= hi and name in names for lo, hi, names, _ in own): return False
  those = [one for one in made if one[0] == name]
  if any(one[1] == n for one in those): return False
  within = any(lo < n <= hi and body for lo, hi, _, body in own)
  return next((one for one in reversed(those) if one[2] < n), None) or (those[-1] if within and those else None)


def bound(which):
  """The program that bound a name for a line, and what binds() says of it there."""
  agent, program, n, name = which.split(" ")
  if not (a := calls.get((agent, program))) or not a.value or (one := held_by(a, int(n), name)) is False: return None
  if one: return a, one
  for i in reversed(every):
    b = i.call if i.sort == "program" else None
    if not b or b.agent != agent or b.at >= a.at or not b.value or name not in getattr(b, "bound", ()): continue
    fell = [int(x) for x in re.findall(rf'File "{b.name}", line (\d+), in <module>', b.printed)][-1:]  # what stands behind a fault never ran
    if one := next((one for one in reversed(binds(str(b.value[0]))[0]) if one[0] == name and not (fell and one[2] >= fell[0])), None): return b, one
  return None


@widget("named")
def named(row_, a, n):
  """A line of a program whose names take the pointer, each that something bound and each verb."""
  if a.end is None or not a.value: return None
  older, made, last, seen = learnt(a.agent), [], "", vars(a).setdefault("drawn_names", {})
  key = [bindings.turn, len(verbs(a.agent)), len(mine := holds.get((a.agent, a.name), {})), row_]
  if (got := seen.get(n)) and got[0] == key: return [[*piece] for piece in got[1]]
  for said, look_, *on_ in row_:
    at = 0
    for m in NAME.finditer(said) if look_ in ("", "call") and not on_ else HOLE.finditer(said) if re.match("[rR]?f", said) and look_ == "string" else ():
      if (said[:m.start()] or last)[-1:] == "." or re.match(r"=(?!=)", said[m.end():]): continue  # a part of something, or the word of an argument
      held = held_by(a, n, m[0])
      bound_ = held or held is None and older.get(m[0], a.at) < a.at
      here_ = held is False and m[0] in mine and any(one[:2] == (m[0], n) for one in binds(str(a.value[0]))[0])
      if not bound_ and not here_ and (held is False or m[0] not in verbs(a.agent)): continue
      if m.start() > at: made.append([said[at:m.start()], look_])
      made.append([m[0], look_, f"{'name' if bound_ else 'value' if here_ else 'verb'} {a.agent} {a.name} {n} {m[0]}"])
      at = m.end()
    if said[at:]: made.append([said[at:], look_, *on_])
    last = said
  seen[n] = key, made
  return [[*piece] for piece in made]


def verbs(agent):
  """What furb and its kits give an agent to call, by name. A person alone calls the two that are out."""
  if bindings.given is not (given := me.commands.get(agent, [])): bindings.given, bindings.verbs = given, {c["name"]: c for c in given if not c.get("now") and c["name"] not in ("run", "clear")}
  return bindings.verbs


def line_of(which): return which.rpartition(" ")[0]


def tells(said, does, goes=""):
  """How a thing is called and the first sentence of what it does, in one row. The foot leaves out what has no room, and the way there stands last."""
  room = me.width - 2 * edge() - 5 - len(goes) - (15 + len(home())) * (view.agent != home())
  said, first = short(said, max(room, 12)), re.split(r"(?<=\.)\s", " ".join(does.split("\n\n")[0].split()))[0]
  return [(said, ""), *[(f"  {short(first, room - len(said) - 2)}", "dim")] * bool(first and room - len(said) > 20), (goes, "faint")]


def made_at(which, b, line): return f"line {line}" + ("" if b.name == which.split(" ")[1] else f" of {time.strftime('%H:%M', time.localtime(b.at + me.offset))}")


@widget("under")
def under(a, n):
  """What he opened of a line: a name with its parts one below the other, each of which opens too, and last the way to the line that bound it."""
  made = []
  for which, opened in parted.open.items():
    if not which.startswith(f"{a.agent} {a.name} {n} "): continue
    name, found = which.rpartition(" ")[2], bound(which)
    held = holds.get((a.agent, a.name) if not found else (found[0].agent, found[0].name), {})
    made.append(text((name, "bold"), (f"  {held.get(name, 'nobody told what it holds')}", "dim"), lead=icon("open", ""), cut=True, on=f"name {which}"))
    def parts(those, path):
      for k, (part, said, *inner) in enumerate(those):
        at = [*path, str(k)]
        shut = ".".join(at) not in opened
        made.append(text((part, ""), (f"  {said}", "dim"), lead=["  " * len(at), icon("folded" if shut else "open", "") if inner else "  "], cut=True, on=f"part_of {which} {'.'.join(at)}" if inner else ""))
        if inner and not shut: parts(inner[0], at)
    parts(held.get(name + ".", []), [])
    if found: made.append(text(("Go to definition", "link"), (f"  {made_at(which, found[0], found[1][1])}", "faint"), lead="    ", on=f"made_at {which}"))
  return made


def stays(which):
  """The row that he pressed stays where it is, while others come below it. At the end of the page there is no room below, so all of it goes up."""
  if where.at is None: me.dirty = True; return
  show("hold", next((i.key for i in every if i.sort == "program" and i.call is calls.get(tuple(which.split(" ")[:2]))), ""))


@click("part_of")
def _(which):
  which, _, at = which.rpartition(" ")
  was = parted.open.get(which, [])
  parted.open = {**parted.open, which: [one for one in was if one != at] if at in was else [*was, at]}
  stays(which)


@tip("part_of")
def _(_): return [("click to open or close", "faint")]


@tip("made_at")
def _(_): return [("click to go to the line that set it", ""), ("   alt+left leads back", "faint")]


@tip("name")
def _(which):
  if not (found := bound(which)): return sorts("tip")["line"](line_of(which))
  b, (name, line, until, _, made) = found
  code = str(b.value[0]).split("\n")
  if isinstance(made, DEFS[:2]): said, does = f"{name}({ast.unparse(made.args)})", ast.get_docstring(made) or ""
  else: said, does = " ".join(" ".join(code[line - 1:until]).split()), ""
  goes = f"   click to go to {made_at(which, b, line)}" if isinstance(made, DEFS) else "   click to close" if which in parted.open else "   click to open"
  if what := holds.get((b.agent, b.name), {}).get(name): said, does = f"{name}: {what}", said
  return tells(said, does, goes)


@tip("value")
def _(which):
  agent, program, _, name = which.split(" ")
  return tells(f"{name}: {holds.get((agent, program), {}).get(name, '')}", "", "   click to close" if which in parted.open else "   click to open")


@tip("verb")
def _(which):
  if not (one := verbs(which.split(" ")[0]).get(which.rpartition(" ")[2])): return sorts("tip")["line"](line_of(which))
  usual = lambda said: repr(tuple(said) if isinstance(said, list) else said)
  return tells(f"{one['name']}({', '.join(w['name'] if w['must'] else f'{w['name']}={usual(w.get('default'))}' for w in one['words'])})", one["about"])


@click("verb")
def _(which): pressed(f"line {line_of(which)}")


@click("name", "value")
def _(which):
  """Its parts open below its line. A def has none, so there the press goes to it."""
  if (found := bound(which)) and isinstance(found[1][4], DEFS): return goes_to(which)
  parted.open = {k: v for k, v in parted.open.items() if k != which} if which in parted.open else {**parted.open, which: []}
  stays(which)


@click("made_at")
def goes_to(which):
  if not (found := bound(which)): return pressed(f"line {line_of(which)}")
  b, (_, line, _, end, _) = found
  trail.was, trail.next = [*trail.was[-49:], [view.agent, view.read, places.get(view.agent)]], []  # alt+left leads back to where he stands now
  key = next(i.key for i in every if i.sort == "program" and i.call is b)
  pressed(f"leads {key}  {line}  " + plain(str(b.value[0])).split("\n")[line - 1][:end])


@menu("name", "verb", "value")
def _(which):
  agent, program, n, name = which.split(" ")
  those = sorts("menu")["line"](line_of(which)) if any(a.line == int(n) for a in programs.get((agent, program), [])) else []
  return [[name, None], *[["Go to definition", lambda: goes_to(which)]] * bool(bound(which)), [f"copy {name}", lambda: copy(name)], *those]


def maker(what):
  """The call that changed a file last, made an image or began an agent."""
  same = lambda path: f"/{what}".endswith("/" + path.lstrip("~/")) or f"/{path}".endswith("/" + re.sub(r":\d+$", "", what).lstrip("~/"))
  own = [a for a in calls.values() if a.end is not None and not a.error and a.words]
  return next((a for a in reversed(own) if a.kind in ("write", "edit") and same(str(a.words[0])) or a.kind == "talk" and "begin" in a.words[1] and a.value == what), None) or next((a for a in reversed(own) if a.kind == "bash" and what.rpartition("/")[2] in str(a.words[0])), None)


@click("maker")
def _(what):
  """To the line that made it, with the way back."""
  if not (a := maker(what)): return notice("Nothing in this session made it", "hint")
  dialogs[:] = [d for d in dialogs if isinstance(d, Dialog)]  # a view that led here ends
  if a.agent != view.agent: go(a.agent)
  if (key := next((f"{agent} {name}" for (agent, name), those in programs.items() if a in those), "")) and any(i.key == key for i in items): pressed(f"leads {key} {what.rpartition('/')[2]}")
  else: notice("It was made further up, before what is loaded here", "hint")


@menu("file")
def _(where): return [["show where it was made", lambda: pressed(f"maker {where}")]] * bool(maker(where))


# Where he stopped reading. When he comes back after a while, a quiet row stands above the first thing that came since he left. The side marks each
# agent that said something to him that he has not looked at yet, and the tab of his terminal says how many questions wait.

comes = state("since", least=60, view="", last="", gone=0.0, mark="", at=0.0)

@on("focused")
def _(here):
  if not here:
    if not view.read and items: comes.view, comes.last, comes.gone = view.agent, items[-1].key, me.now
  elif comes.last and me.now - comes.gone >= comes.least: comes.mark, comes.at, comes.last = f"{comes.view} {comes.last}", comes.gone, ""

@wrap("says")
def _(below, said):
  if said.keys() & {"say", "answer"}: comes.mark = ""
  return below

@widget("since")
def came_since(drawn):
  """The rows of the room with that mark in front of the first one that is new. It stays until he leaves so long again, or writes."""
  agent, _, last = comes.mark.partition(" ")
  if agent != view.agent or view.read or last not in me.at: return drawn
  new = next((one for one in drawn if me.at.get(one[0], -1) > me.at[last]), None)
  if not new: return drawn
  said = f"New since {clock(comes.at)}  "
  mark = text((said, "accent"), ("─" * max(me.width - 2 * edge() - len(said) - 2, 0), "line"), lead="  ")
  return [[key, column(mark, node) if key == new[0] else node] for key, node in drawn]

spoke = state("spoke", seen={}, since=0.0)
heard = types.SimpleNamespace(key=None, last={}, tab="")

def to_him(i): return i.sort == "talk" and i.who in agents and i.to in ("", "@people", "@" + me.who)

@widget("unread")
@once
def not_looked():
  """The agents whose last words to him he has not seen. He sees what the page shows at its end while he looks at this window."""
  if not spoke.since: spoke.since = me.now
  if heard.key != (key := (len(every), len(items), view.agent, looks_ := me.focused and where.at is None and not view.read)):
    heard.key, heard.last = key, {i.who: i.at for i in every if to_him(i)}
    if looks_ and (new := {i.who: i.at for i in items if to_him(i)}).items() - spoke.seen.items(): spoke.seen = {**spoke.seen, **new}
  return {name for name, at in heard.last.items() if at > spoke.seen.get(name, spoke.since)}

@widget("tab")
def tab_says():
  """The name of this session, with the count of the questions that wait for him before it, as a browser counts what is new."""
  own = show("session name") or me.folder.rstrip("/").rsplit("/", 1)[-1] or "furb"
  asks = sum(me.opened in ("", a.agent) for a in questions())
  return f"({asks}) " * bool(asks) + short(own, 40)

@on("drawn")
def _(*_):
  not_looked()  # also where no list of the agents shows, or what he read there would count as new later
  if (said := show("tab") or "") != heard.tab and me.title in ("", heard.tab): title(said); heard.tab = said


# While a model thinks, one row says how many tokens that took by now and its last words, and a click opens all of it. A program that he opens keeps
# what was thought before it.

folds, mused = state("folds"), state("musings", those=[])  # those are the last ones that ended, each as [agent and program, words, seconds, tokens]
LAST, LONG = 12, 2000  # so many of them outlive this window, each with so many characters
now_ = {}  # by agent and program, what one that is still written has thought

def told(many_): return f"{many_:,} token{'s' * (many_ != 1)}" if many_ else ""
def whole(words): return box(markdown(words), edge="none", pad=2)

def thinking(a, flow, which):
  """The row of a model that thinks. Its last words pass at the end, and the first ones stand in what a click opens."""
  who = [] if a.agent == view.agent else [(a.agent + " ", "bold")]
  count, words = told(flow.thought), " ".join(unmarked(flow.thinks).split())
  room = me.width - sum(len(s) for s, *_ in who) - len(count) - 34
  open_ = folds.get(f"thinks {which}")
  last = "" if open_ or room < 12 else words if len(words) <= room else "…" + words[-room:].partition(" ")[2]
  on = {"on": f"thinks {which}"} if words else {}
  right = [(seconds(int(a.lasted)), "dim"), *stopping(f"halt {a.agent}")] if a.lasted >= 1 else None
  head = text(*who, *shine("Thinking" if not who else "thinking"), (f"   {count}" * bool(count), "dim"), (f"   {last}" * bool(last), "faint"), lead="  ", right=right, left=2, inset=2, cut=True, **on)
  return column("", head, *([whole(flow.thinks)] if open_ and words else []))

def thought(which, below):
  """What was thought before a program, above it once he opened that."""
  one = next((one for one in mused.those if one[0] == which), None)
  if not one: return below
  _, words, took, count = one
  first = short(" ".join(unmarked(words).split()), 200)
  said = " ".join(["Thought", *[seconds(took)] * (took >= 1)])
  open_ = folds.get(f"thinks {which}")
  on = {"on": f"thinks {which}"} if words else {}
  head = text((said, "faint"), (f"  {first if first and not open_ else told(count)}", "faint"), lead="  ", left=2, inset=2, cut=True, **on)
  return column("", head, *([whole(words)] if open_ and words else []), below)

@wrap("program")
def _(below, i):
  a = i.call
  which, flow = f"{a.agent} {a.name}", live.get((a.agent, a.name))
  if a.end is None:
    if not flow or not (flow.thinks or flow.thought): return below
    writes = flow.text.strip()
    if not writes or which not in now_: now_[which] = [flow.thinks[:LONG], int(me.now - a.at), flow.thought]  # its program can come whole, in the step that ends it
    if writes: return below
    return below if flow.waits and "think" not in flow.waits.lower() else thinking(a, flow, which)
  if which in now_: mused.those = [*mused.those, [which, *now_.pop(which)]][-LAST:]
  return thought(which, below) if below and getattr(i, "how", "shut") != "shut" else below

@click("thinks")
def _(which): folds[f"thinks {which}"] = not folds.get(f"thinks {which}"); me.dirty = True
@tip("thinks")
def _(which): return [("what the model thought before it wrote", ""), ("   click to fold" if folds.get(f"thinks {which}") else "   click to read all of it", "faint")]


# What made the model be asked for a reply, and what was open then: one row below the head of a program that he opened, and in the tip of a folded one.

def news_of(a):
  """What was new for that reply, as [name, text]: what stands behind the program before it. After a compaction the model is given all of its past again."""
  parts = [*(a.words[2:] or [[]])[0]][:-1]  # the last one says whose turn it is
  return parts[max((n for n, (name, _) in enumerate(parts, 1) if re.fullmatch(r"turn|reply\d+", name)), default=0):]
@lasting
def asked_by(a):
  """Who and what made the model be asked, people first. What furb and its kits add by themselves asked for nothing."""
  got = {}
  for name, said in news_of(a):
    who, first, one = name.split(" ")[0], f' "{short(said, 40)}"', asked.get((a.agent, name))
    if one or who[:1] == "@" or who in agents: got[name] = who[:1] != "@", (one.who if one else who).lstrip("@") + first
    elif (b := calls.get((a.agent, who))) and b.kind in ("bash", "ask"): got[who] = 2, f'the end of "{short(b.words[0], 40)}"' if b.kind == "bash" else f"the answer of {b.words[0]}"
    elif name[:10] == "from reply": got["from"] = 3, "what its program printed"
  who = [said.strip() for _, said in sorted(got.values(), key=lambda one: one[0])]
  return "Asked by " + ", ".join(who[:2]) + f", {len(who) - 2} more" * (len(who) > 2) if who else ""
def still_open(a):
  """The requests and the messages that were open then, beside what had just come. An older page alone changes that."""
  if a.known.get("open", ("",))[0] != (key := every and every[0].key):
    new, over_ = {part for one in news_of(a) for part in one}, {b.words[0] for b in calls.values() if b.agent == a.agent and b.kind in ("answer", "stop") and b.at < a.at}
    those = {one.at: one.text for (agent, id), one in asked.items() if agent == a.agent and one.at < a.at and id not in new | over_ and (one.get("end") or a.at) >= a.at}
    talk = [i for i in every if i.sort == "talk" and i.agent == a.agent and i.at < a.at]
    since = max((i.at for i in talk if i.who == a.agent and i.to[:1] in ("", "@")), default=0)
    a.known["open"] = key, (those.values(), [i.text for i in talk if i.at > since and getattr(i, "plain", False) and i.text not in new])
  return a.known["open"][1]
@widget("whence")
def whence(a):
  """The row of an open program, or none when nothing new came and nothing was open."""
  who, left = asked_by(a), " and ".join(many(len(those), what) for those, what in zip(still_open(a), ("request", "message")) if those)
  return text((who, "faint"), lead="  ", right=(f"  {left} open" * bool(left), "faint"), cut=True, on=f"whence {a.name}") if who or left else None
@widget("whence tip")
def whence_tip(a): return asked_by(a)
@widget("whence parts")
def whence_parts(agent, name): return news_of(calls[agent, name]) if (agent, name) in calls else []
@tip("whence")
def _(name): return [("press shows what was new for it", ""), *[(f"   open: {short(said, 60)}", "dim") for those in still_open(calls[view.agent, name]) for said in those]]


# A line in the room where a name of a model stands for another version than before, and one where a model made up what it wrote.

def version(a):
  """The whole name of the model that gave a reply, as its provider told it, or none."""
  return ((a.value[2] or {}).get("version") or "") if a.kind == "reply" and a.value and len(a.value) > 2 else ""
def plainly(model):
  """The name of a model without its effort, which is the end of it."""
  name, _, last = model.rpartition("/")
  return name if last in ready(model).get("efforts", []) else model

newer_ = types.SimpleNamespace(key=None, of={})
def newly():
  """The replies that another version gave than the last one of that name, also across other models: (agent, reply) to both versions."""
  key = len(calls), len(running()), len(look(models=True))
  if key == newer_.key: return newer_.of
  last, of = {}, {}
  for a in sorted((a for a in calls.values() if version(a)), key=lambda a: int(a.name.removeprefix("reply") or 0)):
    one = a.agent, plainly(a.words[0])
    was, last[one] = last.get(one), version(a)
    if was and was != last[one]: of[a.agent, a.name] = was, last[one]
  newer_.key, newer_.of = key, of
  return of

@wrap("program")
def versioned(below, i):
  """A quiet line where a name stands for another version than before, so nobody wonders why its answers differ."""
  if not (two := newly().get((i.call.agent, i.call.name))): return below
  return column("", text((f"{plainly(i.call.words[0])} is now {two[1]}. It was {two[0]}", "dim"), lead=icon("swaps"), cut=True), below)

MADE_UP = {"result": "The model made up a result here. furb cut it, and the agent goes on", "tool": "The model called a tool it does not have. furb cut it, and the agent goes on"}

@wrap("program")
def cut_off(below, i):
  """A quiet line right below a program at whose end the model wrote what never happened, so nobody takes it for a result."""
  a = i.call
  what = (a.value[2] or {}).get("made_up") if a.end is not None and a.value and len(a.value) > 2 else None
  return column(below, text((MADE_UP[what], "dim"), lead="  ", most=3)) if what in MADE_UP else below


# A press on a link to a text, such as Markdown, code or a log, opens it whole over the page, at the line that the link names. All else goes on to its
# own program.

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

def part_at(line, said, parts, starts, wide):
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
    if own.line and parts and cache.here is None: cache.here = part_at(own.line, got[1], parts, starts, wide)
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


# /export copies the whole talk of this view as Markdown, with who said what and each program.

def told_as(i):
  """One thing of the talk as Markdown, or nothing for what is no part of it."""
  at = time.strftime("%Y-%m-%d %H:%M", time.localtime(i.at + me.offset))
  if i.sort == "talk": return f"## {(i.who or me.who).lstrip('@')}{' to ' + i.to.lstrip('@') if i.to else ''}, {at}\n\n{plain(i.text).strip()}"
  if i.sort == "program" and i.call.value:
    code = str(i.call.value[0]).strip("\n")
    fence = "`" * max(3, 1 + max(map(len, re.findall("`+", code)), default=0))
    return f"## {i.agent} ran, {at}\n\n{fence}python\n{code}\n{fence}"
  if i.sort == "ask":
    answered = f"\n\nAnswer: {i.call.value}" if i.call.end is not None and not i.call.error else ""
    return f"## {i.agent} asked, {at}\n\n{plain(str(i.call.words[2])).strip()}{answered}"

@command
async def export():
  """Copy the whole talk as Markdown, with who said what and each program."""
  since = me.now
  if behind(): notice("reading the whole talk")
  while behind() and me.linked and me.now - since < 30: more(); await asyncio.sleep(0.05)
  said = [one for i in items if (one := told_as(i))]
  if not said: return notice("nothing was said here yet", "warn")
  many_ = sum(i.sort == "talk" for i in items)
  copy("\n\n".join(said) + "\n")
  notices[:] = [n for n in notices if not n[0].startswith(("copied", "reading"))]
  notice(f"copied {many(many_, 'message')} as Markdown" + (", without the oldest ones, which did not come in time" if behind() else ""), "warn" if behind() else "")
known_as("export", "transcript", "save")

# The way back and forward.

def steps(from_, to):
  """One view back or forward, as he left it. That of an agent that is gone is left out."""
  while from_ and from_[-1][0] not in agents: from_.pop()
  if not from_: return False
  agent, read, *stood = from_.pop()  # a step within one view says where he stood in it
  to.append([view.agent, view.read, *[places.get(view.agent)] * len(stood)])
  trail.steps = True
  try:
    if agent != view.agent: go(agent)
    if read: show("reads", read)
    elif view.read: go(agent)
    if stood: places[agent] = stood[0]; refill()
  finally: trail.steps = False

# The side buttons of a mouse go as in a browser, also over a draft. What lies over the page is the last place, so back shuts that first.
@key("back", over=True)
def _():
  if dialogs or now.seek is not None: press("esc")
  elif trail.was: steps(trail.was, trail.next)
  elif view.agent != home(): go(home())
  else: return False  # another kit can lead further back, to the session before
@key("forward", over=True)
def _():
  if dialogs or not trail.next: return False
  steps(trail.next, trail.was)

# In a draft these keys go by a word, and with none by a view.
for name_, from_, to_ in ("alt+left", "was", "next"), ("alt+right", "next", "was"):
  key(name_, over=True)(lambda one=from_, to=to_: steps(getattr(trail, one), getattr(trail, to)) if not (state("draft").text or dialogs or show("turned") or now.seek is not None) else False)
@wrap("deeds")
def _(below):
  here_ = [deed("Go back", lambda: press("alt+left", over=True), about="To the view before this one", key="alt+left", group="Here")] * bool(trail.was and trail.was[-1] != [home(), None])
  return [*here_, *[deed("Go forward", lambda: press("alt+right", over=True), about="To the view that you went back from", key="alt+right", group="Here")] * bool(trail.next), *below]
