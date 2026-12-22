"""orders.py WALKS SEED: play events in random orders on the text that a chain runs, and check its laws after each one.

No process, no disk and no clock take part, so a walk is a pure function of its number. Every second walk runs the built-in kits too. An
event can also be another text of furb, a kit that comes again or a copy of the chain, so each law holds across these. The laws:
  waits    each open prompt names at least one act that is open, or the clock
  one      at most one reply runs at a time
  due      while no reply runs, no prompt is left that must be asked
  fair     a prompt that must be asked sees each other prompt asked once at most before it
  fresh    a message goes to the model before anybody is asked what to do
  answered a reply that was asked is stopped only by a person who stops its prompt
  grow     what a model has read changes only at a compaction
  kept     the text of an open prompt is never gone, also after a compaction
  heard    each message of a person stands in exactly one turn
  once     the end of a command that no word awaited is told once, and that of an awaited one never
  rules    each AGENTS.md stands whole exactly once, and the list of skills too
  shrink   past the limit exactly one compaction is asked
  noise    no turn tells of a task that the collector of Python found
  kit      a kit that comes again hears each event once
  end      once the model answers and the acts end, each prompt gets its answer and nothing runs, within a bound of replies
Each fault in PLANTS is then planted alone and must break a law, or this check proves nothing. It exits 1 on a fault."""
import functools, gc, hashlib, json, os, pathlib, random, sys, types

root = pathlib.Path(__file__).resolve().parent.parent
sys.modules["_furb"] = types.ModuleType("_furb")
KERNEL = (root / "guest/kernel.py").read_text()
TEXTS = {p.stem: p.read_text() for p in sorted((root / "text").glob("*.py"))}
compiled = functools.lru_cache(maxsize=256)(compile)

PROGRAMS = [
  "pass", "close(1)", "print('seen')", "raise ValueError('mine')", "a = bash('left')", "await bash('waited')", "a = bash('left'); close(2)",
  "close(3); await bash('after')", "close(4); raise ValueError('after')", "await prompt(int, 'myself')", "await prompt(int, 'person', '@people')",
  "await asyncio.sleep(1)", "await asyncio.Event().wait()", "bash('stopped').cancel()", "await asyncio.wait([bash('timed')], timeout=1)",
  "await asyncio.gather(bash('one'), bash('two'))", "tell('hello')", "tell('done', '@ada', 'src/log.rs:1'); close(5)", "this is no program",
  "async with asyncio.timeout(1): await bash('slow')", "await bash('waited'); close(8)", "await asyncio.gather(bash('one'), bash('two')); close(9)",
  "[close(6, id) for id in [*prompts] if id != 'room']", "await prompt(int, 'crafted', craft=['b = bash(\"made\")', 'await b; close(7)'])",
  "compact([], 'in short')", "compact([t[0] for t in turns[-3:]], 'in short')", "close([[], 'in short'])", "close([[t[0] for t in turns[:4]], 'in short'])",
  "await chain('reader')", "await skill('x')", "await kit('extra'); extra()", "read('src/a.rs')", "await edit('src/deep/b.rs', ('a', 'b'))", "write('c.rs', 'c')",
]
PLANTS = [
  ("a prompt can starve", "  prompts[p.id] = prompts.pop(p.id)\n", ""),
  ("the count of idle replies never falls", "        p.news, p.idle = True, 0", "        p.news = True"),
  ("a prompt with no act rests", 'return "rests" if self.id == "room" else "asks"', 'return "rests"'),
  ("two replies at once", "if not p or any(a.first for a in acts.values()): return", "if not p: return"),
  ("a message is dropped at a close", "  for a in acts.values(): a.by = heir(a.by)", "  for a in [a for a in acts.values() if a.by is p]: a.cancel()"),
  ("news is told and wakes nobody", "        p.news, p.idle = True, 0", "        p.idle = 0"),
  ("an awaited result is told again", "      a.heard |= bool(a._callbacks)\n", ""),
  ("a result that nobody awaited is lost", "    if not a.heard:\n", "    if a.heard:\n"),
  ("a compaction drops what a person said", ' or t[0][0] == "@"]', "]"),
  ("a compaction drops an open prompt", " or t[0] in prompts", ""),
  ("the past of a model changes", "    news.clear()\n    if p.craft", "    news.clear()\n    if len(turns) > 4: turns[1] = ['user', 'other']\n    if p.craft"),
  ("a compaction loses the rules", '"say", "compact")', '"say")'),
  ("a copy trusts what it never read", "  for path in held.keys() - whole: del held[path]\n", ""),
  ("the rules are told twice", "    if old == text: continue\n", "    old = None\n"),
  ("a copy never compacts", 'getattr(me, "shrink", "") not in acts', 'not getattr(me, "shrink", "")'),
  ("a copy keeps the tasks of its source", "      for t in sorted(asyncio.all_tasks(), key=asyncio.Task.get_name): t.cancel(", "      for t in []: t.cancel("),
  ("a kit that comes again hears twice", "  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]\n", ""),
]

