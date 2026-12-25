"""kernel: what stands under furb in the sandbox. A loop with no clock of its own, one way in, one way out, and the pinned library.

No model reads it. It holds what makes a sandbox a pure function of its events: time comes with the event, chance comes from the creation,
a call is named by the row that the log gives it, and an import gives the same text for ever."""
import ast, asyncio, contextvars, gc, graphlib, heapq, keyword, warnings, importlib.machinery, importlib.util, json, sys, types
import _furb
from collections import deque
import abc, base64, bisect, collections, difflib, csv, copy, dataclasses, datetime, decimal, enum, fnmatch, fractions, functools, glob, hashlib, html, inspect, io, itertools, linecache, math, operator, os, pathlib, random, re, shlex, statistics, string, textwrap, time, tomllib, traceback, typing, urllib.parse, uuid

LIBRARY = base64, bisect, collections, copy, csv, dataclasses, datetime, decimal, difflib, enum, fnmatch, fractions, functools, glob, hashlib, heapq, html, inspect, io, itertools, json, math, operator, os, pathlib, random, re, shlex, statistics, string, sys, textwrap, time, tomllib, traceback, typing, urllib, uuid
out, lines = [], []
program = contextvars.ContextVar("program", default="")
NEW = "# furb: another kernel\n"  # so begins what crates/furb-agent/interpreter/renew.py brings
REST = "\n# What follows is in no text"  # below it stands what no model reads at its start

def send(kind, *words):
  """Say an effect. Its name is its kind and the row that it takes in the log, so no two effects of a session share one.
  A Refused as the last word goes as no value and its reason, in the form in which a call ends."""
  p = furb.asking.get()
  if kind in ("ask", "talk") and words and not isinstance(words[0], str): raise furb.Refused(f"to takes the name of an agent, or \"@people\", and not {words[0]!r:.100}. ask(answer_type, message, to) takes no time: asyncio.wait_for(ask(..), seconds) bounds a wait")
  if words and isinstance(words[-1], furb.Refused): words = *words[:-1], None, str(words[-1]) or "it gave no reason"
  out.append(plain([kind, p and p.id, *words])); lines.append(line()); loop.deep = 0
  return f"{kind}{loop.row + len(out)}"

def plain(said):
  """An effect as JSON holds it, taken at the line that says it. What JSON cannot hold is refused there, so it breaks no step, and what the program changes later is not in it."""
  try:
    text = json.dumps(said, allow_nan=False); got = json.loads(text)
    if "\\ud" in text: json.dumps(got, ensure_ascii=False).encode()  # half of a pair is no character, and nothing outside reads it
    return got
  except (TypeError, ValueError, RecursionError) as why:
    raise furb.Refused(f"{', '.join([str(why), *getattr(why, '__notes__', ())[:-1]])}. What a program gives travels as JSON: give str, int, float, bool, None, and lists and dicts of them, such as str(value)") from None

def line():
  """The line of the program that says an effect, so a window can show the effect there. No log compares it, and none needs it."""
  name, f = program.get(), sys._getframe(2)
  while f and f.f_code.co_filename != name: f = f.f_back
  return f and f"{name}:{f.f_lineno}"

class Library:
  """The import of a module that the snapshot does not hold: its text is pinned with the interpreter, so no log needs it."""
  @staticmethod
  def find_spec(name, path=None, target=None):
    got = _furb.library(name)
    return importlib.util.spec_from_loader(name, Library(got[1:]), is_package=got[:1] == b"p") if got else None
  def __init__(self, code): self.code = code
  def create_module(self, spec): return None
  def exec_module(self, module): exec(compile(self.code, module.__name__, "exec"), module.__dict__); close()
  def get_source(self, name): return self.code.decode()

def loosed(t):
  """A new future in the place of what a task waits for."""
  on, new = t._fut_waiter, loop.create_future()
  for f, context in [(f, c) for f, c in on._callbacks or () if getattr(f, "__self__", None) is t]:
    on.remove_done_callback(f); new.add_done_callback(f, context=context)
  on.add_done_callback(lambda f: f.cancelled() or f.exception())  # nobody reads it any more
  return new

def turn(self):
  """The hash of what can be awaited: its turn among those that were hashed. By its address, as Python has it, a set of calls gives another order in each interpreter, and a past that plays again on one made anew makes other calls."""
  if not hasattr(self, "turn"): loop.made += 1; self.turn = loop.made
  return self.turn

class Future(asyncio.Future): __hash__ = turn
class Task(asyncio.Task): __hash__ = turn

class Program(asyncio.Task):
  """A program of an agent. One that waits for others and is stopped ends alone and at once, where asyncio stops all that it waits for."""
  others, __hash__ = None, turn
  def cancel(self, msg=None):
    if Program.others is not None: Program.others.append(self); return False
    Program.others = others = []
    try: got = super().cancel(msg)
    finally: Program.others = None
    if others: loosed(self).cancel(msg)
    return got

