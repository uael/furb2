"""window: what a person sees of a session, in Python that he can change while it is open.

A part is a function with a public name that gives what it shows. A kit brings its own from its window.py, by the same doors as furb:
  @part("clock")       show("clock") now gives what this function gives. The same name again replaces the part.
  @wrap("top")         takes what the part gives, and gives something around it or in its place. hide("top") shows nothing there.
  @part("act bash")    the look of one kind of act. "act <kind>" goes before "act".
  @command             a function that a person calls as /name words. Its first line is its help.
  @key("ctrl+g")       runs at a key. It gives False to pass the key on.
  @on("fact")          hears each event of that kind.
  @complete("/")       what the sign completes: a function from the word so far to [name, about] pairs.
A fault of a part shows as a line, and the part below stands in for it. state(name) outlives a new version of the code and a restart."""
import asyncio, difflib, inspect, json, re, time, traceback, types

me = types.SimpleNamespace(who="", id="", folder="", model="", width=80, height=24, now=0.0, due=None, linked=False, why="", paper="#16161c", focused=True, n=0, count=0, theme=None, laid={}, rows=[0], skip=0)
out, made, doors, kits, kept, notices, dialogs = [], [], {}, {}, {}, [], []
loading = "furb"

# What a part is made of. Rust lays it out, and it alone knows how wide a text is.

def pieces(x):
  """A text, a (text, style) pair or a list of both, as the pieces of one paragraph."""
  if x is None: return []
  if isinstance(x, str): return [[x, ""]]
  if isinstance(x, tuple): return [list(x)]
  return [p for y in x for p in (pieces(y) if not (isinstance(y, list) and len(y) == 2 and isinstance(y[0], str) and isinstance(y[1], str)) else [y])]

def text(*x, lead=None, right=None, **o):
  """A paragraph. lead stands before its first row and indents the others, right stands at the right end of the first, cut=True keeps one row, on="name" takes a click."""
  if lead: o["lead"] = pieces(lead)
  if right: o["right"] = pieces(right)
  return ["t", o, pieces(list(x))]

def nodes(xs): return [text(x) if isinstance(x, (str, tuple)) else x for x in xs if x is not None and x is not False]
def column(*x, **o): return ["c", o, nodes(x)]
def row(*x, **o):
  """Parts side by side: one with w=20 is that wide, one with grow=True takes the rest."""
  return ["r", o, nodes(x)]
def box(x, title=None, foot=None, **o):
  """A frame around a part: edge is round, bar or none."""
  if title: o["title"] = pieces(title)
  if foot: o["foot"] = pieces(foot)
  return ["b", o, *nodes([x])]
def middle(x, **o): return ["m", o, *nodes([x])]
def feed(items, skip=0, **o):
  """Named parts, one under the other, of which the end is seen. Only this hides rows of a list, and skip says how many of the end."""
  return ["f", {**o, "skip": skip}, items]
def edit(value, caret, **o): return ["e", o, value, caret]

def seconds(s):
  s = max(0, s)
  if s < 10: return f"{s:.1f}s" if s % 1 >= 0.05 else f"{s:.0f}s"
  if s < 60: return f"{s:.0f}s"
  return f"{s // 60:.0f}m {s % 60:02.0f}s" if s < 3600 else f"{s // 3600:.0f}h {s % 3600 // 60:02.0f}m"

def many(n, one): return f"{n} {one}" + "s" * (n != 1)
def short(value, most=200):
  line = " ".join(str(value).split())
  return line if len(line) <= most else line[:most - 1] + "…"
def plain(value): return re.sub(r"\x1b(\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(\x07|\x1b\\)|.)", "", value).replace("\r\n", "\n")

