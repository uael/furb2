"""tour: a person of a long day goes through all of the window, on a session that is open: each sign, command, key, agent and view. What is wrong comes with its steps and its image.

  uv run -q --no-project xtask/check/tour.py FOLDER [out=PLACE] [size=68x55] [PART]...   in a new window on the session that is open for FOLDER. PART names one or more of its parts.
                                                                                          Play a phone at 68x55 and a wide screen at 198x66: each has faults that the other lacks
  uv run -q --no-project xtask/check/tour.py --control [PART]...                         on a session of its own, where each planted fault must be seen

It looks and never acts: the link of this window passes what looks, and refuses each word, command, answer and stop, so the people and agents there meet nothing of it. The window has a home of
its own, so no draft or fold of a person changes. Each kind of fault that a person had to find himself is a law here. For what no law can see, such as two signs for one thing, it keeps images:
an agent who made none of the change judges them.

It ends with 0, with 3 for faults, and with 1 when it could not play. PLACE holds faults.json and the images."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb.tour]
# when = "asked"
# builds = true
# args = ["--control", "presses", "foot", "talks", "wide"]
# [tool.furb.tour_lists]
# when = "asked"
# builds = true
# args = ["--control", "signs", "commands", "python"]
# ///
import contextlib, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, tomllib
for name in [n for n in os.environ if n[:3] == "REX"]: del os.environ[name]  # a pane that it opened would stand in the terminal of a person
import eye, flows, pyte

LINK = """#!/usr/bin/env python3
import json, os, subprocess, sys, threading
side = subprocess.Popen([os.environ["TOUR_FURB"], "socket"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**{k: v for k, v in os.environ.items() if k[:5] != "FURB_" or k == "FURB_ROOT"}, **({"FURB_HOME": os.environ["TOUR_HOME"]} if os.environ.get("TOUR_HOME") else {})})
lock, out = threading.Lock(), sys.stdout.buffer
def tell(line):
  with lock: out.write(line); out.flush()
def back():
  for line in side.stdout: tell(line)
  os._exit(0)
threading.Thread(target=back, daemon=True).start()
for line in sys.stdin.buffer:
  try: said = json.loads(line)
  except ValueError: continue
  acts = not said.keys() <= {LOOKS}
  with open(os.environ["TOUR_ACTS"], "a") as kept: kept.write(("ACT " if acts else "look ") + " ".join(said) + "\\n")
  if acts: tell((json.dumps({"refused": said.get("key", ""), "why": "this window only looks"}) + "\\n").encode()); continue
  side.stdin.write(line); side.stdin.flush()
