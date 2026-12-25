"""reload: a window that begins anew keeps the page, what he is at and each key, by each way in which one begins anew, and takes the same time in a long session as in a short one.

  uv run -q --no-project xtask/check/reload.py [PLAY]..             each play, or those named: these laws
      stands  no frame shows another page than the one before, so nothing blinks, jumps or stands empty. After a kill the first frame is that page
      types   what he types meanwhile is taken once, where he was: the caret in his draft, a question, the settings, another agent
      grows   what is read of the past does not grow with it, the processor time until it rests is at most MOST, and no program that ended stays as a dead child
      rests   what time alone brings comes at its time, with no key and no word of the session
      wakes   a window begins from the snapshot of its widgets and kits, which one that goes over has made before
      needs   with a snapshot that is damaged or of other texts all these hold too, so no start needs it to be right
      waits   no newer build cuts a menu, and it comes once that is shut
      holds   the folder that an open window reads is never taken away, and one whose folder is gone all the same goes over at once
      opens   a window that opens for the first time says that it loads before it does what takes seconds
  uv run -q --no-project xtask/check/reload.py --control [LAW]..    each law sees the fault that is planted for it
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
# args = ["build_up", "build_long_up", "build_other", "menu", "tidied", "first"]
# [tool.furb.reload_texts]
# when = "after"
# builds = true
# args = ["texts", "texts_card", "fault", "fault_card"]
# [tool.furb.reload_kills]
# when = "after"
# builds = true
# args = ["kill", "kill_up", "kill_card", "kill_other"]
# [tool.furb.reload_memory]
# when = "after"
# builds = true
# args = ["kill_woken", "kill_torn", "kill_texts"]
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
# args = ["--control", "grows", "waits", "rests", "opens"]
# ///
import concurrent.futures, json, os, re, shutil, subprocess, sys, time
import motion, smooth
from smooth import SIZE, UP, slower, used, window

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
def counted(top):
  if me.whole and not begun.whole: begun.whole = True; title("WHOLE")
  return column(top, text(f"THINGS {len(every) - begun.had}" if me.whole else " "))  # its row stands always: one that came with the past moved the page, on a machine so busy that the top was drawn before that
def begun(*opens):  # only a kit that the snapshot held hears that the window opens
  begun.had, begun.whole = len(every), False
  title("AT " + me.id + " WOKE" * bool(opens))
  loop.call_later(1, lambda at: title(f"LATE {me.now - at:.1f}"), me.now + 1)
begun()
on("open")(begun)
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
def form(w): w.type("/config\r"); w.until("Search settings"); w.type("mod"); w.until("› mod")
def formed(w): w.until("› model"); w.type("\x1b"); w.until("ALL IS SAID|it got|Part")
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
  "kill_woken": ("kill", LONG, 40, draft, "wor", drafted), "kill_torn": ("kill", LONG, 0, draft, "wor", drafted), "kill_texts": ("kill", SHORT, 0, draft, "wor", drafted),
  "daemon": ("daemon", LONG, 40, draft, "wor", drafted), "daemon_other": ("daemon", SHORT, 0, other, "still you\r", othered),
}
page = lambda frame: [re.sub(r"(?<=main asks) +", " ", re.sub(r"[\u2801-\u28ff] tests  .*| +(now|\d+[smhd]( \d+[sm])?)(?= |$)", lambda one: "  tests" * ("tests" in one[0]), row)).rstrip() for row in frame.texts[3:SIZE[1] - 8]]  # with no times, and not what the other agent does. The top tells how it stands, the input what he types
tops = lambda frame: [" ".join(row.split())[:60] for row in frame.texts[:4] + frame.texts[-4:]]  # one row more or less there or in the foot moves the whole page, and 150 plays sought that in between
os.environ.pop("SNAPSHOTS", None)  # eye.py, which motion.py reads, names one folder for all trees: a play that tears or removes those there did it to each other play, and one found the snapshot of a text that another play had made
BEGINS = b"]2;AT "  # what the kit of this check says once in each sandbox

def snapshots(base): return [*(base / "home/snapshots").glob("*.window.*")]
def torn(base):
  """Other bytes in the middle of each snapshot of a window."""
  for path in snapshots(base):
    with path.open("r+b") as file: file.seek(path.stat().st_size // 2); file.write(b"\x5a" * 65536)
def retexted(base): path = base / "ready/crates/furb-client/widgets/window.py"; path.write_text(path.read_text() + "\n# another text\n")
MEMORY = {"kill_woken": lambda base: None, "kill_torn": torn, "kill_texts": retexted}  # what comes over the snapshots while no window is there

def begins(way, w, base, between=lambda base: None):
  """Begin the window anew by one way, and wait until the old one is gone."""
  late, began = time.monotonic() + window.LAST, w.raw.count(BEGINS)
  if way == "kill":
    w.kill(); between(base); w.open(); film, began = motion.Film(w), len(w.raw)
    while len(w.raw) == began: w.read(0.01); assert time.monotonic() < late, "the window said nothing"  # before that the terminal is not its own, and turns enter into another key
    return film
  if way == "daemon": w.daemon(); return w.film
  if way == "build": os.utime((base / "ready/furb").resolve(), (time.time() - 5,) * 2)
  if way == "texts": retexted(base)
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
  w.until("to main +script"); w.type("go\r"); w.until("main asks"); w.rest(1)  # its program says the other words while it is still written
  if planted:  # it acts only on a window that begins, and the open one goes over to it first
    had, late = w.raw.count(BEGINS), time.monotonic() + window.LAST
    kit("zz", planted)
    while w.raw.count(BEGINS) == had: w.read(0.05); assert time.monotonic() < late, "the window never took what is planted"
    w.rest(10)
  return w, base

def played(name, planted=""):
  way, turns, up, sets, keys, comes = PLAYS[name]
  broken, (w, base) = [], opened(turns, planted)
  if planted: window.LAST = 15  # it waits for what never comes
  try:
    if name in MEMORY:
      late = time.monotonic() + window.LAST
      while not snapshots(base): w.rest(0.5); assert time.monotonic() < late, "wakes: no snapshot that holds the kits stands there"
    sets(w)
    for _ in range(up): w.type(UP); w.read(0.02)
    w.rest(1.5)
    late, stood = time.monotonic() + window.LAST, time.time()
    while way in ("kill", "fault") and not any(one.stat().st_mtime > stood for one in w.session().glob("slot.*.json")): w.read(0.05); assert time.monotonic() < late, "stands: no page was kept"  # it is kept each second, and later on a busy disk: neither a kill nor a fault can tell more
    film = motion.Film(w)
    was = page(film.frames[-1])
    had = w.raw.count(BEGINS)
    film = begins(way, w, base, MEMORY.get(name, lambda base: None))
    cost, began = 0 if way == "kill" else used(w.pid), time.monotonic()
    w.type(keys)
    late = time.monotonic() + window.LAST
    while way == "kill" and (w.raw.count(BEGINS) <= had or w.raw.rfind(b"]2;WHOLE") < w.raw.rfind(BEGINS)): w.read(0.02); assert time.monotonic() < late, "stands: the page of before never gave way to one that is whole"  # its words say nothing, since the page of before holds them all
    w.rest(2.5)
    while not re.search(rb"(?s)\]2;(LATE.*\]2;WHOLE|WHOLE.*\]2;LATE)", w.raw[w.raw.rfind(BEGINS):]) and time.monotonic() < late: w.read(0.02)  # a busy machine brings both after that: how late it came to its widget, and that the page is no longer the one of before, which holds all that the window before saw
    w.rest(0.1)
    cost = (used(w.pid) - cost) / slower()
    frames, _ = film.cut()
    if way == "kill": frames = frames[next((n for n, one in enumerate(frames) if any("THINGS" in row if name in ("kill_torn", "kill_texts") else row.strip() for row in one.texts)), 0):]  # until the page is here it shows nothing, or after a second only where he types
    if way == "kill" and "\r" in keys: frames = frames[:next((n for n, one in enumerate(frames) if re.search("still you|answered main", "\n".join(one.texts))), len(frames))]  # its first frame can show already what he said meanwhile
    told = lambda frame: ["" if way == "fault" and re.search("cuts computed too long|all fuel consumed", row) else row for row in page(frame)]  # it says in the empty row under the page which kit is off
    same = [told(frame) == was for frame in frames]
    whole = next((frame for frame, one in zip(frames, same) if one), None)
    if ("\r" in keys or sets is form) and True in same: end = len(same) - same[::-1].index(True); frames, same = frames[:end], same[:end]  # from there on it shows what he did
    if False in same or not same and not (way == "kill" and "\r" in keys):
      other = frames[same.index(False)] if same else film.frames[-1]
      if os.environ.get("SHOWS"):
        for frame in frames: print(f"--- {frame.at - began:.2f} s", *[f"{n + 4}: {a.strip()[:240]!r} | {b.strip()[:240]!r}" for n, (a, b) in enumerate(zip(was, told(frame))) if a != b][:7], sep="\n    ")
      row = next((n for n, (a, b) in enumerate(zip(was, told(other))) if a != b), 0)
      broken.append(f"stands: {same.count(False)} of {len(same)} frames show another page. Row {row + 4} was {was[row].strip()[:240]!r} and is {told(other)[row].strip()[:240]!r}. The rows above and at the foot were {tops(film.frames[0])} and are {tops(other)}")
    things = int((re.findall(r"THINGS (\d+)", w.text()) or [0])[0])
    if way not in ("daemon",) and things > READ: broken.append(f"grows: it holds {things} things, and {READ} are a page")
    raw = bytes(w.raw[w.raw.rfind(BEGINS):])
    woke, late = b" WOKE" in raw[:200].partition(b"\x07")[0], re.search(rb"\]2;LATE (\d+\.\d)", raw)
    if not woke and way != "daemon": broken.append(f"wakes: it read the kits itself. It began as {re.findall(BEGINS + rb"[^\x07]*", bytes(w.raw))}, the snapshots are {sorted(round(time.time() - path.stat().st_mtime) for path in snapshots(base))} s old")
    if not late or float(late[1]) > 1.5: broken.append(f"rests: what was due after 1 s came {late[1].decode() + ' s late' if late else 'never'}")
    look, late = lambda: [row.split()[2:] for row in subprocess.run(["ps", "-axo", "ppid=,stat=,command="], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.splitlines() if row.split()[0] == str(w.pid) and "Z" in row.split()[1]], time.monotonic() + 5
    while (dead := look()) and time.monotonic() < late: time.sleep(0.2)  # each one that ends is dead for the moment until the window takes its end, and on a busy machine one look met that
    if dead: broken.append(f"grows: programs that ended stand as dead children of the window: {dead}")
    most = MOST * (2.5 if name in ("kill_torn", "kill_texts") else 1)  # these make a snapshot too: together 1.0 to 1.9 s at GitHub
    if cost > most: broken.append(f"grows: {cost:.2f} s of a processor, and {most} are there")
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
    w.press(x, y, 2); w.until("Copy the last answer"); w.rest(0.5)
    began = w.raw.count(BEGINS)
    os.utime((base / "ready/furb").resolve(), (time.time() - 5,) * 2)
    late = time.monotonic() + window.LAST
    while w.raw.count(BEGINS) == began and "furb updates itself" not in w.text(): w.read(0.05); assert time.monotonic() < late, "no word of the newer build:\n" + w.text()
    late = time.monotonic() + (window.LAST if planted else 1.5)  # on a slow machine a build that nothing holds back takes some seconds
    while w.raw.count(BEGINS) == began and time.monotonic() < late: w.read(0.05)
    if w.raw.count(BEGINS) != began or "Copy the last answer" not in w.text(): return ["waits: the newer build took the window with a menu open"]
    w.type("\x1b"); late = time.monotonic() + window.LAST
    while w.raw.count(BEGINS) == began: w.read(0.05); assert time.monotonic() < late, "waits: the newer build never came"
    print("  menu: the newer build waited for it", flush=True)
    return []
  finally: w.over()

def tidied(planted=""):
  """Three landings of texts alone come while a menu holds the window back, and each time what nobody needs is taken away. The folder that it reads stays, and once that is gone all the same it goes over at once. Seven windows of a person said for hours that a file of their folder was away."""
  import land
  land.must = lambda *words: subprocess.run(words, check=True)
  if planted: land.programs = set
  w, base = opened(SHORT)
  away = lambda: "No such file" in w.text() and [f"holds: the window says {re.search('.*No such file.*', w.text())[0].strip()}"]
  try:
    x, y = w.find("Part \\d+")
    w.press(x, y, 2); w.until("Copy the last answer"); w.rest(0.5)
    own, began = (base / "ready").resolve(), w.raw.count(BEGINS)
    serves = lambda: json.loads(next((base / "home/sessions").glob("*/build.json")).read_text())["root"]
    for n in range(3):
      at = own.with_name(f"later{n}"); shutil.copytree(own, at, symlinks=True)
      (base / "new").symlink_to(at); (base / "new").rename(base / "ready"); retexted(base)
      land.clear([one for one in own.parent.iterdir() if one != at]); w.rest(2.5)
      if not own.exists(): return ["holds: the folder that an open window reads was taken away"]
      if away(): return away()
    if w.raw.count(BEGINS) != began: return ["waits: the newer texts took the window with a menu open"]
    late = time.monotonic() + window.LAST
    while serves() == str(own): w.read(0.1); assert time.monotonic() < late, f"the session stays on its first folder: {[one.read_text() for one in (base / 'home/sessions').glob('*/build.json')]}, {sorted(one.name for one in own.parent.iterdir())}, {os.readlink(base / 'ready')}, {(base / 'daemon.log').read_text()[-900:] if (base / 'daemon.log').exists() else [one.read_text()[-900:] for one in (base / 'home/sessions').glob('*/daemon.log')]}"
    own.rename(gone := own.with_name(".gone")); shutil.rmtree(gone); late = time.monotonic() + window.LAST
    while w.raw.count(BEGINS) == began: w.read(0.05); assert time.monotonic() < late, "holds: the window stays on a folder that is gone:\n" + w.text()
    w.until("THINGS"); w.rest(2)
    if away(): return away()
    print("  tidied: its folder stood until it was gone, and then it went over", flush=True)
    return []
  finally: w.over()

def first(planted=""):
  """A window that finds no page of before and no snapshot of its texts says that it loads, before it makes that snapshot, which takes seconds."""
  w, base = opened(SHORT)
  try:
    w.kill()
    for path in snapshots(base): path.unlink()
    for path in (base / "home/sessions").rglob("slot.*.json"):
      if not planted: path.unlink(); continue
      before, shown = path.read_bytes()[1 << 16:].rsplit(b',"', 1); kept = before + b',"' + planted.encode() + b'"' + shown.rsplit(b'"', 1)[1]
      path.write_bytes((b"furb slot 1 %012d\n" % (len(kept) + (1 << 16) - 25)).ljust(1 << 16, b"\0") + kept)  # its head tells the bytes behind that, or the window sets it aside
    w.open(); late = time.monotonic() + window.LAST
    while not re.search(r"\w", w.text()): w.read(0.01); assert time.monotonic() < late, "opens: the window never said a word"
    if made := snapshots(base): return [f"opens: the screen stood empty until {made[0].name} was made"]
    print(f"  first: it says {' '.join(w.text().split())[:80]!r}", flush=True)
    w.until("THINGS")
    return []
  finally: w.over()

ALONE = {"menu": menu, "tidied": tidied, "first": first}
PLANTS = {
  "opens": (r'[\"t\",{},[]]', "first"),  # a page of before with nothing on it
  "stands": ('ends = [0 if me.whole else me.now + 9]\n@on("open")\ndef _(*_): ends[0] = me.now + 9\n@wrap("top")\ndef _(top): return column(top, *["it blinks"] * 4) if me.now < ends[0] else top\n', "kill_up"),
  "rests": ("loop.call_later = lambda wait, f, *a: type(loop).call_later(loop, wait + 2, f, *a)\n", "build"),
  "types": ('def lost(*_):\n  if not me.whole: state("draft").text = ""\nlost()\non("open")(lost)\n', "kill_up"),
  "grows": ('@on("grown")\ndef _(many, place):\n  if not many: more()\n', "kill_torn"),
  "holds": ("nothing is known to run", "tidied"),
  "waits": ('@wrap("menu")\ndef _(node):\n  for d in dialogs: d.lasts = True\n  return node\n', "menu"),
}

def main(words):
  """Each in a process of its own, since the windows of one process share what they read."""
  control, names = words[:1] == ["--control"], [word for word in words if word != "--control"]
  if len(names) != 1:
    names = names or [*(PLANTS if control else [*PLAYS, *ALONE])]
    run = lambda name: subprocess.run([sys.executable, "-B", __file__, *["--control"] * control, name], stdout=subprocess.PIPE, text=True)
    with concurrent.futures.ThreadPoolExecutor(max(2, os.cpu_count() // 3)) as pool: got = [*pool.map(run, names)]
    print("".join(one.stdout for one in got), end="")
    bad = sum(one.returncode != 0 for one in got)
    print(f"{len(got)} plays, {bad} faults")
    return bad > 0
  name = names[0]
  planted, play = PLANTS[name] if control else ("", name)
  try: broken = ALONE[play](planted) if play in ALONE else played(play, planted)
  except AssertionError as why: broken = [(said := re.sub(r"\s*\n\s*", " | ", f"{why}"))[:300] + " .. " + said[-600:]]
  if control:
    seen = next((one for one in broken if one.startswith(name + ":")), None)
    print(f"{name}: sees what was planted: {seen[:160]}" if seen else f"{name}: NOT SEEN, what was planted. {broken}")
    return not seen
  print("".join(f"{name}: FAULT {one[:900]}\n" for one in broken) or f"{name}: holds\n", end="")
  return bool(broken)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
