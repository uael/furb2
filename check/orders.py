"""orders.py WALKS SEED: play events in random orders on the text that a mind runs, and check its laws after each one.

No process, no disk and no clock take part, so a walk is a pure function of its number. Each walk runs with a random part of the kits, one
in four with none, so the core must hold without any of them. This file names no kit: the folder of each brings a check.py with its own
programs, files, laws and faults. An event can also be another text of furb or of its kernel, a kit that comes, changes or goes, a command or a copy of the mind. The laws:
  waits    each open prompt names at least one act that is open, or the clock
  one      at most one reply runs at a time
  due      while no reply runs, no prompt is left that must be asked
  fair     a prompt that must be asked sees each other prompt asked once at most before it
  fresh    a message goes to the model before anybody is asked what to do
  answered a reply that was asked is stopped only by a person who stops its prompt
  left     work that was left to run is stopped only by a person who stops its prompt
  grow     what a model has read changes only when it forgets
  kept     the text of an open prompt is never gone
  heard    each message of a person stands in exactly one turn
  once     the end of a command that no word awaited is told once, and that of an awaited one never
  noise    no turn tells of a task that the collector of Python found
  kit      a kit that comes again hears each event once
  copy     a copy runs nothing of the programs of its source, whatever wakes or collects them
  shape    a person answers with a value of the shape that was asked, or with nothing
  first    a message of a person is read before any other prompt is asked
  stop     a program that is stopped by its name ends
  shown    what a show picks is told once, whether its read is awaited or not, and a read with no show is not told
  free     what a program printed goes when the model forgets it
  owed     a call that nobody awaits, and one that cannot work here, are told
  runs     a turn names all that still runs for its prompt
  gone     a kit that is turned off leaves no hook, no verb, no program and no act, and the next turn says so
  command  a command wakes no model, and who gave it gets one answer
  ring     no program waits for itself, also through another one
  undone   after a step was undone the mind reads why, and what was let go runs no more
  end      once the model answers and the acts end, each prompt gets its answer and nothing runs, within a bound of replies
Each planted fault, of the core and of each kit, must break a law, or this check proves nothing. It exits 1 on a fault."""
import asyncio, fnmatch, functools, gc, hashlib, json, os, pathlib, random, re, sys, tomllib, types
from collections import Counter

root = pathlib.Path(__file__).resolve().parent.parent
sys.modules["_furb"] = types.ModuleType("_furb")
sys.modules["_furb"].library = lambda name: None
KERNEL, RENEW = (root / "guest/kernel.py").read_text(), (root / "guest/renew.py").read_text()
TEXTS = {"engine": (root / "text/engine.py").read_text(), **{p.parent.name: p.read_text() for p in sorted((root / "kits").glob("*/mind.py"))}}
TEXTS["beat"] = "@on('born', 'kit')\nasync def _beat(*_):\n  bash('beat')\n  await asyncio.sleep(1)\n  me.beats = getattr(me, 'beats', 0) + 1"  # a program of a kit that waits for the clock alone, with an act that nothing awaits
LATER = [p.parent.name for p in sorted((root / "kits").glob("*/kit.toml")) if not tomllib.loads(p.read_text())["default"]]  # a mind loads these when it needs them
CHECKS = {}
for path in sorted((root / "kits").glob("*/check.py")):
  CHECKS[path.parent.name] = found = types.ModuleType(f"check of {path.parent.name}")
  exec(compile(path.read_text(), str(path), "exec"), found.__dict__)
compiled = functools.lru_cache(maxsize=256)(compile)