"""
LOOKS = {"agents", "before", "bytes", "context", "entries", "files", "folders", "for", "kit", "known", "last", "login", "look", "models", "most", "open", "past", "paths", "people", "said", "session", "stood", "to", "upto", "view", "window"}  # what a line may hold that only looks. `held back: open ...` with no first screen: the line by which a window opens has a new word, so it stands here too
WAITS = r"(?m)^\W*(Loading the session|loading more)\W*$|loading the session \d+s\W*$"  # as a row of its own or at the end of the top: what people say can hold these words
def busy(he): return 1 if he.few or os.getloadavg()[0] < os.cpu_count() else 4  # how much longer a verdict waits where this machine gives a window little
FRESH = {"/invite", "/rename_session", "/allow"}  # their first word is a new name, or that of a person who may be alone here
SOON = 1.5  # seconds in which a list comes or says what it waits for
CHOICES = {"name", "agent", "model", "level", "to", "id", "kit", "place", "side", "who", "path", "key", "about", "by"}  # words of a command for which furb knows what can stand there
TRIED = "cd resume pause wake new clear compact context model effort config help quit exit login cost usage agents skills kits rewind undo copy find stop fork rename review theme permissions diff status".split()  # what a person types who knows another harness
PARTS = {}

def part(f): PARTS[f.__name__] = f; return f

class Seen(Exception):
  """The fault that a control planted is told, so nothing more has to be played."""

class Tourist(flows.Walker):
  """A person who tries all. He keeps the steps since he last stood at an empty input."""
  def __init__(self, w, room, out):
    super().__init__(w, ("ended", "failed", "cut", "back", "dead"))
    self.room, self.out, self.steps, self.faults, self.images, self.looks, self.few = room, out, [], [], [], {}, ()  # few: the commands that a control plays
    self.held = lambda: 0  # how much of what it did was held back
    self.seeks = {}  # each law that a control planted a fault for, with words of what it says
  def does(self, *steps):
    for step in steps:
      self.steps.append(step); had, held = self.skips, self.held()
      for law, why in self.step(step):
        if law == "dead":  # a press that would act is held back, and a busy machine draws late
          self.w.rest(2)
          if self.held() > held or flows.calm(self.rows()) != flows.calm(self.pressed[2]): continue
        self.law(False, law, why)
      self.law(self.skips == had, "absent", f"{step!r} finds nothing to act on")  # else what follows judges another state
      if self.w.fd not in self.open(): raise EOFError("the window is gone")
  def law(self, holds, law, why):
    """A fault once, however often it shows."""
    plain = re.sub(r"\d+", "", why)
    if holds or any(f["law"] == law and re.sub(r"\d+", "", f["why"]) == plain for f in self.faults): return holds
    image = self.out / f"fault-{len(self.faults) + 1:02}.png"
    self.paint().saved(self.drawn(), str(image))
    self.faults.append({"law": law, "why": why, "steps": self.steps[-6:], "size": "x".join(map(str, self.w.size)), "image": str(image)})
    print(f"FAULT {law}: {why}   {image.name}", flush=True)
    if self.seeks and all(any(f["law"] == one and said in f["why"] for f in self.faults) for one, said in self.seeks.items()): raise Seen
    return False
  def watch(self, seconds):
    """Look at each frame: a part that fails for a moment only is a fault too."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
      self.w.read(0.03)
      if m := re.search(flows.FAILED, self.w.text()): return self.law(False, "failed", re.sub(r"[^\w)]+$", "", m[0])[:90])
    return True
  def shown(self, at):
    """Whether the place lights and whether the pointer shows it, by a second look with a second of time: a row that moved away and a busy machine are no fault."""
    self.point(self.w.size[0], 1); self.rest(); was, end = self.rows(), time.monotonic() + 1
    self.point(*at)
    while True:
      self.w.read(0.02); old, new = (rows[at[1] - 1][at[0] - 1] for rows in (was, self.rows()))
      lit, hand = old != new, self.shape() == "pointer"
      if lit and hand or time.monotonic() > end: return lit, hand
  def keeps(self, name):
    """An image for who judges what no law sees."""
    self.paint().saved(self.drawn(), str(self.out / f"{name}.png")); self.images.append(f"{name}.png")
  def home(self):
    """Whether he finds back: after some esc what he types stands in the input."""
    most = 3 if self.few else 7
    for n in range(most):
      self.w.type("zq"); end = time.monotonic() + (1 if n < most - 1 else 4 * busy(self))  # a busy machine draws late, and only the last look tells a fault
      while not (there := "zq" in (flows.wrote(self.rows()) or "") and "Prompt" in "".join(self.w.screen.display[-6:])) and time.monotonic() < end and self.w.fd in self.open(): self.w.read(0.02)
      if there: self.w.type("\x7f\x7f"); self.rest(); return []
      if self.w.fd not in self.open(): return [("ended", "the window is gone")]
      self.w.type("\x7f\x7f" + eye.key("esc")); self.rest(); self.w.rest(0.3 if n < 4 else 1.2)
    return [("back", f"after {most} times esc what he types does not stand in the input")]
  def empties(self):
    """Back to an empty input, as a person comes there."""
    self.w.type(eye.key("ctrl+u", kitty=self.kitty())); self.rest()
    if bad := self.home(): self.law(False, *bad[0])
    self.steps = []
  def offers(self, wait=SOON):
    """What stands over the input: the rows of the list as [name, what it says, its sign and ink, whether it is the chosen one], and the line that says what a command takes."""
    end = time.monotonic() + wait
    while not any(got := self.offered()) and time.monotonic() < end: self.w.read(0.03)
    return got
  def offered(self):
    rows = self.rows()
    texts = ["".join(c[0] or "" for c in row).rstrip(" ▐") for row in rows]
    if not (those := flows.motion.boxes(rows)): return [], ""
    top, _, _, right = those[-1]
    rows = [row[:right] for row in rows]; texts = ["".join(c[0] or "" for c in row).rstrip(" ▐") for row in rows]  # at a wide screen the side stands beside the list
    if not re.fullmatch(r" *▀+", texts[top - 1]):  # one quiet row with no list, as "No agent is paused", stands on a ground of its own right above the input
      near, ground = texts[top - 1].strip(), next((c[2] for c in rows[top - 1] if (c[0] or "").strip()), None)
      return [], near if near[:1] == "/" or near and ground not in (None, rows[top - 1][0][2]) else ""
    first = next((y for y in range(top - 2, 0, -1) if re.fullmatch(r"[ ▕]*▄+", texts[y])), top - 1)  # the bar of a question that ends right above the list reaches into its first row
    lines = [(rows[y], texts[y]) for y in range(first + 1, top - 1) if texts[y].strip() and not re.fullmatch(r"\W*\d+ of \d+\W*", texts[y])]
    begins = [next((x for x, c in enumerate(row) if re.match(r"[\w@$/~.]", c[0] or "")), 0) for row, _ in lines]
    more = [at >= min(begins) + 8 for at in begins]  # the words of the chosen row go on below it, in their own column
    grounds = [next((c[2] for c in row if c[0].strip()), "") for (row, _), rest in zip(lines, more) if not rest]
    items = []
    for (row, text), at, rest in zip(lines, begins, more):
      if rest:
        if items: items[-1] = (items[-1][0], f"{items[-1][1]} {text.strip()}", *items[-1][2:])
        continue
      ground = next((c[2] for c in row if c[0].strip()), "")
      name, _, about = text.strip().partition("  ")
      if re.search(r"^\W*\d+ of \d+", name): continue  # where he stands in the list
      sign = "".join(c[0] or "" for c in row[:at]).strip()
      items.append((re.sub(r"^[^\w@$/~.]+", "", name), about.strip(), (sign, row[at + 1][1] if at + 1 < len(row) else ""), grounds.count(ground) == 1 and len(grounds) > 2))
    return items, ""
  def walked(self, most=300):
    """Each name of the open list, by going down until the first one comes again."""
    names, still = {}, 0
    for _ in range(most):
      items, _ = self.offered()
      new = [i for i in items if i[0] not in names]
      for i in new: names[i[0]] = i[1]
      self.w.type(eye.key("down")); self.rest(0.03)
      still = 0 if new else still + 1
      if still > len(items) + 1:
        self.w.rest(1); still = len(items) - 2  # a busy machine draws a key late
        if not any(i[0] not in names for i in self.offered()[0]): break
    return names

