"""reload: a window that begins anew keeps the page, what he is at and each key, by each way in which one begins anew, and takes the same time in a long session as in a short one.

  uv run -q --no-project check/reload.py [PLAY]..             each play, or those named: these laws
      stands  no frame shows another page than the one before, so nothing blinks, jumps or stands empty. After a kill the first frame is that page
      types   what he types meanwhile is taken once, where he was: the caret in his draft, a question, the settings, another agent
      grows   what is read of the past does not grow with it, the processor time until it rests is at most MOST, and no program that ended stays as a dead child
      waits   no newer build cuts a menu, and it comes once that is shut
  uv run -q --no-project check/reload.py --control [LAW]..    each law sees the fault that is planted for it
  The ways: build, a newer program. texts, another window.py. fault, a widget that computes without end. kill, of the window. daemon, a kill of the daemon."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb.reload]
# when = "after"
# builds = true
# args = ["build", "build_long", "build_card", "build_form"]
# [tool.furb.reload_places]
# when = "after"
# builds = true
# args = ["build_up", "build_long_up", "build_other", "menu"]
# [tool.furb.reload_texts]
# when = "after"
# builds = true
# args = ["texts", "texts_card", "fault", "fault_card"]
# [tool.furb.reload_kills]
# when = "after"
# builds = true
# args = ["kill", "kill_up", "kill_card", "kill_other"]
# [tool.furb.reload_daemon]
# when = "after"
# builds = true
# args = ["daemon", "daemon_other"]
# [tool.furb.reload_sees]
# when = "after"
# builds = true
# args = ["--control", "stands", "types"]
# [tool.furb.reload_sees_more]
# when = "after"
# builds = true
# args = ["--control", "grows", "waits"]
# ///
import concurrent.futures, os, re, subprocess, sys, time
import motion, smooth
from smooth import SIZE, UP, used, window

SHORT, LONG = 40, 330  # turns of a session
MOST = 1.0  # seconds of a processor from the last frame of one window to the rest of the next
READ = 300  # things of the past that a window holds as it begins: one page of them
WORDS = """if me.name == "tests": say("The tests are here."); return_ = 1
else:
  await start_agent("tests")
""" + "".join("  " + line + "\n" for line in smooth.TURNS.splitlines()) + """
  got = await bash("echo one; echo two")
  say("ALL IS SAID")
  one = await ask(typing.Literal["red", "blue"], "Which one?", to="@people")
  say(f"it got {one}")
---
say("heard it")"""
COUNTS = """@wrap("top")
def counted(top): return column(top, text(f"THINGS {len(every)}")) if me.whole else top
title("AT " + me.id)
"""
CUTS = """@on("focused")
def _(here):
  while not here: pass
