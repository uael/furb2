"""furb: you, with a living Python. This is all the code that runs under you.

Your reply is one Python program, with no fence and no prose: a thought is a comment. Each statement runs as soon as it is whole, while you write the next, and a fault ends the reply. It runs in a module that never ends: each name that you bind stays, and hides a verb of that name until you del it. As in a REPL, you see what you print and the value of a bare expression, and else only faults and what others say.

- You reach the world by calls alone: bash, read, write, ask. A call starts when you make it, and await gives its result. Make together all that can run together, then await asyncio.gather(*calls). One that you leave running wakes you at its end, so never sleep and look again.
- Do in one program all that needs no judgment: loop, branch, try the next candidate, prove, answer. What fails raises, so what stands behind it runs only when it held. End your reply only where you must see something first.
- Each reply reads all your past again, so look at little: `await read("src/log.rs", defined())` shows the shape of a file, defined("receive") one definition, grep("TODO", 2) and span(1, 80) lines. Your program holds the whole file: `t = await read("a.py")`, then `await write(t.replace(old, new).edit(12, 14, new))`. A change of forty files is one loop.
- While you owe an answer and nothing runs, you are asked again at once. Answer once what you saw proves it, or answer(Refused(why), id) with what blocks it, who can act and what you tried.
- People speak at any time. Answer with say(), the result first, in one to three plain sentences, and before long work. Nobody reads what you print.
- Ask what code cannot decide. Another agent knows only what you tell him, and his answer is a claim until you see what shows it.
- Before a step that nobody can undo, look in a reply of its own at what it takes.
"""
me = types.SimpleNamespace(name="", model="", cwd=".", sent=0, idle=0, anew=False)
history, seen = [], set()  # your past as [name, text], of which the model has the first me.sent, and each text that ever came
calls, asks, running, kits = {}, {}, {}, {}  # by name: what is open outside, the type of each answer that you owe, your programs
news, held, hooks = set(), set(), collections.defaultdict(list)  # the names in history that wake you, and of what is paused
program = contextvars.ContextVar("program", default="")

class Refused(Exception):
  """What you asked cannot be, and why."""

class Text(str):
  """A file as you hold it: a str with its path. Each change gives a new Text for write()."""
  def __new__(cls, path, text="", disk=None):
    self = super().__new__(cls, text)
    self.path, self.disk = path, text if disk is None else disk
    return self
  def __repr__(self): return f"{self.path}, {len(self.lines)} lines"
  @property
  def lines(self): return self.removesuffix("\n").split("\n") if self else []
  def replace(self, old, new, count=1):
    """old must stand there exactly count times. count=0 takes each."""
    if not (n := self.count(old)) or count not in (0, n):
      near = difflib.get_close_matches(min(old.split("\n"), key=self.count), self.lines, 3, 0.5)
      raise Refused(f"{self.path}: this stands there {n} times: {old[:200]!r}. The nearest lines: {near}")
    return Text(self.path, super().replace(old, new), self.disk)
  def edit(self, lo, hi, text):
    """Put text in place of the lines lo to hi."""
    rows = self.lines
    if not 1 <= lo <= hi + 1 <= len(rows) + 1: raise Refused(f"{self!r}, and not {lo} to {hi}")
    rows[lo - 1:hi] = Text("", text).lines
    return Text(self.path, "\n".join([*rows, ""]), self.disk)
  def insert(self, line, text): return self.edit(line, line - 1, text)
  def append(self, text): return self.insert(len(self.lines) + 1, text)
  def show(self, how):
    """The lines whose numbers how gives, as span, grep, defined or a function of yours. @12 says that the next line is line 12."""
    rows, here = self.lines, {0, *how(self.lines)}
    lines = [f"@{n}\n" * (n - 1 not in here) + row for n, row in enumerate(rows, 1) if n in here]
    return "\n".join([f"{self.path}, {len(lines)} of {len(rows)} lines", *lines])

def span(lo=1, hi=-1):
  """The lines lo to hi, or -40 to the end."""
  return lambda rows: range(1, len(rows) + 1)[lo - (lo > 0):hi if hi > 0 else hi + 1 or None]

def grep(pattern, around=0):
  """The lines that a regular expression finds, with so many around each."""
  return lambda rows: {m for n, row in enumerate(rows, 1) if re.search(pattern, row) for m in range(n - around, n + around + 1)}

def defined(*names):
  """Each definition of these names whole, in any language that indents. With no name: the first line of each."""
  head = rf"(\s*)(?:[\w()]+ )*?(?:def|class|fn|func|function|struct|enum|trait|impl|mod|type|interface|const)\b(?: \(.*?\))?[^(={{:;]*?\b(?:{'|'.join(names) or r'\w+'})\b"
  def how(rows):
    for n, row in enumerate(rows, 1):
      if m := re.match(head, row):
        body = itertools.takewhile(re.compile(rf"{m[1]}[\s)\]}}{{]|\s*$").match, rows[n:] if names else ())
        yield from range(n, n + 1 + len([*body]))
  return how