@part
def opening(he):
  """From the first moment each sign answers or says what it waits for."""
  began = time.monotonic()
  for sign in "@$/":
    he.does(f"keys={sign}")
    he.law(any(he.offers()), "waits", f"{sign} right after the start shows no list, and does not say that it waits")
    he.empties()
  while re.search(WAITS, he.w.text()) and time.monotonic() - began < 120: he.watch(0.1)
  he.watch(1)
  he.rest(); print(f"  the past stands after {time.monotonic() - began:.0f} s")
  he.law(time.monotonic() - began < 120, "opens", "two minutes after the start the window still reads the past")
  he.keeps("open")

@part
def foot(he):
  """What he can type stands on the screen while the input is empty, also while an agent works."""
  texts = he.w.screen.display
  bar = next(y for y in range(len(texts) - 1, 0, -1) if re.match(r" *▕", texts[y]))
  under = " ".join(texts[bar - 1:])
  for sign, what in ("/", "commands"), ("@", "files and agents"), ("$", "skills"):
    full = max(len(row.rstrip()) for row in texts[bar + 1:] or [""]) + len(f"   {sign} {what}") > len(texts[bar]) - 4  # what runs and how to stop it go first in a full row, and / lists the rest
    he.law(full or re.search(rf"(?<!\S){re.escape(sign)}(?= |$)", under), "unnamed", f"with an empty input nothing on the screen says that {sign} gives {what}")

def kind_of(he, name, about):
  if re.match(r"(an )?agent\b", about): return "an agent"
  if about.startswith(("is here", "is away", "everyone")): return "a person"
  name = name.lstrip("@"); path = pathlib.Path(name).expanduser() if name[:1] in ("~", "/") else he.room / name
  return "a folder" if path.is_dir() else "a file" if path.exists() else "no kind that is told"

