"""states: each screen and state of the window by its name, drawn by the real program in seconds: the empty, the loading and the failed ones too.

eye.py calls it: `eye.py states [WORD]... [out=OUT.png] [sizes=60x24,120x40]` draws those whose name or sentence holds a word, or all of them. As a check:
  uv run -q --no-project xtask/check/states.py              each state draws what it says, with no fault, and two runs give the same screens
  uv run -q --no-project xtask/check/states.py --control    a widget that raises, and a sign that comes by chance, are seen

One real session at rest says who is here, which commands and settings there are and what git holds. A state adds its own lines to those, so a window stands on it at once: nothing runs, no
model is asked, and nobody has to play the way there. A new state is one function below, with @state and the words that show that it stands."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb.states]
# when = "after"
# builds = true
# [tool.furb.states_seen]
# when = "after"
# builds = true
# args = ["--control"]
# ///
import collections, concurrent.futures, contextlib, hashlib, json, multiprocessing, os, pathlib, re, shutil, socket, subprocess, sys, tempfile, threading, time
import eye

STATES, HOURS = {}, 3 * 3600 + 90
LAST = 80  # seconds that a word may take: beside three other checks on a machine of GitHub a page took over 40
SIGNS = set("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏⣇⡏⠟⠻⢹⣸⣴⣦")
def state(stands, *steps, size=None):
  """One state: a pattern that shows that it stands, and what a person does to come there."""
  def put(f): STATES[f.__name__.strip("_")] = f, stands, steps, size; return f
  return put

class Page:
  """What a session says to one window: the lines of the real one, and then what the state adds. Its times lie hours back, so no second that counts makes two runs differ."""
  def __init__(self): self.rows, self.lines, self.looks, self.mute, self.last, self.now = [], [], {}, (), 10 ** 6, time.time() // 60 * 60
  def entry(self, *said, agent="main", ago=HOURS, cause="room", line=None):
    self.last += 1
    self.rows.append({"agent": agent, "row": self.last, "cause": cause, "at": self.now - ago, "undone": None, "line": line, "said": [*said]})
    return f"{said[0]}{self.last}"
  def done(self, name, value=None, error=None, **more): self.entry("done", name, value, error, **{"cause": "", **more})
  def he(self, words, **more): self.entry(  # with another cause the window takes it for a word of a kit and shows nothing, with no fault
    "message", "@ada", "", "", words, **{"cause": 0, **more})
  def says(self, words, to="", **more): self.entry("say", "room", to, "", words, **more)
  def program(self, code, *calls, ends=True, agent="main", ago=HOURS):
    """A program with its commands, each as (line, command, exit code or None while it runs, what it wrote)."""
    name = self.entry("reply", "room", "script", 1, [], agent=agent, ago=ago)
    for line, command, exit_, wrote in calls:
      one = self.entry("bash", "room", command, "", 600, ".", agent=agent, ago=ago, cause=name, line=f"{name}:{line}")
      if exit_ is not None: self.done(one, [exit_, wrote], agent=agent, ago=ago - 40)
    if ends: self.done(name, [code, 100, {}], agent=agent, ago=ago - 45)
    else: self.lines.append({"flow": [agent, name, code]})
    return name
  def agent(self, name, **about): self.lines.append({"agents": {name: {"model": "script", "used": 90000, "window": 200000, **about}}})
  def answers(self, asked, life):
    """What this state says to a line of the window. What it does not know the real session says."""
    if "key" in asked: return [{"kept": asked["key"]}]
    if any(kind in asked for kind in self.mute): return []
    if "look" in asked and (kind := next((k for k in asked if k in self.looks), None)): return [{"seen": asked["look"], kind: self.looks[kind]}]
    ended = {row["said"][1] for row in self.rows if row["said"][0] == "done"}
    said, then = [], self.now - HOURS
    for one in map(json.loads, life.answers(asked)):
      for row in [*one.get("past", ()), *one.get("open", ()), *(one.get("agents", ()) if "look" in asked else ())]: row["at"] = then  # the session behind may be hours old
      if "look" in asked: one["seen"] = asked["look"]
      if "look" in asked and "agents" in one: one["agents"] += [{**one["agents"][0], "name": name, "born": name, "was": [], **about} for line in self.lines if "agents" in line for name, about in line["agents"].items()]
      if "past" in one and "view" in asked: said += [line for line in self.lines if "agents" in line]; one = {**one, "past": [*one["past"], *(row for row in self.rows if row["agent"] == "main" or one["view"] == row["agent"])]}
      if "open" in one: one = {**one, "open": [*one["open"], *(row for row in self.rows if row["said"][0] in ("reply", "bash", "ask") and f"{row['said'][0]}{row['row']}" not in ended)]}
      said.append(one)
    return said + [line for line in self.lines if "agents" not in line] * any("past" in one for one in said)

@state("(?s)What shall we do.*Or begin with")  # what he can begin with comes a moment after the rest
def first(p): """The first page of a new session."""

@state("room")
def loading(p):
  """The page while its past has not come."""
  p.mute = "view", "entries"

@state("The sum is right")
def rests(p):
  """A talk at rest: a question, a program with its commands, and an answer."""
  p.he("Is the sum right?"); p.program('got = await bash("cat sum.py")\nprint(got)\nawait bash("python3 test.py")', (1, "cat sum.py", 0, "def add(a, b): return a + b"), (3, "python3 test.py", 0, "Ran 2 tests\nOK"))
  p.says("The sum is right: both tests hold.", ago=HOURS - 50)

@state("others wait")
def answers(p):
  """A long answer, with a table, a list, code and a link."""
  p.he("Which ways are there?"); p.says("""`keep` writes a row with **no line end**, so two rows of a day stand on one line.

