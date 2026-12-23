"""furb: you, with a living Python. This is the code that runs under you."""
import ast, asyncio, contextvars, difflib, hashlib, inspect, linecache, random, re, traceback, types, typing
from collections import defaultdict

me = types.SimpleNamespace(name="", model="", cwd=".", used=0)
turns, news, asked = [], [], []  # what you read, as [name, text]: a reply is yours, a name with @ is a person
acts, prompts, hooks, kits, running = {}, {}, defaultdict(list), {}, {}
mine, word = contextvars.ContextVar("mine", default=None), contextvars.ContextVar("word", default="")
loop = asyncio.get_running_loop

class Refused(Exception):
  """What you asked cannot be, and why."""

class Text(str):
  """A file as you hold it: a str with its path. Each change gives a new Text, and write() puts it in place."""
  def __new__(cls, path, text="", before=None):
    self = super().__new__(cls, text)
    self.path, self.before = path, before
    return self
  @property
  def lines(self): return self.removesuffix("\n").split("\n") if self else []
  def replace(self, old, new, count=1):
    """old must stand there exactly count times. count=0 takes each."""
    seen = self.count(old)
    if not seen or count and seen != count: raise Refused(f"{self.path}: this stands there {seen} times: {old[:200]!r}")
    return Text(self.path, super().replace(old, new), self)
  def edit(self, lo, hi, text):
    """Put text in place of the lines lo to hi."""
    rows = self.lines
    if not 1 <= lo <= hi + 1 <= len(rows) + 1: raise Refused(f"{self.path} has {len(rows)} lines, and not {lo} to {hi}")
    rows[lo - 1:hi] = Text("", text).lines
    return Text(self.path, "\n".join([*rows, ""]), self)
  def insert(self, line, text): return self.edit(line, line - 1, text)
  def delete(self, lo, hi): return self.edit(lo, hi, "")
  def append(self, text): return self.insert(len(self.lines) + 1, text)
  def undo(self): return self if self.before is None else self.before
  def show(self, how):
    """Print the lines whose numbers how gives. @12 says that the next line is line 12."""
    rows = self.lines
    picked = {0, *how(rows)}
    out = [f"@{n}\n" * (n - 1 not in picked) + row for n, row in enumerate(rows, 1) if n in picked]
    print(f"{self.path}, {len(out)} of {len(rows)} lines\n" + cut("\n".join(out)))

def span(lo=1, hi=-1):
  """Show the lines lo to hi. A number below 0 counts from the end."""
  return lambda rows: range(1, len(rows) + 1)[lo - (lo > 0):hi if hi > 0 else hi + 1 or None]

def grep(pattern, around=0):
  """Show the lines that a regular expression finds, with so many around each."""
  return lambda rows: {m for n, row in enumerate(rows, 1) if re.search(pattern, row) for m in range(n - around, n + around + 1)}

def differs(old):
  """Show the lines that an older Text does not have."""
  return lambda rows: [n + 1 for op, _, _, a, b in difflib.SequenceMatcher(None, old.lines, rows).get_opcodes() if op != "equal" for n in range(a, b)]

def defined(*names):
  """Show each named definition whole, in any language that indents. With no name: the first line of each."""
  which, depth = "|".join(map(re.escape, names)) or r"\w+", lambda row: len(row) - len(row.lstrip())
  begins = re.compile(r"((pub(\([\w ]+\))?|async|export|default|unsafe|public|private|final|abstract)\s+)*(def|class|type|fn|struct|enum|trait|impl|mod|const|static|function|interface|func)\b"
    rf"[^=(]*?\b({which})\b" + rf"|({which})\b[^=(]*=(?!=)" * bool(names))
  def pick(rows):
    found = set()
    for n, row in enumerate(rows):
      if not begins.match(row.lstrip()): continue
      first = last = n
      while names and first and depth(rows[first - 1]) == depth(row) and re.match(r"\s*(@|#\[|///)", rows[first - 1]): first -= 1
      for m in range(n + 1, len(rows) if names else 0):
        if not rows[m].strip(): continue
        if depth(rows[m]) < depth(row) + (rows[m].lstrip()[0] not in ")]}"): break
        last = m
      found |= {*range(first + 1, last + 2)}
    return found
  return pick