@part
def signs(he):
  """@ shows files too, each path has its list, and one look tells the kinds apart. $ finds a skill, and tab puts it in."""
  def seen(so):
    he.does(f"keys={so}"); got = he.offers()
    if not any(got): got = he.offers(5 * busy(he)); he.law(not any(got), "waits", f"what {so[0]} offers comes later than {SOON} s after a word, and until then nothing says that it is looked for")
    lit = lambda those: next((i[0] for i in those if i[3]), "")
    items, chosen, began = got[0], [lit(got[0])], time.monotonic()
    late = lambda: so == "@" and not any(kind_of(he, i[0], i[1]) in ("a file", "a folder") for i in items)  # files can come after the names of agents
    while (gone := time.monotonic() - began) < (1.2 if so in "@$" else 0.3) or gone < (1.5 if he.few else 4) and late():
      he.w.rest(0.1); items = he.offered()[0] or items; chosen.append(lit(items))
    he.law(len({*chosen} - {""}) < 2, "moves", f"the list of {so} lights another row a moment after it came, so enter takes what he did not choose")
    for name, about, look, over in items:
      if not over: he.looks.setdefault(kind_of(he, name, about), set()).add(look)
    return items
  items = seen("@"); he.keeps("at")
  if he.law(items, "empty", "@ lists nothing"):
    kinds = {kind_of(he, i[0], i[1]) for i in items}
    he.law(kinds & {"a file", "a folder"}, "hidden", f"@ shows no file and no folder in sight, only {', '.join(sorted(kinds))}")
  he.empties()
  for so in ("@./", "@../", "@~/", "@/") if not he.few else ():
    he.law(seen(so) or he.offers(5 * busy(he))[0], "empty", f"{so} lists nothing"); he.empties()
  known = [] if he.few else subprocess.run(["git", "-C", he.room, "ls-files"], capture_output=True, text=True).stdout.split("\n")[:-1]
  names = [pathlib.Path(one).name for one in known]
  named = lambda deep: next((one for one in known if one.count("/") == deep and one[0] != "." and len(pathlib.Path(one).stem) > 4 and names.count(pathlib.Path(one).name) == 1), None)
  for whole in filter(None, (named(0), named(1), named(3), (named(1) or "").partition("/")[0])):
    so = whole.rpartition("/")[2]; so = so[:max(4, len(so) - 3)]
    items = seen(f"@{so}")
    he.law(any(i[0].strip("@/").startswith(whole[:20]) for i in items), "finds", f"@{so} does not offer {whole}"); he.empties()
  alike = sorted(a for a in he.looks if any(he.looks[a] & he.looks[b] for b in he.looks if b != a))
  he.law(not alike, "alike", f"{', '.join(alike)} have the same sign and ink in the list of @: only their words tell them apart")
  items = seen("$"); he.keeps("dollar")
  if he.law(items, "empty", "$ lists nothing"):
    name = items[min(2, len(items) - 1)][0].strip("$")
    he.empties(); found = seen(f"${name[:5]}")
    he.law(any(i[0].strip("$") == name for i in found), "finds", f"${name[:5]} does not offer {name}")
    he.empties(); he.does(f"keys=${name[:-1]}<tab>")
    he.law(f"${name}" in (flows.wrote(he.rows()) or ""), "takes", f"tab does not put ${name} into the input")
  he.empties()

@part
def commands(he):
  """Each command says what it takes, and offers what can stand there. What a person of another harness tries is found."""
  he.does("keys=/"); he.keeps("slash")
  every = he.walked(12 if he.few else 300); he.empties()
  print(f"  {len(every)} commands")
  he.law(len(every) > 5, "empty", f"/ lists {len(every)} commands")
  silent, bare = [], []
  for name in he.few or every:
    he.does(f"keys={name[:-1]}<tab>" if name[-1] == "…" else f"keys={name} "); items, usage = he.offers(0.5)
    takes = re.findall(r"^/\S+ \[?(\w+)=?", usage.partition("  ")[0])  # a row such as "No agent is paused" says that there is none to offer
    if takes and takes[0] in CHOICES and name not in FRESH:
      end = time.monotonic() + 2 * busy(he)  # what stands there can come after the line that names it
      while not items and time.monotonic() < end: he.w.read(0.03); items, _ = he.offered()
      if not items: bare.append(f"{name} {takes[0]}")
    if not items and not usage and not any(he.offers(0 if he.few else 2 * busy(he))): silent.append(name)
    he.empties()
  he.law(not bare, "bare", f"{len(bare)} commands take a word that furb knows and offer none: {', '.join(bare)}")
  he.law(not silent, "silent", f"{len(silent)} commands say nothing of what they take: {', '.join(silent)}")
  missing = []
  for word in TRIED[:3] if he.few else TRIED:
    he.does(f"keys=/{word}")
    items, usage = he.offers()
    if not usage and not any(re.search(rf"\b{word}", f"{i[0]} {i[1]}", re.I) for i in items): missing.append(word)
    he.empties()
  he.law(not missing, "tried", f"what a person tries finds nothing: {', '.join('/' + w for w in missing)}")