class Soon(asyncio.Handle): deep = 0
class Late(asyncio.TimerHandle): deep, who = 0, None

class Loop(asyncio.AbstractEventLoop):
  now, row, made, runs, works, ended = 0.0, 0, 0, "", False, []
  deep, spun = 0, []  # how many short sleeps in a row led to what runs now, and the tasks that were stopped for that
  def __init__(self): self.ready, self.timers = deque(), []
  def time(self): return self.now
  def get_debug(self): return False
  def is_running(self): return True
  def is_closed(self): return False
  def call_soon(self, f, *a, context=None):
    h = Soon(f, a, self, context); h.deep = self.deep; self.ready.append(h)
    return h
  def call_later(self, wait, f, *a, context=None): return self.call_at(self.now + wait, f, *a, context=context)
  def call_at(self, when, f, *a, context=None):
    h = Late(when, f, a, self, context); self.made += 1; h.deep, h.who = self.deep + 1 if when - self.now < 0.05 else 0, asyncio.current_task(self)
    heapq.heappush(self.timers, (when, self.made, h))
    return h
  def _timer_handle_cancelled(self, h): pass
  def create_future(self): return Future(loop=self)
  def create_task(self, coro, context=None, **k):
    if isinstance(coro, asyncio.Future): return coro  # a call runs since it was made, so it is its own task
    context = context or contextvars.copy_context()
    code = getattr(coro, "cr_code", None)
    if code is furb.run.__code__: context.run(program.set, coro.cr_frame.f_locals["name"])
    elif code and code.co_qualname == "start.<locals>.safe": context.run(program.set, "")  # a hook of a kit is of no program, also when one set it off
    t = (Program if code is furb.run.__code__ else Task)(coro, loop=self, context=context, **k)
    t.add_done_callback(self.ended.append, context=context)  # in its own, so the host need not hear of another program
    return t
  def call_exception_handler(self, context): furb.to_inbox("furb", f"{context.get('message')}: {context.get('exception')!r}")
  def drain(self):
    while True:
      while self.timers and (self.timers[0][2].cancelled() or self.timers[0][0] <= self.now):
        h = heapq.heappop(self.timers)[2]
        if h.cancelled(): continue
        if getattr(h, "deep", 0) > 30: self.spins(h)
        else: self.ready.append(h)
      if not self.ready and not untied(): return
      h = self.ready.popleft()
      if h.cancelled(): continue
      name = h._context.get(program, "")
      if name != self.runs:
        self.runs = name; _furb.library("@" + name)  # the host asks no more than this: whom to stop when it must cut the step
      self.deep = getattr(h, "deep", 0)
      gc.enable(); h._run(); gc.disable()
      self.deep = 0
  def spins(self, h):
    """What wakes itself again and again, with no event and no call between, is stopped alone. Each of these steps is a row of the log and a save, and the whole session waits for it. One that goes on so is let go."""
    t, self.spun = h.who, [t for t in self.spun if not t.done()]
    context = t.get_context() if t else h._context
    name = context.get(program, "")
    said = f"{name or getattr(t.get_coro() if t else h._callback, '__qualname__', 'a function')} woke itself 30 times in a row and nothing had changed"
    if not t or t.done(): furb.to_inbox("furb", f"{said}, so it was not called again")
    elif t in self.spun: leave(f"{said}, and went on after it was stopped", (lambda c: c.get(program, "") == name) if name else lambda c: c is context)
    else:
      self.spun.append(t)
      loosed(t).set_exception(furb.Refused(f"{said}. Wait for what changes, such as a call, an asyncio.Event or a queue, or sleep for longer"))

loop, lost = Loop(), []

def detach(own=lambda context: True):
  """A copy leaves what runs to its source. No task takes a step here again, whatever wakes it, and each is held for ever, since to collect one runs its cleanup. own picks by their context what goes, and all else goes on."""
  tasks = {t for t in asyncio.all_tasks(loop) if own(t.get_context())}
  for t in tasks:
    on = t._fut_waiter
    for f in [f for f, _ in on._callbacks or () if getattr(f, "__self__", None) is t] if on is not None else (): on.remove_done_callback(f)
  lost.append((tasks, [h for h in loop.ready if own(h._context)], [one for one in loop.timers if own(one[2]._context)]))
  loop.ready, loop.timers = deque(h for h in loop.ready if not own(h._context)), sorted((one for one in loop.timers if not own(one[2]._context)), key=lambda one: one[:2])
  for t in [t for t in furb.running.values() if t in tasks]: del furb.running[t.id]

