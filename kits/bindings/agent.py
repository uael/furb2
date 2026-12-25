"""bindings: a person who points at a name in a program of yours sees what it holds."""
# What follows is in no text that you read at your start.
import ast, asyncio, linecache, re

_SECRET = re.compile(r"(?i)key|token|secret|passw|credential|cookie|auth")
_LONG = re.compile(r"[^\s/]{25,}")  # a word of this length can be a key, and a person reads none so long


def _short(v, deep=0):
  """A value in a few words. Only plain types tell theirs: the __repr__ of another class runs code of its own. The log keeps it, so nothing that can be a key stands in it."""
  kind = type(v)
  if v is None or kind in (bool, float): return repr(v)
  if kind is int: return repr(v) if v.bit_length() < 100 else f"of {v.bit_length():,} bits"
  if kind is str: said = _LONG.sub("…", v[:400]); return repr(said[:60]) + "…" * (len(v) > 400 or len(said) > 60)
  if kind in (list, tuple, dict) and v and deep < 2:
    some = [f"{_short(k, 2)}: {'…' if _SECRET.search(str(k) if type(k) is str else '') else _short(v[k], deep + 1)}" if kind is dict else _short(k, deep + 1) for k, _ in zip(v, range(4))]
    left, right = {list: "[]", tuple: "()", dict: "{}"}[kind]
    return left + ", ".join(some) + ", …" * (len(v) > 4) + right
  return {list: "[]", tuple: "()", dict: "{}"}[kind] if kind in (list, tuple, dict) and not v else "…" if kind in (list, tuple, set, frozenset, dict) else kind.__name__


def _holds(name, v):
  """The type of what a name holds, and what it is."""
  kind, sized = type(v).__name__, lambda many, what: f"{many:,} {what}" + "s" * (many != 1)
  if v is None: return "None"
  if isinstance(v, types.FunctionType): return f"function {v.__name__}"
  if isinstance(v, type): return f"class {v.__name__}"
  if isinstance(v, Out): return f"{kind} = exit {v.code}, {sized(len(v.splitlines()), 'line')}"
  if isinstance(v, Text): return f"{kind} = {v.path}, {sized(len(v.splitlines()), 'line')}"
  if isinstance(v, Call): return f"{kind} = {v.id}, " + ("runs" if not v.done() else "ended")
  if type(v) in (bytes, bytearray): return f"{kind} of {sized(len(v), 'byte')}"
  if _SECRET.search(name): return kind
  if type(v) in (list, tuple, set, frozenset, dict): return f"{kind} of {len(v):,}" + f" = {_short(v)}" * bool(v and type(v) in (list, tuple, dict))  # a set has another order after a restart
  return f"{kind} = {_short(v)}" if type(v) in (bool, int, float, str) else kind


def _fields(v, room, deep=0):
  """What a person opens of a value: each part with what it is, and what that has in it. room is a list of one number, the signs that are left for all of one program, since the log keeps them."""
  kind = type(v)
  if kind is dict: some = ((k if type(k) is str else _short(k, 2), x) for k, x in v.items())
  elif kind in (list, tuple): some = ((str(k), x) for k, x in enumerate(v))
  elif isinstance(v, (type, str, Call, Ask, types.FunctionType, types.ModuleType)): return []
  else:
    try: v = object.__getattribute__(v, "__dict__")  # by no code of its class
    except AttributeError: return []
    if type(v) is not dict: return []
    some = v.items()
  made = []
  for k, x in some:
    if len(made) == 12 or room[0] < 0: made.append(["…", f"{len(v) - len(made):,} more"]); break
    k = _LONG.sub("…", str(k))[:40]
    made.append([k, _holds(k, x)[:120]])
    room[0] -= len(k) + len(made[-1][1]) + 8
    if deep < 2 and not _SECRET.search(k) and (inner := _fields(x, room, deep + 1)): made[-1].append(inner)
  return made


def _made(code):
  """The names that a program binds for all that follows, the last one last. A def says by itself what it is."""
  made = []
  def into(node):
    for one in ast.iter_child_nodes(node):
      if isinstance(one, ast.Name) and isinstance(one.ctx, ast.Store): made.append(one.id)
      elif not isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)): into(one)
  try: into(ast.parse(code))
  except SyntaxError: pass
  return list(dict.fromkeys(reversed(made)))[:24][::-1]


@on("done")
async def _bound(id="", *_):
  """Once a program is over, each window hears what the names hold that it bound. A program ends with no event, so this waits for its end. A copy tells nothing of a program of its source."""
  if str(id)[:5] != "reply": return
  who = me.name
  if task := running.get(id): await asyncio.wait([task])
  held = {one: _holds(one, names[one])[:160] for one in _made("".join(linecache.cache.get(id, (0, None, ()))[2])) if one in names}
  room = [1500]
  held.update({f"{one}.": inner for one in [*held] if not _SECRET.search(one) and (inner := _fields(names[one], room))})  # beside its name, which no name can be
  if held and me.name == who: send("bound", id, held)