PROGRAMS = [
  "pass", "close(1)", "print('seen')", "raise ValueError('mine')", "a = bash('left')", "await bash('waited')", "a = bash('left'); close(2)",
  "close(3); await bash('after')", "close(3); await asyncio.Event().wait()", "close(4); raise ValueError('after')", "await prompt(int, 'myself')", "await prompt(int, 'person', '@people')",
  "await asyncio.sleep(1)", "await asyncio.Event().wait()", "bash('stopped').cancel()", "await asyncio.wait([bash('timed')], timeout=1)",
  "await asyncio.gather(bash('one'), bash('two'))", "tell('hello')", "tell('done', '@ada', 'src/log.rs:1'); close(5)", "this is no program",
  "async with asyncio.timeout(1): await bash('slow')", "await bash('waited'); close(8)", "await asyncio.gather(bash('one'), bash('two')); close(9)",
  "[close(6, id) for id in [*prompts] if id != 'room']", "await prompt(int, 'crafted', craft=['b = bash(\"made\")', 'await b; close(7)'])",
  "forget([], 'in short')", "forget([t[0] for t in turns[-3:]], 'in short')", "await kit('extra'); print(extra())", "await kit('none')", "await read('a')", "await read('quiet')",
  "await read('shown', grep('text'))", "read('shown', span())", "await asyncio.gather(read('shown', defined()), read('shown', grep('t')))", "(await read('a')).edit(9, 9, 'x')",
  "t = await read('a'); await write(t.replace('a', 'c').append('d'))", "write('new', 'x')", "print('seen'); forget([], 'in short')",
]
COMMANDS = {  # each with its answer, or with nothing when that depends on the moment
  "/model opus/high": "opus/high", "/bash echo x  y": "ok", "/run print('p'); 1 + 1": "p\n2", "/run await bash('timed')": None, "/config kits.x.y some words": "told", "/tell hello to=@ada": "done", "/read a": "a text",
  "/stop none": "nothing named none runs", "/close": None, "/forget keep=[] in short": "done", "/bash": None, "/none x": "no command has the name /none", "/reload x": "/reload takes no more words, and not 'x'", "/bash x timeout=soon": "timeout takes number, and not 'soon'",
}
HELD = "box = globals().setdefault('box', asyncio.Queue())\nasync def held(own):\n  try: await box.get()\n  finally: bash(f'held {own}')\nawait held(me.name)"
OWED = {"asyncio.sleep(3)": "never awaited", "import time; time.sleep(1)": "does not work here", "input('x')": "does not work here", "open('x')": "does not work here"}
RING = ["await asyncio.gather(*running.values(), return_exceptions=True)", "await asyncio.gather(*[t for n, t in running.items() if n != word.get()])", "for t in [*running.values()]: await t"]
PROGRAMS += [*RING * 2, *[HELD, "globals().setdefault('box', asyncio.Queue()).put_nowait(1)"] * 3, *OWED, "a = bash('stopped'); stop(a.id)", "[stop(n) for n in [*running] if n != asyncio.current_task().id]", "stop('none')", *(f"await kit('{name}')" for name in LATER)]
PLANTS = [
  ("a prompt can starve", "  prompts[p.id] = prompts.pop(p.id)\n", ""),
  ("the count of idle replies never falls", "        p.news, p.idle, p.called = True, 0,", "        p.news, p.called = True,"),
  ("a prompt with no act rests", 'return "rests" if self.id == "room" else "asks"', 'return "rests"'),
  ("two replies at once", "if not p or any(a.first for a in acts.values()): return", "if not p: return"),
  ("a close ends what was left to run", "  for a in acts.values(): a.by = heir(a.by)", "  for a in [a for a in acts.values() if a.by is p]: a.cancel()"),
  ("news is told and wakes nobody", "        p.news, p.idle, p.called = True, 0,", "        p.idle, p.called = 0,"),
  ("an awaited result is told again", "  a.heard |= bool(a._callbacks)\n", ""),
  ("a result that nobody awaited is lost", "    if not a.heard:\n", "    if a.heard:\n"),
  ("what a person said is forgotten", ' or t[0][0] == "@"]', "]"),
  ("an open prompt is forgotten", " or t[0] in prompts", ""),
  ("the past of a model changes", "    news.clear()\n    if p.craft", "    news.clear()\n    if len(turns) > 4: turns[1] = ['user', 'other']\n    if p.craft"),
  ("a person waits behind the work", "key=lambda p: not p.called", "key=lambda p: 0"),
  ("a message to a prompt that closes wakes nobody", "  if p.called: room.called, room.news, room.idle = True, True, 0\n", ""),
  ("a stop by name ends nothing", "if id in acts | running: stop(id)", "if id in acts | running: pass"),
  ("what a show picks is told to nobody", "    if a.show: a.space.run(value.show, a.show)\n", ""),
  ("a read that is shown is told whole too", "if a.exception() or not a.show: say(", "if True: say("),
  ("what was printed stays for ever", 'say(f"from {word.get() or me.name}", sep', 'say(p.id if p else me.name, sep'),
  ("what still runs is not named", "if heir(x.by) is p]", "if x.by is None]"),
  ("a kit that comes again hears twice", "  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]\n  new = ", "  new = "),
  ("a kit that is off still hears", "  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]\n  _drop", "  _drop"),
  ("a kit that is off still gives its verbs", "  for k in getattr(old, \"__all__\", ()):\n", "  for k in ():\n"),
  ("a kit that is off still runs", "    if name in (getattr(t, \"kit\", None)", "    if name in (None"),
  ("a kit that is off leaves its acts", "  for a in [a for a in acts.values() if a.kit == name]:\n", "  for a in []:\n"),
  ("nobody is told that a kit is off", "  say(f\"kit {name}\", f\"it was turned off", "  str(f\"it was turned off"),
  ("new settings do not reach a kit", "old.settings = settings or {}", "pass"),
  ("a command has no answer", "  send(\"tell\", who, own, cut(\"\\n\".join([*seen, told]).strip()) or \"done\")\n", ""),
  ("a command wakes the model", "  say(name, f\"{who} gave {line}\")\n", "  say(name, f\"{who} gave {line}\")\n  prompts[\"room\"].news = True\n"),
]