class Out(Text):
  """What a command wrote, stderr included, with its exit code."""
  shown, code = False, property(lambda self: self.disk)
  def __repr__(self): return super().__repr__() if self.shown else f"{self.path}\n{shorten(self, 4000) or 'It wrote nothing'}"

class Call(asyncio.Future):
  """What runs outside. It ends awaited or not, and no restart cuts it. Its name is bound: `await bash12` works in each later reply."""
  heard, rest = False, ""
  def __init__(self, id, made=None, show=None):
    super().__init__()
    self.id, self.made, self.show, self.program, self.parts = id, made, show, program.get(), asyncio.Queue()
  def __repr__(self): return self.id
  def __await__(self):
    self.heard = True
    return (yield from super().__await__())
  def cancel(self, msg=None):
    if self.id in calls and not self.done():
      self.heard = True
      send("stop", self.id)
    return super().cancel(msg)

def call(kind, *words, made=None, show=None):
  """Start something outside: each verb is one, and a kit makes its own. made, a verb too, builds the result from the values that come."""
  id = send(kind, *words)
  calls[id] = names[id] = a = Call(id, made, show)
  return a

def bash(command, stdin="", timeout=600, ok=(0,), show=None):
  """Run a shell command in me.cwd, for its Out. A code that ok lacks raises with both ends of the output, but for a search that finds nothing. ok=None takes each, for a failure that you read and go on from."""
  return call("bash", command, stdin, timeout, me.cwd, ok, made=Out, show=show)

def read(path, show=None):
  """The Text of a file or of a def, or the names in a folder. Your program holds it whole, and you read the lines that show picks: none without one."""
  code = callable(path) and inspect.getsource(path)
  if code: path = f"furb://{path.__module__}/{path.__qualname__}"
  return call("read", path, me.cwd, code, made=Text, show=show)

def write(path, text=None):
  """write(text) puts a changed Text in place, also that of a def, and write(path, text) makes a file. You see its lines that stood neither there nor in your program. It is refused when somebody changed the same lines since you read them."""
  text = path if text is None else Text(path, text, "")
  old, code = {*text.disk.split("\n")}, source(program.get())
  return call("write", text.path, text, me.cwd, text.disk, made=Text, show=lambda rows: [n for n, row in enumerate(rows, 1) if row not in old and row not in code])

def ask(answer_type, message, to=""):
  """Ask yourself, or with to="@people" a person and to="judge" another agent, for a plain value of answer_type: str, bool, list[str], typing.Literal["a", "b"], {"ok": bool, "why": str}."""
  return call("ask", to or me.name, typed(answer_type), message)

def answer(value, id):
  """End an ask that you owe, and no work: what runs goes on."""
  if id not in asks or not fits(value, asks[id]): raise Refused(f"You owe {asks}, and {value!r:.200} is no answer to {id}")
  del asks[id]
  news.discard(program.get())
  send("answer", id, value)

def say(text, to="", about=""):
  """Speak to your project, or to one, about a call or a place like "src/log.rs:12". Only what you print after it asks you again."""
  news.discard(program.get())
  send("say", to, about, str(text))

def stop(name=""):
  """End a program or a call, such as "bash12", or all else that runs."""
  for k, one in [*running.items(), *calls.items()]:
    if k == str(name) or not name and k != program.get():
      held.discard(k)
      one.cancel(f"by {program.get()}")
  send("stop", str(name))

def pause(name=""):
  """Hold a program, a call or an ask, or yourself, until resume(name): what it began may end, and nothing new begins."""
  held.add(str(name))
  send("pause", str(name))

def resume(name=""):
  held.remove(str(name))
  send("resume", str(name))

def forget(keep=(), text=""):
  """Cut your past: text stands for what goes. Words of people, what you owe or have not read, other programs that run and the parts that keep names stay. Once no program runs you begin anew, in the newest furb: calls go on, and your defs, plain values and Texts are there."""
  stay = {*keep, *asks, *news, *running} - {program.get()}
  history[:] = [*(t for t in history if first(t) or t[0][0] == "@" or t[0].split()[-1] in stay), ["past", text]]
  me.sent, me.anew = 0, True

def first(row): return bool(re.match("(program )?first", row[0]))

async def begin(state):
  """You begin: at birth, and anew after forget(). Before a model is asked, your first programs run: one shows the verbs of your kits and what you defined with a docstring, and a kit tells in FIRST what is so now."""
  running["first"], lost = asyncio.current_task(), unpack(state)
  me.sent, me.anew, history[:] = 0, False, [t for t in history if not first(t)]
  if lost: tell("past", f"These names could not cross: {', '.join(lost)}")
  for n, code in enumerate(["for _ in (*kits.values(), names): print(face(_))", *(code for kit in kits.values() for code in kit.get("FIRST", ()))]):
    written(a := Call(f"first{n}"), code)
    written(a, "")
    await run(a)
  history.sort(key=lambda t: not first(t))
  del running["first"]