INLINE = re.compile(r"`([^`\n]+)`|\*\*(.+?)\*\*|(?<![\w*])\*([^*\s][^*\n]*)\*(?!\w)|\[([^\]\n]+)\]\(([^)\s]+)\)|(https?://[^\s)>\]]+)")
def inline(line, base=""):
  made, at = [], 0
  for m in INLINE.finditer(line):
    code, bold, italic, label, link, bare = m.groups()
    made += [[line[at:m.start()], base], [code or bold or italic or label or bare, f"{base} {'code' if code else 'bold' if bold else 'italic' if italic else 'link'}".strip()]]
    if link and link != label: made.append([f" {link}", "faint"])
    at = m.end()
  return [p for p in [*made, [line[at:], base]] if p[0]]

PYTHON = re.compile(r"(#[^\n]*)|([rbf]{0,2}(?:'''[\s\S]*?(?:'''|$)|\"\"\"[\s\S]*?(?:\"\"\"|$)|'(?:\\.|[^'\\\n])*'?|\"(?:\\.|[^\"\\\n])*\"?))|\b(and|as|assert|async|await|break|case|class|continue|def|del|elif|else|except|finally|for|from|if|import|in|is|lambda|match|not|or|pass|raise|return|try|while|with|yield|None|True|False)\b|\b(\d[\w.]*)|(\w+)(?=\()")
def python(code):
  """The pieces of a program, each in its color."""
  made, at = [], 0
  for m in PYTHON.finditer(code):
    made += [[code[at:m.start()], ""], [m[0], ("faint", "string", "keyword", "number", "call")[m.lastindex - 1]]]
    at = m.end()
  return [p for p in [*made, [code[at:], ""]] if p[0]]

def markdown(said):
  """A text as people and models write it: headings, lists, quotes, tables and code."""
  made, lines = [], said.expandtabs(4).split("\n")
  while lines:
    line = lines.pop(0)
    if m := re.match(r"\s*(```+|~~~+)\s*(\w*)", line):
      code = []
      while lines and not lines[0].strip().startswith(m[1]): code.append(lines.pop(0))
      if lines: lines.pop(0)
      code = "\n".join(code)
      made.append(box(text(*(python(code) if m[2] in ("py", "python", "") else [[code, ""]]), char=True), edge="none", fill="fill", pad=1))
      if lines and lines[0].strip(): made.append(text(""))
    elif m := re.match(r"(#{1,6})\s+(.*)", line): made.append(text(*inline(m[2], "bold accent" if len(m[1]) < 3 else "bold")))
    elif m := re.match(r"(\s*)([-*+]|\d+[.)])\s+(.*)", line): made.append(text(*inline(m[3]), lead=(m[1] + ("•" if m[2] in "-*+" else m[2]) + " ", "accent")))
    elif m := re.match(r"\s*>\s?(.*)", line): made.append(text(*inline(m[1], "dim"), lead=("▎ ", "faint")))
    elif re.match(r"\s*\|.*\|\s*$", line):
      rows = [line]
      while lines and re.match(r"\s*\|.*\|\s*$", lines[0]): rows.append(lines.pop(0))
      rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows if not re.match(r"[\s|:-]+$", r)]
      wide = max(map(len, rows)) if rows else 0
      made.append(["g", {"head": "bold"}, [[inline(c) for c in r + [""] * (wide - len(r))] for r in rows]])
    elif re.match(r"\s*([-*_])(\s*\1){2,}\s*$", line): made.append(text(("─" * 12, "faint")))
    else: made.append(text(*inline(line)))
  return column(*made)

# The doors of a kit.

def bring(sort, name, f, wraps=False):
  made.append((loading, sort, name, f, wraps))
  return f
def part(name): return lambda f: bring("part", name, f)
def wrap(name): return lambda f: bring("part", name, f, True)
def hide(name): bring("part", name, lambda *x: None)
def command(f): return bring("command", f.__name__.strip("_"), f)
def complete(sign): return lambda f: bring("complete", sign, f)
def key(*names): return lambda f: [bring("key", n, f) for n in names] and f
def on(*kinds): return lambda f: [bring("on", k, f) for k in kinds] and f