class Out(Text):
  """What a command wrote, with its exit code."""
  code = 0

class Act(asyncio.Future):
  """What runs outside. It ends awaited or not, and no restart cuts it. A program that is stopped ends what it began and awaits, unless another one awaits it too."""
  heard, show, kit, what = False, None, None, None
  _asyncio_future_blocking = None  # so gather and wait_for cannot cancel it
  def __await__(self): return _awaits(self)
  def cancel(self, msg=None):
    if acts.pop(self.id, None): send("stop", self.id)
    return super().cancel(msg)

class Prompt:
  """What you were asked. Its state alone says who acts next. The room never closes, and asks only on news."""
  why = who = ""
  def __init__(self, id, shape, craft=()):
    self.id, self.shape, self.craft, self.ended = id, shape, [*craft], []
    self.news, self.called, self.loud, self.idle = id != "room", False, False, 0
  def live(self, those): return [x.id for x in [*those.values()] if x.by is self]
  @property
  def state(self):
    if "setup" in prompts and self.id != "setup" and not self.called: return "waits"
    if self.news: return "asks"
    if self.live(running): return "works"
    if self.live(acts): return "waits"
    return "rests" if self.id == "room" else "asks"

def heir(p):
  """Who hears for a prompt: itself, or the room once it has its answer. A command of a person is his to its end, and wakes nobody."""
  return p and (p if p.who else prompts.get(p.id) or prompts["room"])

def act(kind, *words, made=None, show=None, first=False):
  """Start something outside: each verb is one, and a kit makes its own. made turns the raw value into the result, and no model is asked while a first act runs."""
  a, p = Act(), heir(mine.get())
  a.id, a.by, a.made, a.show, a.space, a.first, a.since = send(kind, *words), p, made, show, contextvars.copy_context(), first, loop().time()
  a.what, a.kit, a.word = (kind, words), _maker(), word.get()
  acts[a.id] = a
  for f in hooks["act"]: start(f, kind, *words)
  return a

def bash(command, stdin="", timeout=600, ok=(0,), show=None):
  """Run a shell command in me.cwd, for its Out, stderr included. A code that ok lacks raises with the output."""
  def made(got):
    out = Out(f"$ {command[:80]}", got[1])
    out.code = got[0]
    if out.code not in ok: raise Refused(f"exit {out.code}: {command[:200]}\n{cut(out, 8000)}")
    return out
  return act("bash", command, stdin, timeout, me.cwd, made=made, show=show)

def read(path, show=None):
  """The Text of a file. Your program holds all of it, and you read the lines that show picks: none without one."""
  return act("read", path, me.cwd, made=lambda got: Text(path, got), show=show)
def write(path, text=None):
  """write(text) puts a changed Text in place and shows what changed. write(path, text) makes a file. It replaces only what yours was made from."""
  if text is None: path, text = path.path, path
  old = text
  while getattr(old, "before", None) is not None: old = old.before
  base = hashlib.sha256(old.encode()).hexdigest() if getattr(old, "path", "") == path else None
  return act("write", path, text, me.cwd, base, made=lambda _: Text(path, text), show=None if old is text else differs(old))

def files(paths: list, known=None, most=0, first=False):
  """The files at these paths, where * fits any name, as [path, text]. known maps a path to the sha256 of what you have, left out. most cuts each text."""
  return act("files", paths, known or {}, most, me.cwd, first=first)

def prompt(shape, message, to="", craft=()):
  """Ask a mind for a plain value of shape: str, bool, list[str], Literal["a", "b"], {"ok": bool, "why": str}. With no to, you answer it yourself later.
  craft holds its first replies, by you, so it starts with the work under way."""
  return act("prompt", to or me.name, shape if isinstance(shape, str) else re.sub(r"<class '(\w+)'>", r"\1", repr(shape)), message, [*craft])

def close(value=None, id=""):
  """Answer your prompt, or the one that id names. It ends no work: what runs goes on, and the room hears its end."""
  p = prompts.get(id) if id else mine.get()
  if not p or prompts.get(p.id) is not p: raise Refused(f"{id or p.id} is not open. Open: {', '.join(prompts)}")
  if p.id == "room": raise Refused("the room stays open: tell() answers there")
  if not fits(value, p.shape): raise Refused(f"{value!r:.200} is no {p.shape}")
  send("close", p.id, value)
  end(p)

