"""kernel: the Python under furb, which no model reads.

It makes a heap a pure function of its events: the time comes with the event, a call is named by the row that the log gives it, and an import gives the same text for ever. What needs no judgment stands here: types, where a statement ends, who sees which name, how a heap becomes the next one."""
import _furb, ast, asyncio, base64, builtins, collections, contextvars, difflib, gc, importlib.machinery, importlib.util, inspect, io, itertools, json, linecache, pickle, re, sys, time, traceback, types, typing

out, verbs = [], {}
names = {"__name__": "__main__", "__builtins__": verbs}  # the module in which the programs run

def send(kind, *words):
  """Say an effect. Its name is its kind and its row in the log. What is no plain value raises here, at the line that said it."""
  if words and isinstance(words[-1], furb.Refused): words = *words[:-1], None, str(words[-1])
  json.dumps(words)
  out.append([kind, by := furb.program.get(), *words])
  for f in furb.hooks["call"] if by else (): furb.start(f, kind, *words)
  return f"{kind}{loop.row + len(out)}"

def source(name, code=None):
  """The text of a program, a kit or furb, where a traceback and inspect.getsource look for it."""
  if code is not None: linecache.cache[name] = len(code), None, code.splitlines(True), name
  return "".join(linecache.getlines(name))

def define(name, code, space): exec(compile(source(name, code), name, "exec"), space)

class Pickler(pickle.Pickler):
  """How the agent crosses into a new heap: a def goes by its source, and a call that is open stays open."""
  def reducer_override(self, x):
    if isinstance(x, types.ModuleType): return importlib.import_module, (x.__name__,)
    if isinstance(x, furb.Text): return type(x), (x.path, str(x), x.disk)
    if isinstance(x, furb.Call): return again, (x.id, x.program, getattr(x.made, "__name__", ""), [x.result()] if x.done() else [])
    if isinstance(x, types.FunctionType) and x.__module__ == "__main__" and names.get(x.__qualname__) is x: return bind, (x.__name__, inspect.getsource(x))
    return NotImplemented

def again(id, by, made, got):
  a = furb.Call(id, verbs.get(made))
  a.program = by
  if got: a.set_result(*got)
  return a

def bind(name, code):
  define(f"furb://__main__/{name}", code, names)
  return names[name]

def dump(x):
  Pickler(f := io.BytesIO()).dump(x)
  return base64.b64encode(f.getvalue()).decode()

def pack():
  """All of the agent, with the names that cannot cross."""
  bound, lost = {}, []
  for k, v in names.items():
    if k[:2] == "__" or k == "_": continue
    try: bound[k] = dump(v) and v
    except BaseException: isinstance(v, furb.Call) or lost.append(k)
  return dump([{k: vars(furb)[k] for k in ("me", "history", "seen", "asks", "news", "held", "calls")}, bound, lost])

def unpack(data):
  state, bound, lost = pickle.loads(base64.b64decode(data)) if data else ({}, {}, [])
  vars(furb).update(state)
  names.update(bound)
  share()
  return lost

def face(space, pad=""):
  """A module or a class, by the heads of what has a docstring in it."""
  text = f'{pad}"""{space["__doc__"]}"""\n' if space.get("__doc__") else ""
  for k, v in space.items():
    if k[0] != "_" and isinstance(v, (type, types.FunctionType)) and v.__doc__ and v.__module__ == (space.get("__module__") or space["__name__"]):
      kind = "class" if isinstance(v, type) else "async " * inspect.iscoroutinefunction(v) + "def"
      text += f"{pad}{kind} {k}{inspect.signature(v)}:\n" + face(vars(v) if kind == "class" else {"__doc__": v.__doc__}, pad + "  ")
  return text

def share():
  """Python looks here for each name that a program or a kit does not bind: the verbs of furb and of all kits."""
  verbs.clear()
  verbs.update(vars(builtins))
  for space in vars(furb), *furb.kits.values(): verbs.update({k: v for k, v in space.items() if k[0] != "_"})
  send("commands", {name: {k: [str(inspect.signature(kit[k])), *about] for k, about in kit.get("COMMANDS", {}).items()} for name, kit in furb.kits.items()})

def typed(t): return t if isinstance(t, str) else re.sub(r"<class '(\w+)'>", r"\1", repr(t))