def leave(text, own=lambda context: context.get(program, "")):
  """Let programs go with none of their code run, and say so to who waits for them."""
  left = [t for t in furb.running.values() if own(t.get_context())]
  detach(own)
  furb.to_inbox("furb", f"{text}\nSo these programs were let go: {', '.join(t.id for t in left) or 'none ran'}. Your names stay, and your calls go on")
  for t in left:
    furb.hearer(t.by).unread = True
    if t.id in furb.calls: furb.calls[t.id].cancel()  # nothing runs what its model still writes
    if who := t.by.who:
      back = furb.asking.set(t.by); furb.say(f"{text}\nSo this command was let go", who, t.id); furb.asking.reset(back)
    furb._wake(t.by)

def rest():
  """Run all that can run. A program that nothing can wake is stopped, and its cleanup can wait for nothing too, so this asks again. One that goes on after three stops is let go."""
  loop.drain()
  for _ in range(3):
    stuck = furb.cancel_deadlocked()
    loop.drain()
    if not stuck: return
  if stuck := {t.id for t in furb.cancel_deadlocked() or ()}: leave(f"no step: {', '.join(sorted(stuck))} waited for what nothing brings, and went on after it was stopped", lambda context: context.get(program, "") in stuck)

def raised():
  """Tell the fault of each task that ended and that nobody awaited. Python tells it once the collector finds the task, which is at no moment of a log."""
  held = {id(one) for t in asyncio.all_tasks(loop) for one in getattr(t._fut_waiter, "_children", ())}  # a gather that gives back faults looks at them once all have ended
  ended, loop.ended[:] = [*loop.ended], [t for t in loop.ended if id(t) in held]
  for t in ended:
    if not t._log_traceback or id(t) in held: continue
    context = t.get_context()
    if p := furb.hearer(context.get(furb.asking)): p.unread = True
    furb.to_inbox(f"from {context.get(program) or t.get_name()}", f"A task raised that nobody awaits:\n{furb._fault(t.exception())}")

def untied():
  """Refuse a wait that can never end, since it waits for itself, also through others. It is refused at once, in the program that ran last: to cancel a ring is a call with no end."""
  gone, waits = {t for tasks, *_ in lost for t in tasks}, {}
  todo = sorted({*asyncio.all_tasks(loop)} - gone, key=lambda t: (len(t.get_name()), t.get_name()))
  while todo:
    if (f := todo.pop()) in waits: continue
    waits[f] = [g for g in getattr(f, "_children", None) or [getattr(f, "_fut_waiter", None)] if g is not None and not g.done()]
    todo += waits[f]
  try: return graphlib.TopologicalSorter(waits).prepare()
  except graphlib.CycleError as x: ring = x.args[1][1:]
  tasks = [t for t in ring if isinstance(t, asyncio.Task)]
  names = [t.id for t in tasks if hasattr(t, "id")]
  t = next((t for t in tasks if getattr(t, "id", None) == loop.runs), tasks[0])
  said = " and ".join(sorted(names)) or "a task"
  loosed(t).set_exception(furb.Refused(f"{said} would wait for each other for ever" if len(names) > 1 else f"{said} would wait for itself for ever. running holds the program that reads it too: leave out running[program.get()]"))
  return True

def undone(text, which=None):
  """The host undid a step. The program that it names is stopped, and its agent is asked what now. With "" the agent only reads why. With None each program is let go with none of its code run, since nothing else helped, and with True what the kits run too."""
  if t := furb.running.get(which):
    t.cancel(text); p = furb.hearer(t.by)
    p.unread = p.now = True  # another program of it can wait for hours
  elif isinstance(which, str):  # it may have been the word of a person, so a program that works or waits holds back none of it
    furb.to_inbox("furb", text)
    furb.asks["room"].unread = furb.asks["room"].now = True
  else:
    leave(text, *[lambda context: True] * (which is True))
    if which is True: loop.call_later(60, lambda: furb.receive("undone", text, which))  # a kit begins its watch again by it. Not in this step, for it may be what failed, and a second failure here ends the agent
    for a in furb.calls.values():  # who awaited it is gone, so its end is told
      if a.by:
        for f, _ in [*(a._callbacks or ())]: a.remove_done_callback(f)
    furb.asks["room"].unread = True
    for p in [*furb.asks.values()]: furb._wake(p)