def end(p):
  """Take a prompt away. What runs for it and a message that it never read go to the room."""
  del prompts[p.id]
  for a in [*acts.values()]: a.by = heir(a.by)
  room = prompts["room"]
  if p.called: room.called, room.news, room.idle, room.why = True, True, 0, ""

def stop(name):
  """End one program, one act, or a prompt with all that runs for it, by its name. All else goes on."""
  if one := (running | acts).get(name): one.cancel()
  elif p := prompts.get(name):
    send("stop", name)
    halt(p)
  else: raise Refused(f"nothing named {name} runs")

def halt(p):
  for one in [x for x in (running | acts).values() if x.by is p and not (x.id in acts and _foreign(x, p))]: one.cancel()
  if p.id != "room": end(p)

def tell(text, to="", about=""):
  """Speak to the room, or to one in it, about an act or a place such as "src/log.rs:12". Nobody reads what you print."""
  _new(mine.get(), text)
  send("tell", to, about, text)
  if not any(t[0] == word.get() and str(text) in t[1] for t in turns): say("told", str(text))

def forget(keep: list, text):
  """Your past changes only here: the parts that keep names, or that a function picks from turns, stay, and text stands for the rest. What people said and what you must answer stays by itself, and your names, programs and acts go on."""
  own = {id(t) for t in _picked(keep)}
  _leave([t for t in turns if id(t) in own or t[0] in prompts or t[0][0] == "@"], text)

def cut(text, most=40000):
  half = most // 2
  return text if len(text) <= most else f"{text[:half]}\n[{len(text) - most} characters hidden]\n{text[-half:]}"

def say(who, text):
  """Put a text in your next turn."""
  news.append([who, cut(text)])

def holds(name):
  """Whether a part of that name stands in what you read."""
  return any(t[0] == name for t in turns + news)

def print(*x, sep=" ", end=""):
  text = sep.join(map(str, x)) + end
  if p := mine.get(): p.loud = True
  _new(p, re.sub(r"\d+", "", text))
  say(f"from {word.get() or me.name}", text)

def on(*kinds):
  """Run a function after each event of these kinds, or at each "act", as a kit does."""
  def put(f):
    for k in kinds: hooks[k].append(f)
    return f
  return put

def start(f, *x):
  """Run a hook: its acts belong to no prompt, and its fault stops nothing."""
  async def safe():
    try:
      got = f(*x)
      if asyncio.iscoroutine(got): await got
    except Exception as e: say(f.__name__, "".join(traceback.format_exception(e, limit=-3)))
  back = mine.set(None)
  loop().create_task(safe()).kit = f.__module__
  mine.reset(back)

def hear(kind, *words):
  """The one way in: the same events always make the same you."""
  match [kind, *words]:
    case ["born", *how]: _born(*how)
    case ["prompt", id, shape, text, craft]:
      prompts[id] = Prompt(id, eval(shape, {"typing": typing}), craft)
      say(id, f"{text}\n[close with {shape}]")
    case ["say", who, to, about, text]:
      if to != "@people":
        p = prompts.get(to) or prompts["room"]
        p.news, p.idle, p.why, p.called = True, 0, "", p.called or who[0] == "@"
      say(who + " to @people" * (to == "@people") + (about and f" about {about}"), text)
    case ["kit", name, code, *given]: _change(name, code, *given)
    case ["set", "model", value, *_]: _take(value)
    case ["command", who, line, *why]: _order(who, line, *why)
    case ["stop", id] if id in prompts: halt(prompts[id])
    case ["stop", id] if id in acts | running: stop(id)
    case ["done", id, value, error] if id in acts: done(acts.pop(id), value, error)
  for f in hooks[kind]: start(f, *words)
  _offer()

def done(a, value, error=None):
  a.heard |= bool(a._callbacks)
  try:
    if error: raise Refused(error)
    if a.made: value = a.made(value)
    if a.show: a.space.run(value.show, a.show)
    a.set_result(value)
  except Exception as why: a.set_exception(why)
  if a.by and a.first: a.by.why = "" if a.by.called else error or ""
  else: _new(a.by, a.what, "failed" if a.exception() else value)
  if (a.exception() or not a.first) and a.by:
    a.by.ended.append(a)
    wake(a.by)
  elif a.exception() and not a.heard: say(a.id, str(a.exception()))