def fits(v, t):
  """Whether a value is of an answer type. A refusal is of each."""
  if isinstance(t, str): t = eval(t, {"typing": typing})
  o, a = typing.get_origin(t), typing.get_args(t)
  if isinstance(v, furb.Refused) or t is typing.Any: return True
  if isinstance(t, dict): return isinstance(v, dict) and v.keys() == t.keys() and all(fits(v[k], t[k]) for k in t)
  if o is typing.Literal: return v in a
  if o is typing.Union: return any(fits(v, x) for x in a)
  if o: return isinstance(v, o) and all(fits(x, a[-1]) for x in (v.values() if o is dict else v))
  return isinstance(v, t or types.NoneType)

def written(a, text):
  """Give a program what is whole of its text: all before the last line that begins a statement at the left edge, once that parses. "" is its end, and None says that it broke off."""
  a.rest = "" if text is None else a.rest + text
  at = max((m.start() for m in re.finditer(r"(?m)^(?!(?:else|elif|except|finally)\b)(?:\w+\W|[\"'(\[{@*])", a.rest)), default=0) if text else len(a.rest)
  try: text and ast.parse(a.rest[:at])
  except SyntaxError: return
  if at: a.parts.put_nowait(a.rest[:at])
  if not text: a.parts.put_nowait("")
  a.rest = a.rest[at:]

class Library:
  """The import of a module that the image does not hold: its text is pinned with the guest, so no log needs it."""
  def find_spec(self, name, path=None, target=None):
    if got := _furb.call(b"lib " + name.encode()):
      spec = importlib.util.spec_from_loader(name, self, is_package=got[:1] == b"p")
      spec.loader_state = got[1:].decode()
      return spec
  def create_module(self, spec): pass
  def exec_module(self, module): define(module.__name__, module.__spec__.loader_state, vars(module))

def turn(self):
  """The hash of what can be awaited is its turn, and not its address, so a set of them has the same order in each life."""
  if not hasattr(self, "turn"): loop.made += 1; self.turn = loop.made
  return self.turn

class Future(asyncio.Future): __hash__ = turn
class Task(asyncio.Task): __hash__ = turn
asyncio.tasks._GatheringFuture.__hash__ = turn

class Loop(asyncio.BaseEventLoop):
  now, row, made, waits = 0.0, 0, 0, ()
  def time(self): return self.now
  def select(self, timeout): return ()
  def _process_events(self, events): pass
  def create_future(self): return Future(loop=self)
  def create_task(self, coro, **k): return Task(coro, loop=self, **k)
  def call_exception_handler(self, context):
    row = ["fault", furb.fault(context["exception"]) if "exception" in context else context["message"]]
    row in furb.history or furb.tell(*row)
  def drain(self):
    """Run all that can run now. What is of a paused program waits."""
    while True:
      ready = [*self.waits, *self._ready]
      self.waits = [h for h in ready if (h._context.get(furb.program) or None) in furb.held]
      self._ready = collections.deque(h for h in ready if h not in self.waits)
      if not self._ready and not (self._scheduled and self._scheduled[0]._when <= self.now): return
      self._run_once()

loop = Loop()
loop._selector, loop._clock_resolution = loop, 0.001

def sleeps():
  """Whether a timer of a program stands. That of a kit wakes no agent."""
  return any(not h.cancelled() and h._context.get(furb.program) for h in loop._scheduled)

def step(data):
  """One event in, its effects out. A raise goes out: the host takes the heap from before."""
  loop.now, loop.row, event = json.loads(data)
  asyncio._set_running_loop(loop)
  if event[0] == "set": exec(event[1], names)  # the host puts a kit, a name or a model in place
  else: furb.receive(*event)
  loop.drain(); furb.ask_model(); loop.drain()
  asyncio._set_running_loop(None)
  text = json.dumps({"calls": out, "runs": [*furb.running], "asks": [*furb.asks], "held": sorted(furb.held), "news": sorted(furb.news), "clock": loop._scheduled[0]._when if loop._scheduled else None})
  out.clear()
  return text.encode()

def begin(engine):
  """Put furb into a heap."""
  global furb
  furb = sys.modules["furb"] = types.ModuleType("furb")
  vars(furb).update({k: v for k, v in globals().items() if k[0] != "_"})
  define("furb", engine, vars(furb))
  furb.Call.__hash__ = turn
  sys.displayhook = lambda value: value is None or furb.tell(furb.program.get(), value)
  share()
  out.clear()

def seal():
  """Shut the image: each later import comes from the pinned library, and what stands here never moves."""
  sys.meta_path[:] = [m for m in sys.meta_path if m is not importlib.machinery.PathFinder] + [Library()]
  sys.path_importer_cache.clear()
  gc.collect(); gc.freeze()