EXTRA = "def extra(n=1):\n  'Do more.'\n  return n\n\n@on('tick')\ndef _hear(*_): pass"

KERNEL_PLANTS = [
  ("a program waits for itself", "if not self.ready and not untied(): return", "if not self.ready: return"),
  ("nobody reads why a step was undone", 'furb.say("furb", text); furb', "furb"),
  ("what is let go takes its results along", "        a.heard = False\n", ""),
  ("another kernel loses what runs", '("out", "program", "loop", "lost")', '("out", "program", "lost")'),
  ("a call that nobody awaits is silent", "  warnings.showwarning = warned\n", "  warnings.showwarning = lambda *a, **k: None\n"),
  ("a copy lets the collector run the cleanup of its source", "  lost.append((tasks, ", "  lost.append((set(), "),
  ("what wakes in a copy goes on in it", "is t] if on is not None else ()", "is t] if False else ()"),
  ("a person answers with a value of another shape", "    if not fits(value, eval(shape", "    if False and not fits(value, eval(shape"),
]

class Broken(Exception): pass

class Walk:
  """One heap with a World made of plain values. rows counts the log, so each act takes the name that the log would give."""
  def __init__(self, texts, kits, sweep=False):
    self.sweep, self.kits, self.known = sweep, {n: [n, texts[n], {}] for n in kits}, {n: CHECKS[n] for n in kits if n in CHECKS}
    self.on, self.asks, self.loose = {*kits}, {}, set()
    self.programs = PROGRAMS + [p for c in self.known.values() for p in getattr(c, "PROGRAMS", [])]
    self.engines = texts["engine"], texts["engine"].replace("is yours{", "is yours now{").replace("def tell(", "def newer(): return 1\n\ndef tell(")
    self.kernel = types.ModuleType("kernel"); self.kernel.__dict__["compile"] = compiled
    self.source = texts.get("kernel", KERNEL)
    exec(compiled(self.source, "kernel", "exec"), self.kernel.__dict__)
    self.kernel.begin(texts["engine"], [*self.kits.values()], {"__name__": "words"})
    self.furb, self.rows, self.replies, self.rule, self.now, self.clock = self.kernel.furb, 0, 0, 0, 0.0, None
    self.said, self.read, self.told, self.ever = [], [], [], []
    self.owed, self.got, self.looks = Counter(), Counter(), Counter()
    self.clear(); self.step("born", "mind1", "script")

  def clear(self): self.open, self.shapes, self.ran, self.passed, self.given, self.fresh, self.called = {}, {}, {}, {}, set(), set(), set()

  @property
  def checks(self): return [c for n, c in self.known.items() if n in self.on]

  def law(self, holds, name, *seen):
    if not holds: raise Broken(f"{name}: {' '.join(map(str, seen))[:600]}")

  def ask(self, name):
    """Let the check of each kit speak at one of its moments: asked, laws or finish."""
    for c in self.checks:
      if found := getattr(c, name, None): found(self)

  def step(self, *event):
    furb, hears, was = self.furb, sum(map(len, self.furb.hooks.values())), event[0] == "kit" and event[1] in self.furb.kits
    self.rows_of = self.rows; self.rows += 1; self.told.append(event)
    if self.sweep: gc.collect()
    got = json.loads(self.kernel.step(json.dumps([self.now, self.rows, event])))
    self.clock, ends = got["clock"], []
    if event[0] == "prompt": self.shapes[event[1]] = event[2]
    if event[0] == "stop":
      self.law(event[1] not in furb.running, "stop", event[1], "still runs")
      if self.shapes.pop(event[1], None): self.move(event[1])
    if event[0] == "furb": self.law(furb.source == event[1], "furb", "the old text stays")
    if event[0] == "kit" and event[2] is None: self.gone(event[1])
    if event[0] == "kit" and event[2] and was: self.law(furb.kits[event[1]].settings == event[3], "kit", event[1], "has other settings"); self.law(sum(map(len, furb.hooks.values())) == hears, "kit", event[1], "hears", hears, "events, then", sum(map(len, furb.hooks.values())))
    for kind, by, *words in got["acts"]:
      self.rows += 1; name = f"{kind}{self.rows}"
      if kind == "bash" and words[0].startswith("held"): self.law(words[0] == f"held {furb.me.name}", "copy", "a program of the source goes on in its copy with", words[0])
      match kind:
        case "tell" if by in self.asks and words[:2] == ["@ada", by]:
          line, answers = self.asks[by]; answers.append(words[2]); self.law(COMMANDS.get(line) in (None, words[2]) or "there is none" in words[2] or "it failed" in words[2] or "it was stopped" in words[2] or words[2].endswith("was let go"), "command", line, "is answered by", words[2])
        case "tell" | "forget" | "commands": pass
        case "stop":
          self.law(event[0] == "stop" or not words[0].startswith("reply"), "answered", words[0], "was asked and is stopped by", event)
          self.law(event[0] == "stop" or self.open.get(words[0], ("", "", [""]))[2][0] != "left", "left", words[0], "was left to run and is stopped by", event)
          self.open.pop(words[0], None)
          if words[0] in self.shapes: ends.append(["stop", words[0]])
        case "close":
          self.law(words[0] in self.shapes, "one answer", words[0]); del self.shapes[words[0]]; self.move(words[0])
          if words[0] in self.open: ends.append(["done", words[0], words[1], None])
        case _:
          self.open[name] = kind, by, words
          if kind in ("reply", "craft"):
            self.law(not self.called or by in self.called, "first", by, "is asked before", self.called)
            called = by in self.called; self.called.discard(by)
            self.replies += kind == "reply"; self.fresh.discard(by); self.passed.pop(by, None)
            for p in furb.prompts.values():
              if p.state == "asks" and not called: self.passed.setdefault(p.id, []).append(by)
            if kind == "reply":
              told = re.findall(r"(\w+) \(\d+ s\)", furb.turns[-1][1]); live = [x.id for x in [*furb.running.values(), *furb.acts.values()] if furb.heir(x.by) is furb.prompts[by] and x.id != name]
              self.law(told == live, "runs", "the turn of", by, "names", told, "and there run", live)
          elif kind == "prompt" and "did nothing" in words[2]: self.law(by not in self.fresh, "fresh", by, "asks what now with a message unread")
    if event[0] == "command": self.law(not any(kind == "reply" for kind, *_ in got["acts"]) or event[2][:5] in ("/stop", "/clos"), "command", event[2], "wakes the model")
    if any(kind == "reply" for kind, *_ in got["acts"]): self.ask("asked")
    self.holds(got); self.ask("laws")
    for e in ends: self.done(e)

  def holds(self, got):
    furb = self.furb; asks = [p.id for p in furb.prompts.values() if p.state == "asks"]
    self.law(set(got["waits"]) == set(self.shapes), "waits", "the open prompts are", [*self.shapes], "and it names", got["waits"])
    for id, names in got["waits"].items():
      alive = [n for n in names if n in self.open or n == "clock" and self.clock is not None]
      self.law(names and alive == names and id not in names, "waits", id, "names", names, "and open is", [*self.open])
    self.passed = {id: self.passed.get(id, []) for id in asks}
    for id, others in self.passed.items(): self.law(len(others) == len(set(others)), "fair", id, "waits while these are asked", others)
    self.law(not self.kernel.untied(), "ring", "programs wait for each other", [*furb.running])
    noise = [t for t in furb.turns + furb.news if t[0] == "furb" and "no step" not in t[1]]; self.law(not noise, "noise", noise)
    self.law(set(furb.acts) == set(self.open), "acts", [*furb.acts], "against", [*self.open])
    runs = [n for n, (kind, *_) in self.open.items() if kind in ("reply", "craft")]
    self.law(len(runs) < 2, "one", runs)
    self.law(not asks or any(a.first for a in furb.acts.values()), "due", asks)
    grown = furb.turns[:len(self.read)] == self.read
    self.law(grown or any(kind == "forget" for kind, *_ in got["acts"]), "grow", "turn", next((i for i, (x, y) in enumerate(zip(furb.turns, self.read)) if x != y), len(self.read)))
    new = furb.turns[len(self.read):] if grown else [t for t in furb.turns if t not in self.read]
    self.ever += [t[0] for t in new if t[0].startswith("bash")]
    self.got += Counter(text for _, said in new for text in {*OWED.values()} if text in said)
    self.looks["told"] += sum(said.count("shown, ") for _, said in new)
    self.law(not any("quiet text" in said or said.strip() == "shown text" for _, said in new), "shown", "a read is told whole")
    if any(kind == "forget" and words[1] == [] for kind, *words in got["acts"]):
      left = [t for t in self.read if (t[0].startswith("from ") or t[1].strip() == "seen") and any(t is u or t == u for u in furb.turns)]; self.law(not left, "free", "after forget there stands", left)
    self.read = [[*t] for t in furb.turns]
    for id in self.shapes: self.law(any(t[0] == id and "[close with" in t[1] for t in furb.turns + furb.news), "kept", id, "is open and its text is gone")

  def gone(self, name):
    furb = self.furb
    self.law(name not in furb.kits and not any(f.__module__ == name for fs in furb.hooks.values() for f in fs), "gone", name, "still hears")
    left = [k for k, v in self.kernel.names.items() if getattr(v, "__module__", "") == name]; self.law(not left, "gone", name, "still gives", left)
    left = [a.id for a in furb.acts.values() if a.kit == name]; self.law(not left, "gone", name, "still runs", left)
    left = [t for t in asyncio.all_tasks(self.kernel.loop) if getattr(t, "kit", "") == name and not t.cancelling()]; self.law(not left, "gone", name, "still has the programs", left)
    self.law(any(t[0] == f"kit {name}" and "turned off" in t[1] for t in furb.turns + furb.news), "gone", name, "goes and nobody is told")

  def turned(self, name):
    """A person turns a kit off, or on again, or changes its text or its settings."""
    how = self.rows % 3
    if name not in self.on: self.on.add(name)
    elif how == 0: self.on.remove(name); return self.step("kit", name, None)
    elif how == 1: self.kits[name] = [name, self.kits[name][1] + "\n# newer", self.kits[name][2]]
    else: self.kits[name] = [name, self.kits[name][1], {"n": self.rows}]
    self.step("kit", *self.kits[name])

  def takes(self, act, name):
    """A mind asks for a kit: it comes as an event, and then the act ends."""
    code = {**{n: TEXTS[n] for n in LATER}, "extra": EXTRA}.get(name)
    if not code: return self.give(act, None, "there is none")
    self.step("kit", name, code, {}); self.give(act, True)

  def done(self, event):
    if event[0] == "done" and self.open.pop(event[1], None) is None: return
    self.step(*event)

  def answer(self, name, shape, value):
    """A person answers. A value of another shape raises before anything changed, so the log holds it as cut and the question stays."""
    event = "answer", "@ada", name, value, shape
    if self.kernel.fits(value, eval(shape)):
      self.open.pop(name)
      return self.step(*event)
    self.rows += 1
    try: self.kernel.step(json.dumps([self.now, self.rows, event]))
    except self.furb.Refused: return
    self.law(False, "shape", value, "answers", shape)

  def give(self, name, value=None, error=None):
    if self.open[name][0] == "read" and self.open[name][2][0] == "shown" and error is None: self.looks["asked"] += 1
    if self.open[name][0] == "bash": self.ran[name] = self.open[name][2][0]
    if self.open[name][0] == "reply" and value and value[0] in OWED: self.owed[OWED[value[0]]] += 1
    self.done(["done", name, value, error])

  def move(self, id):
    """A prompt is over: a message that it never read is for the room."""
    if id in self.called: self.called.remove(id); self.called.add("room")

  def files(self):
    found = {}
    for c in self.checks: found |= c.files(self) if hasattr(c, "files") else {}
    return found

  def good(self, kind, words):
    """What the World gives when an act ends well."""
    match kind:
      case "craft": return [words[0], 0]
      case "model": return words[0]
      case "config" | "reload": return "told"
      case "bash": return [0, "ok"]
      case "read": return self.files().get(words[0], f"{words[0]} text")
      case "files":
        new = lambda path, text: words[1].get(path) != hashlib.sha256(text.encode()).hexdigest()
        return [[path, text[:words[2] or None]] for where in words[0] for path, text in sorted(self.files().items()) if fnmatch.fnmatchcase(path, where) and new(path, text)]
      case _: return 1

  def moves(self, rnd):
    """Each event that can come now, as a function."""
    can = []
    for name, (kind, by, words) in self.open.items():
      if kind == "reply": can += [lambda n=name: self.give(n, [rnd.choice(self.programs), rnd.choice([100] * 9 + [300_000])])] * 3 + [lambda n=name: self.give(n, None, rnd.choice(["the provider refused", "too long by 7 tokens"]))]
      elif kind == "prompt" and words[0] != "@people":
        if name not in self.given: can.append(lambda n=name, w=words: (self.given.add(n), self.step("prompt", n, *w[1:])))
      elif kind == "kit": can.append(lambda n=name, w=words: self.takes(n, w[0]))
      else:
        if kind == "prompt": can += [lambda n=name, w=words: self.answer(n, w[1], 1), lambda n=name, w=words: self.answer(n, w[1], b"no value".hex() if w[1] == "int" else 1.5)]
        can.append(lambda n=name, k=kind, w=words: self.give(n, self.good(k, w)))
        if kind == "bash": can.append(lambda n=name: self.give(n, [1, "it failed"]))
        elif kind not in ("craft", "files", "prompt"): can.append(lambda n=name: self.give(n, None, "there is none"))
    if self.clock is not None: can.append(self.tick)
    if len(self.said) < 12: can.append(lambda: self.say(rnd.choice(["", "@people", *self.shapes])))
    if len(self.shapes) < 4: can.append(lambda: self.step("prompt", f"prompt{self.rows + 1}", "int", "from a person", []))
    if rnd.random() < 0.2: can += [lambda: self.step("furb", self.engines[self.rows % 2]), self.renew, self.copy, lambda: setattr(self, "rule", self.rule + 1)]
    if any(kind == "prompt" and by is None for kind, by, _ in self.open.values()): can.append(self.copy)  # a kit asks for itself, and its copy must know that nobody answers there
    if self.kits and rnd.random() < 0.3: can.append(lambda: self.turned(rnd.choice([*self.kits])))
    if rnd.random() < 0.3: can.append(lambda: self.command(rnd.choice([*COMMANDS])))
    if self.furb.running and rnd.random() < 0.2: can.append(lambda: self.step("stop", rnd.choice(sorted(self.furb.running))))
    if rnd.random() < 0.1: can.append(lambda: self.undone(rnd.choice(["", None, None, *sorted(self.furb.running)])))
    if self.shapes and rnd.random() < 0.2: can.append(lambda: self.halt(rnd.choice(sorted(self.shapes))))
    return can

  def renew(self):
    """Another kernel, as the host sends it. All that lives goes on."""
    sys.modules["kernel"] = self.kernel
    self.step("furb", f"{RENEW}_renew({json.dumps(self.source)})\n")
    self.step("furb", self.engines[self.rows % 2])

  def undone(self, which):
    """The host undid a step. What a program that is let go had read already can be told once more."""
    runs, furb = [*self.furb.running], self.furb
    if which is None: self.ran.clear(); self.loose |= {n for n, (_, by, _) in self.open.items() if by}
    self.step("undone", f"no step {self.rows}", which)
    self.law(any(f"no step {self.rows_of}" in t[1] for t in furb.turns + furb.news), "undone", "the mind reads nothing of it")
    if which is None: self.law(not {*runs} & {*furb.running}, "undone", "there still run", [*furb.running])

  def tick(self): self.now = max(self.now, self.clock); self.step("tick")

  def say(self, to):
    if to != "@people": self.fresh.add(to or "room"); self.called.add(to or "room")
    says = ["", *(s for c in self.checks for s in getattr(c, "SAYS", []))]
    self.said.append(f"message {len(self.said)} of ada. {says[self.rows % len(says)]}"); self.step("say", "@ada", to, "", self.said[-1])

  def command(self, line): self.asks[f"command{self.rows + 1}"] = line, []; self.step("command", "@ada", line)

  def halt(self, id):
    """A person stops a prompt: who asked it hears that at once."""
    self.step("stop", id)
    if id in self.open: self.give(id, None, "ada stopped it")

  def copy(self):
    """From here the walk follows a copy of the mind: what runs, and what was not read yet, stays with the source."""
    self.asks = {}
    self.clear(); self.owed, self.got, self.looks = Counter(), Counter(), Counter(); self.said = [text for text in self.said if any(text in t[1] for t in self.furb.turns)]
    self.step("born", f"mind{self.rows + 1}", "script")
    if box := self.kernel.names.get("box"): box.put_nowait(1)  # what a program of the source waits for comes in the copy too

  def rest(self):
    """From here the model answers each prompt at once and each act ends. All must come to rest."""
    before, most = self.replies, 6 * (len(self.shapes) + len(self.open) + len(self.said) + 4)
    first = lambda which: next((n for n, a in self.open.items() if which(n, *a)), None)
    mind = lambda n, kind, by, words: kind == "prompt" and words[0] != "@people"
    while self.open or self.clock is not None:
      self.law(self.replies - before <= most, "end", "after", most, "replies still open are", {n: a[:2] for n, a in self.open.items()})
      if name := first(lambda n, kind, *_: kind == "reply"):
        by = self.open[name][1]
        self.give(name, ["tell('noted')" if by not in self.shapes else "close([[], 'in short'])" if self.shapes[by].startswith("tuple") else "close(0)", 100])
      elif name := first(lambda n, *a: mind(n, *a) and n not in self.given): self.given.add(name); self.step("prompt", name, *self.open[name][2][1:])
      elif name := first(lambda n, kind, *_: kind == "kit"): self.takes(name, self.open[name][2][0])
      elif name := first(lambda n, *a: not mind(n, *a)): self.give(name, self.good(self.open[name][0], self.open[name][2]))
      elif self.clock is not None: self.tick()
      else: self.law(False, "end", [*self.open], "wait for ever")

  def finish(self):
    self.rest(); self.law(not self.shapes, "end", "no answer for", self.shapes)
    self.law(not self.furb.running, "end", "programs still run", [*self.furb.running.values()])
    self.say(""); self.rest()
    for name, command in self.ran.items():
      if command in ("left", "waited", "one", "two", "slow", "after"): self.law(self.ever.count(name) == (command == "left" or name in self.loose), "once", name, command, "is told", self.ever.count(name), "times")
    for name, (line, answers) in self.asks.items(): self.law(len(answers) == 1, "command", name, line, "has the answers", answers)
    self.law(self.looks["asked"] == self.looks["told"], "shown", self.looks)
    self.law(self.owed == self.got, "owed", self.owed, "and told are", self.got)
    people = [t[1] for t in self.furb.turns if t[0][0] == "@"]
    for text in self.said: self.law(sum(text in t for t in people) == 1, "heard", text, "stands in", sum(text in t for t in people), "turns")
    self.ask("finish")

