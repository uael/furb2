"""flows: what a person does from start to goal, what else he may do on the way, and what then breaks.

eye.py calls it, and says how: flow, odd, each, chaos and states. As a check it plays each flow of xtask/check/flows/, some odd ways and some random walks:
  uv run -q --no-project xtask/check/flows.py              each flow, and 6 walks
  uv run -q --no-project xtask/check/flows.py --control    each law sees the fault that is planted for it, and a good change passes

A flow is a file of xtask/check/flows/: its goal in one sentence, what answers in place of a model, and the steps of eye.py that a person plays."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb.flows]
# when = "asked"  # until its walks have run: then after
# builds = true
# [tool.furb.laws]
# when = "after"
# builds = true
# split = 7
# args = ["--control"]
# ///
import concurrent.futures, contextlib, functools, itertools, json, multiprocessing, os, pathlib, random, re, shutil, subprocess, sys, time, tomllib
import eye, kills, motion

HERE = pathlib.Path(__file__).resolve().parent / "flows"
AT_ONCE = int(os.environ.get("FURB_WINDOWS", 3))  # windows that play side by side: each has a daemon and about 60 MB
LATE = 0.1  # seconds from an input to its frame, on a machine that is free
BUSY = lambda: "CI" in os.environ or os.getloadavg()[0] >= os.cpu_count()  # four slow cores draw a frame late now and then also at a low load
MOST = 60  # windows that the search for the shortest steps of one fault may take
STILL = 1.5  # seconds after which a wait that shows nothing new looks dead

# A walk on the paths that nobody planned.

WALK = '''say("""It stands so far. See `sum.py:3`, and https://example.com for the rest.

| name | what it is |
|---|---|
| 日本 | the second one |
| b | short |

