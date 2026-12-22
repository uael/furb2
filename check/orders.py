"""orders.py WALKS SEED: play events in random orders on the text that a chain runs, and check its laws after each one.

One event in some walks gives the open heap another text of furb, so each law also holds across a change.
No process, no disk and no clock take part, so a walk is a pure function of its number. The laws:
  waits    each open prompt names at least one act that is open, or the clock
  one      at most one reply runs at a time
  due      while no reply runs, no prompt is left that must be asked
  grow     what a model has read changes only at a compaction
  kept     the text of an open prompt is never gone, also after a compaction
  heard    each message of a person stands in exactly one turn
  answered a reply that was asked is stopped only by a person who stops its prompt
  once     the end of a command that no word awaited is told once, and that of an awaited one never
  fair     a prompt that must be asked sees each other prompt asked once at most before it
  fresh    a message goes to the model before anybody is asked what to do
  end      once the model answers and the acts end, each prompt gets its answer and nothing runs, within a bound of replies
Each fault in PLANTS is then planted alone and must break a law, or this check proves nothing. It exits 1 on a fault."""
import functools, json, os, pathlib, random, sys, types

here = pathlib.Path(__file__).resolve().parent.parent
sys.modules["_furb"] = types.ModuleType("_furb")
ENGINE, KERNEL = (here / "text/engine.py").read_text(), (here / "guest/kernel.py").read_text()
compiled = functools.lru_cache(maxsize=64)(compile)

PROGRAMS = [
  "pass", "close(1)", "print('seen')", "raise ValueError('mine')", "a = bash('left')", "await bash('waited')", "a = bash('left'); close(2)",
  "close(3); await bash('after')", "close(4); raise ValueError('after')", "await prompt(int, 'myself')", "await prompt(int, 'person', '@people')",
  "await asyncio.sleep(1)", "await asyncio.Event().wait()", "bash('stopped').cancel()", "await asyncio.wait([bash('timed')], timeout=1)",
  "await asyncio.gather(bash('one'), bash('two'))", "tell('hello')", "tell('done', '@ada', 'src/log.rs:1'); close(5)", "this is no program",
  "compact([], 'the past in short')", "compact([t[0] for t in turns[-3:]], 'the past in short')",
  "[close(6, id) for id in [*prompts] if id != 'room']", "await prompt(int, 'crafted', craft=['b = bash(\"made\")', 'await b; close(7)'])",
  "async with asyncio.timeout(1): await bash('slow')", "await bash('waited'); close(8)", "await asyncio.gather(bash('one'), bash('two')); close(9)", "import asyncio as again; t = asyncio.create_task(bash('task').__class__.__await__ and asyncio.sleep(2))",
]
PLANTS = [
  ("a prompt can starve", "  prompts[p.id] = prompts.pop(p.id)\n", ""),
  ("the count of idle replies never falls", "    p = prompts.get(to) or prompts[\"room\"]\n        p.news, p.idle = True, 0", "    p = prompts.get(to) or prompts[\"room\"]\n        p.news = True"),
  ("a prompt with no act rests", 'return "rests" if self.id == "room" else "asks"', 'return "rests"'),
  ("two replies at once", "if not p or any(a.first for a in acts.values()): return", "if not p: return"),
  ("a message is dropped at a close", "  for a in acts.values(): a.by = heir(a.by)", "  for a in [a for a in acts.values() if a.by is p]: a.cancel()"),
  ("news is told and wakes nobody", "        p.news, p.idle = True, 0", "        p.idle = 0"),
  ("an awaited result is told again", "      a.heard |= bool(a._callbacks)\n", ""),
  ("a result that nobody awaited is lost", "    if not a.heard:\n", "    if a.heard:\n"),
  ("a compaction drops what a person said", ' or t[0][0] == "@"]', "]"),
  ("a compaction drops an open prompt", " or t[0] in prompts", ""),
  ("the past of a model changes", "    news.clear()\n    if p.craft", "    news.clear()\n    if len(turns) > 4: turns[1] = ['user', 'other']\n    if p.craft"),
]

class Broken(Exception): pass

