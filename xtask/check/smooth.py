"""smooth: what follows the hand, a turn of the wheel, a held key, a drag, a new size, shows in the next picture of the display, also in a long session.

  uv run -q --no-project xtask/check/smooth.py              each turn alone, in a short session and in a long one: these laws, which hold on a busy machine too
      cost   the processor time of a turn: at most MOST, and in the long session hardly more than in the short one
      crowd  the same MOST beside many agents and many commands that run
      menu   the same MOST from a press or a key to the frame of the menu that it opens, there too
      even   each turn moves the text by as many rows as the others
      waste  a frame changes something, and one input draws one frame
      rest   once the hand stops nothing moves
  uv run -q --no-project xtask/check/smooth.py --control [LAW]   each law sees the fault that is planted for it
  uv run -q --no-project xtask/check/smooth.py --pace [TURNS] [WIDExHIGH]   what a person sees: each action at the pace of a hand, with the milliseconds from an
      input to the end of its frame and between two frames, how many of these came more than a picture of a display of 60 Hz late, and what still moves after the last input. A
      busy machine makes these numbers worse, so no law stands on them"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb.smooth]
# when = "after"
# builds = true
# [tool.furb.smooth_sees]
# when = "after"
# on = "here"
# builds = true
# args = ["--control"]
# ///
import collections, os, re, select, statistics, sys, threading, time
import eye, motion
from judged import work

MOST = 8.0 if sys.platform == "darwin" else 24.0  # milliseconds of a processor for one turn or menu: a display of 120 Hz shows a picture every 8.3, and a machine at GitHub is less than half as fast as the one of a person
FIXED = 8.0  # milliseconds of slower() on most machines at GitHub
GROWS = 1.5, 0.5 if sys.platform == "darwin" else 4.0  # how many times as much a turn may cost in the long session, and so many milliseconds more: where time counts and no instructions, the two sessions meet other moments of the machine
SHORT, LONG = 40, 700  # turns of a session
AGENTS, RUNS = 12, 60  # the crowd: agents that rest, and commands that run
SIZE = 200, 57
window = eye.windows()
END = b"\x1b[?2026l"
UP, DOWN = "\x1b[<64;40;15M", "\x1b[<65;40;15M"
MENUS = {"the second button": ("\x1b[<2;40;15M\x1b[<2;40;15m", "Find in this session"), "ctrl+p": ("\x10", "Search commands"), "/": ("/", "/model +Change"), "@": ("@", "\\d+ names")}  # what a person does, and what stands in the menu that it opens
TURNS = '''for turn in range(%d):
  say(f"""## Part {turn}

The harbor of day {turn} is told here with **some words** and `code{turn}.py`, long enough that it takes a second row in the window of a person who reads it at this width, as most do.

- one thing of {turn}
- another thing of {turn}