class Broken(Exception): pass

class Walk:
  """One heap with a World made of plain values. rows counts the log, so each act takes the name that the log would give."""
  def __init__(self, texts, kits, sweep=False):
    self.sweep = sweep
    self.kits = [[n, t] for n, t in texts.items() if n != "engine"] if kits else []
    self.engines = texts["engine"], texts["engine"].replace('"is yours"', '"is yours now"').replace("def tell(", "def newer(): return 1\n\ndef tell(")
    self.kernel = types.ModuleType("kernel"); self.kernel.__dict__["compile"] = compiled
    exec(compiled(KERNEL, "kernel", "exec"), self.kernel.__dict__)
    self.kernel.begin(texts["engine"], self.kits, {"__name__": "words"})
    self.furb, self.rows, self.replies, self.rule, self.now, self.clock = self.kernel.furb, 0, 0, 0, 0.0, None
    self.said, self.read, self.told, self.ever = [], [], [], []
    self.clear(); self.step("born", "chain1", "script")

  def clear(self): self.open, self.shapes, self.ran, self.passed, self.given, self.fresh = {}, {}, {}, {}, set(), set()

  def law(self, holds, name, *seen):
    if not holds: raise Broken(f"{name}: {' '.join(map(str, seen))[:600]}")

  def step(self, *event):
    furb, hears = self.furb, sum(map(len, self.furb.hooks.values()))
    self.rows += 1; self.told.append(event)
    if self.sweep: gc.collect()
    got = json.loads(self.kernel.step(json.dumps([self.now, self.rows, event])))
    self.clock, ends = got["clock"], []
    if event[0] == "prompt": self.shapes[event[1]] = event[2]
    if event[0] == "stop": self.shapes.pop(event[1], None)
    if event[0] == "change": self.law(furb.source == event[1], "change", "the old text stays")
    if event[0] == "kit": self.law(sum(map(len, furb.hooks.values())) == hears, "kit", event[1], "hears", hears, "events, then", sum(map(len, furb.hooks.values())))
    for kind, by, *words in got["acts"]:
      self.rows += 1; name = f"{kind}{self.rows}"
      match kind:
        case "tell" | "compact": pass
        case "stop":
          self.law(event[0] == "stop" or not words[0].startswith("reply"), "answered", words[0], "was asked and is stopped by", event)
          self.open.pop(words[0], None)
          if words[0] in self.shapes: ends.append(["stop", words[0]])
        case "close":
          self.law(words[0] in self.shapes, "one answer", words[0]); del self.shapes[words[0]]
          if words[0] in self.open: ends.append(["done", words[0], words[1], None])
        case _:
          self.open[name] = kind, by, words
          if kind in ("reply", "craft"):
            self.replies += kind == "reply"; self.fresh.discard(by); self.passed.pop(by, None)
            for p in furb.prompts.values():
              if p.state == "asks": self.passed.setdefault(p.id, []).append(by)
          elif kind == "prompt" and "did nothing" in words[2]: self.law(by not in self.fresh, "fresh", by, "asks what now with a message unread")
    if self.kits and any(kind == "reply" for kind, *_ in got["acts"]): self.law(sum(t[0] == "AGENTS.md" and t[1].startswith("rule") for t in furb.turns) == 1, "rules", "a reply is asked and AGENTS.md does not stand whole once in", [t[0] for t in furb.turns])
    self.holds(got)
    for e in ends: self.done(e)

  def holds(self, got):
    furb = self.furb; asks = [p.id for p in furb.prompts.values() if p.state == "asks"]
    self.law(set(got["waits"]) == set(self.shapes), "waits", "the open prompts are", [*self.shapes], "and it names", got["waits"])
    for id, names in got["waits"].items():
      alive = [n for n in names if n in self.open or n == "clock" and self.clock is not None]
      self.law(names and alive == names and id not in names, "waits", id, "names", names, "and open is", [*self.open])
    self.passed = {id: self.passed.get(id, []) for id in asks}
    for id, others in self.passed.items(): self.law(len(others) == len(set(others)), "fair", id, "waits while these are asked", others)
    self.law(not any(t[0] == "furb" for t in furb.turns + furb.news), "noise", [t for t in furb.turns + furb.news if t[0] == "furb"])
    self.law(set(furb.acts) == set(self.open), "acts", [*furb.acts], "against", [*self.open])
    runs = [n for n, (kind, *_) in self.open.items() if kind in ("reply", "craft")]
    self.law(len(runs) < 2, "one", runs)
    self.law(not asks or any(a.first for a in furb.acts.values()), "due", asks)
    grown = furb.turns[:len(self.read)] == self.read
    self.law(grown or any(kind == "compact" for kind, *_ in got["acts"]), "grow", "turn", next((i for i, (x, y) in enumerate(zip(furb.turns, self.read)) if x != y), len(self.read)))
    self.ever += [t[0] for t in (furb.turns[len(self.read):] if grown else [t for t in furb.turns if t not in self.read]) if t[0].startswith("bash")]
    self.read = [[*t] for t in furb.turns]
    for id in self.shapes: self.law(any(t[0] == id and "[close with" in t[1] for t in furb.turns + furb.news), "kept", id, "is open and its text is gone")
    shrinks = [n for n, (kind, _, words) in self.open.items() if kind == "prompt" and words[1].startswith("tuple")]
    self.law(len(shrinks) == (furb.me.used > 250_000) or len(shrinks) == 1 or not self.kits, "shrink", "at", furb.me.used, "tokens the compactions are", shrinks)

  def done(self, event):
    if event[0] == "done" and self.open.pop(event[1], None) is None: return
    self.step(*event)

  def give(self, name, value=None, error=None):
    if self.open[name][0] == "bash": self.ran[name] = self.open[name][2][0]
    self.done(["done", name, value, error])

  def good(self, kind, words):
    """What the World gives when an act ends well."""
    match kind:
      case "craft": return [words[0], 0]
      case "bash": return [0, "ok"]
      case "memory":
        files = {f"{folder}/AGENTS.md".removeprefix("./"): f"rule {self.rule} of {folder}\nand one that stays" for folder in words[0]}
        return [[path, text] for path, text in files.items() if words[1].get(path) != hashlib.sha256(text.encode()).hexdigest()]
      case "skill": return f"what {words[0]} knows" if words[0] else "x: a skill\nextra: a kit"
      case "kit": return "def extra(n=1):\n  'Do more.'\n  return n\n\n@on('tick')\ndef _hear(*_): pass"
      case _: return 1

  def moves(self, rnd):
    """Each event that can come now, as a function."""
    can = []
    for name, (kind, by, words) in self.open.items():
      if kind == "reply": can += [lambda n=name: self.give(n, [rnd.choice(PROGRAMS), rnd.choice([100] * 9 + [300_000])])] * 3 + [lambda n=name: self.give(n, None, rnd.choice(["the provider refused", "too long by 7 tokens"]))]
      elif kind == "prompt" and words[0] != "@people":
        if name not in self.given: can.append(lambda n=name, w=words: (self.given.add(n), self.step("prompt", n, *w[1:])))
      else:
        can.append(lambda n=name, k=kind, w=words: self.give(n, self.good(k, w)))
        if kind == "bash": can.append(lambda n=name: self.give(n, [1, "it failed"]))
        elif kind not in ("craft", "memory", "prompt") and words[0]: can.append(lambda n=name: self.give(n, None, "there is none"))
    if self.clock is not None: can.append(self.tick)
    if len(self.said) < 12: can.append(lambda: self.say(rnd.choice(["", "@people", *self.shapes])))
    if len(self.shapes) < 4: can.append(lambda: self.step("prompt", f"prompt{self.rows + 1}", "int", "from a person", []))
    if rnd.random() < 0.2: can += [lambda: self.step("change", self.engines[self.rows % 2]), self.copy, lambda: setattr(self, "rule", self.rule + 1)]
    if self.kits and rnd.random() < 0.2: can.append(lambda: self.step("kit", *rnd.choice(self.kits)))
    if self.shapes and rnd.random() < 0.2: can.append(lambda: self.halt(rnd.choice(sorted(self.shapes))))
    return can

  def tick(self): self.now = max(self.now, self.clock); self.step("tick")

  def say(self, to):
    if to != "@people": self.fresh.add(to or "room")
    self.said.append(f"message {len(self.said)} of ada."); self.step("say", "@ada", to, "", self.said[-1])

  def halt(self, id):
    """A person stops a prompt: who asked it hears that at once."""
    self.step("stop", id)
    if id in self.open: self.give(id, None, "ada stopped it")

  def copy(self):
    """From here the walk follows a copy of the chain: what runs, and what was not read yet, stays with the source."""
    self.clear(); self.said = [text for text in self.said if any(text in t[1] for t in self.furb.turns)]
    self.step("born", f"chain{self.rows + 1}", "script")

  def rest(self):
    """From here the model answers each prompt at once and each act ends. All must come to rest."""
    before, most = self.replies, 6 * (len(self.shapes) + len(self.open) + len(self.said) + 4)
    first = lambda which: next((n for n, a in self.open.items() if which(n, *a)), None)
    while self.open or self.clock is not None:
      self.law(self.replies - before <= most, "end", "after", most, "replies still open are", {n: a[:2] for n, a in self.open.items()})
      mind = lambda n, kind, by, words: kind == "prompt" and words[0] != "@people"
      if name := first(lambda n, kind, *_: kind == "reply"):
        by = self.open[name][1]
        self.give(name, ["tell('noted')" if by not in self.shapes else "close([[], 'in short'])" if self.shapes[by].startswith("tuple") else "close(0)", 100])
      elif name := first(lambda n, *a: mind(n, *a) and n not in self.given): self.given.add(name); self.step("prompt", name, *self.open[name][2][1:])
      elif name := first(lambda n, *a: not mind(n, *a)): self.give(name, self.good(self.open[name][0], self.open[name][2]))
      elif self.clock is not None: self.tick()
      else: self.law(False, "end", [*self.open], "wait for ever")

  def finish(self):
    self.rest(); self.law(not self.shapes, "end", "no answer for", self.shapes)
    self.say(""); self.rest()
    turns = self.furb.turns
    for name, command in self.ran.items():
      if command in ("left", "waited", "one", "two", "slow", "after"): self.law(self.ever.count(name) == (command == "left"), "once", name, command, "is told", self.ever.count(name), "times")
    for text in self.said: self.law(sum(text in t[1] for t in turns if t[0][0] == "@") == 1, "heard", text, "stands in", sum(text in t[1] for t in turns if t[0][0] == "@"), "turns")
    if self.kits:
      held = self.furb.me.held; self.law(held["AGENTS.md"].startswith(f"rule {self.rule} "), "rules", "it holds", held, "at", self.rule)
      for path in held: self.law(sum(t[0] == path and t[1].startswith("rule") for t in turns) == 1, "rules", path, "stands whole", sum(t[0] == path and t[1].startswith("rule") for t in turns), "times")
      self.law(sum(t[0] == "skills" for t in turns) == 1, "rules", "the list of skills stands", sum(t[0] == "skills" for t in turns), "times")