@part
def python(he):
  """The box for Python has the colors of Python."""
  he.does("press=Python +⌃Y", 'keys=x = [len(w) for w in "a b".split()]  # sum')
  rows = he.rows(); line = next((row for row in rows if "len(w)" in "".join(c[0] or "" for c in row)), [])
  he.keeps("python")
  if he.law(line, "python", "what is typed in the box for Python does not stand there"):
    inks = {c[1] for c in line if (c[0] or "").strip() and c[0] not in "▕▐"}
    he.law(len(inks) > 2, "colors", f"Python in the input has {len(inks)} color" + "s" * (len(inks) != 1))
  he.w.type(eye.key("ctrl+u", kitty=he.kitty())); he.rest(); he.does("press=Prompt +Python"); he.empties()

@part
def keys(he):
  """Each key that the foot names does something, and he finds back."""
  named = re.findall(r"⌃(\w)\b", " ".join(he.w.screen.display[-6:]))
  he.does("keys=/help<enter>"); he.w.rest(0.5); he.keeps("help")
  named += re.findall(r"(?:⌃|ctrl\+)(\w)\b", he.w.text()); he.empties()
  print(f"  keys: {' '.join(dict.fromkeys(named))}")
  for one in dict.fromkeys(["p", *(n.lower() for n in named if n.lower() not in "cdz")]):
    was = he.rows(); he.does(f"keys=<ctrl+{one.lower()}>")
    end = time.monotonic() + 3
    while he.rows() == was and time.monotonic() < end: he.w.read(0.05)
    he.law(he.rows() != was, "dead", f"ctrl+{one.lower()} stands on the screen and changes nothing")
    he.keeps(f"key-{one.lower()}"); he.empties()

@part
def presses(he):
  """Each thing that shows that it takes a press does something, and he finds back."""
  things = he.things()
  for at, _, text, lit, hand in things:
    if not text or lit and hand or "\U0010eeee" in text: continue  # the signs of an image
    lit, hand = he.shown(at)
    he.law(lit == hand, "shows", f"{re.sub(r'[0-9]+', 'N', text)[:40]!r} takes a press and " + ("the pointer does not show it" if lit else "does not light"))
  tried = set()
  for at, cells, text, lit, hand in things:
    plain = re.sub(r"\W|\d", "", text)[:12]
    if not hand or re.search(r"dictat|speak|voice|quit|^hold", text, re.I) or plain in tried or len(tried) > (30 if not he.few else 9 if he.seeks else 1): continue
    tried.add(plain)
    he.does(f"press={at[0]},{at[1]}")
    he.empties()
  print(f"  {len(things)} things take a press, {len(tried)} pressed")

@part
def talks(he):
  """The view of each agent that works stands whole, from its first moment and pages above too. An image of each kind of row goes to who judges the words."""
  kinds, tried = set(), []
  def looks(name, seconds):
    he.watch(seconds)
    has = {m[1] for row in he.w.screen.display if (m := re.match(r"\W*([A-Z]\w+(?: [a-z]+){0,2}).*\d(?:s|m|h)\W*$", row))}
    if has - kinds: kinds.update(has); he.keeps(name)
  while len(tried) < (1 if he.few else 8):
    for _ in range(2):  # the key folds a list that stands
      he.does("keys=<ctrl+b>"); end = time.monotonic() + 1
      while (top := next((y for y, row in enumerate(he.w.screen.display) if re.search(r"\bAgents\b", row)), None)) is None and time.monotonic() < end: he.w.read(0.03)
      if top is not None: rows = he.w.screen.display; break
    else: he.law(False, "absent", "ctrl+b shows no list of the agents"); break
    x = rows[top].index("Agents")
    those = [(m[1], y) for y in range(top + 1, len(rows)) if (m := re.match(r"\W*([\w.-]+)", rows[y][x - 2:]))]
    if not (one := next(((name, y) for name, y in those[1:] if name not in tried), None)): break
    tried.append(one[0]); he.steps = ["keys=<ctrl+b>"]; he.does(f"press={x + 4},{one[1] + 1}")
    looks(f"talk-{len(tried)}", 1.2)
    for n in range(0 if he.few else 5): he.does("keys=<pageup>"); looks(f"talk-{len(tried)}-{n}", 0.2)
    he.empties()
  print(f"  {len(tried)} agents: {', '.join(tried)}. Rows: {', '.join(sorted(kinds))}")

