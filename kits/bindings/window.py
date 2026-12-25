"""The names in a program: the pointer on one says what it holds, and a press opens its parts, with the way to the line that bound it."""

own = state("bindings", open={})  # the line and the name that he opened, as AGENT PROGRAM LINE NAME, to the parts that stand open there

NAME = re.compile(r"[^\W\d]\w*")
HOLE = re.compile(r"(?<=(?<!\{)\{)[^\W\d]\w*")  # a name in an f-string
BINDS = re.compile(r"\s*+(?:(?:async )?(?:def|class) (\w+)|(?:async )?(?:for|with|import|from)\b(.*)|([\w, *()]+?)(?::[^=\n]+)?(?:[-+*/|&%@]|//|\*\*)?=(?!=)|(.*:=.*))")
DEFS = ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef
known = {}  # an agent to each name that its programs bound, with when that was first
cache = types.SimpleNamespace(many=0, left=[], given=None, verbs={}, newest=0, turn=0)  # turn counts what came in older than the rest, which can bind a name of a line that was drawn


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
  if len(every) != cache.many:
    cache.many = len(every)
    cache.left = [i.call for i in every if i.sort == "program" and not hasattr(i.call, "bound")]
  now_, cache.left = cache.left[-60:], cache.left[:-60]
  for a in now_:
    if not a.value: cache.many = -1; continue  # it is still written
    a.bound, cache.turn, cache.newest = roughly(str(a.value[0])), cache.turn + (a.at < cache.newest), max(a.at, cache.newest)
    mine = known.setdefault(a.agent, {})
    for name in a.bound: mine[name] = min(mine.get(name, a.at), a.at)
  if cache.left: again(0.2)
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
  key = [cache.turn, len(verbs(a.agent)), len(mine := holds.get((a.agent, a.name), {})), row_]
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
  if cache.given is not (given := me.commands.get(agent, [])): cache.given, cache.verbs = given, {c["name"]: c for c in given if not c.get("now") and c["name"] not in ("run", "clear")}
  return cache.verbs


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
  for which, opened in own.open.items():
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
  was = own.open.get(which, [])
  own.open = {**own.open, which: [one for one in was if one != at] if at in was else [*was, at]}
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
  goes = f"   click to go to {made_at(which, b, line)}" if isinstance(made, DEFS) else "   click to close" if which in own.open else "   click to open"
  if what := holds.get((b.agent, b.name), {}).get(name): said, does = f"{name}: {what}", said
  return tells(said, does, goes)


@tip("value")
def _(which):
  agent, program, _, name = which.split(" ")
  return tells(f"{name}: {holds.get((agent, program), {}).get(name, '')}", "", "   click to close" if which in own.open else "   click to open")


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
  own.open = {k: v for k, v in own.open.items() if k != which} if which in own.open else {**own.open, which: []}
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