| Way | What changes | Old files |
|---|---|---|
| A line end behind each row | one line | their last row joins the next |
| A file for each row | the reader too | must be moved |

1. Write `row.text + "\\n"`, since each reader splits there.
2. Mend the old files once:

```python
for path in folder.glob("*.log"):
  path.write_text(path.read_text() + "\\n")
```

See [the manual](https://docs.python.org/3/library/pathlib.html). The others wait.""")

@state("sleep 900")
def works(p):
  """Work that goes on: a program with one command that ended, one that runs and one that failed."""
  p.he("Build it and play the tests"); p.program('await bash("make")\nawait bash("make lint", ok=None)\nawait bash("sleep 900")', (1, "make", 0, "built in 3 s"), (2, "make lint", 1, "sum.py:3 unused name"), (3, "sleep 900", None, ""))

@state("exit 2")
def failed(p):
  """A program that a command ended, and what the agent said of it."""
  p.he("Play the tests"); name = p.entry("reply", "room", "script", 1, [], []); one = p.entry("bash", "room", "make test", "", 600, ".", cause=name, line=f"{name}:1")
  p.done(one, [2, "test_sum: 1 + 1 gives 0\nmake: *** [test] Error 2"]); p.done(name, ['await bash("make test")', 100, {}]); p.says("The test of the sum fails with exit 2, since it subtracts.")

@state("Which database")
def asks(p):
  """A question with choices."""
  p.he("Store the sessions"); p.entry("ask", "room", "@people", 'typing.Literal["Postgres", "SQLite"]', "Which database shall hold the sessions?", [])

@state("What shall it be called")
def asks_words(p):
  """A question that takes his own words."""
  p.he("Make a new kit"); p.entry("ask", "room", "@people", "str", "What shall it be called?", [])

@state("tester asks", size=(150, 36))
def agents(p):
  """Several agents, one at work, one that waits for a person and one at rest."""
  for name in ("judge", "tester", "writer"): p.agent(name)
  p.he("Review it with three others"); p.program('await bash("make test")', (1, "make test", None, ""), agent="judge"); p.entry("ask", "room", "@people", "bool", "May I delete the old logs?", [], agent="tester")
  p.says("Three others look at it now.")

@state("limit until")
def limited(p):
  """Agents that a limit of their account holds: the row of each, the one row for all others and the foot say until when."""
  held = json.dumps({"waits": "limit: The usage limit of this account is reached", "until": p.now + 8 * 3600}) + "\n"
  for name in "main", *(f"writer{n}" for n in range(9)):
    if name != "main": p.agent(name)
    if name == "writer3": p.program("await bash('make')", (1, "make all", None, ""), agent=name); continue
    p.lines.append({"flow": [name, p.entry("reply", "room", "script", 1, [], agent=name), held]})

@state("half a thought", "paste=half a thought\\nand a second line")
def draft(p):
  """A draft of several lines that he has not sent."""
  rests(p)

@state("Search", "keys=<ctrl+p>")
def palette(p):
  """The list of all that he can do."""
  rests(p)

@state("Write .zzzz", "keys=<ctrl+p>", "until=Search", "type=zzzz", "wait=0.3")
def palette_empty(p):
  """That list when nothing fits his word."""
  rests(p)

@state("/", "type=/")
def commands(p):
  """The commands behind a slash."""
  rests(p)

@state("(?i)settings", "keys=/config<enter>", "wait=0.3")
def settings(p):
  """The page of the settings."""
  rests(p)

DIFF = 'HEAD 1\n["%s", ""]\ndiff --git a/sum.py b/sum.py\nindex 1..2 100644\n--- a/sum.py\n+++ b/sum.py\n@@ -1,4 +1,5 @@\n def add(a, b):\n-  return a - b\n+  """The sum of both."""\n+  return a + b\n \n def twice(a): return 2 * a\n'
CHANGES = ".furb/git/changes.diff"
@state(r"The sum of both", "keys=/changes<enter>", "wait=0.3")
def changes(p):
  """The view of what changed."""
  rests(p); p.looks["files"] = [[CHANGES, DIFF % "/room"], [".furb/git/threads.jsonl", ""]]

@state("Looking at what changed", "keys=/changes<enter>", "wait=0.3")
def changes_loading(p):
  """That view while git is asked."""
  rests(p); p.looks["files"] = []

@state("Nothing changed", "keys=/changes<enter>", "wait=0.3")
def changes_empty(p):
  """That view when nothing changed."""
  rests(p); p.looks["files"] = [[CHANGES, 'HEAD 1\n["/room", ""]\n'], [".furb/git/threads.jsonl", ""]]

class Told:
  """What the session behind the states answered once, as its file holds it: so no daemon has to begin for an image."""
  def __init__(self, path): self.told, self.lacks = json.loads(path.read_text()), {}
  def named(asked): return re.sub(r'[^"\\]*/furb-states-\w+|\broom-\w{8}\b', "room", json.dumps(asked, sort_keys=True))  # the folder of each window has a name of its own
  def answers(self, asked):
    if not (got := self.told.get(name := Told.named(asked), [])) and {"look", "entries"} & {*asked}: self.lacks[name] = "it answered nothing" if name in self.told else "it was never asked"
    return got
LIVES = {}
def serves(door, page, life):
  """The socket of a session for one window, which says the lines of this page."""
  def one(link):
    with contextlib.suppress(OSError, ValueError), link, link.makefile("rwb") as file:  # the window ended
      for text in file:
        asked = json.loads(text)
        for said in [{"opened": "states"}] * ("open" in asked) + page.answers(asked, life): file.write(json.dumps(said).encode() + b"\n")
        file.flush()
  def all_():
    with contextlib.suppress(OSError):
      while True: threading.Thread(target=one, args=(door.accept()[0],), daemon=True).start()
  door.listen(); threading.Thread(target=all_, daemon=True).start()

def ten(now):
  """A zone in which it is ten o'clock in this minute, so no hour on the screen differs from one run to the next. `date` knows no seconds of a zone, and on Linux no name of one with under three letters: it took UTC then, and the hour of a limit changed with each minute."""
  off = int(now % 86400) // 60 - 600
  return f"TEN{'-' * (off < 0)}{abs(off) // 60}:{abs(off) % 60:02}"

def steady(hand, seconds=2.4):
  """The screen with each cell at rest, where a sign that turns is the same in each image, and the cells over which a light went meanwhile."""
  end, seen = time.monotonic() + seconds, []
  while time.monotonic() < end or not seen: hand.w.rest(0.06); seen.append(hand.rows())
  def one(cells):
    many = {*cells}
    if len(many) == 1: return cells[0]
    signs = {cell[0] for cell in many}
    sign = "⠹" if signs <= SIGNS else "0" if len(signs) > 1 and all(one.isdigit() for one in signs) else collections.Counter(cell[0] for cell in cells).most_common(1)[0][0]
    return (sign, *min((cell[1:] for cell in many), key=repr))
  columns = [[*zip(*rows)] for rows in zip(*seen)]
  return [[*map(one, row)] for row in columns], {(y, x) for y, row in enumerate(columns) for x, cells in enumerate(row) if len({cell[1:] for cell in cells}) > 1}

def drawn(name, size, light, plant, real):
  """The cells of one state in a window of its own, where its caret stands, which cells a light went over, and what is wrong with it."""
  import judged, window
  f, stands, steps, _ = STATES[name]
  if real not in LIVES: LIVES[real] = Told(real / "told.json") if (real / "told.json").exists() else judged.Life(real / "room", os.environ["FURB_BIN"], real / "home")
  life = LIVES[real]
  f(page := Page())
  base = pathlib.Path(tempfile.mkdtemp(prefix="furb-states-", dir="/tmp")).resolve()
  shutil.copytree(real / "home", base / "home", symlinks=True, ignore=shutil.ignore_patterns("sessions", "*.part", "*.new"))
  (base / "room").mkdir(); (base / ".cache").mkdir(); (base / "bin").symlink_to(real / "bin")
  (base / ".cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")  # the compiled interpreter
  if plant:
    (kit := base / "home/kits/zz").mkdir()
    (kit / "window.py").write_text(plant); (kit / "kit.toml").write_text('about = "one more"\ndefault = true\n')
  (place := base / "home/sessions" / hashlib.sha256(os.fsencode(base / "room")).hexdigest()[:12]).mkdir(parents=True)
  door, wrong = socket.socket(socket.AF_UNIX), ""
  door.bind(str(place / "socket")); serves(door, page, life)
  w = window.Window(base, *size, env={"TZ": ten(page.now), "HOME": str(base)})
  hand = eye.Hand(w); hand.most, lit = LAST, set()
  try:
    if steps: w.until("The sum is right", LAST); w.until("to main", LAST)  # a list that opens before the talk came keeps its first rows, and what came later stands at its end
    if light: hand.paper(True)
    hand.play(steps); w.until(stands, LAST); hand.rest(0.2, 1)
    rows, lit = steady(hand)
    if fault := re.search(r"\w+ of \w+ failed: .*", w.text()): wrong = fault[0].strip()
  except (AssertionError, ValueError) as why: rows, wrong = hand.rows(), (re.search(r"\w+ of [\w-]+ failed: .*", str(why)) or [str(why)[:3000]])[0].strip()
  finally: caret = hand.caret(); door.close(); w.over()
  if wrong and (lacks := getattr(life, "lacks", {})): wrong += "".join(f"\n    no answer stands for {name[:300]}: {why}" for name, why in lacks.items())
  return rows, caret, lit, wrong

def stood():
  """The session at rest behind all of them: its home, and what it says to a window. It is asked once for each program and each text of an agent, so a change of what is drawn needs none."""
  root = eye.ROOT
  texts = [p for part in ("kits/*/agent.py", "kits/*/look.py", "kits/*/kit.toml", "crates/furb-agent/text/*") for p in sorted(root.glob(part)) if p.is_file()]
  digest = hashlib.sha256(b"".join([os.environ["FURB_BIN"].encode(), pathlib.Path(__file__).read_bytes(), *(p.read_bytes() for p in texts)])).hexdigest()[:12]
  if (kept := eye.BEDS / f"states-{digest}").exists(): os.utime(kept); return kept
  w = eye.staged(('say("heard")', False), (100, 30), outside=False)
  end = time.monotonic() + 60
  while not w.rows("select row from entry where kind = 'answer'") and time.monotonic() < end: w.rest(0.1)  # its first turn, in which each kit begins
  w.kill()
  try:
    for name in "first", "settings": drawn(name, (100, 30), False, "", w.base)
    life, end = LIVES.pop(w.base), time.monotonic() + 40
    while (none := [name for name, got in life.told.items() if not got]) and time.monotonic() < end:  # a look has some seconds there, and the first ones of a session take more
      for name in none: del life.told[name]; life.answers(json.loads(name))
    life.end()
  finally: subprocess.run(["pkill", "-KILL", "-f", f"serve {w.room}"])
  (w.base / "told.json").write_text(json.dumps({Told.named(json.loads(name)): [line.decode() for line in got] for name, got in life.told.items()}))
  shutil.rmtree(w.base / "home/sessions", ignore_errors=True)
  try: shutil.move(w.base, kept)
  except OSError: shutil.rmtree(w.base, ignore_errors=True)  # another one made it meanwhile
  return kept

def draws(asks, real, plant=""):
  with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("FURB_WINDOWS", 0)) or max(4, os.cpu_count() - 2), mp_context=multiprocessing.get_context("fork")) as pool:
    return [*pool.map(drawn, *zip(*[(*one, plant, real) for one in asks]))]