def shorten(text, most=40000):
  half = most // 2
  return text if len(text) <= most else f"[A PART: the first and last {half} of {len(text)} characters. Its [{half}:{-half}] is the rest]\n{text[:half]}\n[..]\n{text[-half:]}"

def tell(who, what, by=""):
  """Put a text into your past, a Text by its name and size. What came of a reply wakes you."""
  text = shorten(repr(what) if isinstance(what, Text) else str(what))
  history.append([who, text])
  if (by or who)[:5] == "reply": news.add(who)
  if (bare := re.sub(r"\d", "", text)) not in seen: me.idle = seen.add(bare) or 0
  send("told", who, text)

def print(*x, sep=" ", end=""): tell(program.get() or me.name, sep.join(map(str, x)) + end)

def on(kind):
  """Run a function after each event of this kind, or on("call") at each call of yours."""
  return lambda f: hooks[kind].append(f) or f

def start(f, *words):
  """Run a function beside all else: its fault is told and stops nothing."""
  async def apart():
    program.set("")
    try:
      if inspect.isawaitable(got := f(*words)): await got
    except Exception as x: loop.call_exception_handler({"exception": x})
  loop.create_task(apart(), name=f.__module__)

def kit(name):
  """Load a kit: more verbs, which you read then."""
  return call("kit", name)

def load(name, code="", **given):
  """A kit is a program that stays, in a module of its own: it hooks itself in by on(), and what it binds is a verb for all. With no code it goes."""
  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]
  for t in asyncio.all_tasks(): t.get_name() == name and t.cancel()
  kits[name] = {"__name__": name, "__builtins__": verbs, **given}
  define(name, code, kits[name])
  tell(f"kit {name}", face(kits[name]) or "It is off")
  if not code: del kits[name]
  share()

def receive(kind, *words):
  """The one way in: the same events always make the same you."""
  match [kind, *words]:
    case ["begin", state]: loop.create_task(begin(state))
    case ["say", who, text, *wants]:
      me.idle = 0
      if wants: asks[who] = wants[0]  # an ask is words that want a value of this type
      tell(who, text, "reply")
    case ["run", code]: loop.create_task(run(call("run", code)))  # as stop("bash12") of a person
    case ["wrote", id, text] if id in calls: written(calls[id], text)
    case ["done", id, value, error] if id in calls and not calls[id].done():
      a = calls[id]
      a.heard |= bool(a._callbacks)  # so gather() awaits
      try:
        if error: raise Refused(error)
        if a.made: value = a.made(*value)
        if a.show:
          value.shown = True
          tell(a.program or id, value.show(a.show))
        a.set_result(value)
      except Exception as x: a.set_exception(x)
  for f in hooks[kind]: start(f, *words)

def ask_model():
  """After each event, the one place that asks a model: when something new came, or when nothing can wake you while you owe an answer or a program runs. One reply is written at a time, and one beside it for a person."""
  for a in [a for a in calls.values() if a.done() and a.program not in running]:
    del calls[a.id]
    if not a.heard and (got := a.exception() or a.result()) is not None: tell(a.id, got, a.program)
  if me.anew and not running: return send("begin", pack())
  new, outside = news - running.keys(), [a.id for a in calls.values() if a.program and not a.done() and a.id not in asks]
  if "" in held or "first" in running or sum(id[:5] == "reply" for id in outside) > any(re.match("@|reply", who) for who in new): return
  if not (new or {*asks, *running} - held and not (outside or sleeps())): return
  news.clear()
  me.idle += 1
  if me.idle % 4 == 0:
    ask(str, "My last replies brought nothing new. What now?", "@people").program = "reply"
    return
  history.append(["turn", f"{time.asctime(time.gmtime(loop.time()))} UTC, in {me.cwd}. You owe: {', '.join(asks)}. What runs: {', '.join(running | dict.fromkeys(outside))}"])
  loop.create_task(run(call("reply", me.model, me.sent, history[me.sent:])))
  me.sent = len(history)

async def run(a):
  """One program, statement by statement as it is written. A raise ends it alone, and what ran stays."""
  program.set(a.id)
  running[a.id], a.program, a.heard, code = asyncio.current_task(), a.id, True, ""
  try:
    while part := await a.parts.get():
      row, line, code = 0, code.count("\n"), source(a.id, code + part)
      history.append([f"program {a.id}", part])
      for node in ast.parse("\n" * line + part, a.id).body:
        row, before = loop.row, len(calls)
        got = eval(compile(ast.Interactive([node]), a.id, "single", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), names)
        if got: await got
  except asyncio.CancelledError as x: tell(a.id, f"stopped {x}")
  except BaseException as x:
    for one in [*calls.values()][before:] if row == loop.row else (): one.cancel()  # a statement that raised before it waited began nothing
    tell(a.id, fault(x))
  a.cancel()
  del running[a.id]

def fault(x):
  """A fault without the lines of furb and of the library."""
  return re.sub(r'  File "(furb"|kernel|[/<]).*\n(    .*\n)*', "", "".join(traceback.format_exception(x)))
