"""tour: a person of a long day goes through all of the window, on a session that is open: each sign, command, key, agent and view. What is wrong comes with its steps and its image.

  uv run -q --no-project xtask/check/tour.py FOLDER [out=PLACE] [size=68x55] [PART]...   in a new window on the session that is open for FOLDER. PART names one or more of its parts
  uv run -q --no-project xtask/check/tour.py --control                                   on a session of its own, where each planted fault must be seen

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
# args = ["--control"]
# ///
import contextlib, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
for name in [n for n in os.environ if n[:3] == "REX"]: del os.environ[name]  # a pane that it opened would stand in the terminal of a person
import eye, flows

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
LOOKS = {"agents", "before", "bytes", "context", "entries", "files", "for", "kit", "known", "last", "login", "look", "models", "most", "open", "past", "paths", "people", "said", "to", "upto", "view", "window"}  # what a line may hold that only looks
WAITS = r"Reading what was said here|reading the past|more is on its way"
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
    self.seeks = None  # the law and the words of the fault that a control planted
  def does(self, *steps):
    for step in steps:
      self.steps.append(step); had = self.skips
      for law, why in self.step(step): self.law(False, law, why)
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
    if self.seeks and law == self.seeks[0] and self.seeks[1] in why: raise Seen
    return False
  def keeps(self, name):
    """An image for who judges what no law sees."""
    self.paint().saved(self.drawn(), str(self.out / f"{name}.png")); self.images.append(f"{name}.png")
  def home(self):
    """Whether he finds back: after some esc what he types stands in the input."""
    for n in range(7):
      self.w.type("zq"); end = time.monotonic() + 1
      while not (there := "zq" in (flows.wrote(self.rows()) or "") and "Prompt" in "".join(self.w.screen.display[-6:])) and time.monotonic() < end and self.w.fd in self.open(): self.w.read(0.02)
      if there: self.w.type("\x7f\x7f"); self.rest(); return []
      if self.w.fd not in self.open(): return [("ended", "the window is gone")]
      self.w.type("\x7f\x7f" + eye.key("esc")); self.rest(); self.w.rest(0.3 if n < 4 else 1.2)
    return [("back", "after 7 times esc what he types does not stand in the input")]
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
    top = next((y for y in range(len(texts) - 1, 0, -1) if re.match(r" *╻", texts[y])), None)
    if top is None: return [], ""
    if not re.fullmatch(r" *▀+", texts[top - 1]): return [], texts[top - 1].strip() if texts[top - 1].strip()[:1] == "/" else ""
    first = next((y for y in range(top - 2, 0, -1) if re.fullmatch(r" *▄+", texts[y])), top - 1)
    lines = [(rows[y], texts[y]) for y in range(first + 1, top - 1) if texts[y].strip() and not re.fullmatch(r"\W*\d+ of \d+\W*", texts[y])]
    grounds = [next((c[2] for c in row if c[0].strip()), "") for row, _ in lines]
    items = []
    for (row, text), ground in zip(lines, grounds):
      name, _, about = text.strip().partition("  ")
      if re.search(r"^\W*\d+ of \d+", name): continue  # where he stands in the list
      at = next((x for x, c in enumerate(row) if re.match(r"[\w@$/~.]", c[0] or "")), 0)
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
      if still > len(items) + 1: break
    return names

@part
def opening(he):
  """From the first moment each sign answers or says what it waits for."""
  began = time.monotonic()
  for sign in "@$/":
    he.does(f"keys={sign}")
    he.law(any(he.offers()), "waits", f"{sign} right after the start shows no list, and does not say that it waits")
    he.empties()
  while re.search(WAITS, he.w.text()) and time.monotonic() - began < 120: he.w.read(0.1)
  he.rest(); print(f"  the past stands after {time.monotonic() - began:.0f} s")
  he.law(time.monotonic() - began < 120, "opens", "two minutes after the start the window still reads the past")
  he.keeps("open")

@part
def foot(he):
  """What he can type stands on the screen while the input is empty, also while an agent works."""
  texts = he.w.screen.display
  bar = next(y for y in range(len(texts) - 1, 0, -1) if re.match(r" *[╹┃]", texts[y]))
  under = " ".join(texts[bar - 1:])
  for sign, what in ("/", "commands"), ("@", "files and agents"), ("$", "skills"):
    he.law(re.search(rf"(?<!\S){re.escape(sign)}(?= |$)", under), "unnamed", f"with an empty input nothing on the screen says that {sign} gives {what}")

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
    if not any(got): got = he.offers(5); he.law(not any(got), "waits", f"what {so[0]} offers comes later than {SOON} s after a word, and until then nothing says that it is looked for")
    first = got[0]
    end = time.monotonic() + ((1.5 if he.few else 4) if so == "@" else 0.3)  # files can come after the names of agents
    he.w.rest(0.3); items = he.offers()[0]
    while so == "@" and time.monotonic() < end and not any(kind_of(he, i[0], i[1]) in ("a file", "a folder") for i in items): he.w.rest(0.2); items = he.offers()[0]
    he.law(not first or not items or first[0][0] == items[0][0], "moves", f"the list of {so} puts another row under his hand a moment after it came, so enter takes what he did not choose")
    for name, about, look, over in items:
      if not over: he.looks.setdefault(kind_of(he, name, about), set()).add(look)
    return items
  items = seen("@"); he.keeps("at")
  if he.law(items, "empty", "@ lists nothing"):
    kinds = {kind_of(he, i[0], i[1]) for i in items}
    he.law(kinds & {"a file", "a folder"}, "hidden", f"@ shows no file and no folder in sight, only {', '.join(sorted(kinds))}")
  he.empties()
  for so in ("@./", "@../", "@~/", "@/") if not he.few else ():
    he.law(seen(so), "empty", f"{so} lists nothing"); he.empties()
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
    he.empties(); he.does(f"keys=${name}<tab>")
    he.law(f"${name}" in (flows.wrote(he.rows()) or ""), "takes", f"tab does not put ${name} into the input")
  he.empties()

@part
def commands(he):
  """Each command says what it takes, and offers what can stand there. What a person of another harness tries is found."""
  he.does("keys=/"); he.keeps("slash")
  every = he.walked(); he.empties()
  print(f"  {len(every)} commands")
  he.law(len(every) > 5, "empty", f"/ lists {len(every)} commands")
  silent, bare = [], []
  for name in [n for n in every if not he.few or n in he.few]:
    he.does(f"keys={name} "); items, usage = he.offers(0.5)
    takes = re.findall(r" \[?(\w+)=?", usage.partition("  ")[0])
    if not items and takes and takes[0] in CHOICES: bare.append(f"{name} {takes[0]}")
    if not items and not usage: silent.append(name)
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
  he.does("press=Python +⌃R", 'keys=x = [len(w) for w in "a b".split()]  # sum')
  rows = he.rows(); line = next((row for row in rows if "len(w)" in "".join(c[0] or "" for c in row)), [])
  he.keeps("python")
  if he.law(line, "python", "what is typed in the box for Python does not stand there"):
    inks = {c[1] for c in line if (c[0] or "").strip() and c[0] not in "┃▐"}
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
    he.law(he.rows() != was or he.w.rest(0.6) and he.rows() != was, "dead", f"ctrl+{one.lower()} stands on the screen and changes nothing")
    he.keeps(f"key-{one.lower()}"); he.empties()

@part
def presses(he):
  """Each thing that shows that it takes a press does something, and he finds back."""
  things = he.things()
  for at, _, text, lit, hand in things: text and he.law(lit and hand, "shows", f"{re.sub(r'[0-9]+', 'N', text)[:40]!r} takes a press and " + ("the pointer does not show it" if lit else "does not light"))
  tried = set()
  for at, cells, text, lit, hand in things:
    plain = re.sub(r"\W|\d", "", text)[:12]
    if not hand or re.search(r"dictat|speak|voice|quit|^hold", text, re.I) or plain in tried or len(tried) > (4 if he.few else 30): continue
    tried.add(plain)
    was = he.rows(); he.does(f"press={at[0]},{at[1]}")
    he.empties()
  print(f"  {len(things)} things take a press, {len(tried)} pressed")

@part
def wide(he):
  """At a wide screen the side stands there, and an agent opens by a press and leads back."""
  small = "x".join(map(str, he.w.size))
  he.does("size=170x50"); he.w.rest(1); he.keeps("wide")
  asks = [int(n) for n in re.findall(r"(\d+) questions?\b", he.w.text())]
  he.law(max(asks, default=0) <= 5, "questions", f"{max(asks, default=0)} questions wait for him at once")
  presses(he); he.keeps("wide-after"); he.does(f"size={small}")

@contextlib.contextmanager
def visit(room, out, size, home="", looks=LOOKS):
  """A window of its own on the session that is open for a folder, by a link that lets through what only looks."""
  window = eye.windows()
  base = pathlib.Path(tempfile.mkdtemp(prefix=".tour-", dir="/tmp"))
  for name in "room", "home", "bin": (base / name).mkdir()
  (base / "home/snapshots").symlink_to(os.environ["SNAPSHOTS"])
  (base / "bin/ssh").write_text(LINK.replace("{LOOKS}", repr(looks)))
  for name in "rex", "gh", "pbcopy", "osascript": (base / "bin" / name).write_text("#!/bin/sh\nexit 1\n")
  for one in (base / "bin").iterdir(): one.chmod(0o755)
  w = window.Window(base, *size, env={"PATH": f"{base / 'bin'}:{os.environ['PATH']}", "EDITOR": "true", "VISUAL": "true", "TOUR_FURB": os.environ.get("TOUR_FURB") or os.environ["FURB_BIN"], "TOUR_HOME": str(home), "TOUR_ACTS": str(base / "acts")}, place=f"here:{room}")
  try:
    w.until(r"(?m)^ *┃", 60)
    yield Tourist(w, room, out)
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
    except EOFError: he.law(False, "ended", f"the window ended in {name}"); break
    print(f"  {len(he.faults) - had} faults, {time.monotonic() - began:.0f} s", flush=True)
  return he.faults

def tour(room, out, size, names):
  with visit(room, out, size) as he: faults = goes(he, ["opening", *[n for n in names or PARTS if n != "opening"]])
  (out / "faults.json").write_text(json.dumps(faults, indent=1, ensure_ascii=False))
  print(f"{len(faults)} faults. Images to judge in {out}: {' '.join(he.images)}")
  return faults

# The controls, on a session of their own.

WORDS = """await write("src/deep/inside/harbor.py", "a = 1\\n")
await write("notes.md", "one\\n")
await bash("git init -q; git add -A")
say("They are " + "here.")"""
PLANTS = {  # law: the part that sees it, words of what it says, and the window.py of a kit that brings the fault
  "hidden": ("signs", "@ shows no file", '@complete("@")\ndef _(so): return [[f"kid{n}", "an agent, opus"] for n in range(9)]\n'),
  "waits": ("signs", "nothing says that it is looked for", 'at = {}\n@complete("@")\ndef _(so): again(0.1); return [["src/late.py", ""]] if me.now - at.setdefault("n", me.now) > 2.5 else []\n'),
  "empty": ("commands", "/ lists 0", '@complete("/")\ndef _(so): return []\n'),
  "failed": ("python", "failed", flows.PLANTS["failed"].replace("amber", "x")),
  "bare": ("commands", "/zebra name", '@command\ndef zebra(name):\n  """Paint the zebra."""\n'),
  "dead": ("presses", "changes nothing", flows.PLANTS["dead"]),
}

def planted(law, part=""):
  """What breaks its law with its fault, or a part with nothing planted: the faults."""
  part, _, plant = PLANTS.get(law, (part, "", ""))
  w = eye.staged((WORDS, False), (68, 55), plant, outside=False)
  try:
    he = Tourist(w, w.room, pathlib.Path(tempfile.mkdtemp(prefix=".tour-", dir="/tmp")))
    he.does("keys=go<enter>", "until=They are here"); he.steps, he.few, he.seeks = [], ("/zebra", "/help", "/model", "/stop"), law and (law, PLANTS[law][1])
    with contextlib.redirect_stdout(told := io.StringIO()), contextlib.suppress(Seen): goes(he, [part])
    faults = he.faults
    if os.environ.get("TOUR_TIMES"): print(law or f"good {part}", re.findall(r"faults, (\d+ s)", told.getvalue()), flush=True)
    shutil.rmtree(he.out); return [(f["law"], f["why"]) for f in faults]
  finally: w.over()

def held(lets):
  """Whether a word of the visitor reaches the session that he visits. lets is what the link is told beside what looks."""
  w = eye.staged((WORDS, False), (68, 55))
  try:
    with contextlib.redirect_stdout(io.StringIO()), visit(w.room, pathlib.Path("/tmp"), (68, 55), w.base / "home", LOOKS | lets) as he:
      he.play(["until=to main", "keys=a word of the visitor<enter>", "wait=2"])
    return not any("visitor" in said for said in w.said())
  finally: w.over()

def control():
  eye.windows(); bad = []
  with flows.processes(12) as pool:  # each waits for its window more than it computes
    runs = {law: pool.submit(planted, law) for law in PLANTS}
    good = {part: pool.submit(planted, "", part) for part in dict.fromkeys(p for p, *_ in PLANTS.values())}
    kept, went = pool.submit(held, set()), pool.submit(held, {"key", "say", "about"})
    for law, run in runs.items():
      sees = lambda run: [why for one, why in run.result() if one == law and PLANTS[law][1] in why]
      seen = sees(run) or sees(pool.submit(planted, law))  # beside three others a light can come late
      wrong = [why for one, why in good[PLANTS[law][0]].result() if one == law and PLANTS[law][1] in why]
      print(f"{law}: " + (f"FAULT it is told with nothing planted: {wrong[0][:120]}" if wrong else f"sees it: {seen[0][:120]}" if seen else f"NOT SEEN: {run.result()}"[:700]), flush=True)
      if wrong or not seen: bad.append(law)
    if not kept.result(): bad.append("link"); print("FAULT a word of the visitor reached the session that he looks at")
    elif went.result(): bad.append("link"); print("NOT SEEN: a link that lets words through")
    else: print("no word of the visitor reaches the session, and a link that lets words through is seen")
  return bool(bad)

def main(words):
  given = dict(w.split("=", 1) for w in words if "=" in w)
  if words == ["--control"]: sys.exit(control())
  names = [w for w in words if "=" not in w]
  if not names or not pathlib.Path(names[0]).is_dir(): sys.exit(__doc__)
  out = pathlib.Path(given.get("out") or tempfile.mkdtemp(prefix="furb-tour-", dir="/tmp")); out.mkdir(parents=True, exist_ok=True)
  sys.exit(3 if tour(pathlib.Path(names[0]).resolve(), out, tuple(map(int, given.get("size", "68x55").split("x"))), names[1:]) else 0)

if __name__ == "__main__": main(sys.argv[1:])