```python
def f{turn}(a, b):
  return a + b + {turn}
```""")
  if turn %% 10 == 0: await bash(f"echo the command of {turn}")
say("ALL IS" + " SAID")'''
CROWD = f'''
for n in range({AGENTS}): await start_agent(f"hand{{n}}")
for _ in range({RUNS}): bash("cat ../hold", timeout=3600)'''
STREAM = "\n---\n# slowly\nsay(" + repr("\n\n".join(f"Part {n} of the stream tells of the harbor, and of what stands behind it at number {n * n}." for n in range(1, 60))) + ")"

def used(pid):
  """The seconds that a process took of a processor. macOS counts instructions, which other work does not change, and 14 million of them take a millisecond."""
  return work(pid) / 14e3

def slower():
  """How much longer this machine takes for one fixed work than most at GitHub do. One there took 7 ms for a turn for which another one took 31, so each cost is divided by it. Where instructions are counted it is 1."""
  if sys.platform == "darwin": return 1.0
  def took():
    began = time.thread_time(); held = {f"{n} of the harbor": [n] for n in range(20_000)}; "".join(sorted(held, key=lambda one: one[::-1])).count("harbor")
    return time.thread_time() - began
  return min(took() for _ in range(3)) * 1000 / FIXED

def opened(turns, size, planted="", crowd=False):
  base = window.stage("smooth")
  os.mkfifo(base / "hold")  # each command of the crowd waits at it until freed() opens it
  with (base / "home/furb.toml").open("a") as file: file.write("kits.agents.most = 0\n")  # an agent may have six others at work, and the crowd is larger
  (base / "home/kits/script/words").write_text(CROWD * crowd + "\n" + TURNS % turns + STREAM)
  if planted:
    (kit := base / "home/kits/zz").mkdir()
    (kit / "window.py").write_text(planted); (kit / "kit.toml").write_text('about = "a planted fault"\ndefault = true\n')
  w = window.Window(base, *size)
  w.until("to main +script"); w.type("go\r"); w.until("ALL IS SAID|Part 59 of"); w.rest(1.5)
  return w

def freed(w):
  """Let the commands of the crowd end, which outlive a daemon, and then the session."""
  hold = os.open(w.base / "hold", os.O_RDWR); time.sleep(0.2); os.close(hold)
  w.over()

def turned(w, many, key):
  """Each input alone, and the frames that it brings: (milliseconds of a processor for each, how far the text went at each, frames that changed nothing, frames after the last)."""
  film = motion.Film(w)
  began, went, waste = used(w.pid), [], 0
  for _ in range(many):
    w.type(key); end = time.monotonic() + 5
    while len(w.film.frames) < 2 and time.monotonic() < end: w.read(0.02)
    w.rest(0.01)
    frames, _ = film.cut()
    far = {down for a, b in zip(frames, frames[1:]) for down in motion.moves(a, b)}
    went.append(max(far, key=abs) if far else 0)
    waste += sum(a.rows == b.rows for a, b in zip(frames, frames[1:])) + max(len(frames) - 2, 0)
  cost = (used(w.pid) - began) / many * 1000 / slower()
  w.rest(0.5); frames, _ = film.cut(); w.film = None
  return cost, went, waste, sum(bool(motion.moves(a, b)) for a, b in zip(frames, frames[1:]))  # a time of the session that goes on moves no text

def opens(w):
  """Each menu opened and shut eight times: the milliseconds of a processor until the frame that shows it stands, in the middle of all, by what a person did."""
  film, costs, stood = motion.Film(w), collections.defaultdict(list), [0]
  take = film.take
  def taken(got): stood[0] = used(w.pid); take(got)  # before the frame is read here, since the window goes on meanwhile
  film.take = taken
  def step(did, key, sign, there):
    began, late = used(w.pid), time.monotonic() + 5
    w.type(key)
    while any(re.search(sign, row) for row in film.frames[-1].texts) != there:
      w.read(0.005); assert time.monotonic() < late, f"menu: {did} shows nothing:\n" + "\n".join(film.frames[-1].texts)
    costs[did].append((stood[0] - began) * 1000 / slow); w.rest(0.3)
  for _ in range(8):
    slow = slower()
    for name, (key, sign) in MENUS.items(): film.cut(); step(name, key, sign, True); step(f"the way out of {name}", "\x7f" if key.isprintable() else "\x1b", sign, False)
  w.film = None
  return {did: statistics.median(took) for did, took in costs.items()}

def judged(planted="", plays=((SHORT, False), (LONG, False), (SHORT, True))):
  """Plays the sessions, each as its turns and whether a crowd is there, and gives the laws that broke."""
  broken, costs = [], []
  for turns, crowd in plays:
    w = opened(turns, SIZE, planted, crowd)
    try:
      turned(w, 10, UP)  # what is drawn for the first time costs more
      rounds = [turned(w, 20, UP) for _ in range(3)]
      menus = opens(w) if crowd else {}
    finally: freed(w)
    cost, went = min(one[0] for one in rounds), sum((one[1] for one in rounds), [])  # what other work adds to a round is no cost of a turn
    waste, late = (sum(one[at] for one in rounds) for at in (2, 3))
    assert cost and all(menus.values()), f"a cost of nothing was not measured: {cost} {menus}"
    if not crowd: costs.append(cost)
    usual = statistics.mode(went)
    print(f"  {turns} turns{f', {AGENTS} agents and {RUNS} commands' * crowd} at {SIZE[0]}x{SIZE[1]}: {cost:.1f} ms of a processor for each turn of the wheel, {usual} rows down at each, {waste} frames too many, {late} after the last, on a machine that takes {slower():.2f} of the usual time")
    if menus: print("  a menu there: " + ", ".join(f"{one:.1f} ms for {name}" for name, one in menus.items()))
    broken += [f"menu: {name} takes {one:.1f} ms of a processor, and {MOST:.0f} are there" for name, one in menus.items() if one > MOST]
    if crowd:  # its spinner and its seconds move by themselves, so the laws on what moves say nothing here
      if cost > MOST: broken.append(f"crowd: a turn takes {cost:.1f} ms of a processor beside {AGENTS} agents and {RUNS} commands, and {MOST:.0f} are there")
      continue
    if not usual or sum(far != usual for far in went) > len(went) // 20: broken.append(f"even: the text went {sorted(set(went))} rows at a turn, and {usual} is usual")
    if waste > len(went) // 20: broken.append(  # the session says something by itself now and then
      f"waste: {waste} frames for {len(went)} turns changed nothing or came beside another")
    if late: broken.append(f"rest: the text moves {late} times after the last turn")
  if not costs: return broken
  if costs[1] > MOST: broken.append(f"cost: a turn takes {costs[1]:.1f} ms of a processor, and {MOST:.0f} are there")
  if costs[1] > costs[0] * GROWS[0] + GROWS[1]: broken.append(f"cost: a turn takes {costs[0]:.1f} ms with {SHORT} turns and {costs[1]:.1f} with {LONG}, so it grows with the past")
  return broken

PLANTS = {
  "cost": '@wrap("top")\ndef _(top):\n  sum(len(i.key) for _ in range(400) for i in items)\n  return top\n',
  "crowd": '@wrap("top")\ndef _(top):\n  for _ in [*agents] * 4: [a for a in running() if not show("hides", a)]\n  return top\n',
  "menu": '@on("menu")\ndef _(*_): sum(n * n for n in range(1_000_000))\n',
  "even": 'count = [0]\n@on("wheel")\ndef _(*_):\n  count[0] += 1\n  if count[0] % 3 == 0: press("wheelup")\n',
  "waste": 'late = [0.0]\n@on("wheel")\ndef _(*_): late[0] = me.now + 0.004\n@wrap("foot")\ndef _(foot):\n  if late[0] > me.now: again(0.004)\n  return column(foot) if late[0] > me.now else text("after")\n',
  "rest": '@on("wheel")\ndef _(*_): loop.call_later(0.2, press, "wheelup")\n',
}

# What a person sees, at the pace of a hand.

def paced(w, name, inputs, rate, tail=0.6):
  """Give inputs at so many a second while another thread takes what comes, so that reading is in no time."""
  got, going, sent = [], [True], []
  def take():
    while going[0]:
      if select.select([w.fd], [], [], 0.02)[0]:
        try: got.append((time.perf_counter(), os.read(w.fd, 1 << 20)))
        except OSError: pass
  reader = threading.Thread(target=take); reader.start()
  start = time.perf_counter() + 0.05
  for n, one in enumerate(inputs):
    while (left := start + n / rate - time.perf_counter()) > 0: time.sleep(left if left > 0.002 else 0)
    sent.append(time.perf_counter())
    if callable(one): one()
    else: os.write(w.fd, one.encode())
  time.sleep(tail); going[0] = False; reader.join()
  frames, left, was = [], b"", None
  whole = any(END in b for _, b in got)
  for at, b in got:
    left += b
    while END in left if whole else left:
      one, end, left = left.partition(END) if whole else (left, b"", b"")
      w.stream.feed(motion.clean(one)); new = [motion.look(w.screen, y) for y in range(w.screen.lines)], w.screen.cursor.x, w.screen.cursor.y
      frames.append((at, len(one), new != was)); was = new
  go = [f for f in frames if f[0] >= sent[0] and f[2]]
  if len(go) < 3: return print(f"{name:16} {len(go)} frames, so nothing moved")
  part = lambda x, p: sorted(x)[min(len(x) - 1, int(len(x) * p))]
  late = [(next((f[0] for f in go if f[0] >= t), t) - t) * 1000 for t in sent]
  gaps = [(b[0] - a[0]) * 1000 for a, b in zip(go, go[1:])]
  after = [f for f in go if f[0] > sent[-1]]
  print(f"{name:16}{(len(go) - 1) / (go[-1][0] - go[0][0]):5.0f}/s of {rate:3}  to frame {part(late, .5):5.1f} {part(late, .99):6.1f} {max(late):6.1f}  between {part(gaps, .5):5.1f} {part(gaps, .99):6.1f}  late {sum(g > 1000 / rate + 16.7 for g in gaps):3}  "
    f"{len([f for f in frames if f[0] >= sent[0]]) - len(go):3} change nothing  {len(after)} after the hand, until {max((f[0] - sent[-1]) * 1000 for f in after) if after else 0:4.0f} ms  {statistics.median(f[1] for f in go):6.0f} bytes", flush=True)

def pace(w, size):
  wide, high = size
  point = lambda x, y, code=0, end="M": f"\x1b[<{code};{x};{y}{end}"
  def fling(seq):
    speed, left, made = 50.0, 0.0, []
    while speed > 0.6: left += speed / 8; made.append(seq * int(left)); left -= int(left); speed *= 0.97
    return [one for one in made if one]
  paced(w, "wheel up", [UP] * 100, 120); paced(w, "wheel down", [DOWN] * 80, 120)
  paced(w, "fling up", fling(UP), 120); paced(w, "fling down", fling(DOWN), 120)
  paced(w, "page up", ["\x1b[5~"] * 40, 30); paced(w, "page down", ["\x1b[6~"] * 36, 30)
  w.type("\x1b[1;5F")
  w.rest(0.5)
  paced(w, "typing", [*"the harbor of the day is told here with some words "] , 30)
  paced(w, "arrow left", ["\x1b[D"] * 40, 30); w.type("\x15" * 2); w.rest(0.3)
  paced(w, "drag", [point(30, 8)] + [point(30 + n % 60, 8 + n * (high - 20) // 100, 32) for n in range(100)] + [point(80, high - 13, 0, "m")], 120); w.rest(0.3)
  def sized(n): return lambda: w.resize(wide - n % 20, high - n % 8)
  paced(w, "size", [sized(n) for n in range(1, 41)], 60); w.resize(wide, high); w.rest(0.5)
  w.type("/"); w.rest(0.4); paced(w, "list", ["\x1b[B"] * 40, 30); w.type("\x1b"); w.rest(0.3); w.type("\x15"); w.rest(0.3)
  w.type("tell more\r"); w.until("Part 3 of the stream")
  paced(w, "wheel, it writes", ([UP] * 20 + [DOWN] * 20) * 3, 120)

def main(words):
  if words[:1] == ["--control"]:
    bad = []
    for law, planted in PLANTS.items() if len(words) < 2 else [(words[1], PLANTS[words[1]])]:
      seen = [one for one in judged(planted, ((SHORT, law in ("crowd", "menu")), (LONG, False))[:1 if law in ("crowd", "menu") else 2]) if one.startswith(law + ":")]
      print(f"{law}: " + (f"sees what was planted: {seen[0][:120]}" if seen else "NOT SEEN, what was planted"), flush=True); bad += [law] * (not seen)
    return bool(bad)
  if words[:1] == ["--pace"]:
    size = next((tuple(map(int, w.split("x"))) for w in words if re.fullmatch(r"\d+x\d+", w)), SIZE)
    turns = next((int(w) for w in words if w.isdecimal()), LONG)
    print(f"{turns} turns at {size[0]}x{size[1]}, a load of {os.getloadavg()[0]:.0f} on {os.cpu_count()} processors. Milliseconds: the median, the 99th of a hundred and the slowest")
    w = opened(turns, size)
    try: pace(w, size)
    finally: w.over()
    return False
  broken = judged()
  print("\n".join(broken) or "what follows the hand holds")
  return bool(broken)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