def walk(texts, seed, number, steps=30):
  rnd = random.Random(f"{seed} {number}"); w = Walk(texts, number % 2, number % 16 == 1)
  try:
    for _ in range(rnd.randrange(3, steps)):
      if can := w.moves(rnd): rnd.choice(can)()
    w.finish()
  except Exception as x:
    held = [f"{p.id} {p.state} words {len(p.words)} idle {p.idle} news {p.news}" for p in w.furb.prompts.values()] + [f"{a.id} by {a.by and a.by.id}" for a in w.furb.acts.values()]
    return f"walk {number}: {type(x).__name__} {x} | {'; '.join(held)}", w.told
  return None, w.rows

def main(walks, seed):
  rows = 0
  for number in range(walks):
    fault, seen = walk(TEXTS, seed, number)
    if fault:
      print(fault); [print("  ", json.dumps(e)[:160]) for e in seen[-14:]]
      return 1
    rows += seen
  print(f"{walks} walks, {rows} rows, no fault")
  missed = 0
  for name, old, new in PLANTS:
    places = [n for n, text in TEXTS.items() if text.count(old) == 1]
    if len(places) != 1: print(f"planted: {name}: its place is gone"); missed += 1; continue
    wrong = {**TEXTS, places[0]: TEXTS[places[0]].replace(old, new)}
    caught = next((f for n in range(walks) if (f := walk(wrong, seed, n)[0])), None)
    print(f"planted: {name}: {caught[:150] if caught else 'NOT SEEN'}"); missed += not caught
  return 1 if missed else 0

if __name__ == "__main__":
  sys.unraisablehook = lambda *_: None  # words of a walk that is over
  code = main(int(sys.argv[1]), sys.argv[2])
  sys.stdout.flush()
  os._exit(code)  # words that still wait must not run while Python ends
