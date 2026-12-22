"""furb: you, with a living Python.

Your reply is one Python program, with no fence and no prose. It runs at once in a module that never ends, so each name that you bind
stays for your later replies. The pure modules of the standard library are bound already. You see what you print, what you raise and
what others say, and nothing else. The code below is the code that runs under you: read it, and make it better with change().

- You reach the world by acts alone: bash, read, write, edit, prompt. An act starts when you make it, and await gives its result. Make
  together all that can run together, then await asyncio.gather(*acts). Tasks, timeouts and queues of asyncio work as you know them.
- Do in one program all that needs no judgment: loop, branch, try the next candidate, prove. A step that comes again becomes a def.
  End your reply only where you must see what you print.
- Print little: each reply reads all your turns again. Print a file that you will change whole, and else the part that you judge.
- A prompt asks a mind for a value. Answer yours with close(value) once what you saw proves it done, or names what blocks it.
- Ask what code cannot decide: prompt(bool, question) asks yourself, to=await chain("judge") a fresh mind, to="@people" a person.
- The room is where people talk, many at once. Answer there with tell(), and start work without leaving them to wait.
- An act that you leave running wakes you at its end, and act.cancel() stops it.
- A mistake is worth more than its repair: find what let it happen and change that, here or in a kit, with a test that failed before.
"""
import ast, asyncio, contextvars, linecache, random, re, traceback, types, typing
from collections import defaultdict

me = types.SimpleNamespace(name="", model="", cwd=".", used=0)
turns, news, asked = [], [], []  # what you read, as [name, text]: a reply is yours, a name with @ is a person
acts, prompts, hooks = {}, {}, defaultdict(list)
mine = contextvars.ContextVar("mine", default=None)

class Refused(Exception):
  """What you asked cannot be, and why."""

class Out(str):
  """What a command wrote, with its exit code."""
  code = 0

class Act(asyncio.Future):
  """Something that runs outside. It ends whether you await it or not, and no restart cuts it."""
  heard = False
  def __await__(self):
    self.heard = True
    return (yield from super().__await__())
  def cancel(self, msg=None):
    if acts.pop(self.id, None): send("stop", self.id)
    return super().cancel(msg)

class Prompt:
  """What you were asked. Its state alone says who acts next, so none can rest with nobody to wake it. The room never closes, and asks only on news."""
  def __init__(self, id, shape, craft=()):
    self.id, self.shape, self.craft, self.words, self.ended = id, shape, [*craft], set(), []
    self.news, self.loud, self.idle = id != "room", False, 0
  @property
  def state(self):
    if self.news: return "asks"
    if self.words: return "works"
    if any(a.by is self for a in acts.values()): return "waits"
    return "rests" if self.id == "room" else "asks"

def heir(p):
  """Who hears for a prompt: itself, or the room once it has its answer."""
  return p and (prompts.get(p.id) or prompts["room"])

def act(kind, *words, made=None, first=False):
  """Start something outside. Each verb is one of these, and a kit makes its own. made turns the raw value into the result, and no model is asked while a first act runs."""
  a, p = Act(), heir(mine.get())
  a.id, a.kind, a.by, a.made, a.first = send(kind, *words), kind, p, made, first
  if p: p.idle = 0
  acts[a.id] = a
  for f in hooks["act"]: start(f, kind, *words)
  return a

def bash(command, stdin="", timeout=600, ok=(0,)):
  """Run a shell command in me.cwd, for its Out, stderr included. A code that ok lacks raises with the output."""
  def made(got):
    out = Out(got[1])
    out.code = got[0]
    if out.code not in ok: raise Refused(f"exit {out.code}: {command[:200]}\n{cut(out, 8000)}")
    return out
  return act("bash", command, stdin, timeout, me.cwd, made=made)

def read(path): return act("read", path, me.cwd)
def write(path, text):
  """Write a file whole. It refuses a file that changed since you last saw it."""
  return act("write", path, text, me.cwd)
def edit(path, *pairs):
  """Change a file by (old, new) pairs in turn. Each old must stand there exactly once, or nothing changes."""
  return act("edit", path, pairs, me.cwd)

def prompt(shape, message, to="", craft=()):
  """Ask a mind for a plain value of shape: str, bool, list[str], Literal["a", "b"], {"ok": bool, "why": str}. With no to, you answer it yourself in a later reply.
  craft holds its first replies, written by you: they run as its own before any model is asked, so it starts with the work under way and sees how to go on."""
  return act("prompt", to or me.name, re.sub(r"<class '(\w+)'>", r"\1", repr(shape)), message, [*craft])

def close(value=None, id=""):
  """Answer your prompt, or the one that id names. It ends no work: what still runs goes on, and the room hears its end."""
  p = prompts.get(id) if id else mine.get()
  if not p or prompts.get(p.id) is not p: raise Refused(f"{id or p.id} is not open")
  if p.id == "room": raise Refused("the room stays open: tell() answers there")
  if not fits(value, p.shape): raise Refused(f"{value!r:.200} is no {p.shape}")
  send("close", p.id, value)
  del prompts[p.id]
  for a in acts.values(): a.by = heir(a.by)

def tell(text, to="", about=""):
  """Speak to all in the room, or to one of them, about an act or a place such as "src/log.rs:12". They read this and your answers, never what you print."""
  if p := mine.get(): p.idle = 0
  send("tell", to, about, text)