def wake(p):
  """An act that ended is told once no word of its prompt runs: one may await it."""
  if p.live(running): return
  for a in p.ended:
    if not a.heard:
      heir(p).news, p.loud = True, False
      got = a.exception() or a.result()
      told = (cut(a.what[1][2], 400) + "\n" if a.what[0] == "prompt" else "") + (f"{got.path} is done" if type(got) is Text else str(got))
      if a.exception() or not a.show: say(a.id, told)
      if p.who: a.space.run(send, "tell", p.who, p.id, cut(f"{a.id}: {told}".strip()))
  p.ended.clear()

def outside():
  """The acts that the world ends, which a prompt to yourself is not."""
  return [a for a in acts.values() if a.id not in prompts]

def waits(p):
  """What can wake a prompt: its own acts, else the reply that it queues behind, else all that a word of it may await."""
  q = prompts.get("setup", p)
  works = q.live(running)
  return p.live(acts) or q.live(acts) or [a.id for a in outside() if a.first or works] + ["clock"] * bool(works and loop().timers)

def kit(name):
  """Load a kit: code that runs under you and stays. You read what each of its verbs does. A person can turn one off at any moment, so ask when you need it: if "x" in kits: kits["x"].verb()."""
  return act("kit", name)

def config(key="", value="", *, place=""):
  """The settings of furb and its kits, each with what it does and the file that gives it, or one of them. With a value it is set, which acts at once. Each function here is a command too: a person says /config model opus."""
  return act("config", key, value, place)

def model(name):
  """Take another model from your next reply on, such as "opus/high"."""
  return act("model", name, made=_take)

def reload():
  """Take furb and its kits as their files are now. Work goes on."""
  return act("reload")

def turn():
  """The only place that asks a model. One reply at a time, so your turns only grow and stay cached. Who a person called comes first, and who was asked last waits longest."""
  p = next((p for p in sorted(prompts.values(), key=lambda p: not p.called) if p.state == "asks"), None)
  if not p or any(a.first for a in acts.values()): return
  prompts[p.id] = prompts.pop(p.id)
  back, idle, p.news, p.called = mine.set(p), p.idle + 1, False, False
  if not _stuck(p, idle):
    now = loop().time()
    runs = [f"{x.id} ({now - x.since:.0f} s)" for x in (running | acts).values() if heir(x.by) is p]
    turns.extend([*news, ["turn", f"{p.id} is yours{': tell() speaks there' * (p.id == 'room')}{', and for it run ' * bool(runs)}{', '.join(runs)}"]])
    news.clear()
    if p.craft: a = act("craft", p.craft.pop(0), first=True)
    else:
      same = _same()
      asked[:] = turns
      a = act("reply", me.model, same, turns[same:], first=True)
      p.idle = idle
    a.made = lambda got: answer(a, *got)
  mine.reset(back)
  return True

def answer(a, code, used, *_):
  p, name = a.by, a.id
  me.used = used or me.used
  turns.append([name, code])
  running[name] = task = loop().create_task(run(p, name, code))
  task.id, task.by, task.since = name, p, loop().time()

