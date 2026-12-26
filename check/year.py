"""A year of one agent in one run, under the real engine with no furb. The time is a value of each event, so a year takes minutes.
Each day a person speaks some twelve times. The model works in programs that bind names, commands end late or fail, a kit watches by the clock, and the kit compact cuts the past once it is long.
A bound holds on every day, so what grows with the days breaks one: each line shows its worst in every quarter.
uv run -q --no-project -p 3.14 python -B check/year.py [days] [seed]"""
import collections, gc, json, random, re, resource, sys, time, tomllib
import engine

DAY, KIT = 86400, engine.HOME.parent.parent / "kits/compact"
SETTINGS = {name: one["default"] for name, one in tomllib.loads((KIT / "kit.toml").read_text())["settings"].items()}
engine.KITS = {"watch": engine.KITS["watch"], "compact": (KIT / "agent.py").read_text()}
BOUNDS = {  # the worst that a day may show, in this Python: that of the closed box takes some three times as long
  "past after a compact, characters": 60_000,
  "what crosses into a new memory, bytes": 6_000_000,
  "log that a start plays, bytes": 12_000_000,
  "steps that a start plays": 6_000,
  "a new memory, ms": 400,
  "one step, ms": 80,
  "memory, MB": 400,
}

class Year(engine.World):
  def __init__(self, seed):
    self.chance, self.worst, self.day, self.count = random.Random(seed), collections.defaultdict(lambda: collections.defaultdict(float)), 0, 0
    made = engine.heap
    def heap():
      begun, one = time.process_time(), made()  # of the processor, so what runs beside it counts for nothing
      inner, self.birth = one.step, True
      def step(data):
        begun = time.process_time()
        try: return inner(data)
        finally: self.sees("a new memory, ms" if '["begin"' in data[:80] else "one step, ms", (time.process_time() - begun) * 1000)
      one.step = step
      return one
    engine.heap = heap
    super().__init__()
  def load(self, name, code=""): self.step("set", f"load({name!r}, {code!r}, settings={SETTINGS if name == 'compact' else {}!r})")
  def sees(self, what, much): self.worst[what][self.day] = max(self.worst[what][self.day], much)
  def born(self, *state):
    self.log.clear()
    if state: self.sees("what crosses into a new memory, bytes", len(json.dumps(state)))
    super().born(*state)
    if state: self.sees("past after a compact, characters", self.long())
    gc.collect()  # the heap before: that of the closed box goes whole
  def long(self): return sum(len(text) for _, text in self.heap.furb.history)
  def end(self, id, value=None, error=None):
    kind, what, *_ = self.open[id]
    if value is None and not error:
      if kind == "bash" and self.chance.random() < 0.05: error = f"exit 1: {what}\nno rule to make it"
      elif kind == "bash": value = [f"$ {what}, exit 0", "".join(f"{self.chance.random()} of {what}\n" for _ in range(self.chance.choice([1, 5, 40, 300]))), 0]
      elif kind == "ask" and what != "main": value = "Go on"
    super().end(id, value, error)
  def program(self):
    """What the model writes: each kind of work once in a while, half of it under a name that is new."""
    self.count += 1
    n = self.count
    self.step("set", f"me.used, me.window = {self.long() * 2 // 5}, 1000000")  # as the daemon tells it with each reply
    text = f"Until day {self.day}: {'what was decided. ' * 200}"
    asked = " ".join(text for who, text in self.heap.furb.history if who in self.state["asks"])
    owed = "".join(f"del {name}\n" for name in re.findall(r"(\w+) [\d,]+", asked.partition("the largest first: ")[2]))
    owed += "".join(f"answer({dict(keep=[], text=text) if 'keep' in str(self.heap.furb.asks[id]) else True!r}, {id!r})\n" for id in self.state["asks"])
    return owed + self.chance.choice([
      f"out{n} = await bash('make part{n}')\nprint(out{n})\n",
      f"out = await bash('make part{n}')\nprint(out[-2000:])\nsay('Part {n} is made')\n",
      f"def part{n}(x):\n  'Part {n} of the work.'\n  return x + {n}\nprint(part{n}(1))\n",
      f"rows{n} = [*range({n % 500})]\nprint(len(rows{n}))\n",
      f"a, b = await asyncio.gather(bash('look {n}'), read('src/{n % 40}.py', span()))\n",
      f"t = await read('src/{n % 40}.py')\nawait write(t.replace('x = ', 'x{n} = ', 0))\n",
      f"bash('slow {n}')\nsay('It runs')\n",
      f"await asyncio.sleep({n % 900})\nprint('later {n}')\n",
      f"1/0 + {n}\n",
      f"say('Done {n}')\n",
      f"say('Done {n}')\n",
    ])
  def settle(self, slow=False):
    """Until only the clock, a person or a slow command goes on with it."""
    while self.open:
      if self.replies() and (text := self.program()) and self.replies(): self.reply(text)  # it can stop a reply that wrote nothing yet
      elif ids := [id for id, (kind, what, *_) in self.open.items() if slow or "slow" not in what]: self.end(self.chance.choice(ids))
      else: break
      self.now += self.chance.choice([1, 5, 30])
  def until(self, moment):
    while (due := self.state["clock"]) and due <= moment:
      self.now = max(self.now, due)
      self.step("clock")
      assert self.state["clock"] != due, f"the clock of day {self.day} stands"
      self.settle()
    self.now = max(self.now, moment)
  def lives(self, days, begins=1_790_000_000):
    self.now = begins
    self.settle()
    self.step("run", "watch('date', 60)")
    for self.day in range(days):
      for moment in sorted(self.chance.randrange(8 * 3600, 23 * 3600) for _ in range(12)):
        self.until(begins + self.day * DAY + moment)
        self.say(f"Day {self.day}: " + "look at this part and say what is so. " * self.chance.choice([1, 3, 12]))
        self.settle()
      self.settle(slow=True)
      self.read, self.said = "", []
      self.sees("log that a start plays, bytes", sum(len(a) + len(b) for a, b in filter(None, self.log)))
      self.sees("steps that a start plays", len(self.log))
      self.sees("memory, MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 << (20 if sys.platform == "darwin" else 10)))

if __name__ == "__main__":
  days, seed = [*map(int, sys.argv[1:]), 365, 1][:2] if len(sys.argv) < 3 else map(int, sys.argv[1:3])
  one, begun = Year(seed), time.perf_counter()
  one.lives(days)
  print(f"{days} days, {one.count} replies, {one.row} rows, {time.perf_counter() - begun:.0f} s. The worst of each quarter:")
  red = 0
  for what, most in BOUNDS.items():
    quarters = [max((much for day, much in one.worst[what].items() if day * 4 // days == n), default=0) for n in range(4)]
    red += (bad := max(quarters) > most)
    print(f"{'RED  ' if bad else 'green'} {what:40} {' '.join(f'{much:12,.0f}' for much in quarters)}   at most {most:,}")
  sys.exit(red > 0)