def states(out, words=(), sizes="", light=False):
  """The states that one of these words names, all of them with none, as one image."""
  began = time.monotonic(); eye.windows()
  import paint
  names = [name for name, (f, *_) in STATES.items() if not words or any(re.search(word, f"{name} {f.__doc__}", re.I) for word in words)]
  if not names: sys.exit(f"no state has {' or '.join(words)}: {', '.join(STATES)}")
  asks = [(name, tuple(map(int, size.split("x"))), light) for name in names for size in (sizes or "x".join(map(str, STATES[name][3] or (100, 30)))).split(",")]
  real = stood(); at = time.monotonic() - began; got = draws(asks, real)
  drew = time.monotonic() - began
  tiles = [paint.captioned(paint.view(rows, light, paint.em(), caret=caret), f"{name} {size[0]}x{size[1]}: {wrong.partition(chr(10))[0] or STATES[name][0].__doc__.strip()}") for (name, size, _), (rows, caret, _, wrong) in zip(asks, got)]
  told = paint.pages(tiles, out)
  print(f"{len(tiles)} states in {time.monotonic() - began:.1f} s, the session behind them {at:.1f}, the windows {drew - at:.1f}", *(f"FAULT {name} {size[0]}x{size[1]}: {wrong}" for (name, size, _), (*_, wrong) in zip(asks, got) if wrong), *told, sep="\n")
  return any(wrong for *_, wrong in got)