@part
def wide(he):
  """At a wide screen the side stands there, and an agent opens by a press and leads back."""
  small = "x".join(map(str, he.w.size))
  he.does("size=170x50"); he.w.rest(1); he.keeps("wide")
  asks = [int(n) for n in re.findall(r"(\d+) questions?\b", he.w.text())]
  asks += [len(re.findall(r"  \d+ \S", "  " + row.strip(" ▕"))) for row in he.w.screen.display if re.match(r"[ ▕]*1 \S.*  2 \S.*  3 \S", row)]  # the tabs of a card
  he.law(max(asks, default=0) <= 5, "questions", f"{max(asks, default=0)} questions wait for him at once")
  if not he.few: presses(he); he.keeps("wide-after")
  he.does(f"size={small}")

def kits_of(room, home):
  """The switch of each kit that the settings of a person and of this folder hold, and nothing else of them. A window runs the kits of its own settings alone: with none of them it told of a session what that person never sees."""
  mine, its = ((tomllib.loads(one.read_text()) if one.is_file() else {}) for one in ((home / "furb.toml" if home else pathlib.Path("~/.config/furb/furb.toml").expanduser()), pathlib.Path(room) / ".furb/furb.toml"))
  own = next((said for path, said in mine.get("project", {}).items() if pathlib.Path(path).expanduser() == pathlib.Path(room)), {})
  on = {name: said["on"] for those in (mine, own, its) for name, said in those.get("kits", {}).items() if isinstance(said, dict) and "on" in said}
  return "".join(f"[kits.{json.dumps(name)}]\non = {json.dumps(it)}\n" for name, it in on.items())

@contextlib.contextmanager
def visit(room, out, size, home="", looks=LOOKS):
  """A window of its own on the session that is open for a folder, by a link that lets through what only looks."""
  window = eye.windows()
  base = pathlib.Path(tempfile.mkdtemp(prefix=".tour-", dir="/tmp"))
  for name in "room", "home", "bin": (base / name).mkdir()
  (base / "home/furb.toml").write_text(kits_of(room, home))
  (base / "home/snapshots").symlink_to(os.environ["SNAPSHOTS"])
  (base / "bin/ssh").write_text(LINK.replace("{LOOKS}", repr(looks)))
  for name in "rex", "gh", "pbcopy", "osascript": (base / "bin" / name).write_text("#!/bin/sh\nexit 1\n")
  for one in (base / "bin").iterdir(): one.chmod(0o755)
  w = window.Window(base, *size, env={"PATH": f"{base / 'bin'}:{os.environ['PATH']}", "EDITOR": "true", "VISUAL": "true", "TOUR_FURB": os.environ.get("TOUR_FURB") or os.environ["FURB_BIN"], "TOUR_HOME": str(home), "TOUR_ACTS": str(base / "acts")}, place=f"here:{room}")
  try:
    w.until(r"(?m)^ *┃", 60)
    he = Tourist(w, room, out); he.held = lambda: (base / "acts").read_text().count("ACT ") if (base / "acts").exists() else 0
    yield he
  finally:
    acts = (base / "acts").read_text().splitlines() if (base / "acts").exists() else []
    print(f"held back: { {a[4:]: acts.count(a) for a in dict.fromkeys(acts) if a[:3] == 'ACT'} or 'nothing'}", flush=True)
    try: w.kill()
    except OSError: pass
    shutil.rmtree(base, ignore_errors=True)

def goes(he, names):
  """Play these parts, and give the faults."""
  for name in names:
    print(f"{name}: {PARTS[name].__doc__}", flush=True); began, had = time.monotonic(), len(he.faults)
    he.steps = []
    try: PARTS[name](he)
    except (EOFError, OSError, eye.windows().Still): he.law(False, "ended", f"the window ended in {name}"); break
    print(f"  {len(he.faults) - had} faults, {time.monotonic() - began:.0f} s", flush=True)
  return he.faults

def tour(room, out, size, names):
  with visit(room, out, size) as he: faults = goes(he, ["opening", *[n for n in names or PARTS if n != "opening"]])
  (out / "faults.json").write_text(json.dumps(faults, indent=1, ensure_ascii=False))
  print(f"{len(faults)} faults. Images to judge in {out}: {' '.join(he.images)}")
  return faults

# The controls, on a session of their own.

WORDS = """if me.name != "main":
  say("I read " + "along.")
  await bash("sleep 99")
elif "begun" not in globals():
  begun = True  # what the helper says asks again, and each turn would begin one more
  await write("src/deep/inside/harbor.py", "a = 1\\n")
  await write("notes.md", "one\\n")
  await bash("git init -q; git add -A")
  ask(str, "Read it", await start_agent("helper"))
  say("They are " + "here.")"""