class Walk:
  """One heap with a World made of plain values. rows counts the log, so each act takes the name that the log would give."""
  def __init__(self, engine):
    self.kernel = types.ModuleType("kernel")
    self.kernel.__dict__["compile"] = compiled
    exec(compiled(KERNEL, "kernel", "exec"), self.kernel.__dict__)
    self.kernel.begin(engine, "", {"__name__": "words"})
    self.rows, self.now, self.clock = 0, 0.0, None
    self.open, self.given, self.prompts, self.said, self.read, self.replies, self.told, self.ran, self.fresh, self.passed, self.ever = {}, set(), set(), [], [], 0, [], {}, set(), {}, []
    self.texts = engine, engine.replace("is yours\"", "is yours now\"").replace("def tell(", "def newer(): return 1\n\ndef tell(")
    self.step("born", "chain1", "script")

  def law(self, holds, name, *seen):
    if not holds: raise Broken(f"{name}: {' '.join(map(str, seen))[:600]}")

  def step(self, *event):
    self.rows += 1; self.told.append(event)
    got = json.loads(self.kernel.step(json.dumps([self.now, self.rows, event])))
    self.clock = got["clock"]
    ends = []
    for kind, by, *words in got["acts"]:
      self.rows += 1; name = f"{kind}{self.rows}"
      if kind == "stop":
        self.law(event[0] == "stop" or not words[0].startswith("reply"), "answered", words[0], "was asked and is stopped by", event)
        self.open.pop(words[0], None); ends += [["stop", words[0]]] if words[0] in self.prompts else []
      elif kind == "close":
        self.law(words[0] in self.prompts, "one answer", words[0]); self.prompts.discard(words[0])
        if words[0] in self.open: ends.append(["done", words[0], words[1], None])
      elif kind not in ("tell", "compact"):
        self.open[name] = kind, by, words
        if kind in ("reply", "craft"):
          self.replies += kind == "reply"; self.fresh.discard(by); self.passed.pop(by, None)
          for p in self.kernel.furb.prompts.values():
            if p.state == "asks": self.passed.setdefault(p.id, []).append(by)
        elif kind == "prompt" and "did nothing" in words[2]: self.law(by not in self.fresh, "fresh", by, "asks what now with a message unread")
    furb = self.kernel.furb
    if event[0] == "change": self.law(furb.source == event[1], "change", "the old text stays")
    if event[0] == "prompt": self.prompts.add(event[1])
    if event[0] == "stop": self.prompts.discard(event[1])
    self.law(set(got["waits"]) == self.prompts, "waits", "the open prompts are", self.prompts, "and it names", got["waits"])
    for id, names in got["waits"].items():
      alive = [n for n in names if n in self.open or n == "clock" and self.clock is not None]
      self.law(names and alive == names and id not in names, "waits", id, "names", names, "and open is", [*self.open])
    self.passed = {p.id: self.passed.get(p.id, []) for p in furb.prompts.values() if p.state == "asks"}
    for id, others in self.passed.items(): self.law(len(others) == len(set(others)), "fair", id, "waits while these are asked", others)
    self.law(set(furb.acts) == set(self.open), "acts", [*furb.acts], "against", [*self.open])
    first = [n for n, (kind, *_) in self.open.items() if kind in ("reply", "craft")]
    self.law(len(first) < 2, "one", first)
    self.law(first or not any(p.state == "asks" for p in furb.prompts.values()), "due", [p.id for p in furb.prompts.values() if p.state == "asks"])
    grown = furb.turns[:len(self.read)] == self.read
    self.law(grown or any(kind == "compact" for kind, *_ in got["acts"]), "grow", "turn", next((i for i, (x, y) in enumerate(zip(furb.turns, self.read)) if x != y), len(self.read)))
    self.ever += [t[0] for t in (furb.turns[len(self.read):] if grown else [t for t in furb.turns if t not in self.read]) if t[0].startswith("bash")]
    for id in self.prompts: self.law(any(t[0] == id and "[close with" in t[1] for t in furb.turns + furb.news), "kept", id, "is open and its text is gone")
    self.read = [[*t] for t in furb.turns]
    for e in ends: self.done(e)

  def done(self, event):
    if event[0] == "done" and self.open.pop(event[1], None) is None: return
    self.step(*event)

  def give(self, name, value=None, error=None):
    if self.open[name][0] == "bash": self.ran[name] = self.open[name][2][0]
    self.done(["done", name, value, error])

  def moves(self, rnd):
    """Each event that can come now, as a function."""
    can = []
    for name, (kind, by, words) in self.open.items():
      if kind == "reply": can += [lambda n=name: self.give(n, [rnd.choice(PROGRAMS), 100])] * 3 + [lambda n=name: self.give(n, None, "the provider refused")]
      elif kind == "craft": can.append(lambda n=name, w=words: self.give(n, [w[0], 0]))
      elif kind == "bash": can += [lambda n=name: self.give(n, [0, f"out of {n}"]), lambda n=name: self.give(n, [1, "it failed"])]
      elif kind == "prompt" and words[0] == "@people": can.append(lambda n=name: self.give(n, 1))
      elif kind == "prompt" and name not in self.given: can.append(lambda n=name, w=words: (self.given.add(n), self.step("prompt", n, *w[1:])))
    if self.clock is not None: can.append(self.tick)
    if len(self.said) < 12: can.append(lambda: self.say(rnd.choice(["", "@people", *self.prompts])))
    if len(self.prompts) < 4: can.append(lambda: self.step("prompt", f"prompt{self.rows + 1}", "int", "from a person", []))
    if rnd.random() < 0.2: can.append(lambda: self.step("change", self.texts[self.rows % 2]))
    if self.prompts and rnd.random() < 0.2: can.append(lambda: self.halt(rnd.choice(sorted(self.prompts))))
    return can

  def halt(self, id):
    """A person stops a prompt: who asked it hears that at once."""
    self.step("stop", id)
    if id in self.open: self.give(id, None, "ada stopped it")

  def tick(self): self.now = max(self.now, self.clock); self.step("tick")
  def say(self, to):
    if to != "@people": self.fresh.add(to or "room")
    self.said.append(f"message {len(self.said)} of ada."); self.step("say", "@ada", to, "", self.said[-1])

  def finish(self):
    """From here the model answers each prompt at once and each act ends. All must come to rest."""
    before, most = self.replies, 6 * (len(self.prompts) + len(self.open) + len(self.said) + 4)
    while self.open or self.clock is not None:
      self.law(self.replies - before <= most, "end", "after", most, "replies still open are", {n: a[:2] for n, a in self.open.items()})
      name = next((n for n, a in self.open.items() if a[0] in ("reply", "craft")), None) or next(iter(self.open), None)
      if name is None: self.tick(); continue
      kind, by, words = self.open[name]
      if kind == "reply": self.give(name, ["tell('noted')" if by == "room" else "close(0)", 100])
      elif kind == "craft": self.give(name, [words[0], 0])
      elif kind == "bash": self.give(name, [0, "ok"])
      elif words[0] == "@people": self.give(name, 1)
      elif name not in self.given: self.given.add(name); self.step("prompt", name, *words[1:])
      elif len([n for n in self.open if n not in self.given]) == 0 and self.clock is not None: self.tick()
      else: other = next((n for n in self.open if n != name and not (self.open[n][0] == "prompt" and n in self.given)), None); self.law(other, "end", name, "waits for ever"); self.open[name] = self.open.pop(name)
    self.law(not self.prompts, "end", "no answer for", self.prompts)
    if any(self.said): self.step("say", "@ada", "", "", "the last one"); self.give(next(iter(self.open)), ["tell('bye')", 1])
    read = [t[1] for t in self.kernel.furb.turns]
    for name, command in self.ran.items():
      times = self.ever.count(name)
      if command in ("left", "waited", "one", "two", "slow", "after"): self.law(times == (command == "left"), "once", name, command, "is told", times, "times")
    for text in self.said: self.law(sum(text in t for t in read) == 1, "heard", text, "stands in", sum(text in t for t in read), "turns")

