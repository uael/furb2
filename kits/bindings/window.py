"""The names in a program: the pointer on one says what bound it, and a press goes there."""

NAME = re.compile(r"[^\W\d]\w*")
HOLE = re.compile(r"(?<=(?<!\{)\{)[^\W\d]\w*")  # a name in an f-string
BINDS = re.compile(r"\s*(?:(?:async )?(?:def|class) (\w+)|(?:async )?(?:for|with|import|from)\b(.*)|([\w, *()]+?) *(?::[^=\n]+)?(?:[-+*/|&%@]|//|\*\*)?=(?!=)|(.*:=.*))")
DEFS = ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef
known = {}  # an agent to each name that its programs bound, with when that was first
cache = types.SimpleNamespace(many=0, left=[])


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
    a.bound = roughly(str(a.value[0]))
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
    fell = [int(x) for x in re.findall(rf'File "{b.name}", line (\d+)', b.printed)][-1:]  # what stands behind a fault never ran
    if one := next((one for one in reversed(binds(str(b.value[0]))[0]) if one[0] == name and not (fell and one[2] >= fell[0])), None): return b, one
  return None


@widget("named")
def named(row_, a, n):
  """A line of a program whose names take the pointer, each that something bound."""
  if a.end is None or not a.value: return None
  older, made, last = learnt(a.agent), [], ""
  for said, look_, *on_ in row_:
    at = 0
    for m in NAME.finditer(said) if look_ in ("", "call") and not on_ else HOLE.finditer(said) if re.match("[rR]?f", said) and look_ == "string" else ():
      if (said[:m.start()] or last)[-1:] == "." or re.match(r"=(?!=)", said[m.end():]): continue  # a part of something, or the word of an argument
      held = held_by(a, n, m[0])
      if not held and (held is False or older.get(m[0], a.at) >= a.at): continue
      if m.start() > at: made.append([said[at:m.start()], look_])
      made.append([m[0], look_, f"name {a.agent} {a.name} {n} {m[0]}"])
      at = m.end()
    if said[at:]: made.append([said[at:], look_, *on_])
    last = said
  return made


def line_of(which): return which.rpartition(" ")[0]


@tip("name")
def _(which):
  if not (found := bound(which)): return sorts("tip")["line"](line_of(which))
  b, (name, line, until, _, made) = found
  code = str(b.value[0]).split("\n")
  if isinstance(made, DEFS[:2]): said, does = f"{name}({ast.unparse(made.args)})", (ast.get_docstring(made) or "").split("\n\n")[0]
  else: said, does = " ".join(" ".join(code[line - 1:until]).split()), ""
  first = re.split(r"(?<=\.)\s", " ".join(does.split()))[0]
  goes = f"   click to go to line {line}" + ("" if b.name == which.split(" ")[1] else f" of {time.strftime('%H:%M', time.localtime(b.at + me.offset))}")
  room = me.width - 2 * edge() - 4 - len(goes) - (15 + len(home())) * (view.agent != home())  # the foot leaves out what has no room, and the way there stands last
  said = short(said, max(room, 12))
  return [(said, ""), *[(f"  {short(first, room - len(said) - 2)}", "dim")] * bool(first and room - len(said) > 20), (goes, "faint")]


@click("name")
def _(which):
  if not (found := bound(which)): return pressed(f"line {line_of(which)}")
  b, (_, line, _, end, _) = found
  trail.was, trail.next = [*trail.was[-49:], [view.agent, view.read, places.get(view.agent)]], []  # alt+left leads back to where he stands now
  key = next(i.key for i in every if i.sort == "program" and i.call is b)
  pressed(f"leads {key}  {line}  " + plain(str(b.value[0])).split("\n")[line - 1][:end])


@menu("name")
def _(which):
  agent, program, n, name = which.split(" ")
  those = sorts("menu")["line"](line_of(which)) if any(a.line == int(n) for a in programs.get((agent, program), [])) else []
  return [[f"copy {name}", lambda: copy(name)], *those]