CROWD = WORDS + """
  for n in range(7): choose(f"Which door is number {n}?", {"left": "", "right": ""}, "left")"""
PLANTS = {  # what is planted: the part that sees it, each law with words of what it says, and the window.py of a kit that brings the faults
  "agents before files": ("signs", {"hidden": "@ shows no file"}, '@complete("@")\ndef _(so): return [[f"kid{n}", "an agent, opus"] for n in range(9)]\n'),
  "a list that comes late": ("signs", {"waits": "nothing says that it is looked for"}, 'at = {}\n@complete("@")\ndef _(so): again(0.1); return [["src/late.py", ""]] if me.now - at.setdefault("n", me.now) > 2.5 else []\n'),
  "lists that mislead": ("signs", {"moves": "the list of @", "alike": "have the same sign", "finds": "does not offer", "takes": "tab does not put"}, """at = {}
@complete("@")
def _(so):
  again(0.1); rows = [["notes.md", "words"], ["src/", "a folder"], ["kid", "an agent, opus"], ["lib/", "a folder"], ["a.md", "words"]]
  return rows[int((me.now - at.setdefault("n", me.now)) / 0.4) % 2:]
@complete("$")
def _(so): return [["$" + c * 9, "a skill"] for c in "abc"] if len(so.strip("$")) < 3 else [["$zz", "a skill"]]
"""),
  "a foot that says nothing": ("foot", {"unnamed": "/ gives commands"}, '@wrap("foot")\ndef _(foot): return text("a foot")\n'),
  "no command": ("commands", {"empty": "/ lists 0", "tried": "/cd"}, '@complete("/")\ndef _(so): return []\n'),
  "commands with no words": ("commands", {"bare": "/zebra name"}, '@command\ndef zebra(name):\n  """Paint the zebra."""\n'),
  "a command that is silent": ("commands", {"silent": "/zebra"}, '@command\ndef zebra(stripe):\n  """Paint the zebra."""\n@wrap("list")\ndef _(rows): return None if "zebra" in str(rows) and "help" not in str(rows) else rows\n'),
  "a box that breaks": ("python", {"failed": "failed"}, flows.PLANTS["failed"].replace("amber", "x")),
  "a box with no colors": ("python", {"colors": "has 1 color"}, '@wrap("input")\ndef _(box):\n  def pale(one):\n    if isinstance(one, list): return [pale(o) for o in one]\n    return {k: v for k, v in one.items() if k != "code"} if isinstance(one, dict) else one\n  return pale(box)\n'),
  "a press that does nothing": ("presses", {"dead": "changes nothing", "shows": "'flat' takes a press and does not light"}, flows.PLANTS["dead"] + '@wrap("top")\ndef flat(top): return column(top, text(("   a flat thing   ", "over", "nothing flat")))\n'),
  "a fault for one frame": ("talks", {"failed": "ZeroDivisionError"}, 'at = {"n": 0}\n@wrap("foot")\ndef _(foot):\n  if view.agent == "main": return foot\n  at["n"] += 1; again(0.1)\n  return 1 / 0 if at["n"] == 2 else foot\n'),
  "a crowd of questions": ("wide", {"questions": "questions wait"}, ""),
  "keys that he cannot leave": ("python", {"back": "does not stand in the input"}, '@key("type", over=True)\ndef _(said): return None if {*said} & {*"zq"} else False\n'),
  "a window that ends": ("signs", {"ended": "the window"}, '@complete("@")\ndef _(so): do("quit"); return []\n'),
}
GOOD = "presses", "foot talks wide", "signs", "commands python"  # the parts with nothing planted, those of one window together: an open takes 5 s of the 30 that a check has
SKILL = '@complete("$")\ndef skills(so): return [["$harbor", "When a ship comes"]]\n'  # the kit that lists the skills of a machine is off here

def planted(name, part=""):
  """What breaks laws with these faults, or a part with nothing planted: the faults."""
  part, seeks, plant = PLANTS.get(name, (part, {}, SKILL))
  w = eye.staged((CROWD if "questions" in seeks else WORDS, False), (68, 24), plant, outside=False)
  try:
    he = Tourist(w, w.room, pathlib.Path(tempfile.mkdtemp(prefix=".tour-", dir="/tmp")))
    he.does("keys=go<enter>", "until=They are here"); he.steps, he.few, he.seeks = [], ("/help", "/model", "/resume", *re.findall(r"@command\ndef (\w+)", plant)), seeks
    he.few = tuple("/" + n.lstrip("/") for n in he.few)
    began = time.monotonic()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.suppress(Seen): goes(he, part.split())
    if os.environ.get("TOUR_TIMES"): print(f"{name or 'good'}, {part}: {time.monotonic() - began:.0f} s", flush=True)
    shutil.rmtree(he.out); return [(f["law"], f["why"]) for f in he.faults]
  finally: w.over()