async def run(p, name, code):
  """One program of yours. A raise ends it alone."""
  mine.set(p)
  word.set(name)
  linecache.cache[name] = len(code), None, code.splitlines(True), name
  try:
    got = eval(compile(code, name, "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), names)
    if got: await got
  except asyncio.CancelledError as x: say(f"from {name}", f"stopped {x}")
  except BaseException as x:
    heir(p).news = True
    say(f"from {name}", "".join(traceback.format_exception(x, limit=-3)))
  del running[name]
  if p.loud: p.news, p.loud = True, False
  wake(p)

# What follows is in no text that you read at your start. await read("furb:text/engine.py", defined()) names it.

def free():
  """Stop each program that nothing can wake, and give them. The kernel asks until none is left, since one can wait again as it stops."""
  if outside() or loop().timers: return []
  stuck = [t for t in running.values() if not heir(t.by).live(acts)]
  for t in stuck: t.cancel("since nothing that runs can wake it")
  return stuck

def _awaits(a):
  """Each await has a future of its own, so a stop of one leaves the others. The act belongs to the program that began it, then to one that still awaits it, and the last of these takes it along when it is stopped."""
  own = loop().create_future()
  go = lambda _: own.done() or own.set_result(None)
  a.add_done_callback(go)
  try: yield from own
  except asyncio.CancelledError:
    a.remove_done_callback(go)
    if a.word == word.get():
      a.word = next((c.get(word) for _, c in a._callbacks or ()), None)
      if a.word is None: a.cancel()
    raise
  a.heard = True
  return a.result()

def _foreign(a, p):
  """Whether a program that is not of this prompt awaits an act."""
  return any(heir(c.get(mine)) is not p for _, c in a._callbacks or ())

def _same():
  """How many of its turns the model was asked with before, which its provider has in its cache. A past that was cut keeps fewer."""
  return next((n for n, (old, now) in enumerate(zip(asked, turns)) if old is not now), min(len(asked), len(turns)))

def _picked(keep):
  """The parts of turns that keep picks: those that it names, or those that a function gives back."""
  if not callable(keep):
    if not isinstance(keep, (list, tuple, set)): raise Refused(f"keep takes names, or a function from turns to those that stay, and not {keep!r}")
    return [t for t in turns if {t[0], t[0].removeprefix("from ")} & {*keep}]
  stay, known = [*keep([*turns])], {id(t) for t in turns}
  if any(id(t) not in known for t in stay): raise Refused("a filter picks parts of the turns that it is given, and makes none")
  return stay

def _leave(stay, text):
  """The one place where a past changes. What stands before the first part that goes is what a provider still has in its cache, so the text comes after it."""
  own = {id(t) for t in stay}
  at = next((n for n, t in enumerate(turns) if id(t) not in own), len(turns))
  turns[at:] = [["past", text]] + [t for t in turns[at:] if id(t) in own]
  me.used = 0
  send("forget", [t[0] for t in stay], text)
  for f in hooks["forget"]: start(f)

def _born(name, model, given=None):
  """A mind begins, fresh or as a copy, which leaves to its source all that runs and all that it was asked. The programs that its maker wrote for it run before anybody asks it, so minds that begin alike read the same at their start."""
  was, me.name, me.model, me.given = me.name, name, model or me.model, given or {}
  random.seed()
  for old in acts, prompts, news: old.clear()
  if was: say("born", f"You are {name} from here on, a copy of {was}. What {was} was asked stays with it{', and so does what runs: ' * bool(running)}{', '.join(running)}. Answer what you are asked after this.")
  detach()
  prompts["room"] = Prompt("room", None)
  if craft := me.given.get("craft"): hear("prompt", "setup", "None", "Your setup, by who made you.", [*craft, "close()"])

def mind(name, source="", model="", given=None, made=None):
  """Begin another mind, for its name, which gets a number when it is taken: a fresh one, or a copy of source as the log holds it at the end of this step, on the model of source. It finds given in me.given."""
  return act("mind", name, source, model or ("" if source else me.model), given, made=made)

def minds():
  """Each mind of the session: its name, its source, its model, what its last reply read, what it is asked, and what each prompt waits for."""
  return act("minds")

def retire(name):
  """End a mind: what runs for it stops, who waits for it hears so, and its room is given back. Its past stays: await read("mind:reader", span(-40))."""
  return act("retire", name)

_offered = []

def cost():
  """What each mind of the session spent on each model, in tokens."""
  return act("cost")

_seen = set()

def _new(p, *what):
  """What a prompt never had before is progress, so its count of idle replies falls. The same act with the same end is none, and an act that fails again is none whatever it says."""
  key = hash(repr(what))
  if p and key not in _seen: p.idle = 0
  _seen.add(key)

def _stuck(p, idle):
  """Three replies that brought nothing new are told to the mind. Six, or three that failed, or one that needs a person, are asked of who gave the task: another mind, or the people."""
  if idle > 6 or p.why and (idle > 3 or p.why.startswith("needs a person")):
    asker = p.id.partition(".")[0] if "." in p.id and not p.why.startswith("needs a person") else "@people"
    prompt(str, f"{p.id} cannot go on: {p.why.strip() or 'six replies brought nothing new'}. What now?", asker)
    p.idle, p.why = 0, ""
    return True
  if idle == 4: say("idle", "Three replies brought nothing new. Try another way, wait in one program, or close(Refused(why)).")

def _take(name):
  """Another model answers from now on, also what waits for the one before, such as at its limit."""
  if name != me.model:
    me.model = name
    for a in [a for a in acts.values() if a.id.startswith("reply")]:
      if a.by: a.by.news = True
      a.cancel()
  return name

def _tasks(): return sorted(asyncio.all_tasks(), key=lambda t: (len(t.get_name()), t.get_name()))

def _maker():
  """The space whose code runs now: that of a kit, which takes what it made along when it goes, or yours."""
  f = inspect.currentframe()
  while f and f.f_globals.get("__name__") == __name__: f = f.f_back
  return f and f.f_globals.get("__name__")

def load(name, code, settings=None):
  """Run a kit, or its next version, over the names of furb, and give what it binds. When it raises, the version before stays."""
  old = {k: [*fs] for k, fs in hooks.items()}
  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]
  new = types.ModuleType(name)
  space = vars(new)
  space.update({**globals(), "__name__": name, "source": code, "settings": settings or {}})
  had = dict(space)
  try: exec(compile(code, name, "exec"), space)
  except BaseException:
    hooks.clear()
    hooks.update(old)
    raise
  new.__all__ = [k for k, v in space.items() if k[0] != "_" and had.get(k) is not v]
  _drop(name)
  kits[name] = new
  names.update({k: space[k] for k in new.__all__})
  return {k: space[k] for k in new.__all__}

def _drop(name):
  """Take back the names that a kit gave, but not one that has another value by now."""
  old = kits.pop(name, None)
  for k in getattr(old, "__all__", ()):
    if names.get(k) is getattr(old, k): del names[k]
    if k in globals(): names.setdefault(k, globals()[k])

def teach(name, code, settings=None):
  """Load a kit and say what each of its verbs does."""
  new = load(name, code, settings)
  if told := "\n".join(f"{k}{inspect.signature(v)}: {inspect.getdoc(v)}" for k, v in new.items() if isinstance(v, types.FunctionType)): say(f"kit {name}", told)

def _change(name, code, settings=None):
  """A kit comes, changes, or goes when it has no code. New settings alone run nothing again."""
  old = kits.get(name)
  if code is None: _off(name) if old else None
  elif getattr(old, "source", None) == code: old.settings = settings or {}
  else:
    try: (load if old else teach)(name, code, settings)
    except Exception as why: say(f"kit {name}", f"this text does not run, so {'the one before stays' if old else 'it brings nothing'}: {why!r}")

def _off(name):
  """A kit goes with its hooks, its verbs, its programs and its acts. What it kept in me stays, for when it comes back."""
  old, gone = kits[name], [*_verbs(kits[name])]
  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]
  _drop(name)
  for t in _tasks():
    if name in (getattr(t, "kit", None), getattr(t.get_coro().cr_frame, "f_globals", {}).get("__name__")): t.cancel()
  vars(old)["__name__"] = ""  # what its programs still do as they stop, such as the end of a mind, is not taken from them
  for a in [a for a in acts.values() if a.kit == name]:
    send("stop", a.id)
    done(acts.pop(a.id), None, f"the kit {name} was turned off")
  say(f"kit {name}", f"it was turned off, so these are gone: {', '.join(gone) or 'its hooks'}")