def walk(texts, seed, number, steps=30):
  rnd = random.Random(f"{seed} {number}"); names = [n for n in texts if n not in ("engine", "kernel")]
  w = Walk(texts, [[], names][number % 4] if number % 4 < 2 else [n for n in names if rnd.random() < 0.5], number % 16 == 1)
  try:
    for _ in range(rnd.randrange(3, steps)):
      if can := w.moves(rnd): rnd.choice(can)()
    w.finish()
  except Exception as x:
    held = [f"{p.id} {p.state} programs {len(p.live(w.furb.running))} idle {p.idle} news {p.news}" for p in w.furb.prompts.values()] + [f"{a.id} by {a.by and a.by.id}" for a in w.furb.acts.values()]
    return f"walk {number} with {[*w.kits]}, on {sorted(w.on)}: {type(x).__name__} {x} | {'; '.join(held)}", w.told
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
  for owner, name, old, new in [("kernel", *p) for p in KERNEL_PLANTS] + [("engine", *p) for p in PLANTS] + [(n, *p) for n, c in CHECKS.items() for p in getattr(c, "PLANTS", [])]:
    whole = TEXTS.get(owner, KERNEL)
    if whole.count(old) != 1: print(f"planted in {owner}: {name}: its place is gone"); missed += 1; continue
    wrong = {**TEXTS, owner: whole.replace(old, new)}
    caught = next((f for n in range(walks) if (f := walk(wrong, seed, n)[0])), None)
    print(f"planted in {owner}: {name}: {caught[:150] if caught else 'NOT SEEN'}"); missed += not caught
  return 1 if missed else 0

if __name__ == "__main__":
  sys.unraisablehook = lambda *_: None  # words of a walk that is over
  code = main(int(sys.argv[1]), sys.argv[2])
  sys.stdout.flush()
  os._exit(code)  # words that still wait must not run while Python ends
