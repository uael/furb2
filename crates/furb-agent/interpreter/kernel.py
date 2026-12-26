"""kernel: the Python under furb, which no model reads.

It makes a heap a pure function of its events: the time comes with them, and a call is named by its row."""
import ast, asyncio, base64, builtins, collections, contextvars, difflib, gc, importlib, inspect, io, itertools, json, linecache, pickle, re, sys, time, traceback, types, typing
from posixpath import join, normpath

out, verbs, turns = [], {}, itertools.count()
main = sys.modules["__main__"] = types.ModuleType("__main__")
names = vars(main)  # the module in which the programs run
names["__builtins__"] = verbs

def send(kind, *words):
  """Say an effect, named by its kind and its row. What is no plain value raises here, at the line that said it."""
  if words and isinstance(words[-1], furb.Refused): words = *words[:-1], None, str(words[-1])
  by, at = furb.program.get(), sys._getframe()
  while at and at.f_code.co_filename != by: at = at.f_back
  out.append(json.dumps([kind, f"{by}:{at.f_lineno}" if at else by, *words]))
  for f in furb.hooks["call"] if by else (): furb.start(f, kind, *words)
  return f"{kind}{loop.row + len(out)}"

def source(name, code=None):
  """The text of a program, a kit or furb, where a traceback looks for it."""
  if code is not None: linecache.cache[name] = len(code), None, code.splitlines(True), name
  return "".join(linecache.getlines(name))

def define(name, code, space, own=None): exec(compile(source(name, code), name, "exec"), space, own)

class Sure(set):
  """The names of a program that a person or furb runs: what it bound itself, then the verbs, then what the agent bound."""
  def __getitem__(self, k): return (names if k in self or k not in verbs else verbs)[k]
  def __setitem__(self, k, v):
    self.add(k)
    names[k] = v
  def __delitem__(self, k): del names[k]

class Pickler(pickle.Pickler):
  """How a value crosses into a new heap: a call that is open stays open."""
  def reducer_override(self, x):
    if isinstance(x, types.ModuleType): return importlib.import_module, (x.__name__,)
    if isinstance(x, furb.Text): return type(x), (x.path, str(x), x.disk)
    if isinstance(x, furb.Call): return again, (x.id, x.program, getattr(x.made, "__name__", ""), *([x.result()] if x.done() else []))
    return NotImplemented

def again(id, by, made, *got):
  if id in furb.calls: return furb.calls[id]
  a = furb.Call(id, verbs.get(made))
  a.program = by
  if got: a.set_result(*got)
  return a

def dump(x):
  Pickler(f := io.BytesIO()).dump(x)
  return base64.b64encode(f.getvalue()).decode()

def loaded(data): return pickle.loads(base64.b64decode(data))

def pack():
  """The past, and each name in its order, as code and data."""
  rows = {"me.history": ("history[:] = _", furb.history)}  # plain, so that a face can read what stays
  for k, v in [*names.items(), *((f"me.{k}", v) for k, v in vars(furb.me).items())]:
    if k[:2] == "__" or k == "_" or isinstance(v, furb.Call) and v.done() and k == v.id: continue
    mine = getattr(v, "__module__", "") == "__main__" and getattr(v, "__qualname__", "") == k
    try: rows[k] = (inspect.getsource(v), "") if mine else (f"{k} = loaded(_)", dump(v))
    except BaseException: rows[k] = "raise", ""
  return dump({k: vars(furb)[k] for k in ("asks", "news", "held", "calls")}), rows

def unpack(state="", rows={}):
  """Take it in, for the names that are lost."""
  if state: vars(furb).update(loaded(state))
  share()
  lost = []
  for k, (code, names["_"]) in rows.items():
    try: define(f"furb://__main__/{k}", code, names, Sure("_") if names["_"] else None)
    except Exception: lost.append(k)
  return lost

def face(space, pad=""):
  """A module or a class, by the heads of what has a docstring."""
  text = f'{pad}"""{space["__doc__"]}"""\n' if space.get("__doc__") else ""
  for k, v in space.items():
    if k[0] != "_" and isinstance(v, (type, types.FunctionType)) and v.__doc__ and v.__module__ == space.get("__module__", space.get("__name__")):
      kind = "class" if isinstance(v, type) else "async " * inspect.iscoroutinefunction(v) + "def"
      try: head = str(inspect.signature(v))
      except Exception: head = ""  # a class on Exception or str has none
      text += f"{pad}{kind} {k}{head}:\n" + face({**vars(v), "__doc__": v.__doc__}, pad + "  ")
  return text

def share():
  """Where Python looks for each name that a program or a kit does not bind."""
  verbs.clear()
  verbs.update(vars(builtins) | vars(furb) | {"call": own, "came ": came})  # with a space no program can bind it
  for kit in furb.kits.values():
    kit["below"] = {**verbs}
    verbs.update(kit)
  furb.call = verbs["call"]
  send("commands", {name: {k: [[*map(str, inspect.signature(kit[k]).parameters.values())], about] for k, about in kit.get("COMMANDS", {}).items()} for name, kit in furb.kits.items()})