def sorts(sort): return {name: found[-1][3] for (s, name), found in doors.items() if s == sort}

def load(name, code):
  """Take the next version of a kit in place of the one before, or none for an empty text. When it raises, the one before stays."""
  global loading
  before, loading = [*made], name
  made.clear()
  try: exec(compile(code, name, "exec"), {**{k: v for k, v in globals().items() if k[0] != "_"}, "__name__": name})
  except BaseException as why:
    made[:] = before
    return notice(f"window.py of {name} does not run, so the one before stays: {fault(why)}", "bad")
  finally: loading = "furb"
  at = next((i for i, m in enumerate(before) if m[0] == name), len(before))
  made[:] = before[:at] + made + [m for m in before[at:] if m[0] != name]
  if code: kits[name] = code
  else: kits.pop(name, None)
  doors.clear()
  for one in made: doors.setdefault(one[1:3], []).append(one)
  for (sort, what), found in doors.items():
    who = [m[0] for m in found if not m[4] and m[0] != "furb"]
    if sort == "part" and name in who and len(who) > 1: notice(f"{who[-1]} shows {what} in place of {who[-2]}", "warn")

def fault(why):
  where = traceback.extract_tb(why.__traceback__)
  line = next((f" at line {t.lineno} of {t.filename}" for t in reversed(where) if t.filename in (*kits, loading)), "")
  return f"{type(why).__name__}: {why}{line}"

def show(name, *x):
  """What a part shows now, through each kit that wraps it. A part that fails says so once, and the one below it stands in."""
  layers = doors.get(("part", name), [])
  def at(i):
    if i < 0: return None
    kit, _, _, f, wraps = layers[i]
    try: return f(at(i - 1), *x) if wraps else f(*x)
    except Exception as why:
      notice(f"{name} of {kit} failed: {fault(why)}", "bad")
      return at(i - 1)
  return at(len(layers) - 1)

def has(name): return ("part", name) in doors

class State(dict):
  """What a part keeps, by name and as an attribute. It takes only what JSON can hold."""
  __getattr__ = dict.get
  def __setattr__(self, k, v):
    if self.get(k) != v: self[k] = v; me.dirty = True
def state(name, **first):
  """The state of a part, which a new version of its code and a restart both find again."""
  one = kept.get(name)
  if not isinstance(one, State): one = kept[name] = State(one or {})
  for k, v in first.items(): one.setdefault(k, v)
  return one
me.dirty = False

def do(kind, *x): out.append([kind, *x])
def save():
  """Keep the state on the disk now, and not at the next pause."""
  me.dirty = False
  do("keep", kept, True)
def again(wait):
  """Draw again after so many seconds."""
  me.due = min(me.due or 1e300, me.now + wait)

def notice(said, style="dim", stay=8):
  """Say something to this person alone, for some seconds."""
  notices[:] = [n for n in notices if n[0] != said][-3:] + [[said, style, me.now + stay]]
def say(who, said): notice(f"{who}: {said}", "bad")  # the loop of the kernel tells a fault here

async def run(name, work):
  """What a command or a key began and that waits for something."""
  try: await work
  except asyncio.CancelledError: pass
  except Exception as why: notice(f"{name} failed: {fault(why)}", "bad")

def call(name, f, *x):
  try: got = f(*x)
  except Exception as why: return notice(f"{name} failed: {fault(why)}", "bad")
  if asyncio.iscoroutine(got): loop.create_task(run(name, got)); return None
  return got

def press(name, *x):
  """Give a key to the newest dialog, else to each function that asked for it, the newest first, until one takes it. A function of @key("*") gets each key that no other took, with its name."""
  if dialogs: return call(name, dialogs[-1], name, *x)
  for asked, *also in (name,), ("*", name):
    for m in reversed(doors.get(("key", asked), [])):
      if call(name, m[3], *also, *x) is not False: return True
  return False