RAISES = '@wrap("top")\ndef _(below): return 1 / 0\n'
CHANCE = 'luck = []\n@wrap("top")\ndef _(below): luck or luck.append(me.now); return column(below, text(f"{luck[0]:.6f}"))\n'  # what is random comes by the same seed in each window
def check(names, plant=""):
  """What is wrong with these states, and where two runs of one differ."""
  asks = [(name, (100, 30), False) for name in names for _ in "ab"]
  got = draws(asks, stood(), plant)
  said = []
  for name, (one, _, lit, wrong), (two, _, also, again) in zip(names, got[::2], got[1::2]):
    line = lambda row: re.sub(r"\d+s\b|(?<=\dh )\d+m\b", "0s", "".join(cell[0] for cell in row).strip())
    same = lambda y, a, b: line(a) == line(b) and (re.search(r"\b0s\b", line(a)) or all(m == n or (y, x) in lit | also for x, (m, n) in enumerate(zip(a, b))))  # seconds count as the machine lets them, and shift what stands beside them
    if wrong or again: said.append(f"{name}: {wrong or again}")
    elif at := next((y for y, (a, b) in enumerate(zip(one, two)) if not same(y, a, b)), None): said.append(f"{name}: two runs differ in row {at + 1}, {line(one[at])[:80]!r} and {line(two[at])[:80]!r}{next((f", in column {x + 1}: {m} and {n}" for x, (m, n) in enumerate(zip(one[at], two[at])) if m != n and (at, x) not in lit | also), "")}")
  return said

if __name__ == "__main__":
  began = time.monotonic(); eye.windows()
  if "--control" in sys.argv:
    raised, lucky = check(["first", "rests"], RAISES), check(["first", "rests"], CHANCE)
    seen = [len(raised) == 2 and all("failed" in one for one in raised), len(lucky) == 2 and all("differ" in one for one in lucky)]
    print(*(f"{'SEEN' if saw else 'NOT SEEN'} {what}: {said}" for saw, what, said in zip(seen, ("a widget that raises", "a sign that comes by chance"), (raised, lucky))), sep="\n"); sys.exit(not all(seen))
  said = check(sys.argv[1:] or [*STATES])
  print(*said, f"{len(sys.argv[1:] or STATES)} states, each twice, {len(said)} at fault, {time.monotonic() - began:.1f} s", sep="\n"); sys.exit(bool(said))