def _verbs(kit):
  """What a kit gives to call: each function that is no hook."""
  hooked = [f for fs in hooks.values() for f in fs]
  return {k: f for k in getattr(kit, "__all__", ()) if isinstance(f := getattr(kit, k), types.FunctionType) and f not in hooked}

def _actions():
  """Each function that a person can call: those of furb, and the verbs of each kit."""
  return {k: globals()[k] for k in "bash read write files prompt close stop tell forget kit config model reload cost minds retire".split()} | {k: f for one in kits.values() for k, f in _verbs(one).items()}

def _kind(t):
  """What a person reads of a type."""
  return {str: "text", bool: "yes or no", int: "number", float: "number", list: "list of texts"}.get(t, "any")

def _words(f):
  """The words that a command takes, with the type of each: its annotation, else the type of its default, else a text."""
  return [(p, p.annotation if p.annotation is not p.empty else str if p.default is p.empty else type(p.default)) for p in inspect.signature(f).parameters.values()]

def _offer():
  """Say what can be called as a command, when that changed."""
  now = [me.name, source, *(getattr(k, "source", k) for k in kits.values())]
  if now == _offered: return
  _offered[:] = now
  shape = lambda p, t: {"name": p.name, "type": _kind(t), "must": p.default is p.empty} | ({} if p.default is p.empty else {"default": p.default})
  send("commands", [{"name": "run", "about": "Run Python in this mind.", "words": [{"name": "code", "type": "text", "must": True}]}]
    + [{"name": k, "about": (inspect.getdoc(f) or "").partition("\n")[0], "words": [shape(p, t) for p, t in _words(f)]} for k, f in _actions().items()])

