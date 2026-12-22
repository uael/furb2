"""kernel: what stands under furb in the heap. A loop with no clock of its own, one door in, one door out, and the pinned library.

No model reads it. It holds what makes a heap a pure function of its events: time comes with the event, chance comes from the birth,
an act is named by the row that the log gives it, and an import gives the same text for ever."""
import asyncio, gc, heapq, importlib.machinery, importlib.util, json, sys, types
import _furb
from collections import deque
import abc, base64, bisect, collections, difflib, csv, copy, dataclasses, datetime, decimal, enum, fnmatch, fractions, functools, glob, hashlib, html, inspect, io, itertools, linecache, math, operator, os, pathlib, random, re, shlex, statistics, string, textwrap, time, tomllib, traceback, typing, urllib.parse, uuid

LIBRARY = base64, bisect, collections, copy, csv, dataclasses, datetime, decimal, difflib, enum, fnmatch, fractions, functools, hashlib, heapq, html, inspect, io, itertools, json, math, operator, random, re, shlex, statistics, string, textwrap, time, tomllib, traceback, typing, uuid
out = []

def send(kind, *words):
  """Say an effect. Its name is its kind and the row that it takes in the log, so no two effects of a session share one."""
  p = furb.mine.get()
  out.append([kind, p and p.id, *words])
  return f"{kind}{loop.row + len(out)}"

class Library:
  """The import of a module that the image does not hold: its text is pinned with the guest, so no log needs it."""
  @staticmethod
  def find_spec(name, path=None, target=None):
    got = _furb.call(b"lib " + name.encode())
    return importlib.util.spec_from_loader(name, Library(got[1:]), is_package=got[:1] == b"p") if got else None
  def __init__(self, code): self.code = code
  def create_module(self, spec): return None
  def exec_module(self, module): exec(compile(self.code, module.__name__, "exec"), module.__dict__)

class Loop(asyncio.AbstractEventLoop):
  now, row, made = 0.0, 0, 0
  def __init__(self): self.ready, self.timers = deque(), []
  def time(self): return self.now
  def get_debug(self): return False
  def is_running(self): return True
  def is_closed(self): return False
  def call_soon(self, f, *a, context=None):
    h = asyncio.Handle(f, a, self, context); self.ready.append(h)
    return h
  def call_later(self, wait, f, *a, context=None): return self.call_at(self.now + wait, f, *a, context=context)
  def call_at(self, when, f, *a, context=None):
    h = asyncio.TimerHandle(when, f, a, self, context); self.made += 1
    heapq.heappush(self.timers, (when, self.made, h))
    return h
  def _timer_handle_cancelled(self, h): pass
  def create_future(self): return asyncio.Future(loop=self)
  def create_task(self, coro, **k): return asyncio.Task(coro, loop=self, **k)
  def call_exception_handler(self, context): furb.say("furb", f"{context.get('message')}: {context.get('exception')!r}")
  def drain(self):
    while True:
      while self.timers and (self.timers[0][2].cancelled() or self.timers[0][0] <= self.now):
        h = heapq.heappop(self.timers)[2]
        if not h.cancelled(): self.ready.append(h)
      if not self.ready: return
      h = self.ready.popleft()
      if not h.cancelled(): h._run()

loop = Loop()

def step(data):
  """One event in, its effects out. Nothing else enters or leaves a heap."""
  loop.now, loop.row, event = json.loads(data)
  asyncio._set_running_loop(loop)
  swap(event[1]) if event[0] == "change" else furb.hear(*event)
  loop.drain()
  if not outside() and not loop.timers:
    for t in [t for p in furb.prompts.values() if not own(p) for t in p.words]: t.cancel("since nothing that runs can wake it")
    loop.drain()
  while furb.turn(): loop.drain()
  asyncio._set_running_loop(None)
  text = json.dumps({"acts": out, "waits": {p.id: waits(p) for p in furb.prompts.values() if p.id != "room"}, "clock": loop.timers[0][0] if loop.timers else None})
  out.clear()
  return text.encode()

def own(p): return [a.id for a in furb.acts.values() if a.by is p]

def outside():
  """The acts that something out of this heap will end. A prompt that this mind asked itself is none: it ends by a word of its own."""
  return [a for a in furb.acts.values() if a.id not in furb.prompts]

def waits(p):
  """The open acts that can wake a prompt: its own, else the reply that it queues behind, else all that a word of it can await. An act
  is always younger than the prompt that made it, so from each prompt these names lead to something outside."""
  return own(p) or [a.id for a in outside() if a.first or p.words] + ["clock"] * bool(p.words and loop.timers)

def load(name, code):
  """A kit runs in a space of its own, over the names of furb, and gives the names that it binds."""
  space = {**vars(furb), "__name__": name}; had = dict(space)
  exec(compile(code, name, "exec"), space)
  return {k: v for k, v in space.items() if k[0] != "_" and had.get(k) is not v}

def swap(code):
  """Another text of furb in an open heap. Each def and each class takes its new body in place, so every holder has it; the state stays; a word that runs ends on the body that it began with."""
  space = vars(furb); old = dict(space)
  try: exec(compile(code, "furb", "exec"), space)
  except Exception as x:
    space.clear(); space.update(old); furb.say("furb", f"this text of furb does not run, so the old one stays: {x!r}")
    return
  fresh = space["hooks"]
  for k, v in list(space.items()):
    if k not in old:
      if k[0] != "_": names.setdefault(k, v)
      continue
    was = old[k]
    if was is v or type(was) is not type(v): continue
    if isinstance(v, types.FunctionType): was.__code__, was.__defaults__, was.__kwdefaults__, was.__doc__ = v.__code__, v.__defaults__, v.__kwdefaults__, v.__doc__
    elif isinstance(v, type):
      for m, f in vars(v).items():
        g = f.fget if isinstance(f, property) else f
        for c in getattr(g, "__closure__", None) or ():
          if c.cell_contents is v: c.cell_contents = was
        if isinstance(g, types.FunctionType) or m[0] != "_": setattr(was, m, f)
    space[k] = was
  for kind, fs in fresh.items(): space["hooks"][kind] += [f for f in fs if f.__name__ not in old]
  furb.source = code

def begin(engine, kits, space):
  """Put furb into a heap. space is the module in which the words of the chain run."""
  global furb, names
  names = space
  furb = sys.modules["furb"] = types.ModuleType("furb")
  furb.__dict__.update(send=send, names=names, load=load, source=engine + kits)
  for code in engine, kits: exec(compile(code, "furb", "exec"), furb.__dict__)
  names.update({m.__name__: m for m in LIBRARY})
  names.update({k: v for k, v in vars(furb).items() if k[0] != "_"}, furb=furb)

def seal():
  """Shut the image: each later import comes from the pinned library, and what stands here never moves."""
  sys.meta_path[:] = [m for m in sys.meta_path if m is not importlib.machinery.PathFinder] + [Library]
  sys.path_importer_cache.clear()
  gc.collect(); gc.freeze()
