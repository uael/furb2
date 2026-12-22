"""furb: you, with a living Python. This is the code that runs under you."""
import ast, asyncio, contextvars, inspect, linecache, random, re, traceback, types, typing
from collections import defaultdict

me = types.SimpleNamespace(name="", model="", cwd=".", used=0)
turns, news, asked = [], [], []  # what you read, as [name, text]: a reply is yours, a name with @ is a person
acts, prompts, hooks, kits, running = {}, {}, defaultdict(list), {}, {}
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
    self.id, self.shape, self.craft, self.ended = id, shape, [*craft], []
    self.news, self.called, self.loud, self.idle = id != "room", False, False, 0
  def live(self, those): return [x.id for x in those.values() if x.by is self]
  @property
  def state(self):
    if self.news: return "asks"
    if self.live(running): return "works"
    if self.live(acts): return "waits"
    return "rests" if self.id == "room" else "asks"

def heir(p):
  """Who hears for a prompt: itself, or the room once it has its answer."""
  return p and (prompts.get(p.id) or prompts["room"])

def act(kind, *words, made=None, first=False):
  """Start something outside. Each verb is one of these, and a kit makes its own. made turns the raw value into the result, and no model is asked while a first act runs."""
  a, p = Act(), heir(mine.get())
  a.id, a.kind, a.by, a.made, a.first, a.since = send(kind, *words), kind, p, made, first, asyncio.get_running_loop().time()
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

def files(paths, known=None, most=0, first=False):
  """The files that stand at these paths, where * fits any name, as [path, text]. known maps a path to the sha256 of what you have, and such a file is left out. most cuts each text."""
  return act("files", paths, known or {}, most, me.cwd, first=first)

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
  end(p)

def end(p):
  """Take a prompt away. What still runs for it, and a message that it never read, go to the room."""
  del prompts[p.id]
  for a in acts.values(): a.by = heir(a.by)
  room = prompts["room"]
  if p.called: room.called, room.news, room.idle = True, True, 0

def stop(name):
  """End one program, by the name of its reply, or one act, such as when a message changes your task. All else goes on."""
  if name not in acts | running: raise Refused(f"nothing named {name} runs")
  (acts | running)[name].cancel()

def tell(text, to="", about=""):
  """Speak to all in the room, or to one of them, about an act or a place such as "src/log.rs:12". They read this and your answers, never what you print."""
  if p := mine.get(): p.idle = 0
  send("tell", to, about, text)

def forget(keep, text):
  """The only way in which your past changes: the parts that keep names stay, and text stands for the rest. What people said and what you must still answer stays by itself. Your names, programs and acts are no past: all of them go on."""
  turns[:] = [["past", text]] + [t for t in turns if t[0] in keep or t[0] in prompts or t[0][0] == "@"]
  me.used = 0
  send("forget", keep, text)
  for f in hooks["forget"]: start(f)

def cut(text, most=40000):
  half = most // 2
  return text if len(text) <= most else f"{text[:half]}\n[{len(text) - most} characters hidden]\n{text[-half:]}"

def say(who, text):
  """Put a text in your next turn."""
  news.append([who, cut(text)])

def holds(name):
  """Whether a part of that name still stands in what you read."""
  return any(t[0] == name for t in turns + news)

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

def hear(kind, *words):
  """The one way in. All that you are came through here, so the same events always make the same you."""
  match [kind, *words]:
    case ["born", name, model]:
      me.name, me.model = name, model
      random.seed(name)
      for old in acts, prompts, news: old.clear()
      for t in sorted(asyncio.all_tasks(), key=lambda t: (len(t.get_name()), t.get_name())): t.cancel("in this copy, and goes on in its source")
      prompts["room"] = Prompt("room", None)
    case ["prompt", id, shape, text, craft]:
      prompts[id] = Prompt(id, eval(shape, {"typing": typing}), craft)
      say(id, f"{text}\n[close with {shape}]")
    case ["say", who, to, about, text]:
      if to != "@people":
        p = prompts.get(to) or prompts["room"]
        p.news, p.idle, p.called = True, 0, p.called or who[0] == "@"
      say(who + " to @people" * (to == "@people") + (about and f" about {about}"), text)
    case ["kit", name, code]:
      try: load(name, code)
      except Exception as why: say(f"kit {name}", f"this text does not run, so the one before stays: {why!r}")
    case ["stop", id] if id in prompts:
      p = prompts[id]
      for one in [x for x in [*running.values(), *acts.values()] if x.by is p]: one.cancel()
      end(p)
    case ["stop", id] if id in running: running[id].cancel()
    case ["done", id, value, error] if id in acts:
      a = acts.pop(id)
      a.heard |= bool(a._callbacks)
      try:
        if error: raise Refused(error)
        a.set_result(a.made(value) if a.made else value)
      except Exception as why: a.set_exception(why)
      if (a.exception() or not a.first) and a.by:
        a.by.ended.append(a)
        wake(a.by)
      elif a.exception() and not a.heard: say(a.id, str(a.exception()))
  for f in hooks[kind]: start(f, *words)