def walk(engine, seed, number, steps=30):
  rnd = random.Random(f"{seed} {number}"); w = Walk(engine)
  try:
    for _ in range(rnd.randrange(3, steps)):
      can = w.moves(rnd)
      if can: rnd.choice(can)()
    w.finish()
  except Exception as x:
    furb = w.kernel.furb
    held = [f"{p.id} {p.state} words {len(p.words)} idle {p.idle} news {p.news}" for p in furb.prompts.values()] + [f"{a.id} by {a.by and a.by.id}" for a in furb.acts.values()]
    return f"walk {number}: {type(x).__name__} {x} | {'; '.join(held)}", w.told
  return None, w.rows

def main(walks, seed):
  rows = 0
  for number in range(walks):
    fault, seen = walk(ENGINE, seed, number)
    if fault:
      print(fault); [print("  ", json.dumps(e)[:160]) for e in seen[-14:]]
      return 1
    rows += seen
  print(f"{walks} walks, {rows} rows, no fault")
  missed = 0
  for name, old, new in PLANTS:
    if ENGINE.count(old) != 1: print(f"planted: {name}: its place is gone"); missed += 1; continue
    caught = next((f for n in range(walks) if (f := walk(ENGINE.replace(old, new), seed, n)[0])), None)
    print(f"planted: {name}: {caught[:150] if caught else 'NOT SEEN'}"); missed += not caught
  return 1 if missed else 0

if __name__ == "__main__":
  sys.unraisablehook = lambda *_: None  # words of a walk that is over
  code = main(int(sys.argv[1]), sys.argv[2])
  sys.stdout.flush()
  os._exit(code)  # words that still wait must not run while Python ends