def _order(who, line, why=""):
  """A person calls a function. No model is asked, and you read of it in your next turn."""
  name = f"command{loop().row}"
  p = Prompt(name, None)
  p.who = who
  say(name, f"{who} gave {line}")
  running[name] = task = loop().create_task(run(p, name, f"await furb._called({who!r}, {line!r}, {why!r})"))
  task.id, task.by, task.since = name, p, loop().time()

async def _called(who, line, why=""):
  """Run a command, and tell who gave it what came of it."""
  own, (name, _, rest) = word.get(), line.removeprefix("/").partition(" ")
  try:
    if why: raise Refused(why)
    got = await _play(own, rest) if name == "run" else _call(name, rest.strip())
    if inspect.isawaitable(got): got = await got
    told = "" if got is None else got if isinstance(got, str) else repr(got)
  except asyncio.CancelledError as x: told = f"it was stopped {x}".strip()
  except Refused as x: told = str(x)
  except BaseException as x: told = "".join(traceback.format_exception_only(x)).strip()
  seen = [t[1] for t in turns + news if t[0] == f"from {own}"]
  if told: say(f"from {own}", cut(told, 2000))
  send("tell", who, own, cut("\n".join([*seen, told]).strip()) or "done")

async def _play(name, code):
  """Run Python, and give the value of its last line."""
  tree = ast.parse(code, name)
  last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
  for part, how in (tree, "exec"), (last and ast.Expression(last.value), "eval"):
    got = part and eval(compile(part, name, how, ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), names)
    if inspect.iscoroutine(got): got = await got
  return got

def _call(name, rest):
  """Call a function with the words of a line. key=value stands before or after the others, and the last of those takes the rest."""
  f = _actions().get(name)
  if not f: raise Refused(f"no command has the name /{name}")
  all_, given = _words(f), {}
  key = "|".join(p.name for p, _ in all_) or "$^"
  while m := re.match(rf"({key})=(\S*)(\s+|$)", rest) or re.search(rf"(?:^|\s+)({key})=(\S*)()$", rest):
    given[m[1]] = m[2]
    rest = rest[m.end():] if m.start() == 0 else rest[:m.start()]
  plain = [p for p, _ in all_ if p.name not in given and p.kind is not p.KEYWORD_ONLY]
  takes = [p for p in plain if p.default is p.empty] or plain
  if rest and not takes: raise Refused(f"/{name} takes no more words, and not {rest!r}")
  given |= zip([p.name for p in takes], rest.split(None, len(takes) - 1) if rest else [])
  return f(**{p.name: _typed(p.name, t, given[p.name]) for p, t in all_ if p.name in given})

def _typed(name, kind, said):
  """A word of a command as the type that the function takes."""
  if kind is str: return said
  if kind is bool and said in ("yes", "on", "true", "True", "no", "off", "false", "False"): return said in ("yes", "on", "true", "True")
  if kind is list and said[:1] != "[": return said.split()
  try: got = ast.literal_eval(said)
  except (ValueError, SyntaxError): got = said
  if _kind(kind) != "any" and not isinstance(got, (int, float) if kind in (int, float) else kind): raise Refused(f"{name} takes {_kind(kind)}, and not {said!r}")
  return got