def back(to, model, stands, given):
  """The agent is again what it was before that row of its log, and hears so here. Its programs of that time are let go, and what a kit does goes on. A call or an ask that still stands outside goes on, and one that ended since is over. The model is the one that it had last."""
  over = {id for id in furb.calls if id not in stands} | {id for id, p in furb.asks.items() if p.asker[:1] not in "@" and p.asker != furb.me.name and id not in stands}
  left = [x for x in (furb.running | furb.calls).values() if x.by and (x.id in furb.running or x.id in over)]
  detach(lambda context: context.get(program, ""))
  for x in left:
    if x.id in furb.calls and x.id not in over: x.cancel()  # nothing runs what its model still writes
  for id in over:
    a = furb.calls.pop(id, None)
    furb.asks.pop(id, None)
    if a and not a.by:  # of a kit, whose work goes on: what it looked at is looked at again, and all else could happen twice
      if a.what[0] in ("files", "read") or a.what[0] == "config" and not any(a.what[1][1:]): a.id = send(a.what[0], *a.what[1]); furb.calls[a.id] = a
      else: a.cancel()
  for a in furb.calls.values():
    if a.by:  # who awaited it is gone, so its end is told
      a.heard = False
      for f, _ in [*(a._callbacks or ())]: a.remove_done_callback(f)
  furb.me.model = model or furb.me.model  # a person who takes back an agent that cannot go on names none
  furb._offered.clear()
  for x in left:
    if not getattr(x, "who", ""): furb.hearer(x.by).unread = True  # nobody else goes on with it
  furb.to_inbox("back", f"You are back where you stood before row {to} of your log. What came since is set aside, and you read none of it." + f" What ran for you then is over, so begin again what you still need: {', '.join(x.id for x in left)}." * bool(left))
  furb.receive("back", to, given)

def rested():
  """Whether the last thing that ran for an ask has just ended. Each hook of "rest" hears so once."""
  was, loop.works = loop.works, bool(furb.running) or any(a.by for a in furb.calls.values())
  if was and not loop.works:
    for f in furb.hooks["rest"]: furb.start(f)
    return True