def held(lets):
  """Whether a word of the visitor reaches the session that he visits. lets is what the link is told beside what looks."""
  w = eye.staged((WORDS, False), (68, 55))
  try:
    with contextlib.redirect_stdout(io.StringIO()), visit(w.room, pathlib.Path("/tmp"), (68, 55), w.base / "home", LOOKS | lets) as he:
      he.play(["until=to main", "keys=a word of the visitor<enter>", "wait=2"])
    return not any("visitor" in said for said in w.said())
  finally: w.over()

def whole():
  """Whether the screen of a check holds all of a frame in whose middle a film ended."""
  window, (out, to) = eye.windows(), os.pipe()
  w = object.__new__(window.Window); w.fd, w.modes, w.screen = out, b"none", pyte.Screen(30, 2)
  w.stream, window.OPEN[out], frame = pyte.ByteStream(w.screen), w, b"\x1b[?2026hall of the frame\x1b[?2026l"
  flows.motion.Film(w); os.write(to, frame[:14]); w.read(1); w.film = None; os.write(to, frame[14:]); w.read(1)
  del window.OPEN[out]; os.close(out); os.close(to)
  return "all of the frame" in w.text()

def control(parts):
  """The controls of these parts. All of them at once took 52 s at a load of 67, so two checks share them."""
  bad = [] if whole() else ["screen"]; print("a film that ends in a frame leaves the screen whole" if not bad else "FAULT the screen loses what a film held when it ended", flush=True)
  with flows.processes(min(12, os.cpu_count())) as pool:  # on 4 cores twelve windows at once showed no first screen in 60 s. Each waits for its window more than it computes, and holds some 350 MB with its session. The longest go first
    clean = {those: pool.submit(planted, "", those) for those in GOOD if {*those.split()} & {*parts}}
    good = {part: run for those, run in clean.items() for part in those.split()}
    runs = {name: pool.submit(planted, name) for name in sorted((n for n in PLANTS if PLANTS[n][0] in parts), key=lambda name: "presses commands signs foot python talks wide".index(PLANTS[name][0]))}
    kept, went = pool.submit(held, set()), pool.submit(held, {"key", "say", "about"})
    for name, run in runs.items():
      part, seeks, _ = PLANTS[name]
      sees = lambda got: {law: why for law, why in got if law in seeks and seeks[law] in why}
      seen, wrong = sees(run.result()), sees(good[part].result())
      if len(seen) < len(seeks): seen |= sees(pool.submit(planted, name).result())  # beside eleven others a light can come late
      for law in seeks:
        print(f"{law}: " + (f"FAULT it is told with nothing planted: {wrong[law][:120]}" if law in wrong else f"sees {name}: {seen[law][:100]}" if law in seen else f"NOT SEEN: {name}: {run.result()}"[:700]), flush=True)
        if law in wrong or law not in seen: bad.append(law)
    for part, run in clean.items():
      if run.result() and (told := pool.submit(planted, "", part).result()): bad.append(part); print(f"FAULT with nothing planted {part} tells {told}"[:500])
    if not kept.result(): bad.append("link"); print("FAULT a word of the visitor reached the session that he looks at")
    elif went.result(): bad.append("link"); print("NOT SEEN: a link that lets words through")
    else: print("no word of the visitor reaches the session, and a link that lets words through is seen")
  return bool(bad)

def main(words):
  given = dict(w.split("=", 1) for w in words if "=" in w)
  if words[:1] == ["--control"]: sys.exit(control(words[1:] or [*PARTS]))
  names = [w for w in words if "=" not in w]
  if not names or not pathlib.Path(names[0]).is_dir(): sys.exit(__doc__)
  out = pathlib.Path(given.get("out") or tempfile.mkdtemp(prefix="furb-tour-", dir="/tmp")); out.mkdir(parents=True, exist_ok=True)
  sys.exit(3 if tour(pathlib.Path(names[0]).resolve(), out, tuple(map(int, given.get("size", "68x55").split("x"))), names[1:]) else 0)

if __name__ == "__main__": main(sys.argv[1:])