def words(f, rest):
  """The words after a command, each in the type that the signature gives. The last text takes the rest of the line."""
  takes = [p for p in inspect.signature(f).parameters.values() if p.kind is not p.VAR_KEYWORD]
  got, named = [], {}
  for i, p in enumerate(takes):
    rest = rest.strip()
    if not rest: break
    while (m := re.match(r"(\w+)=(\S+)\s*", rest)) and m[1] in [q.name for q in takes]: named[m[1]] = m[2]; rest = rest[m.end():]
    if not rest or p.name in named: continue
    one, rest = (rest, "") if i == len(takes) - 1 or p.kind is p.VAR_POSITIONAL else (rest.split(None, 1) + [""])[:2]
    got.append(p.annotation(one) if p.annotation in (int, float) else one)
  return got, named

def order(line):
  """Run a line that starts with /. It gives False when no command has that name, so what was typed stays."""
  name, _, rest = line[1:].partition(" ")
  known = sorts("command")
  if name not in known:
    near = difflib.get_close_matches(name, known, 1)
    notice(f"no command is named /{name}" + (f", but /{near[0]} is" if near else ": / alone lists them"), "bad")
    return False
  got, named = words(known[name], rest)
  call(f"/{name}", known[name], *got, **named) if not named else call(f"/{name}", lambda: known[name](*got, **named))
  return True

# The session, from its facts alone.

class Act:
  """Something that a mind did or still does. end is the time of its end, or None."""
  end = value = error = None
  def __init__(self, mind, name, kind, by, words, at): self.mind, self.name, self.kind, self.by, self.words, self.at = mind, name, kind, by, words, at
  @property
  def lasted(self): return (self.end or me.now) - self.at

class Item:
  """One thing in the room: sort is talk, work, ask or note."""
  def __init__(self, sort, at, **o): self.sort, self.at, self.key = sort, at, f"i{len(items)}"; self.__dict__.update(o)

acts, minds, requests, waits, live, items, halted = {}, {}, {}, {}, {}, [], []
DONE = "tell", "close", "stop", "forget", "craft"  # what is done once the log holds it

def running(mind=None): return [a for a in acts.values() if a.end is None and mind in (None, a.mind)]
def questions(): return [i.act for i in items if i.sort == "ask" and i.act.end is None]

def put(sort, at, **o):
  items.append(Item(sort, at, **o))
  return items[-1]

def work(a):
  """Add an act to what its mind does since it last spoke."""
  last = minds.setdefault(a.mind, State(model="", used=0)).get("work")
  if not last: last = minds[a.mind]["work"] = put("work", a.at, mind=a.mind, acts=[])
  last.acts.append(a)

def talk(mind, at, **o):
  if mind in minds: minds[mind]["work"] = None
  return put("talk", at, **o)