def fault(rows):
  """The line at which these lines stop being a program, or None."""
  try: compile("\n".join(rows), "reply", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
  except (SyntaxError, ValueError) as why: return getattr(why, "lineno", 0) or 1

def prose(rows):
  """Whether these lines are words, and no statement stands there, also no broken one."""
  text = "\n".join(rows)
  misspelled = lambda row: "(" in row and row.split()[1:] and not fault([row.split(None, 1)[1]])  # a word before a call, such as awiat bash("x"), is no prose
  words = lambda row: fault([row]) and not misspelled(row) and not keyword.iskeyword(row.split()[0]) and re.search(r"^\s*[^\w\s#'\"(\[{@]|[^\W\d]+[,:]? [^\W\d]+", row)
  return all(text.count(a) == text.count(b) for a, b in ("()", "[]", "{}")) and all(not row.strip() or words(row) for row in rows)

def speech(rows):
  """Whether a reply is words alone, as of one that speaks and forgot say(). A sign of a program in any line makes it none, so its fault is told."""
  plain = lambda row: re.fullmatch(r"[\w\s.,:;!?%*`'-]+", row) and not keyword.iskeyword(row.split()[0])
  return all("=" not in row and (prose([row]) or plain(row)) for row in rows if row.strip())

def final(rows):
  """Whether a reply is the answer itself: words, with no line of a program and no word of what its writer does next. A row such as `x = f(` is a program that broke, so its fault is told."""
  ends = "\n".join(rows).strip().split("\n\n")[-1]
  plain = lambda row: re.fullmatch(r"[\w\s.,:;!?%*`'/#()-]+", row) and not keyword.iskeyword(row.split()[0]) and not re.fullmatch(r"\s*[\w.]+\(.*\)\s*", row)
  return all(prose([row]) or plain(row) for row in rows if row.strip()) and not re.search(r"(?i)\b(i'll|i will|i am going to|i'm going to|let me|let's|next,? i|now i)\b|[:…]$|\.\.\.$", ends)

TOOL = re.compile(r'\s*<(?:\w+:)?invoke name="(?!python)')

def acting(rows, ran=False):
  """These lines of a program, or a fault in their place when they are a value alone, such as the call of a tool in JSON: Python takes it, and it does nothing."""
  value = lambda n: isinstance(n, (ast.Dict, ast.List, ast.Tuple, ast.Constant, ast.UnaryOp, ast.unaryop, ast.Load)) or isinstance(n, ast.Name) and n.id in ("true", "false", "null")
  body = ast.parse("\n".join(rows)).body
  alone = not ran and body and all(isinstance(one, ast.Expr) and all(map(value, ast.walk(one.value))) for one in body)
  if not alone: return rows
  return ["# " + row if row.strip() else "" for row in rows] + ["raise Refused('This reply is a value alone, which does nothing: write Python that acts, such as await bash(command) or answer(value)')"]

def mended(text, to="", ran=False, id=""):
  """The program of a reply. A model can write words before it or after it. They become comments, and a program that is indented as a whole moves to the left, so each line keeps its number, and in its past it reads programs alone. Words alone are said in the room, where they end its turn, and answer an ask of which no program ran. Once a program ran for an ask they are a fault: a note between two steps once ended the work of hours. A call of a tool becomes a fault that says what to write."""
  rows = text.split("\n")
  aside = lambda part: ["# " + row.strip() if re.match(r"\s*\w", row) else "" for row in part]
  if fault(rows) is None: return "\n".join(acting(rows, ran))
  called = next((n for n, row in enumerate(rows) if TOOL.match(row)), None)
  if called is not None:
    before = aside(rows[:called]) if prose(rows[:called]) else mended("\n".join(rows[:called]), ran=ran).split("\n")
    if fault(before) is None: return "\n".join([*before, "raise Refused('This reply began to call a tool, and you have none: write Python, such as await bash(command)')"])
  for head in range(min(60, len(rows))):
    if not prose(rows[:head]): break
    body = textwrap.dedent("\n".join(rows[head:])).split("\n")
    at = fault(body)
    tail = len(body) if at is None else at - 1
    held = body[:tail]
    if (ran or any(row.strip() and row.lstrip()[0] != "#" for row in held)) and fault(held) is None and prose(body[tail:]): return "\n".join(aside(rows[:head]) + acting(held, ran) + aside(body[tail:]))
  said = re.sub(r"</?[\w:]+[^<>]*>", "", text).strip()  # a tag alone, such as <parameter>, is a call that broke and no words
  return f"{to}({text.strip()!r}{id})" if said and (to == "say" and speech(rows) or to == "answer" and not ran and final(rows)) else text

def pieces(text, last=False, p=None, ran=False):
  """The statements at the top of what a model wrote, each with the lines before it, and the rest, which is no whole statement yet. One with a body goes on until a line at the left edge begins another. A fault of form is a piece too, so all that stands before it runs. While words can still become comments, they wait for the end."""
  rows = re.findall(r".*\n|.+$", mended(text, "say" if p and p.id == "room" else "answer" if p and p.answer_type is str and not p.last else "", ran, f", {p.id!r}" if p and len(furb.asks) > 2 and p.id != "room" else "") if last else text)
  bare, end = [row.removesuffix("\n") for row in rows], len(rows)
  while end and (at := fault(bare[:end])): end = next((n for n in range(min(end, at) - 1, 0, -1) if re.match(r"(?!(else|elif|except|finally)\b)[^\s#)\]}]", bare[n])), 0)
  cuts, tree = [0], ast.parse("".join(rows[:end])).body
  if tree and end == len(rows) and not last and {"body", "cases"} & {*tree[-1]._fields}: tree.pop()
  for one in tree:
    if min(d.lineno for d in [one, *getattr(one, "decorator_list", ())]) <= cuts[-1]: cuts.pop()
    cuts.append(one.end_lineno)
  found, rest = ["".join(rows[a:b]) for a, b in itertools.pairwise(cuts)], "".join(rows[cuts[-1]:])
  words = lambda row: prose([row]) or speech([row])
  if last or end < len(rows) and not words(bare[end]) and broken(rest): return found + [rest] * bool(rest or not found), ""
  return (found, rest) if ran or acting(bare[:cuts[-1]]) == bare[:cuts[-1]] else ([], text)  # a value alone waits, since it is a fault when nothing follows it

def broken(text):
  """Whether no line that still comes can make a program of this text."""
  try: compile(text, "reply", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT | 0x4000)  # it tells a text that only lacks its end by a fault of its own, as codeop asks for it
  except (SyntaxError, ValueError) as x: return type(x).__name__ != "_IncompleteInputError"

def step(data):
  """One event in, its effects out. Nothing else enters or leaves a sandbox."""
  gc.disable()  # it runs the cleanup of lost programs at any line, which can start a call or a task. So it runs under words alone, never in a loop of this file
  loop.now, loop.row, event = json.loads(data); loop.runs = ""
  asyncio._set_running_loop(loop)
  if event[0] != "tick":  # something can have changed
    for *_, h in loop.timers:
      if type(h) is Late: h.deep = 0
  if event[0] == "answered":  # of a person. answer() asks the same of an agent. A value that does not fit raises here, and the host undoes the step
    _, who, id, value, answer_type = event
    if not fits(value, eval(answer_type, {"typing": typing})): raise furb.Refused(f"{value!r:.200} is no {answer_type}")
    if a := furb.calls.get(id): furb.to_inbox(f"{who} about {id}: {' '.join(a.what[1][2].split())[:100]}", str(value), row=loop.row)  # his words alone stand under his name, also when a program takes the value
    event = "done", id, value, None
  match event:
    case ["begin", engine, kits]:  # other texts in a sandbox that lived nothing
      sys.modules["__main__"] = types.ModuleType("__main__"); begin(engine, kits, vars(sys.modules["__main__"]))
    case ["furb", code]: swap(code)
    case ["kit", name, code, *given]: renew(name, code, *given)
    case ["undone", *words]: undone(*words)
    case ["back", *words]: back(*words)
    case _: furb.receive(*event)
  rest()
  while raised() or furb.ask_model() or rested(): loop.drain()
  busy = lambda p: p.id != "room" or p.unread or any(x.by and furb._owed(x) is p for x in (furb.running | furb.calls).values())  # what the words of a person began goes on too, and is what a stop of the room ends. A call that only tells how the agent stands is of nobody
  waits = {p.id: on for p in furb.asks.values() if busy(p) and ((on := furb.waits(p)) or p.id != "room")}
  asyncio._set_running_loop(None)
  text = json.dumps({"calls": out, "lines": lines, "waits": waits, "clock": loop.timers[0][0] if loop.timers else None})
  out.clear(); lines.clear(); gc.enable()
  return text.encode()

def taken(space, old, held=None):
  """A new text of a module ran in the space of the old one. Each def and each class takes its new body in place, so every holder has it. What else stood there stays, or only what held names."""
  for k, v in list(space.items()):
    was = old.get(k, v)
    if held and k in old and k in held: space[k] = was; continue
    if was is v or type(was) is not type(v): continue
    if isinstance(v, types.FunctionType): was.__code__, was.__defaults__, was.__kwdefaults__, was.__doc__ = v.__code__, v.__defaults__, v.__kwdefaults__, v.__doc__
    elif isinstance(v, type):
      if [b.__name__ for b in was.__bases__] != [b.__name__ for b in v.__bases__]:  # no class changes what it is made from, so what is made from now on is of the new one
        if names.get(k) is was: names[k] = v
        continue
      for m, f in vars(v).items():
        g = f.fget if isinstance(f, property) else f
        for c in getattr(g, "__closure__", None) or ():
          if c.cell_contents is v: c.cell_contents = was
        if isinstance(g, types.FunctionType) or m[0] != "_": setattr(was, m, f)
    elif held or isinstance(v, (str, int, float, tuple)): continue  # a constant takes its new value
    space[k] = was

def swap(code):
  """Another text of furb in an open sandbox. Each def and each class takes its new body in place, so every holder has it; the state stays; a word that runs ends on the body that it began with. A raise goes out: the host then takes the sandbox from before, and the text before."""
  space = vars(furb); space.pop("_move", None); old = dict(space)
  exec(compile(code, "furb", "exec"), space)
  fresh = space["hooks"]
  gone = [k for k, v in old.items() if space[k] is v and getattr(v, "__module__", "") == furb.__name__]
  taken(space, old)
  for a in furb.calls.values():  # the end of a call that runs is read by the code that began it, which knows the classes of its time
    f = a.made
    if f and f.__globals__ is space: a.made = types.FunctionType(f.__code__, old, f.__name__, f.__defaults__, f.__closure__)
  for k, v in space.items():
    if k not in old and k[0] != "_": names.setdefault(k, v)
  for kind, fs in fresh.items(): space["hooks"][kind] += [f for f in fs if f.__name__ not in old]
  if code.startswith(NEW): return  # crates/furb-agent/interpreter/renew.py: the engine comes again after it
  if not furb.source.startswith(NEW): changed("furb", furb.source, code)
  furb.source = code
  source("furb", code)
  for k in gone:
    if names.get(k) is old[k]: del names[k]
  if "_move" in space: space["_move"]()  # what this text alone brings, to move the state that it changed. It can run twice

def renew(name, code, *given):
  """A kit comes, changes, or goes when it has no code. A raise goes out: the host then takes the sandbox from before, and the text before."""
  was = getattr(furb.kits.get(name), "source", None)
  furb.receive("kit", name, code, *given)
  if was and code: changed(f"kit {name}", was, code)

def changed(what, *texts):
  """Say what an agent has not read of a new text that it runs on."""
  if told := "\n".join(difflib.unified_diff(*(text.partition(REST)[0].splitlines() for text in texts), lineterm="", n=1)): furb.to_inbox(f"{what} is changed", told)

def renewed(old, code):
  """Another text of this kernel ran in its place, sent by crates/furb-agent/interpreter/renew.py. What lives stays."""
  for one in gc.get_objects():  # an older text hashed these by their address, and a set of then finds them by that alone
    if isinstance(one, asyncio.Future): one.turn = hash(one)
  taken(globals(), old, ("out", "lines", "program", "loop", "lost", "caught"))
  asyncio.tasks._GatheringFuture.__hash__ = furb.Call.__hash__ = turn
  lend()
  names.update({m.__name__: m for m in LIBRARY if m.__name__ not in names})
  names.setdefault("exec", with_source)
  sources(code)
  close()

def source(name, code):
  """The text that runs under a name, where inspect.getsource and a traceback look for it."""
  linecache.cache[name] = len(code), None, code.splitlines(True), name

def sources(code):
  """An agent reads each function that it can call by inspect.getsource: of furb, of a kit, of this kernel and of the library."""
  source("kernel", code)
  source("furb", furb.source)
  for name, kit in furb.kits.items(): source(name, kit.source)
  furb.__file__ = "furb"  # inspect finds the text of a class by the file of its module
  first = type(json.__spec__.loader)  # it brought what the snapshot holds, and interpreter.c gives it no such door
  if not hasattr(first, "get_source"): first.get_source = Library.get_source

caught = set()
def catches(code, at, x):
  """A program caught a fault that rose inside the text of furb or of a kit. Its agent reads it once, whatever the program made of it, so it stands in the log, where xtask/check/repair.py finds it."""
  if not re.fullmatch(r"(reply|first_programs|command)\d+", code.co_filename) or not isinstance(x, Exception) or isinstance(x, furb.Refused): return
  t = x.__traceback__
  while t and t.tb_next: t = t.tb_next
  place = t and (t.tb_frame.f_code.co_filename, t.tb_lineno)
  if not t or place in caught or place[0] not in ("furb", "kernel", *furb.kits): return
  caught.add(place)
  furb.to_inbox("furb", "Your program caught this. It is a fault inside the text of furb or of a kit, and it is told once:\n" + "".join(traceback.format_exception(x)))

def lend():
  """What furb takes from here, and what the interpreter tells."""
  see = sys.monitoring
  if not see.get_tool(3): see.use_tool_id(3, "furb")
  see.register_callback(3, see.events.EXCEPTION_HANDLED, catches); see.set_events(3, see.events.EXCEPTION_HANDLED)
  vars(furb).update(send=send, typed=typed, fits=fits, detach=detach, leave=leave, pieces=pieces)

def typed(s):
  """The text of a type whose values JSON holds, as an ask sends it. A text is read as the type that it names. Any other type is refused here, in the program that asks."""
  if isinstance(s, str):
    try: s = eval(s, {**vars(typing), "typing": typing})
    except Exception as why: raise furb.Refused(f"{s!r:.200} names no type: {why}")
    return typed(s)
  o, a = typing.get_origin(s), typing.get_args(s)
  texts = lambda those: all(type(x) is str for x in those)
  if isinstance(s, dict) and texts(s): return "{" + ", ".join(f"{k!r}: {typed(x)}" for k, x in s.items()) + "}"
  if o is typing.Literal and all(type(x) in (str, int, bool, types.NoneType) for x in a): return repr(s)
  if o in (typing.Union, types.UnionType): return " | ".join(map(typed, a))
  if o is tuple and a[1:] == (...,): return f"list[{typed(a[0])}]"
  if o in (list, tuple) or o is dict and (a[:1] in ((), (str,)) or typing.get_origin(a[0]) is typing.Literal and texts(typing.get_args(a[0]))): return f"{o.__name__}[{', '.join(map(typed, a))}]" if a else o.__name__
  if s in (None, types.NoneType): return "None"
  if s is typing.Any: return "typing.Any"
  if s in (str, int, float, bool, list, tuple, dict): return s.__name__
  raise furb.Refused(f"no answer can be {s!r:.200}, since it travels as JSON. Ask for str, int, float, bool, None, list[...], tuple[...], dict[str, ...], typing.Literal[...], a union of them, or the fields of a class as {{'path': str, 'line': int}}, and make your own value from what comes")

def fits(v, s):
  """Whether a value answers an ask that asks for a type. A Refused answers each one."""
  return isinstance(v, furb.Refused) or shaped(v, s)

def shaped(v, s):
  """Whether a value has a type."""
  o, a = typing.get_origin(s), typing.get_args(s)
  if isinstance(s, dict): return isinstance(v, dict) and v.keys() == s.keys() and all(shaped(v[k], s[k]) for k in s)
  if o is typing.Literal: return any(type(v) is type(x) and v == x for x in a)  # to Python 1 is True
  if o in (typing.Union, types.UnionType): return any(shaped(v, x) for x in a)
  if o is dict: return isinstance(v, dict) and all(shaped(k, a[0]) and shaped(x, a[1]) for k, x in v.items())
  if o is tuple: return isinstance(v, (tuple, list)) and len(v) == len(a) and all(map(shaped, v, a))
  if o: return isinstance(v, (list, tuple)) and all(shaped(x, a[0]) for x in v)
  if s in (int, float) and isinstance(v, bool): return False
  return s is typing.Any or isinstance(v, {None: types.NoneType, float: (float, int), list: (list, tuple), tuple: (list, tuple)}.get(s, s))  # JSON writes 1.0 as 1 too, and a tuple as a list

INSTEAD = {"await read(path), or write(path, text)": "open pathlib.Path.open pathlib.Path.read_text pathlib.Path.read_bytes pathlib.Path.write_text pathlib.Path.write_bytes",
  "await ask(str, question, '@people')": "input", "await asyncio.sleep(seconds)": "time.sleep",
  "await files(['src/*.py'])": "os.listdir os.scandir os.walk os.path.exists os.path.isfile os.path.isdir os.path.getsize os.path.getmtime glob.glob glob.iglob pathlib.Path.exists pathlib.Path.is_file pathlib.Path.is_dir pathlib.Path.iterdir pathlib.Path.glob pathlib.Path.rglob pathlib.Path.walk",
  "me.cwd": "os.getcwd os.path.abspath os.path.realpath pathlib.Path.cwd pathlib.Path.absolute pathlib.Path.resolve",
  "await bash(command)": "os.stat os.mkdir os.makedirs os.remove os.unlink os.rename os.replace os.rmdir pathlib.Path.stat pathlib.Path.touch pathlib.Path.mkdir pathlib.Path.unlink pathlib.Path.rename pathlib.Path.replace pathlib.Path.rmdir "
    "subprocess.run subprocess.call subprocess.check_call subprocess.check_output subprocess.getoutput shutil.copy shutil.copyfile shutil.copytree shutil.move shutil.rmtree shutil.which tempfile.mkdtemp tempfile.mkstemp urllib.request.urlopen urllib.request.urlretrieve"}
def refuse(name, works, was=None):
  """A call of Python that cannot work in an agent, or that would stop all of it, says what works. No file stands here, so without this a glob finds nothing and a path never exists. The library itself still calls what was."""
  def refused(*a, **k):
    if was and (by := sys._getframe(1).f_globals) is not names and by.get("__name__") not in furb.kits: return was(*a, **k)
    raise furb.Refused(f"{name}() does not work here. Use {works}")
  refused.was = was
  return refused

def close():
  """Refuse each such call in the modules that are here by now."""
  for works, those in INSTEAD.items():
    for name in those.split():
      at, _, k = name.rpartition(".")
      module, _, kind = at.rpartition(".")
      holder = sys.modules.get(at) or getattr(sys.modules.get(module), kind, None)
      if not at: names[k] = refuse(name, works)
      elif hasattr(holder, k): setattr(holder, k, refuse(name, works, getattr(getattr(holder, k), "was", None) or vars(holder)[k]))

def with_source(code, globals=None, locals=None, /, **k):
  """exec() as an agent has it: what it makes keeps its source, so a function is changed by its words alone, again and again, and a fault in it shows its line."""
  by = sys._getframe(1)
  if isinstance(code, str):
    furb._source(at := f"exec {hashlib.sha256(code.encode()).hexdigest()[:8]}", code)
    code = compile(code, at, "exec")
  exec(code, by.f_globals if globals is None else globals, locals if locals is not None else by.f_locals if globals is None else globals, **k)

def warned(message, *a, **k):
  """A call that nobody awaits did not run: the program that made it reads so."""
  name = f"{message}".split("'")[1:2] or ["it"]
  furb.print(f"{message}, so it did not run: await {name[0]}() for its result, or asyncio.create_task({name[0]}()) to let it run beside")

def begin(engine, kits, space):
  """Put furb into a sandbox. kits holds a name, a text and the settings for each kit, and space is the module in which the programs of the agent run."""
  global furb, names
  names = space
  furb = sys.modules["furb"] = types.ModuleType("furb")
  vars(furb).update(names=names, source=engine)
  lend()
  exec(compile(engine, "furb", "exec"), furb.__dict__)
  asyncio.tasks._GatheringFuture.__hash__ = furb.Call.__hash__ = turn
  names.update({m.__name__: m for m in LIBRARY})
  names.update({k: v for k, v in vars(furb).items() if k[0] != "_"}, furb=furb, exec=with_source)
  close()
  warnings.resetwarnings(); warnings.simplefilter("ignore"); warnings.filterwarnings("always", ".*was never awaited")
  warnings.showwarning = warned
  for kit in kits: furb.load(*kit)
  sources(sys._getframe(1).f_locals.get("text", ""))  # boot() of interpreter.c holds the text of this kernel under that name

def seal():
  """Shut the snapshot: each later import comes from the pinned library, and what stands here never moves."""
  sys.meta_path[:] = [m for m in sys.meta_path if m is not importlib.machinery.PathFinder] + [Library]
  sys.path_importer_cache.clear()
  gc.collect(); gc.freeze()