```python
def add(a, b):
  return a + b
```""")
one = await bash("echo one; echo two")
two = await bash("echo the sum is wrong; exit 3", ok=(0, 3))
---
# slowly
say("\\n\\n".join(f"Part {n} of the answer tells of the harbor, and of what stands behind it at number {n * n}." for n in range(1, 25)))
---
got = await ask(typing.Literal["red", "blue"], "Which color shall it have?", to="@people")
say(f"It is {got}.")
---
await write("sum.py", "def add(a, b):\\n  return a + b\\n")
await bash("echo begun; sleep 4; echo late")
say("The command took its time.")
---
raise ValueError("a program can fail")
---
say("Heard.")'''
KEYS = "up down left right tab shift+tab enter pageup pagedown home end backspace delete shift+enter".split()
CHORDS = "ctrl+b ctrl+f ctrl+g ctrl+x ctrl+k ctrl+u ctrl+a ctrl+e ctrl+w ctrl+end alt+up alt+down alt+left alt+right shift+up shift+left alt+backspace".split()
WORDS = "amber basin cedar delta ember fjord grove island jasper kettle lantern nickel orchard pepper quarry ribbon saddle timber umber valley willow".split()
SIZES = "60x24 80x24 120x40 200x57 100x30 70x18 45x15 110x40 109x40".split()
QUIET = {"hover", "wheel", "size", "light", "focus", "wait", "restart", "drag"}  # what a person does with no wish to change what he wrote

def words(hand):
  """What stands on the screen and could take a press, as patterns."""
  return [(re.escape(m[0]), x) for row in hand.w.screen.display for x, m in enumerate(re.finditer(r"[\w/.:@$+]{2,}(?: [\w/.:@$+]{2,})?", row)) if not re.search(r"quit|\d\d:\d\d|\d+s\b|/\w+/|window-|/room", m[0])]

def chosen(chance, hand):
  """The next step of a walk: likely what a person does, and now and then what nobody does."""
  there = words(hand) or [("furb", 0)]
  some = lambda: chance.choice(there)[0]
  kind = chance.choices("press second double hover drag wheel nav chord esc type send size light focus paste slash wait restart".split(), (26, 5, 3, 8, 3, 8, 14, 10, 9, 10, 8, 6, 1, 1, 3, 6, 4, 2))[0]
  match kind:
    case "press" | "second" | "double" | "hover": return [f"{kind}={some()}"]
    case "drag": return [f"drag={some()}>>{some()}"]
    case "wheel": return [f"wheel={chance.choice((-9, -3, -1, 1, 3, 9))}"]
    case "nav": return [f"keys=<{chance.choice(KEYS)}>"]
    case "chord": return [f"keys=<{chance.choice(CHORDS)}>"]
    case "esc": return ["keys=<esc>"] * chance.choice((1, 1, 2))
    case "type": return [f"keys={chance.choice(WORDS)} "]
    case "send": return [f"keys={chance.choice(WORDS)}<enter>"]
    case "size": return [f"size={chance.choice(SIZES)}"]
    case "light": return [f"light={int(not hand.light)}"]
    case "focus": return ["focus=0", "focus=1"]
    case "paste": return ["paste=" + "\\n".join(chance.sample(WORDS, chance.choice((1, 2, 9))))]
    case "slash":
      name = chance.choice(("", "he", "config", "context", "help", "find", "members", "changes", "rewind", "nothing"))
      return [f"type={chance.choice('@$')}"] if chance.random() < 0.2 else [f"type=/{name}", *["keys=<enter>"] * (len(name) > 2)]
    case "wait": return [f"wait={chance.choice((0.2, 0.5, 1.2))}"]
    case "restart": return ["wait=0.7", f"restart={chance.choice(('window', 'daemon'))}"]  # what he typed in the last half second is not kept yet

# The laws, each of which holds after each step of anybody.

FAILED = r"failed: (?:\w*Error|\w*Exception)\b.*|the window failed.*|window\.py of \w+ .*(?:does not run|too long).*|a window cannot do.*"
def wrote(rows):
  """What stands in the input: the last rows with a bar at their left, or None with no input on the screen."""
  if not (those := motion.boxes(rows)): return None
  top, end, x, right = those[-1]
  texts = ["".join(c[0] or " " for c in row[x + 1:right]).strip() for row in rows[top + 1:end]]  # its first and its last row are its air
  if borders := [n for n in range(1, len(texts)) if not texts[n] and not texts[n - 1]]: texts = texts[borders[-1] + 1:]  # a question stands right above it, in one box with it
  return re.sub(r"\s", "", "".join(texts[:-2] if texts and re.match(r"(to|answers|Prompt) ", texts[-1]) else texts))  # who reads it stands below

TIMES = re.compile(r"[\u2800-\u28ff]|\b\d\d:\d\d(:\d\d)?\b|\b\d+(\.\d+)?(s|m|min|h)\b")
def calm(rows):
  """A screen without what goes on by itself, such as a spinner, a time and a light, so that a press beside them that does nothing is seen."""
  return [(TIMES.sub(lambda m: " " * len(m[0]), "".join((c[0] or " ")[0] for c in row)), [c[2] for c in row]) for row in rows]

def cuts(rows):
  """Rows whose text is cut though there is room, or runs into the edge, as words."""
  for y, row in enumerate(rows, 1):
    text = "".join((c[0] or " ")[0] for c in row)  # a cell can hold a sign and its marks, and a place here is a cell
    if len(row) >= 50 and re.match(r"[\w…]", text[-1]): yield f"row {y} runs into the right edge: {text.strip()[-50:]!r}"
    for m in re.finditer(r"…( +)(?=\S|$)", text):
      free = sum(row[x][2] == row[m.start()][2] for x in range(m.start(1), m.end(1)))
      if free >= 12 and m.end(1) < len(text) - 2: yield f"row {y} is cut before {free} free columns: {text[max(0, m.start() - 40):m.start() + 1].strip()!r}"

class Walker(eye.Hand):
  """A person whose each step is judged by the laws."""
  def __init__(self, w, laws=()):
    super().__init__(w)
    self.skips, self.laws, self.drawn_, self.pressed = 0, laws, None, None
  def place(self, sought):
    found = self.places(sought)
    if not found: raise LookupError(sought)
    x, y, last = found[0]
    return (x + min(last, x + 8)) // 2, y
  def step(self, step):
    """Play one step, and give each law that broke, as (its name, what shows it)."""
    kind, _, what = step.partition("=")
    was, film = self.rows(), motion.Film(self.w)
    self.pressed = None
    if kind == "press":
      try: at = self.place(what)
      except LookupError: self.w.film = None; self.skips += 1; return []
      self.point(*at); self.rest(); lights = time.monotonic() + (3 if BUSY() else 0.6)
      while self.shape() != "pointer" and time.monotonic() < lights: self.w.read(0.02)  # on a busy machine a light comes late
      self.pressed = at, self.shape() == "pointer", self.rows(), len(self.w.raw), eye.opened()
    try: self.play([step])
    except LookupError: self.skips += 1
    except AssertionError as why:
      self.w.film = None
      return [("ended", str(why).splitlines()[0])]
    letters, end = kind in ("keys", "type") and re.sub(r"<[^>]*>", "", what).strip(), time.monotonic() + 6
    stood = wrote(was) if letters else None
    while letters and film.keys and time.monotonic() < end - (0 if (last := film.frames[-1]).at < film.keys[0][0] else 3 if stood is not None and wrote(last.rows) == stood else 9): self.w.read(0.02)  # rest() takes a window that computes for one that is done
    frames, keys = film.cut(); self.w.film = None
    return [one for one in self.judge(kind, what, was, frames, keys) if not self.laws or one[0] in self.laws]
  def judge(self, kind, what, was, frames, keys):
    if self.w.fd not in self.open(): return [("ended", "the window is gone")]
    bad, rows, text = [], self.rows(), self.w.text()
    if m := re.search(FAILED, text): bad.append(("failed", m[0][:200]))
    before, after = wrote(was), wrote(rows)
    if kind in QUIET and before and after is not None and (gone := [w for w in WORDS if w in before and w not in after]) and len(before) < 60: bad.append(("draft", f"{' '.join(gone)} stood in the input, and is gone after {kind}"))
    bad += [("cut", one) for one in cuts(rows)][:1]
    bare = [not re.search(r"[^\s▐▄▀]", line) for line in self.w.screen.display]
    if re.search(r"to the latest\b", text) and (free := max((sum(1 for _ in run) for empty, run in itertools.groupby(bare) if empty), default=0)) >= 8: bad.append(("hidden", f"the foot says that more comes further down, and {free} rows stand empty"))
    if kind in ("keys", "type", "press") and keys:
      stood = next((f for f in reversed(frames) if f.at < keys[0][0]), frames[0])  # a frame that shows nothing new was on its way before the key
      shows = (lambda f: wrote(f.rows)) if before is not None and before != after else lambda f: (f.rows, f.caret)  # the frame of the step before can come after the key on a slow machine
      took = next((f.at - keys[0][0] for f in frames if f.at >= keys[0][0] and shows(f) != shows(stood)), None)
      most = 5 * LATE if BUSY() else LATE
      if took and took > most: bad.append(("late", f"{took * 1000:.0f} ms from the input to a frame"))
    if kind not in ("size", "restart", "light") and (those := motion.flashes(frames, [*keys, *((at, "") for at, *_ in motion.pointers(keys))])): bad.append(("flash", f"{those[0][1]} cells change and come back in {those[0][2]!r}"))
    if self.pressed:
      at, hand, lit, raw, opened = self.pressed
      same = lambda: calm(self.rows()) == calm(lit) and b"\x1b]52;" not in self.w.raw[raw:] and eye.opened() == opened
      if hand and same():
        self.w.rest(0.6)
        if same(): bad.append(("dead", f"a press on {(self.under(lit, at) or what)!r} at {at[0]},{at[1]} changes nothing, though it lights"))
      if hand and (name := self.under(lit, at)) and len(name) > 3:
        plain = lambda row: re.sub(r"[^\w ]|\d+s\b", "", "".join(c[0] for c in row)).strip()
        stood, now = ([y for y, row in enumerate(those, 1) if plain(row) == plain(lit[at[1] - 1])] for those in (lit, rows))
        if stood == [at[1]] and len(now) == 1 and now != stood: bad.append(("under", f"{name!r} goes from row {at[1]} to row {now[0]} when it is pressed, so a second press meets something else"))
    if self.caret() is None and not re.search(r"\besc \w", text) and not self.moves(): bad.append(("keys", "no caret stands on the screen, and no key moves anything: he cannot see where his keys go"))
    return bad
  def under(self, rows, at):
    """The words at a place, from a gap of two columns to the next one."""
    text = "".join(c[0] or " " for c in rows[at[1] - 1])
    return next((m[0].strip() for m in re.finditer(r"\S(?: ?\S)*", text) if m.start() <= at[0] - 1 < m.end()), "").strip("▸▾ ✓✗?")[:40]
  def moves(self):
    was = self.rows(); self.w.type(eye.key("down")); self.rest(); there = self.rows(); self.w.type(eye.key("up")); self.rest()
    return there != was or self.caret() is not None
  def home(self):
    """Whether he finds back: after some esc what he types stands in the input."""
    for n in range(7):
      if self.w.fd not in self.open(): return [("ended", "the window is gone")]
      self.w.type("zq"); self.rest()
      if "zq" in (wrote(self.rows()) or ""): self.w.type("\x7f\x7f"); self.rest(); return []
      self.w.type(eye.key("esc")); self.rest(); self.w.rest(0.3 if n < 4 else 1.2)
    return [("back", "after 7 times esc what he types does not stand in the input")]

@contextlib.contextmanager
def window(program, size=(120, 40), plant="", laws=(), kind=Walker, all_kits=False):
  """A new window, with no kit that reaches out of the machine."""
  w = eye.staged(program, size, plant, outside=all_kits)
  hand = kind(w, laws) if kind is Walker else kind(w)
  hand.most = int(os.environ.get("TRY_LAST", 40 if BUSY() else 12))
  with contextlib.suppress(AssertionError): w.until("Or begin with", 5)  # what git holds comes to the first page a moment after it: a press before that seemed to change the page
  try: yield hand
  finally: w.over()

def walk(seed, steps=40, plant="", laws=(), program=(WALK, False)):
  """A random walk. It gives its steps, and for each law that broke after how many of them, and what shows it."""
  chance, done, bad = random.Random(seed), [], {}
  size = tuple(map(int, chance.choice(SIZES[:5]).split("x")))
  with window(program, size, plant, laws) as hand:
    while len(done) < steps:
      for step in chosen(chance, hand):
        done.append(step)
        for law, why in hand.step(step): bad.setdefault(law, (len(done), why))  # it goes on, for what else breaks
        if "ended" in bad: return size, done, bad
    for law, why in hand.home(): bad.setdefault(law, (len(done), why))
  return size, done, bad

def replay(size, steps, law, plant="", program=(WALK, False), slow=False):
  """Whether these steps break this law again. slow lets the work of the session come to its end before each of the last three, since a walk had more steps before it."""
  with window(program, size, plant, (law,)) as hand:
    for n, step in enumerate(steps):
      if slow and n >= len(steps) - 3: hand.w.rest(1.2)
      if bad := hand.step(step): return n + 1, bad[0]
    if law == "back" and (bad := hand.home()): return len(steps), bad[0]
  return None

def shorter(pool, size, steps, law, plant=""):
  """The fewest steps that still break it: parts go as long as it breaks without them, several tries at once."""
  part, tries, why = max(1, len(steps) // 2), 0, None
  got = next((one for one in pool.map(replay, *zip(*[(size, steps, law, plant, (WALK, False), slow) for slow in (False, True, False)])) if one), None)
  if not got: return steps, None, AT_ONCE
  steps, why = steps[:got[0]], got[1]
  ends = [steps[-many:] for many in (1, 2, 3, 5, 8, 13) if many < len(steps)]  # most faults need the last few alone
  asks = [(test, slow) for test in ends for slow in (False, True)]
  for (test, slow), one in zip(asks, pool.map(replay, *zip(*[(size, test, law, plant, (WALK, False), slow) for test, slow in asks])) if asks else ()):
    if one: steps, why = test[:one[0]], one[1]; break
  part, tries = max(1, len(steps) // 2), len(asks) + AT_ONCE
  while len(steps) > 1:
    tests = [steps[:at] + steps[at + part:] for at in range(0, len(steps), part)]
    tries += len(tests)
    found = [(test, got) for test, got in zip(tests, pool.map(replay, *zip(*[(size, test, law, plant) for test in tests]))) if got and test]
    if found: test, got = min(found, key=lambda one: one[1][0]); steps, why = test[:got[0]], got[1]; part = min(part, max(1, len(steps) // 2))
    elif part == 1 or tries > MOST: return steps, why, tries
    else: part = max(1, part // 2)
  return steps, why, tries

def processes(many=AT_ONCE): return concurrent.futures.ProcessPoolExecutor(many, mp_context=multiprocessing.get_context("fork"))

def filmed(size, steps, out, title, plant="", program=(WALK, False)):
  """The film of the last of these steps in a new window, as one overview: the flow that is kept beside it gives each step at full size."""
  import paint
  was, paint.small = paint.small, True
  with window(program, size, plant, kind=eye.Hand) as hand:
    hand.frames = 4
    try: hand.play(steps[:-2]); hand.play([f"film={out}", *steps[-2:]])
    except (AssertionError, LookupError): pass
    finally: paint.small = was
    return "\n  ".join(line for line in hand.told if line.startswith("LOOK")) or "it shows nothing that changes"

def chaos(seeds, steps=40, folder=".", plant="", laws=(), but=(), say=functools.partial(print, flush=True)):
  """Walk with each of these seeds. Each law that broke comes with its shortest steps, how often they break it, and its film."""
  eye.windows()
  pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
  began, found, once = time.monotonic(), {}, 0
  with processes() as pool:
    runs = {pool.submit(walk, seed, steps, plant, laws): seed for seed in seeds}
    walked = 0
    for run in concurrent.futures.as_completed(runs):
      size, done, bad = run.result(); walked += len(done)
      for law, (many, why) in bad.items():
        if (not laws or law in laws) and law not in but: found.setdefault((law, re.sub(rf"\d+|'[^']*'|\b({'|'.join(WORDS)})\b", "", why).split("in the input")[-1].strip()[:60]), []).append((runs[run], size, done[:many], (law, why)))
    say(f"{len(runs)} walks, {walked} steps in {time.monotonic() - began:.0f} s: {len(found)} kinds of fault")
    for (law, _), those in sorted(found.items(), key=lambda one: -len(one[1])):
      seed, size, done, bad = min(those, key=lambda one: len(one[2]))
      short, why, tries = shorter(pool, size, done, law, plant)
      held = sum(bool(one) for one in pool.map(replay, *zip(*[(size, short, law, plant, (WALK, False), slow) for slow in (False, True, False, True)]))) if why else 0
      say(f"{'FAULT' if held else 'ONCE'} {law}: {bad[1]}\n  seed {seed}, {len(those)} of {len(runs)} walks, {size[0]}x{size[1]}")
      if not held: once += 1; say(f"  the same steps did not break it again, so it hangs on the moment: {' '.join(map(repr, short[-6:]))}"); continue
      name = pathlib.Path(folder) / f"{law}-{seed}"
      name.with_suffix(".toml").write_text(f"goal = {json.dumps('Breaks the law ' + law + ': ' + why[1], ensure_ascii=False)}\nsize = \"{size[0]}x{size[1]}\"\nmodel = '''\n{WALK}\n'''\nsteps = {json.dumps(short, indent=2, ensure_ascii=False)}\n")
      seen = filmed(size, short, f"{name}.png", law, plant)
      say(f"  {len(short)} of {len(done)} steps break it, {held} of 4 times ({tries} tries): {' '.join(map(repr, short))}\n  {why[1]}\n  {seen}\n  again: eye.py flow {name}.toml")
  return len(found) - once

# A flow, from its start to its goal.

def read(name):
  path = pathlib.Path(name) if str(name).endswith(".toml") else HERE / f"{name}.toml"
  if not path.exists(): sys.exit(f"no flow is named {name}: {', '.join(sorted(p.stem for p in HERE.glob('*.toml')))}")
  flow = tomllib.loads(path.read_text())
  return flow["goal"], (flow["model"].strip("\n"), False), flow["steps"], tuple(map(int, flow.get("size", "120x40").split("x")))

NAMES = {"up": "↑|up|arrows", "down": "↓|down|arrows", "pageup": "pageup|pgup", "pagedown": "pagedown|pgdn", "space": "space"}
def doubts(hand, kind, what):
  """What may hold a person back before a step: he sees no name for the key, or not at once which place to press."""
  text = hand.w.text().lower()
  if kind == "keys":
    for name in dict.fromkeys(re.findall(r"<([^<>\s]+)>", what)):
      if name != "enter" and not re.search(NAMES.get(name, re.escape(name)), text): yield f"nothing on the screen names {name}"
  if kind in ("press", "double", "second", "hover") and not re.search(r"^\d+,\d+$|#\d+$", what):
    if len(at := hand.places(what)) > 1: yield f"{len(at)} places look right"
    if at:
      x, y = hand.place(what); hand.point(x, y); hand.rest()
      if hand.shape() != "pointer": yield "nothing says that it takes a press"

def play(name, out=None, quiet=False, plant=""):
  """Play a flow, and tell each step with its times and its doubts. It gives whether the goal was reached, and how many doubts there are.
  With a file for it, one image shows what each step changed. With none, only the steps with a fault or a doubt are drawn."""
  import paint
  goal, program, steps, size = read(name)
  lines, tiles, doubt, drawn = [f"{name}: {goal}"], [], 0, None
  with window(program, size, plant, kind=eye.Hand) as hand:
    began = time.monotonic()
    for n, step in enumerate(steps, 1):
      kind, _, what = step.partition("=")
      held = [*doubts(hand, kind, what)]
      film, at, broke = motion.Film(hand.w), time.monotonic(), ""
      try: hand.play([step])
      except (AssertionError, ValueError) as why: broke = str(why).splitlines()[0]
      frames, keys = film.cut(); hand.w.film = None
      since = [f.at for f in frames if f.at >= at] or [at]
      gap = max(b - a for a, b in zip([at, *since], [*since, time.monotonic()]))
      if kind in ("until", "gone") and gap > STILL: held.append(f"nothing moves for {gap:.1f} s while he waits")
      if kind == "wheel" and frames[-1].rows == frames[0].rows: held.append("the wheel moves nothing")
      if keys and not broke and kind in ("keys", "type", "press") and since[0] - at > 0.5: held.append(f"the first sign of it comes after {since[0] - at:.1f} s")
      if m := re.search(FAILED, hand.w.text()): broke = m[0]
      doubt += len(held)
      first = "" if not keys else f"{(since[0] - keys[0][0]) * 1000 if since[0] >= keys[0][0] else 0:4.0f} ms"
      lines.append(f"  {n:>2} {step[:60]:60} {first:>8} {time.monotonic() - at:5.2f} s" + "".join(f"\n     DOUBT {one}" for one in held) + (f"\n     FAULT {broke}" if broke else ""))
      now = hand.rows()
      if broke or held or out and now != drawn:
        area = paint.around(paint.parts(drawn, now), *hand.w.size, least=(60, 6)) if out and drawn and len(drawn) == len(now) and len(drawn[0]) == len(now[0]) and not broke else None
        tile = paint.view(now, hand.light, paint.em(), area, hand.caret(), hand.at and (hand.at[0] - 1, hand.at[1] - 1, False))
        tiles.append(paint.captioned(tile, f"{n} {step} {time.monotonic() - began:.1f} s", (255, 90, 90) if broke or held else (150, 220, 150)))
        drawn = now
      if broke: break
  lines.insert(1, f"  {'FAULT the goal is not reached' if broke else 'HOLDS the goal is reached'} in {time.monotonic() - began:.1f} s, {doubt} doubts")
  if tiles: lines += ["  " + line for line in paint.pages(tiles, out or str(eye.BEDS / f"{pathlib.Path(name).stem}.png"))]
  if not quiet: print("\n".join(lines))
  return not broke, doubt, lines

ODD = {  # what a person does on his way, and that must take nothing from him
  "resizes": ["size=60x24", "size=120x40"], "leaves for another program": ["focus=0", "wait=0.2", "focus=1"], "turns the light on": ["light=1", "light=0"],
  "scrolls up and down": ["wheel=-3", "wheel=3"], "presses an empty place": ["press=@empty"], "opens the help and leaves it": None,
  "selects a text": ["drag=@some"], "loses the daemon": ["restart=daemon"], "closes the window and opens it": ["wait=0.7", "restart=window"],
}
def detour(name, after, odd, out, plant=""):
  """Play a flow with something odd after one of its steps. It gives why the goal is not reached, or None."""
  goal, program, steps, size = read(name)
  with window(program, size, plant, kind=eye.Hand) as hand:
    for n, step in enumerate(steps, 1):
      try: hand.play([step])
      except (AssertionError, ValueError) as why: return f"step {n} {step!r}: {str(why).splitlines()[0]}\n  LOOK " + eye.sys.modules["paint"].saved(eye.sys.modules["paint"].view(hand.rows(), caret=hand.caret()), out)
      if n != after: continue
      extra = ODD[odd] or ["second=furb", "keys=<esc>"]
      if extra == ["press=@empty"]:
        row = next((y for y, text in enumerate(hand.w.screen.display, 1) if not text.strip()), 2)
        extra = [f"press={hand.w.size[0] // 2},{row}"]
      if extra == ["drag=@some"]:
        y = next((y for y, text in enumerate(hand.w.screen.display, 1) if len(text.strip()) > 20 and y > 2), 3)
        extra = [f"drag=8,{y}>>24,{y}"]
      try: hand.play([f"size={size[0]}x{size[1]}" if one == "size=120x40" else one for one in extra])
      except (AssertionError, ValueError) as why: return f"{odd}: {str(why).splitlines()[0]}"
  return None

def odd(names, folder):
  """Play each flow with each odd thing after each of its steps."""
  eye.windows()
  pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
  with processes() as pool: held = [*pool.map(play, names, [None] * len(names), [True] * len(names))]
  for name, (reached, *_) in zip(names, held):
    if not reached: print(f"FAULT {name} does not reach its goal by the straight way, so no odd one is played: eye.py flow {name}")
  broken, names = sum(not reached for reached, *_ in held), [name for name, (reached, *_) in zip(names, held) if reached]
  asks = [(name, after, one, f"{folder}/{pathlib.Path(name).stem}-{after}-{one.replace(' ', '-')}.png") for name in names for after in range(1, len(read(name)[2])) for one in ODD]
  began = time.monotonic()
  with processes() as pool: got = [*pool.map(detour, *zip(*asks))] if asks else []
  bad = [(ask, why) for ask, why in zip(asks, got) if why]
  print(f"{len(asks)} odd ways through {len(names)} flows in {time.monotonic() - began:.0f} s, {len(bad)} do not reach the goal")
  for (name, after, one, _), why in bad[:20]: print(f"FAULT {name}: he {one} after step {after} {read(name)[2][after - 1]!r}, then {why[:200]}")
  return len(bad) + broken

# Each thing of a state, pressed in a window of its own.

def pressed(program, steps, size, at, out, plant=""):
  """What a press on one place of a state does, and whether esc or the same press takes it back."""
  with window(program, size, plant) as hand:
    hand.play(steps); hand.point(*at)
    end, was = time.monotonic() + 4, None
    while was != (was := hand.rows()) and time.monotonic() < end: hand.w.rest(0.5)  # what changes by itself is not what the press did
    was, raw, opened = hand.rows(), len(hand.w.raw), len(eye.opened())
    hand.press(*at); hand.rest(); hand.w.rest(0.6)
    now, new = hand.rows(), hand.w.raw[raw:]
    if hand.w.fd not in hand.open(): return "ends the window", None
    if len(eye.opened()) > opened: return f"opens {eye.opened()[opened:].strip()} outside", None
    if b"\x1b]52;" in new: return "copies", None
    rows = [y for y, (a, b) in enumerate(zip(calm(was), calm(now)), 1) if a != b]
    if not rows: return "DEAD: nothing changes", None
    said = f"changes rows {rows[0]} to {rows[-1]}"
    name = hand.under(was, at)
    there = [y for y, row in enumerate(now, 1) if name and name in "".join(c[0] for c in row)]
    if there and at[1] not in there: said += f", and goes to row {there[0]} from under the pointer"
    paint = hand.paint()
    paint.captioned(paint.view(now, hand.light, paint.em(), paint.around(paint.parts(was, now), *hand.w.size, least=(60, 6)), hand.caret(), (at[0] - 1, at[1] - 1, False)), name, (255, 90, 90) if at[1] not in there and there else (150, 220, 150)).save(out)
    hand.w.type(eye.key("esc")); hand.rest(); hand.w.rest(0.2)
    bare = lambda rows: [[c[0] for c in row] for row in rows[:-1]]
    if bare(hand.rows()) == bare(was): return said + ", esc takes it back", out
    hand.press(*at); hand.rest()
    return said + (", the same press takes it back" if bare(hand.rows()) == bare(was) else ", and neither esc nor the same press takes it back"), out

def each(program, steps, out=None, size=(120, 40)):
  """Press each thing of a state in a window of its own. With a file for it, one image shows what each press changed. With none, only those with a fault are drawn."""
  import paint
  began = time.monotonic()
  with window(program, size) as hand: hand.play(steps); things = hand.things()
  names = [f"{eye.BEDS}/press.{os.getpid()}.{n}.png" for n in range(len(things))]
  with processes() as pool: got = [*pool.map(pressed, *zip(*[(program, steps, size, at, name) for (at, *_), name in zip(things, names)]))]
  tiles, bad, lines = [], 0, []
  for (at, _, text, lit, hand_), (said, image) in zip(things, got):
    wrong = "DEAD" in said or "from under" in said or not (lit and hand_)
    bad += wrong
    lines.append(f"  {'FAULT' if wrong else 'DOUBT' if 'neither' in said else '     '} {at[0]},{at[1]} {text[:44]!r} {said}" + ("" if lit else ", and does not light") + ("" if hand_ else ", and the pointer stays an arrow"))
    if image and (out or wrong): tiles.append(paint.Image.open(image).copy()); tiles[-1].info.update(cell=(6 if paint.small else 9, 18), title=text)
  for name in names: pathlib.Path(name).unlink(missing_ok=True)
  print(f"{'FAULT' if bad else 'HOLDS'} {len(things)} things take a press, {bad} of them with a fault, in {time.monotonic() - began:.1f} s", *lines, sep="\n")
  if tiles: print(*paint.pages(tiles, out or str(eye.BEDS / "each.png")), sep="\n")
  return bad

def panel(name, size, light):
  _, program, steps, _ = read(name)
  with window(program, size, kind=eye.Hand) as hand:
    hand.paper(light)
    try: hand.play(steps)
    except AssertionError: pass
    return hand.rows(), hand.caret()

def states(out, names, sizes):
  """One view in each of its states, as one image: a panel for each flow and size."""
  import paint
  began = time.monotonic(); eye.windows()
  asks = [(name, tuple(map(int, size.split("x"))), False) for name in names for size in sizes.split(",")]
  with processes() as pool: got = [*pool.map(panel, *zip(*asks))]
  tiles = [paint.captioned(paint.view(rows, light, paint.em(), caret=caret), f"{name} {size[0]}x{size[1]}") for (name, size, light), (rows, caret) in zip(asks, got)]
  print(f"{len(tiles)} panels in {time.monotonic() - began:.1f} s", *paint.pages(tiles, out), sep="\n")

# The control: a fault for each law, as a kit of a person, and the law that must see it.

PLANTS = {
  "failed": '@wrap("foot")\ndef broken(foot): return foot if not state("draft").text else 1 / 0\n',
  "draft": '@on("wheel")\ndef eats(*x): state("draft").text = ""\n',
  "cut": '@wrap("top")\ndef short(top): return column(top, text("a name that is cut too early…" + " " * 30 + "x"))\n',
  "hidden": '@wrap("top")\ndef says(top): return column(top, text("ctrl+end to the latest"))\n',
  "dead": 'turn = {"n": 0}\n@wrap("top")\ndef dead(top):\n  turn["n"] += 1\n  again(0.1)\n  return column(top, text("   " + "⠋⠙⠹⠸"[turn["n"] % 4] + f" thinks  {turn[\'n\'] // 10}s"), text(("   nothing at all   ", "accent", "nothing here")))\n@click("nothing")\ndef _(rest): pass\n',
  "under": 'here = {"n": 0}\n@wrap("top")\ndef goes(top): return column(top, *[text("")] * here["n"], text(("   a thing that goes   ", "accent", "goes here")))\n@click("goes")\ndef _(rest): here["n"] = 3 - here["n"]\n',
  "flash": 'at = {"n": 0}\n@on("key", "type")\ndef _(*x): at["n"] = me.now\n@wrap("top")\ndef blinks(top):\n  gone = me.now - at["n"]\n  if gone < 9: again(0.05)\n  return column(top, text("" if gone < 9 and gone % 0.5 > 0.35 else "   a line that goes out and comes back"))\n',  # by the clock and some times: a slow machine draws few frames, and one that is empty for a single frame is never seen there
  "back": '@key("*")\ndef _(name, *x): return None if state("held", on=0).on else False\n@key("type")\ndef _(said):\n  if state("held", on=0).on or "delta" in state("draft").text: state("held").on = 1; return None\n  return False\n',
  "late": 'was = {"at": -9, "page": None}\n@on("type")\ndef _(*x): was["at"] = me.now\n@wrap("input")\ndef lags(below):\n  if me.now - was["at"] < 1 and was["page"]: again(0.05); return was["page"]\n  was["page"] = below\n  return below\n',  # by the clock: work that took as long was cut by the sandbox, and then the word never stood there
}
STEPS = {"failed": ["keys=amber "], "draft": ["keys=amber ", "wheel=-1"], "cut": ["wait=0.1"], "hidden": ["wait=0.1"], "dead": ["press=nothing at all"], "under": ["press=a thing that goes"], "flash": ["keys=amber ", "wait=3"], "back": ["keys=delta ", "keys=x"], "late": ["keys=amber "]}
NOISE = ["hover=furb", "wheel=1", "size=80x24", "size=120x40", "keys=<left>"]
GOOD = '@wrap("top")\ndef more(top): return column(top, text(("  one more row  ", "accent", "more here")), text("open" if state("more", on=0).on else ""))\n@click("more")\ndef _(rest): state("more").on = 1 - state("more").on\n'

def control():
  """Each law sees its fault and shrinks it to the steps that make it, and a good change of the window breaks none."""
  eye.windows(); bad, out = [], str(eye.BEDS / "control.png")
  mine = [one for one in kills.share([*PLANTS, "odd ways", "each", "copied", "rested", "good"]) if one != "copied" or shutil.which("sandbox-exec")]  # a bed of a real session stands behind a wall of macOS
  tells = functools.partial(print, flush=True)
  with processes() as pool:
    for law in [one for one in mine if one in PLANTS]:
      steps, why, tries = shorter(pool, (120, 40), [*NOISE, *STEPS[law], *NOISE[:2]], law, PLANTS[law])
      held = why and why[0] == law and len(steps) <= len(STEPS[law]) + 1
      tells(f"{law}: " + (f"sees it in {len(steps)} steps of {len(NOISE) + len(STEPS[law]) + 2} ({tries} tries): {why[1][:100]}" if held else f"NOT SEEN, {steps} {why}"))
      if not held: bad.append(law)
    plays = {"odd ways": lambda: [("a wheel that empties the input", pool.submit(detour, "asks", 2, "scrolls up and down", out, PLANTS["draft"])), ("", pool.submit(detour, "asks", 2, "turns the light on", out))],
      "each": lambda: [("a thing that lights and does nothing", pool.submit(pressed, (WALK, False), [], (120, 40), (10, 2), out, PLANTS["dead"])), ("", pool.submit(pressed, (WALK, False), [], (120, 40), (10, 2), out, GOOD))]}
    for name, planted, got in [(name, *one) for name in mine if name in plays for one in plays[name]()]:
      said = got.result(); said = said[0] if isinstance(said, tuple) else said
      seen = bool(said) and (name != "each" or "DEAD" in said)
      tells(f"{name}: " + (f"{'sees' if seen else 'NOT SEEN,'} {planted}: {str(said)[:90]!r}" if planted else "FAULT it refuses what is good: " + str(said) if seen else "what is good passes"))
      if seen != bool(planted): bad.append(name)
    if "good" in mine and (why := pool.submit(replay_all, GOOD, [*NOISE, "press=one more row", "keys=amber ", "press=one more row", "wheel=-1", "keys=<esc>"]).result()): bad.append("good"); tells(f"FAULT a good change is refused: {why}")
  for name, law, other, says in ("copied", copied, False, "a copy of a session does nothing, and one that acts is seen"), ("rested", rested, 1000, "a bed that nobody asks for ends and opens again, and one that never ends is seen"):
    if name not in mine: continue
    if why := law(): bad.append(name); tells(f"FAULT {why}")
    elif not law(other): bad.append(name); tells(f"NOT SEEN: {name}")
    else: tells(says)
  print(f"{len(mine)} of {len(PLANTS) + 5} laws of what a person does, {len(bad)} faults")
  return bool(bad)

def copied(held=True):
  """What is wrong with the copy of a session at work, or nothing. A copy went on with the programs of its agents beside the real ones, in the folders and on the accounts of the person."""
  base, bed = eye.BEDS / f"copied{held:d}", eye.BEDS / f"copy{held:d}"
  for place in base, bed: eye.ends(place); shutil.rmtree(place, ignore_errors=True)
  base.mkdir(parents=True)
  w, hold = eye.staged((f'''while not await bash("test -e {base}/go && echo it came", ok=(0, 1)): await asyncio.sleep(0.1)
await bash("echo once >> {base}/did")''', False)), eye.hold
  did = lambda: len((base / "did").read_text().split()) if (base / "did").exists() else 0
  def until(what, get):
    end = time.monotonic() + 60
    while not get():
      if time.monotonic() > end: raise AssertionError(f"{what} did not come in 60 s")
      eye.windows().OPEN and w.read(0.05)
  try:
    w.type("go\r"); w.until("test -e")
    if not held: eye.hold = lambda bed: None
    eye.make(bed, w.session(), w.room)
    copy = eye.windows().Window(bed)
    if held: until("a command of the copy", lambda: any((bed / "still").glob("held.*")))
    else: copy.until("test -e"); copy.rest(1)
    (base / "go").touch(); until("the work of the real one", did)
    if not held: until("the work of the copy", lambda: did() > 1)
    return "the copy did the work of the real one again" if did() > 1 else None
  finally:
    eye.hold = hold; w.over(); eye.ends(bed)
    for place in base, bed: shutil.rmtree(place, ignore_errors=True)

def rested(seconds=1):
  """What is wrong with a bed that nobody asks for anything, or nothing. Two that were left open took 2.4 cores for half an hour beside the checks of all. It ends by itself, and the next step opens it in its size."""
  bed, door = eye.BEDS / f"rested{seconds}", eye.BEDS / f"rested{seconds}.sock"
  eye.main("down", bed.name)
  shutil.move(eye.windows().stage("eye"), bed); (bed / "size").write_text("100x30")
  serves = subprocess.Popen([sys.executable, "-B", "-c", f"import eye; eye.RESTS = {seconds}; eye.serve({bed.name!r}, '100x30')"], cwd=HERE.parent, stdin=subprocess.DEVNULL)
  try:
    end = time.monotonic() + 60
    while not door.exists():
      if serves.poll() is not None or time.monotonic() > end: return "the bed did not open"
      time.sleep(0.05)
    try: serves.wait(seconds + 20 if seconds < 60 else 5)
    except subprocess.TimeoutExpired: return "a bed that nobody asks for goes on"
    if door.exists() or subprocess.run(["pgrep", "-f", f"serve {bed}/room"], capture_output=True).stdout: return "its door or its daemon outlives it"
    if eye.main(bed.name, "until=commands") or (bed / "size").read_text() != "100x30": return "the next step does not open it again in its size"
  finally: serves.kill(); serves.wait(); eye.main("down", bed.name)

def replay_all(plant, steps):
  with window((WALK, False), (120, 40), plant) as hand: return [bad for step in steps for bad in hand.step(step)] + hand.home()

def main(words):
  if words == ["--control"]: return control()
  eye.windows()
  names = words or sorted(p.stem for p in HERE.glob("*.toml"))
  with processes() as pool: got = [*pool.map(play, names, [None] * len(names), [True] * len(names))]
  for held, _, lines in got: print("\n".join(lines if not held else [lines[0], lines[-1]]))
  found = 0 if words else chaos(range(6), 30, eye.BEDS / "walks")
  return any(not held for held, *_ in got) or bool(found)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