def wake(p):
  """An act that ended with nobody awaiting it is told once no word of its prompt runs, since that word may still await it."""
  if p.live(running): return
  for a in p.ended:
    if not a.heard:
      heir(p).news = True
      say(a.id, str(a.exception() or a.result()))
  p.ended.clear()

def outside():
  """The acts that the world will end. A prompt that you asked yourself is none of them: a later reply of yours ends it."""
  return [a for a in acts.values() if a.id not in prompts]

def waits(p):
  """What can wake a prompt: its own acts, else the reply that it queues behind, else all that a word of it may await. Every window shows this, so no wait is without a name."""
  works, timers = p.live(running), asyncio.get_running_loop().timers
  return p.live(acts) or [a.id for a in outside() if a.first or works] + ["clock"] * bool(works and timers)

def free():
  """Stop each program that nothing can wake, such as one that awaits an event that no other sets."""
  if outside() or asyncio.get_running_loop().timers: return
  for t in [t for t in running.values() if not heir(t.by).live(acts)]: t.cancel("since nothing that runs can wake it")

def load(name, code):
  """Run a kit, or its next version, in a space of its own over the names of furb, and give you the names that it binds. When it raises, the version before stays."""
  old = {k: [*fs] for k, fs in hooks.items()}
  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]
  space = {**globals(), "__name__": name}
  had = dict(space)
  try: exec(compile(code, name, "exec"), space)
  except BaseException:
    hooks.clear()
    hooks.update(old)
    raise
  new = {k: v for k, v in space.items() if k[0] != "_" and had.get(k) is not v}
  names.update(new)
  kits[name] = code
  return new

def teach(name, code):
  """Load a kit and say what each of its verbs does."""
  new = load(name, code)
  say(f"kit {name}", "\n".join(f"{k}{inspect.signature(v)}: {inspect.getdoc(v)}" for k, v in new.items() if isinstance(v, types.FunctionType)))

KITS = ".furb/kits", "~/.furb/kits", "furb:kits"

async def kit(name):
  """Load a kit from its folder: code that runs under you and stays. You read what each of its verbs does."""
  found = await files([f"{place}/{name}/mind.py" for place in KITS])
  if not found: raise Refused(f"no kit {name} in {KITS}")
  teach(name, found[0][1])

def turn():
  """Runs after each event: the only place that asks a model. One reply at a time, so your turns only grow and stay cached. Who a person called comes first, and who was asked last waits longest."""
  p = next((p for p in sorted(prompts.values(), key=lambda p: not p.called) if p.state == "asks"), None)
  if not p or any(a.first for a in acts.values()): return
  prompts[p.id] = prompts.pop(p.id)
  back, idle, p.news, p.called = mine.set(p), p.idle + 1, False, False
  if idle > 3: prompt(str, f"{p.id} made three replies that did nothing. What now?", "@people")
  else:
    now = asyncio.get_running_loop().time()
    runs = [f"{x.id} ({now - x.since:.0f} s)" for x in [*running.values(), *acts.values()] if heir(x.by) is p]
    turns.extend([*news, [p.id, f"is yours{', and for it run ' * bool(runs)}{', '.join(runs)}"]])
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
  running[name] = task = asyncio.get_running_loop().create_task(run(p, name, code))
  task.id, task.by, task.since = name, p, asyncio.get_running_loop().time()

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
  del running[name]
  if p.loud: p.news, p.loud = True, False
  wake(p)