def fact(n, mind, row, cause, at, said, cut=None, **_):
  me.n = max(me.n, n)
  kind, *w = said
  if cut: return put("note", at, text=f"a step of {mind} was undone: {short(cut)}", style="bad")
  if cause:
    a = acts[mind, f"{kind}{row}"] = Act(mind, f"{kind}{row}", kind, w[0], w[1:], at)
    if kind in DONE: a.end = at
    match kind, w[1:]:
      case "tell", [to, about, text]: talk(mind, at, who=mind, text=text, to=to, about=about)
      case "close", [id, value]:
        asked = requests.pop((mind, id), None)
        if asked and "." not in id and (mind, id) not in acts: talk(mind, at, who=mind, text=value if isinstance(value, str) else json.dumps(value, ensure_ascii=False), to="", about="")
      case "stop", [id] if (mind, id) in acts: acts[mind, id].end, acts[mind, id].error = at, "stopped"
      case "prompt", [to, *_] if to[:1] == "@": put("ask", at, act=a)
      case ("forget" | "stop" | "craft"), _: pass
      case _ if a.by: work(a)
    return
  match kind, w:
    case "say", [who, to, about, text]:
      if who[:1] != "@": return
      mine = who == "@" + me.who
      item = talk(None, at, who=who, text=text, to=to, about=about, mine=mine)
      for m in minds.values(): m["work"] = None
      sent = next((k for k, p in state("sent").items() if mine and p["text"] == text and at >= p["at"] - 2), None)
      if sent: del state("sent")[sent]; me.dirty = True
    case "prompt", [id, shape, text, *_]:
      requests[mind, id] = State(mind=mind, id=id, shape=shape, text=text, at=at)
      if "." not in id and (mind, id) not in acts: talk(None, at, who="", text=text, to="", about="", mine=True)
    case "done", [id, value, error] if (mind, id) in acts:
      a = acts[mind, id]
      a.end, a.value, a.error = at, value, error
      live.pop((mind, id), None)
      if a.kind == "reply" and isinstance(value, list) and value[1:] and value[1]: minds[mind]["used"] = value[1]
    case "stop", [id]:
      requests.pop((mind, id), None)
      if (mind, id) in acts and acts[mind, id].end is None: acts[mind, id].end, acts[mind, id].error = at, "stopped"
    case "born", [name, model, *_]: minds.setdefault(mind, State(used=0))["model"] = model

def line(said):
  """One line of the door."""
  match said:
    case {"fact": f}: fact(**f)
    case {"kept": key}:
      if one := state("sent").get(key): one["got"] = True; me.dirty = True
    case {"refused": key, "why": why}:
      one = state("sent").pop(key, None)
      for f in doors.get(("on", "refused"), []): call("refused", f[3], one, why)
      notice(f"furb refused it: {why}", "bad", 30)
      me.dirty = True
    case {"waits": now}: waits.clear(); waits.update(now)
    case {"halted": now}: halted[:] = now
    case {"live": [mind, name, text]}: live[mind, name] = text

def send(**said):
  """Say an event in the name of this person. It stands in the state until the log holds it, so neither a lost link nor a kill loses it."""
  me.count += 1
  key = f"{me.id}.{me.count}"
  state("sent")[key] = {"at": me.now, "got": False, "text": "", **{k: v for k, v in said.items() if k == "say"}, "line": {"key": key, **said}}
  if "say" in said: state("sent")[key]["text"] = said["say"]
  save()
  if me.linked: do("send", state("sent")[key]["line"])

# What comes in, and what goes out.

def hear(kind, *x):
  match [kind, *x]:
    case ["open", about, old]:
      me.__dict__.update(about)
      for name, had in (old or {}).items(): state(name).update(had)
    case ["size", wide, high]: me.width, me.height = wide, high; me.laid.clear()
    case ["laid", tall, skip, rows]: me.skip, me.rows = skip, rows; me.laid.update(tall)
    case ["kit", name, code]: load(name, code)
    case ["line", said]: line(said)
    case ["linked"]:
      me.linked, me.why = True, ""
      do("send", {"who": me.who, "facts": me.n})
      for one in state("sent").values(): do("send", one["line"])
    case ["lost", why]: me.linked, me.why = False, why
    case ["paper" | "focused" as name, value]: setattr(me, name, value)
    case ["note", said]: notice(said, "bad", 30)
    case ["key", name]: press(name)
    case ["type", said]: press("type", said)
    case ["paste", said]: press("paste", plain(said).replace("\r", "\n"))
    case ["mouse", what, name, *at]:
      if what.startswith("wheel"): press(what)
      elif what == "down" and name: press("click", name)
  for m in doors.get(("on", kind), []): call(kind, m[3], *x)

def draw():
  notices[:] = [n for n in notices if n[2] > me.now]
  if notices: again(min(n[2] for n in notices) - me.now)
  tree = show("screen") or text("no part shows a screen")
  if (theme := show("theme")) != me.theme:
    me.theme = theme
    do("theme", theme)
  if me.dirty: me.dirty = False; do("keep", kept, False)
  return tree