"""
LEFT = "\x1b[D"

def draft(w): w.type("half a d" + LEFT); w.until("half a d")
def drafted(w): w.until("half a word"); return "it is in the input"
def card(w): draft(w); w.type("\t"); w.until("› 1"); w.type("\x1b[B"); w.until("› 2")
def carded(w): w.until("it got blue"); w.type("wor"); w.until("half a word")
def form(w): w.type("/config\r"); w.until("changes"); w.type("mod"); w.until("mod")
def formed(w): w.until("model"); w.type("\x1b"); w.until("ALL IS SAID|it got|Part")
def other(w): w.type("@tests\r"); w.until("← tests"); w.type("go\r"); w.until("The tests are here|heard it"); w.rest(1)
def othered(w): w.until("still you"); w.rest(1); assert w.rows("select count(*) from entry where kind = 'message' and said like '%still you%'", "tests") == ["1"], "types: the message stands so many times: " + str(w.rows("select count(*) from entry where kind = 'message' and said like '%still you%'", "tests"))

# name: the way, the turns of the session, the turns of the wheel up, what he is at, what he types meanwhile, what comes of it
PLAYS = {
  "build": ("build", SHORT, 0, draft, "wor", drafted), "build_long": ("build", LONG, 0, draft, "wor", drafted),
  "build_up": ("build", SHORT, 40, draft, "wor", drafted), "build_long_up": ("build", LONG, 40, draft, "wor", drafted),
  "build_card": ("build", SHORT, 0, card, "\r", carded), "build_form": ("build", SHORT, 0, form, "el", formed), "build_other": ("build", SHORT, 0, other, "still you\r", othered),
  "texts": ("texts", LONG, 40, draft, "wor", drafted), "texts_card": ("texts", SHORT, 0, card, "\r", carded),
  "fault": ("fault", LONG, 40, draft, "wor", drafted), "fault_card": ("fault", SHORT, 0, card, "\r", carded),
  "kill": ("kill", LONG, 0, draft, "wor", drafted), "kill_up": ("kill", SHORT, 40, draft, "wor", drafted), "kill_card": ("kill", SHORT, 0, card, "\r", carded), "kill_other": ("kill", SHORT, 0, other, "still you\r", othered),
  "daemon": ("daemon", LONG, 40, draft, "wor", drafted), "daemon_other": ("daemon", SHORT, 0, other, "still you\r", othered),
}
page = lambda frame: [re.sub(r" +(now|\d+[smhd]( \d+[sm])?)(?= |$)", "", row).rstrip() for row in frame.texts[3:SIZE[1] - 8]]  # with no times. The top tells how it stands, the input what he types
BEGINS = b"]2;AT "  # what the kit of this check says once in each sandbox

def begins(way, w, base):
  """Begin the window anew by one way, and wait until the old one is gone."""
  late, began = time.monotonic() + window.LAST, w.raw.count(BEGINS)
  if way == "kill":
    w.kill(); w.open(); film, began = motion.Film(w), len(w.raw)
    while len(w.raw) == began: w.read(0.01); assert time.monotonic() < late, "the window said nothing"  # before that the terminal is not its own, and turns enter into another key
    return film
  if way == "daemon": w.daemon(); return w.film
  if way == "build": os.utime((base / "ready/furb").resolve(), (time.time() - 5,) * 2)
  if way == "texts": path = base / "ready/window/window.py"; path.write_text(path.read_text() + "\n# another text\n")
  if way == "fault": w.type("\x1b[O")  # what a terminal says when another window gets the keys
  while w.raw.count(BEGINS) == began:
    w.read(0.02)
    assert time.monotonic() < late, "the window never began anew:\n" + w.text()
  return w.film

def opened(turns, planted=""):
  base = window.stage("lands")
  (base / "home/kits/script/words").write_text(WORDS % turns)
  def kit(name, text): (at := base / "home/kits" / name).mkdir(exist_ok=True); (at / "window.py").write_text(text); (at / "kit.toml").write_text('about = "of this check"\ndefault = true\n')
  kit("counts", COUNTS); kit("cuts", CUTS)  # the one that computes without end stays out afterwards
  w = window.Window(base, *SIZE)
  w.until("to main +script"); w.type("go\r"); w.until("script asks"); w.rest(1)  # its program says the other words while it is still written
  if planted: kit("zz", planted); w.rest(1)  # an open window takes a new kit at once, so what is planted acts only on the one that begins
  return w, base

def played(name, planted=""):
  way, turns, up, sets, keys, comes = PLAYS[name]
  broken, (w, base) = [], opened(turns, planted)
  if planted: window.LAST = 15  # it waits for what never comes
  try:
    sets(w)
    for _ in range(up): w.type(UP); w.read(0.02)
    w.rest(1.5)
    film = motion.Film(w)
    was, t = page(film.frames[-1]), time.monotonic()
    film = begins(way, w, base)
    cost, began = 0 if way == "kill" else used(w.pid), time.monotonic()
    w.type(keys); w.rest(2.5)
    cost = used(w.pid) - cost
    frames, _ = film.cut()
    if way == "kill": frames = frames[next((n for n, one in enumerate(frames) if any(row.strip() for row in one.texts)), 0):]  # until the page is here it shows nothing
    same = [[row if "the window failed and began again" not in row else "" for row in page(frame)] == was for frame in frames]  # it says so in the empty row under the page
    whole = next((frame for frame, one in zip(frames, same) if one), None)
    if ("\r" in keys or sets is form) and True in same: end = len(same) - same[::-1].index(True); frames, same = frames[:end], same[:end]  # from there on it shows what he did
    if False in same or not same:
      other = frames[same.index(False)] if same else film.frames[-1]
      if os.environ.get("SHOWS"):
        for frame in frames: print(f"--- {frame.at - began:.2f} s", *[f"{n + 4}: {a.strip()[:240]!r} | {b.strip()[:240]!r}" for n, (a, b) in enumerate(zip(was, page(frame))) if a != b][:7], sep="\n    ")
      row = next((n for n, (a, b) in enumerate(zip(was, page(other))) if a != b), 0)
      broken.append(f"stands: {same.count(False)} of {len(same)} frames show another page. Row {row + 4} was {was[row].strip()[:240]!r} and is {page(other)[row].strip()[:240]!r}")
    things = int((re.findall(r"THINGS (\d+)", w.text()) or [0])[0])
    if way not in ("daemon",) and things > READ: broken.append(f"grows: it holds {things} things, and {READ} are a page")
    dead = subprocess.run(["ps", "-axo", "ppid=,stat="], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.splitlines()
    dead = sum(row.split()[0] == str(w.pid) and "Z" in row.split()[1] for row in dead)
    if dead: broken.append(f"grows: {dead} programs that ended stand as dead children of the window")
    if cost > MOST: broken.append(f"grows: {cost:.2f} s of a processor, and {MOST} are there")
    w.film = None
    try: comes(w)
    except AssertionError as why: broken.append(f"types: {str(why)[:200]}\n" + "\n".join(line for line in w.text().splitlines()[-9:] if line.strip()))
    print(f"  {name}: {turns} turns, {up} up, {things} things, {cost:.2f} s of a processor, the page after {(whole.at if whole else 0) - began if way == 'kill' and whole else 0:.2f} s, {len(frames)} frames" + "".join("\n    " + one for one in broken), flush=True)
    return broken
  finally: w.over()

def menu(planted=""):
  """While a menu is open a newer build waits, and says so. Once it is shut the build comes."""
  w, base = opened(SHORT, planted)
  try:
    x, y = w.find("Part \\d+")
    w.press(x, y, 2); w.until("copy the last answer"); w.rest(0.5)
    began = w.raw.count(BEGINS)
    os.utime((base / "ready/furb").resolve(), (time.time() - 5,) * 2)
    late = time.monotonic() + window.LAST
    while w.raw.count(BEGINS) == began and "a newer furb takes over" not in w.text(): w.read(0.05); assert time.monotonic() < late, "no word of the newer build:\n" + w.text()
    w.rest(1.5)
    if w.raw.count(BEGINS) != began or "copy the last answer" not in w.text(): return ["waits: the newer build took the window with a menu open"]
    w.type("\x1b"); late = time.monotonic() + window.LAST
    while w.raw.count(BEGINS) == began: w.read(0.05); assert time.monotonic() < late, "waits: the newer build never came"
    print("  menu: the newer build waited for it", flush=True)
    return []
  finally: w.over()

PLANTS = {
  "stands": ("me.held = {}\nme.back = False\n", "build"),
  "types": ('if not me.whole: state("draft").text = ""\n', "kill_up"),
  "grows": ('@on("grown")\ndef _(many, place):\n  if not many: more()\n', "build_long"),
  "waits": ('@wrap("menu")\ndef _(node):\n  for d in dialogs: d.lasts = True\n  return node\n', "menu"),
}

def main(words):
  """Each in a process of its own, since the windows of one process share what they read."""
  control, names = words[:1] == ["--control"], [word for word in words if word != "--control"]
  if len(names) != 1:
    names = names or [*(PLANTS if control else [*PLAYS, "menu"])]
    run = lambda name: subprocess.run([sys.executable, "-B", __file__, *["--control"] * control, name], stdout=subprocess.PIPE, text=True)
    with concurrent.futures.ThreadPoolExecutor(max(2, os.cpu_count() // 3)) as pool: got = [*pool.map(run, names)]
    print("".join(one.stdout for one in got), end="")
    bad = sum(one.returncode != 0 for one in got)
    print(f"{len(got)} plays, {bad} faults")
    return bad > 0
  name = names[0]
  planted, play = PLANTS[name] if control else ("", name)
  try: broken = menu(planted) if play == "menu" else played(play, planted)
  except AssertionError as why: broken = [re.sub(r"\s*\n\s*", " | ", f"{why}")[:900]]
  if control:
    seen = next((one for one in broken if one.startswith(name + ":")), None)
    print(f"{name}: sees what was planted: {seen[:160]}" if seen else f"{name}: NOT SEEN, what was planted. {broken}")
    return not seen
  print("".join(f"{name}: FAULT {one[:900]}\n" for one in broken) or f"{name}: holds\n", end="")
  return bool(broken)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