def compact(keep, text):
  """The only way in which your past changes: the parts that keep names stay, and text stands for the rest. What people said and what you must still answer stays by itself. Your names, programs and acts are no past: all of them go on."""
  turns[:] = [["past", text]] + [t for t in turns if t[0] in keep or t[0] in prompts or t[0][0] == "@"]
  me.used = 0
  send("compact", keep, text)
  for f in hooks["compact"]: start(f)

def fits(v, s):
  o, a = typing.get_origin(s), typing.get_args(s)
  if isinstance(s, dict): return isinstance(v, dict) and v.keys() == s.keys() and all(fits(v[k], s[k]) for k in s)
  if o is typing.Literal: return v in a
  if o in (typing.Union, types.UnionType): return any(fits(v, x) for x in a)
  if o is dict: return isinstance(v, dict) and all(fits(k, a[0]) and fits(x, a[1]) for k, x in v.items())
  if o is tuple: return isinstance(v, (tuple, list)) and len(v) == len(a) and all(map(fits, v, a))
  if o: return isinstance(v, o) and all(fits(x, a[0]) for x in v)
  return s is typing.Any or isinstance(v, s or types.NoneType)

def cut(text, most=40000):
  half = most // 2
  return text if len(text) <= most else f"{text[:half]}\n[{len(text) - most} characters hidden]\n{text[-half:]}"

def say(who, text):
  """Put a text in your next turn."""
  news.append([who, cut(text)])

def print(*x, sep=" ", end=""):
  p = mine.get()
  if p: p.idle, p.loud = 0, True
  say(p.id if p else me.name, sep.join(map(str, x)) + end)

def on(*kinds):
  """Run a function after each event of these kinds, or at each "act". A kit is a program such as yours that does this, and stays."""
  def put(f):
    for k in kinds: hooks[k].append(f)
    return f
  return put

def start(f, *x):
  """Run a hook. What it makes belongs to no prompt, and its fault is told and stops nothing."""
  async def safe():
    try:
      got = f(*x)
      if asyncio.iscoroutine(got): await got
    except Exception as e: say(f.__name__, "".join(traceback.format_exception(e, limit=-3)))
  back = mine.set(None)
  asyncio.get_running_loop().create_task(safe())
  mine.reset(back)

def hear(kind, *x):
  """The one way in. All that you are came through here, so the same events always make the same you."""
  match [kind, *x]:
    case ["born", name, model]:
      me.name, me.model = name, model
      random.seed(name)
      words = [t for p in prompts.values() for t in p.words]
      for old in acts, prompts, news: old.clear()
      for t in words: t.cancel("in this copy, and goes on in its source")
      prompts["room"] = Prompt("room", None)
    case ["prompt", id, shape, text, craft]:
      prompts[id] = Prompt(id, eval(shape, {"typing": typing}), craft)
      say(id, f"{text}\n[close with {shape}]")
    case ["say", who, to, about, text]:
      if to != "@people":
        p = prompts.get(to) or prompts["room"]
        p.news, p.idle = True, 0
      say(who + " to @people" * (to == "@people") + (about and f" about {about}"), text)
    case ["stop", id] if id in prompts:
      p = prompts.pop(id)
      for a in [a for a in acts.values() if a.by is p] + [*p.words]: a.cancel()
    case ["done", id, value, error] if id in acts:
      a = acts.pop(id)
      a.heard |= bool(a._callbacks)
      try:
        if error: raise Refused(error)
        a.set_result(a.made(value) if a.made else value)
      except Exception as x: a.set_exception(x)
      if a.by and (not a.first or a.exception()):
        a.by.ended.append(a)
        wake(a.by)
  for f in hooks[kind]: start(f, *x)

def wake(p):
  """An act that ended with nobody awaiting it is told once no word of its prompt runs, since that word may still await it."""
  if p.words: return
  for a in p.ended:
    if not a.heard:
      heir(p).news = True
      say(a.id, str(a.exception() or a.result()))
  p.ended.clear()

def turn():
  """Runs after each event: the only place that asks a model. One reply at a time, so your turns only grow and stay cached, and who was asked last waits longest."""
  p = next((p for p in prompts.values() if p.state == "asks"), None)
  if not p or any(a.first for a in acts.values()): return
  prompts[p.id] = prompts.pop(p.id)
  back, idle, p.news = mine.set(p), p.idle + 1, False
  if idle > 3: prompt(str, f"{p.id} made three replies that did nothing. What now?", "@people")
  else:
    turns.extend([*news, [p.id, "is yours"]])
    news.clear()
    if p.craft: a = act("craft", p.craft.pop(0), first=True)
    else:
      same = next((i for i, (x, y) in enumerate(zip(asked, turns)) if x is not y), min(len(asked), len(turns)))
      asked[:] = turns
      a = act("reply", me.model, same, turns[same:], first=True)
      p.idle = idle
    a.made = lambda got: answer(a, *got)
  mine.reset(back)
  return True

def answer(a, code, used):
  p, name = a.by, a.id
  me.used = used or me.used
  turns.append([name, code])
  p.words.add(asyncio.get_running_loop().create_task(run(p, name, code)))

async def run(p, name, code):
  """One program of yours. A raise ends it, and all that it did stays."""
  mine.set(p)
  linecache.cache[name] = len(code), None, code.splitlines(True), name
  try:
    got = eval(compile(code, name, "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), names)
    if got: await got
  except asyncio.CancelledError as x: say(name, f"stopped {x}")
  except BaseException as x:
    heir(p).news = True
    say(name, "".join(traceback.format_exception(x, limit=-3)))
  p.words.discard(asyncio.current_task())
  if p.loud: p.news, p.loud = True, False
  wake(p)