def typed(t): return t if isinstance(t, str) else re.sub(r"<class '(\w+)'>", r"\1", repr(t))

def fits(v, t):
  """Whether a value is of an answer type. A refusal is of each."""
  if isinstance(t, str): t = eval(t)
  o, a = typing.get_origin(t), typing.get_args(t)
  if isinstance(v, furb.Refused) or t is typing.Any: return True
  if isinstance(t, dict): return isinstance(v, dict) and v.keys() == t.keys() and all(fits(v[k], t[k]) for k in t)
  if o is typing.Literal: return v in a
  if o is typing.Union: return any(fits(v, x) for x in a)
  if o: return isinstance(v, o) and all(fits(x, a[-1]) for x in (v.values() if o is dict else v))
  return isinstance(v, t or types.NoneType)

def written(a, text):
  """Give a program its text up to the last line that begins a statement, once that parses. "" is its end, None that it broke off."""
  a.rest = "" if text is None else a.rest + text
  at = max((m.start() for m in re.finditer(r"(?m)^(?!(?:else|elif|except|finally)\b)(?:\w+\W|[\"'(\[{@*])", a.rest)), default=0) if text else len(a.rest)
  try: text and ast.parse(a.rest[:at])
  except SyntaxError: return
  if at:
    a.parts.put_nowait(a.rest[:at])
    a.id[:3] == "run" or furb.history.append([f"program {a.id}", a.rest[:at]])
  if not text: a.parts.put_nowait("")
  a.rest = a.rest[at:]

async def came(value): return await value if inspect.iscoroutine(value) else value

def statements(text, id):
  """Its statements. A bare coroutine is awaited, as that of a command."""
  for node in ast.parse(text, id).body:
    if isinstance(node, ast.Expr): node.value = ast.Await(ast.Call(ast.Name("came ", ast.Load()), [node.value], []))
    yield ast.fix_missing_locations(node)

def turn(self):
  """What can be awaited has its turn as its hash, so a set of them has one order."""
  if not hasattr(self, "turn"): self.turn = next(turns)
  return self.turn

class Future(asyncio.Future): __hash__ = turn
class Task(asyncio.Task): __hash__ = turn
asyncio.tasks._GatheringFuture.__hash__ = turn

def paused(name):
  """A pause of the agent holds each reply that nobody stopped."""
  one = furb.running.get(name)
  return name in furb.held or "" in furb.held and str(name)[:5] == "reply" and not (one and one.cancelling())

class Loop(asyncio.BaseEventLoop):
  row, waits = 0, ()  # now comes with the first event
  def time(self): return self.now
  def select(self, timeout): return ()
  def _process_events(self, events): pass
  def create_future(self): return Future(loop=self)
  def create_task(self, coro, **k): return Task(coro, loop=self, **k)
  def call_exception_handler(self, context):
    row = ["fault", furb.fault(context["exception"]) if "exception" in context else context["message"]]
    row in furb.history or furb.tell(*row)
  def drain(self):
    while True:
      ready = [*self.waits, *self._ready]
      self.waits = [h for h in ready if paused(h._context.get(furb.program) or None)]
      self._ready = collections.deque(h for h in ready if h not in self.waits)
      if not self._ready and not (self._scheduled and self._scheduled[0]._when <= self.now): return
      self._run_once()

loop = Loop()
loop._selector, loop._clock_resolution = loop, 0.001
asyncio._set_running_loop(loop)

def sleeps():
  """Whether a program has a timer. That of a kit wakes nobody."""
  return any(not h.cancelled() and h._context.get(furb.program) for h in loop._scheduled)

def step(data):
  """One event in, its effects out."""
  loop.now, loop.row, event = json.loads(data)
  exec(event[1], names, Sure()) if event[0] == "set" else furb.receive(*event)
  loop.drain(); furb.ask_model(); loop.drain()
  text = f'{{"calls": [{", ".join(out)}], ' + json.dumps({"clock": loop._scheduled[0]._when if loop._scheduled else None, "me": {k: vars(furb.me)[k] for k in ("name", "model", "cwd")}} | {k: sorted(vars(furb)[k]) for k in ("running", "asks", "held", "news")})[1:]
  out.clear()
  return text.encode()

def begin(engine, kits=(), *_):
  """Put furb into a heap, with its kits."""
  global furb, own
  furb = sys.modules["furb"] = types.ModuleType("furb")
  define("furb", engine, vars(furb))
  own = furb.call
  sys.displayhook = lambda value: isinstance(value, (furb.Call, types.NoneType)) or furb.tell(furb.program.get(), value)
  share()
  for code in kits: exec(code, names)  # me has no name, model and cwd yet, so a kit that reads one raises
  assert len(out) < 2 * len(kits) + 2  # each says its face and the commands. A call would have no row
  out.clear()

def seal():
  """What stands here never moves."""
  sys.meta_path.append(sys.modules["start"].Early)  # of interpreter.c: a module that is lacking comes from the pinned library
  ast.dump(ast.parse("0"))  # the first one costs more than all else of a start
  gc.collect(); gc.freeze()
