"""eye.py: the window as an image, in a second: what stands, what changed, what moves and what takes a press. No build, and no model.

  uv run -q --no-project xtask/check/eye.py WHO STEP...

WHO is one of
  a.py               a new window, in which this file answers in place of a model. A line --- parts two replies, and "# slowly" streams one. It ends with the steps
  rich               a scene of xtask/check/flows/ by its name, with the steps that lead there: rich holds a long name, a failed and a running command, a question, a second agent and a draft
  words:asks,draws   the same, with what the scripts of these scenarios of xtask/check/window.py answer
  NAME               a window that stays open, so its state stays too. These open and end one:
      words NAME a.py [120x40]          a new session with such a file, or with words:asks
      bed NAME SESSION ROOM [120x40]    a copy of a real session (the path of its folder in $FURB_HOME/sessions) and of the folder that it worked in, to look at: nothing in it runs or answers
      live NAME SESSION ROOM [66x55]    one more window on that session itself, as it goes on at this moment, with the widgets of FURB_ROOT. It opens in seconds. What is typed, folded and
                                        opened there stays there, so the steps that would reach an agent or a person are refused: enter, ctrl+c, ctrl+d, two esc, and a press that stops, answers or goes on
      up NAME, down NAME                opens it again after a fault, and ends it with its daemon. One that nobody asked for 4 minutes ends by itself, and the next step opens it again for three hours

Beyond one window, each with a new one for each try, three at once:
      flow [NAME]... [out=FOLDER]       plays each flow of xtask/check/flows/, or a .toml of yours: whether he reaches the goal, the time of each step, and where he may hesitate or waits in silence
      odd [NAME]... [out=FOLDER]        the same flows with something odd after each step: another size, a lost daemon, a press beside, a kill. The goal is still reached
      each WHO [out=OUT.png] STEP...    presses each thing of the state after these steps: what it does, whether esc or the same press takes it back, which is dead
      states out=OUT.png NAME... [sizes=60x24,120x40]   the last screen of each of these flows as one panel, for the states of one view
      states out=OUT.png [WORD]...      each state of xtask/check/states.py with that word, or all: the first page, loading, empty, failed, asked, at work. No flow has to lead there
      beside OUT.png [furb pi opencode claude codex crush herdr TREE]... [STEP...]   the same steps in other programs, each with a stand-in for its model, or in another working copy
      chaos SEEDS [steps=40] [but=flash,late] [out=FOLDER]   random walks from these seeds, as 1-20: the laws that broke, each with its shortest steps as a flow, and its film

With no out= only what is wrong gets an image. Each image is at full size, on as many pages as that needs, OUT.png, OUT-2.png, ... small=1 gives one overview in their place, which
says where to look and settles no detail. A side of more than 1,568 pixels or a smaller cell is told as OVERVIEW.

A step is one of these, played in their order. Between two of them the screen comes to rest by itself.
  keys=go<enter>      types it at once. <ctrl+b>, <shift+up>, <esc> and <space> name a key, as the terminal of a person sends it
  type=hello          types it letter by letter, as a person does
  paste=TEXT          \\n is a new line
  press=REGEX         presses the first place where that text stands, also double=, second= for the second button and hover=, which rests there.
                      REGEX#2 is the second place, and 12,5 a column and a row
  drag=REGEX>>REGEX   from one place to another
  wheel=-3            turns it up three times where the pointer is, or in the middle
  size=60x24  light=1  focus=0  restart=window   another terminal, on light paper, one that he left, or a kill of the window or of its daemon
  until=REGEX  gone=REGEX  wait=0.5   until a text comes or leaves, in a minute at most. It is sought in each row as drawn: take one word or two, since a wrapped line parts a longer text
  told=REGEX          until the terminal called him with this text while he looked elsewhere. Twice is a fault
  png=OUT.png         the whole screen
  panel=NAME          keeps this state as one panel, the first one whole and each later one as the part that changed. panels=OUT.png puts them on one image: many states, one look
  sheet=OUT.png       this state at each of sizes=60x24,120x40,200x57 on dark and on light paper, on one image
  diff=OUT.png        what differs from the last diff=, png= or sheet= of this size and paper: the rows as text, and that part alone before and after. diff=1 gives the text alone
  film=OUT.png        from here to the end of the steps: whether something jumps, flashes or comes late, then the frames that tell it on one image, with the pointer, the keys and the
                      times. film=1 draws only one that breaks a law
  map=OUT.png         each thing that takes a press, found by the pointer as a person finds it, and what is wrong with one. map=1 gives the text alone
  count=1             the numbers of the layout: its edges at both sides, plates, colors, contrasts and empty rows, a bar that is shorter than its plate, a text that is cut and does not say
                      so, each with the zoom= and area= that show it
  text=1              its rows, each with its number
A step that comes after a save of crates/furb-client/widgets/*.py or kits/*/window.py waits until the window shows it. zoom=24 before an image draws it as large as a screen of twice
the density, and area=40,0,120,12 takes a part of it alone: columns and rows, from and to.
FURB_BIN names the furb, else target/ready/furb of the main folder. FURB_ROOT names another tree whose window it shows. A bed stands in $FURB_EYES, or in /tmp/furb-eyes.
Each command says its verdict as text first. LOOK names an image with what it costs in tokens: open it when the question is how it looks, since a dump of text shows no color, no
air and no plate. Put many states on one image, and take no image of what a law already judged."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb]  # no check: who changes the window calls it
# ///
import ast, contextlib, itertools, json, os, pathlib, re, shutil, signal, socket, sqlite3, subprocess, sys, time, tomllib

ROOT = pathlib.Path(os.environ.get("FURB_ROOT") or pathlib.Path(__file__).resolve().parents[2])
BEDS = pathlib.Path(os.environ.get("FURB_EYES", "/tmp/furb-eyes")).resolve()
SIZES = "60x24,120x40,200x57"
RESTS, KEPT = 240, 3 * 3600  # seconds after which a bed that nobody asked for anything ends, and after which its folder goes. Thirteen stood open unasked on 25 December and took two cores
LETTERS = dict(up="A", down="B", right="C", left="D", home="H", end="F", f1="P", f2="Q", f3="R", f4="S")
NUMBERS = dict(f5=15, f6=17, f7=18, f8=19, f9=20, f10=21, f11=23, f12=24)
CODES = dict(enter=13, tab=9, esc=27, backspace=127, space=32)

def windows():
  """xtask/check/window.py, on the newest furb that is built, with no words of ours."""
  if "FURB_BIN" not in os.environ:
    git = subprocess.run(["git", "-C", ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True).stdout.strip()
    os.environ["FURB_BIN"] = str(pathlib.Path(git).parent / "target/ready/furb")
  if not os.path.exists(os.environ["FURB_BIN"]): sys.exit(f"{os.environ['FURB_BIN']} is not built: name a furb in FURB_BIN")
  os.environ["FURB_ROOT"] = str(ROOT)
  (BEDS / "bin").mkdir(parents=True, exist_ok=True)
  if (furb := pathlib.Path(os.environ["FURB_BIN"]).resolve()).parent != BEDS / "bin":  # a landing puts a new program in its place, and each open window then changes over in the middle of a step
    if not (own := BEDS / "bin" / f"furb-{furb.stat().st_mtime_ns}").exists():
      try: os.link(furb, own)
      except FileExistsError: pass
      except OSError: shutil.copy2(furb, own)
    os.environ["FURB_BIN"] = os.environ["FURB"] = str(own)
  (snapshots := BEDS / "snapshots").mkdir(parents=True, exist_ok=True)  # each has the digest of its texts in its name, so one folder serves every tree
  os.environ["SNAPSHOTS"] = str(snapshots)
  for name in "open", "xdg-open":
    if not (stand := BEDS / "bin" / name).exists(): stand.write_text(f'#!/bin/sh\necho "$@" >> "$FURB_OPENED"\n'); stand.chmod(0o755)
  if str(BEDS / "bin") not in os.environ["PATH"].split(":"): os.environ["PATH"] = f"{BEDS / 'bin'}:{os.environ['PATH']}"
  for left in pathlib.Path("/tmp").glob("furb-client-*"):  # a command that ends after its window writes its end once more, so an empty shell of the folder comes back
    try: aged = time.time() - left.stat().st_mtime > 600
    except FileNotFoundError: continue  # another window took it away at this moment
    if aged and not (left / "home/furb.toml").exists(): shutil.rmtree(left, ignore_errors=True)
  for left in BEDS.iterdir():  # a bed that ended stays for who opens it again today, at some 6 GB each
    if (left / "home").exists() and not left.with_name(f"{left.name}.sock").exists() and time.time() - left.stat().st_mtime > KEPT: ends(left); shutil.rmtree(left, ignore_errors=True)
  if old := [one for one in (*snapshots.iterdir(), *(BEDS / "bin").glob("furb-*")) if time.time() - one.lstat().st_ctime > KEPT]:  # each landing brings a program and its first snapshots: 6 GB came in seven hours
    used = subprocess.run(["ps", "-axo", "command="], stdout=subprocess.PIPE, universal_newlines=True).stdout + os.environ["FURB_BIN"] + "".join(one.read_text() for one in BEDS.glob("*/furb"))
    for one in old: one.name in used or one.unlink(missing_ok=True)
  words, sys.argv = sys.argv, ["eye"]
  import paint, window
  sys.argv, window.Window.paper, window.Window.terminal = words, paint.PAPER[False], "kitty(0.41.1)"
  return window

def key(name, up=False, kitty=True):
  """The bytes that a terminal sends for a key, by its name."""
  *held, last = name.split("+") if name != "+" else ["+"]
  mods = 1 + sum({"shift": 1, "alt": 2, "ctrl": 4, "super": 8}[one] for one in held)
  tail = f";{mods}{':3' * up}" if mods > 1 or up else ""
  if last in LETTERS: return f"\x1b[{'1' if tail else ''}{tail}{LETTERS[last]}" if tail or last not in ("f1", "f2", "f3", "f4") else f"\x1bO{LETTERS[last]}"
  import motion
  if number := NUMBERS.get(last) or next((way[:-1] for way, one in motion.WAYS.items() if one == last and way[-1] == "~"), ""): return f"\x1b[{number}{tail}~"
  if last not in CODES and len(last) != 1: raise ValueError(f"no key is named {name}")
  code = CODES.get(last) or ord(last)
  if not up and mods == 1 and last != "esc": return chr(code)
  if kitty: return f"\x1b[{code}{tail}u"
  return "" if up else "\x1b[Z" if name == "shift+tab" else "\x1b" * ("alt" in held) + (chr(code & 31) if "ctrl" in held and last != "space" else "\0" if "ctrl" in held else chr(code))
def typed(text, kitty=True):
  """What a step keys= says, as (bytes, the bytes of its keys that go up)."""
  made = []
  for m in re.finditer(r"<((?:(?:ctrl|alt|shift|super)\+)*(?:[a-z]+\d*|[^\s<>]))>|([^<]+|<)", text):
    if m[1]: made.append((key(m[1], kitty=kitty), key(m[1], True, kitty) if kitty and m[1] not in ("enter", "tab", "backspace") else ""))
    else: made.append((ast.literal_eval('"' + re.sub(r'(?<!\\)"', '\\"', m[2]).replace("\n", "\\n") + '"'), key("space", True) if kitty and m[2][-1:] == " " else ""))  # a space that never goes up is held, and a held one dictates
  return made

BACK = re.compile(r"(?<!esc )\besc +(?!esc\b|again\b|stop\b|rewind\b)\w")  # a foot that says what one esc does, such as `esc close`, and not `esc esc stop`

class Hand:
  """A person at a window: he plays steps, and keeps what he saw."""
  most = 60  # seconds that he waits for a text
  frames = 8  # of a film, at most, on its image
  def __init__(self, w):
    self.w, self.light, self.at, self.saw, self.told, self.film_, self.zoom, self.area, self.sizes, self.panels, self.left = w, False, None, {}, [], None, 15, None, SIZES, [], None
    self.seen = self.saved()
  def saved(self): return max((p.stat().st_mtime for p in [*ROOT.glob("crates/furb-client/widgets/*.py"), *ROOT.glob("kits/*/window.py")]), default=0)
  def rows(self): self.paint().images.update(self.w.images()); return [*map(tuple, self.paint().look(self.w.screen))]
  def paint(self):
    import paint
    return paint
  def rest(self, least=0.07, most=0.4):
    """Read until the window drew nothing for a moment. One that shows that work goes on draws ten times a second and never stops."""
    began = last = time.monotonic()
    while (now := time.monotonic()) - last < least and now - began < most:
      if self.w.read(0.01): last = time.monotonic()
  def draws(self, act, most=2):
    """Do what must change the screen, and wait for that frame."""
    frames, end = self.w.frames(), time.monotonic() + most
    act()
    while self.w.frames() == frames and time.monotonic() < end and self.w.fd in self.open(): self.w.read(0.01)
    self.rest()
  def open(self): return sys.modules["window"].OPEN
  def kitty(self): return bool(re.search(rb"\x1b\[>\d+u", self.w.raw[:20000]))
  def places(self, sought):
    """Each place of a text, as its first column, its row from 1 and its last column."""
    if m := re.fullmatch(r"(\d+),(\d+)", sought): return [(int(m[1]), int(m[2]), int(m[1]))]
    sought, _, which = sought.partition("#") if re.search(r"#\d+$", sought) else (sought, "", "")
    found = []
    for y, row in enumerate(self.rows(), 1):
      cells = [(x, c[0]) for x, c in enumerate(row, 1) if c[0]]  # a wide sign is one letter in two cells
      columns = [x for x, sign in cells for _ in sign]
      found += [(columns[m.start()], y, columns[m.end() - 1]) for m in re.finditer(sought, "".join(sign for _, sign in cells)) if m.end() > m.start()]
    return found[int(which) - 1:int(which)] if which else found
  def place(self, sought):
    end = time.monotonic() + 3
    while not (found := self.places(sought)):
      if time.monotonic() > end: raise AssertionError(f"{sought!r} stands nowhere:\n{self.w.text()}")
      self.w.read(0.05)
    x, y, last = found[0]
    return (x + min(last, x + 8)) // 2, y  # as a person aims: into the word, and not at its edge
  def point(self, x, y, code=35, end="M"): self.at = x, y; self.w.point(x, y, code, end)
  def press(self, x, y, button=0, times=1):
    if self.at != (x, y): self.point(x, y); self.w.rest(0.04)
    for _ in range(times): self.point(x, y, button); self.w.rest(0.03); self.point(x, y, button, "m"); self.w.rest(0.05)
  def resize(self, wide, high):
    if (wide, high) != self.w.size: self.draws(lambda: self.w.resize(wide, high))
  def paper(self, light):
    if light != self.light:
      self.light, self.w.paper = light, self.paint().PAPER[light]
      self.draws(lambda: self.w.type(f"\x1b[?997;{1 + light}n"))
  def drawn(self, zoom=None, area=None):
    """An image is of a whole frame: one taken in its middle showed the page of one agent above that of another, which no person sees."""
    end = time.monotonic() + 2
    while self.w.raw.rfind(b"\x1b[?2026h") > self.w.raw.rfind(b"\x1b[?2026l") and time.monotonic() < end: self.w.read(0.01)
    return self.paint().image(self.rows(), self.light, zoom or self.zoom, area or self.area, self.caret())
  def caret(self): return None if self.w.screen.cursor.hidden else (self.w.screen.cursor.x, self.w.screen.cursor.y)
  def keep(self): self.saw[self.w.size, self.light] = self.rows()

  def play(self, steps):
    """Play the steps, and give what they tell."""
    self.told = []
    try:
      for step in steps:
        kind, sign, what = step.partition("=")
        if not sign or not (do := getattr(self, "do_" + kind, None)): raise ValueError(f"no step has the form {step!r}: {', '.join(n[3:] + '=' for n in dir(self) if n[:3] == 'do_')}")
        self.fresh()
        frames, end = self.w.frames(), time.monotonic() + 1.5
        do(what)
        while kind in ("keys", "type", "paste", "press", "double", "second", "wheel") and self.w.frames() == frames and time.monotonic() < end and self.w.fd in self.open(): self.w.read(0.01)  # each input has a frame of its own, also one that changes nothing
        if kind not in ("wait", "text", "zoom", "area", "sizes", "film", "panel", "panels", "small"): self.rest()
    finally:
      if self.film_: self.filmed()
      self.left = self.rows()
    return self.told
  def fresh(self):
    """What was saved since the last step shows now."""
    if (new := self.saved()) > self.seen:
      if self.left: self.saw[self.w.size, self.light] = self.left  # what stood before the save, also when the window showed it before this call
      self.seen, frames = new, self.w.frames()
      while (none := self.w.frames() == frames and self.rows() == self.left) and time.time() < new + 1.5: self.w.read(0.02)
      self.told.append("the save changed nothing on the screen in 1.5 s" if none else "the save shows")
      self.rest()
  def spares(self, what, press=False):
    """In a window on a session at work nothing that a person did not mean reaches its agents."""
    if not getattr(self.w, "live", False): return
    if re.search(r"\b(stop|go on|allow|yes|no|send|try again)\b" if press else r"<(enter|ctrl\+[cd])>|\\r|(<esc>.*){2}", what): raise ValueError(f"{what!r} could reach the agents of a session at work: play it on a bed")
    # The draft of a session at work is that of the person, and what is typed behind it stood in the input of his own window.
    rows = self.w.screen.display
    at = next((n for n, row in enumerate(rows) if re.search(r"\bPrompt +Python\b", row)), 0)
    if not press and at and re.sub(r"<[^<>\s]+>", "", what) and not re.search(r"Message \S|Describe a task", "".join(rows[max(0, at - 3):at])): raise ValueError("a draft of the person stands in the input, and this goes into it")
    # A press on the command of a kit that is off turned that kit on in the agent of the page, as a word of the person.
    if press and (named := re.match(r"\\?/([\w-]+)", what)) and "\ndefault = false" in (kit.read_text() if (kit := pathlib.Path(os.environ["FURB_ROOT"], "kits", named[1], "kit.toml")).exists() else ""): raise ValueError(f"the kit {named[1]} is off, and this press turns it on in an agent at work: play it on a bed")
    # Two steps of one esc each once stopped the first agent of a session: the first found no view to close, so the second one ended its work.
    if not press and "<esc>" in what and not BACK.search("\n".join(self.w.screen.display[-3:])): raise ValueError("the foot names nothing that esc closes here, and a second one stops the agent: leave it out")
  def do_keys(self, what):
    self.spares(what)
    for down, up in typed(what, self.kitty()):
      self.w.type(down)
      if up: self.w.rest(0.03); self.w.type(up)
  def do_type(self, what):
    for sign in what: self.w.type(sign); self.w.rest(0.03)
  def do_paste(self, what): self.w.type("\x1b[200~" + what.replace("\\n", "\r") + "\x1b[201~")
  def do_press(self, what): self.spares(what, True); self.press(*self.place(what))
  def do_double(self, what): self.press(*self.place(what), times=2)
  def do_second(self, what): self.press(*self.place(what), button=2)
  def do_hover(self, what): self.point(*self.place(what)); self.w.rest(0.45)  # a tip comes after a rest
  def do_drag(self, what):
    a, b = (self.place(one) for one in what.split(">>"))
    self.point(*a); self.point(*a, 0)
    for n in range(1, 9): self.point(a[0] + (b[0] - a[0]) * n // 8, a[1] + (b[1] - a[1]) * n // 8, 32); self.w.rest(0.02)
    self.point(*b, 0, "m")
  def do_wheel(self, what):
    x, y = self.at or (self.w.size[0] // 2, self.w.size[1] // 2)
    for _ in range(abs(int(what))): self.point(x, y, 64 if int(what) < 0 else 65); self.w.rest(0.02)
  def do_size(self, what): self.resize(*map(int, what.split("x")))
  def do_light(self, what): self.paper(what == "1")
  def do_focus(self, what): self.w.type("\x1b[I" if what == "1" else "\x1b[O")
  def do_until(self, what): self.w.until(what, self.most)
  def do_gone(self, what):
    end = time.monotonic() + self.most
    while re.search(what, self.w.text()):
      if time.monotonic() > end: raise AssertionError(f"{what!r} stayed for {self.most} s:\n{self.w.text()}")
      self.w.read(0.02)
  def do_told(self, what):
    end = time.monotonic() + self.most
    while not (those := [said for said in self.w.told() if re.search(what, said)]):
      if time.monotonic() > end: raise AssertionError(f"no notice says {what!r}. These came: {self.w.told()}")
      self.w.read(0.02)
    if len(those) > 1: raise AssertionError(f"he was called {len(those)} times: {those}")
  def do_restart(self, what):
    """The window ends as by a kill and opens again, or its daemon does."""
    if what == "daemon": self.w.daemon()
    else: self.w.kill(); self.w.open(); self.w.until("to main |Press enter to answer|Choose above", 60)
    self.w.rest(0.5)
  def do_wait(self, what): self.w.rest(float(what))
  def do_zoom(self, what): self.zoom = int(what)
  def do_area(self, what): self.area = tuple(map(int, what.split(","))) if what else None
  def do_sizes(self, what): self.sizes = what
  def do_text(self, _): self.told += [f"{n:>2} {row.rstrip()}" for n, row in enumerate(self.w.screen.display, 1)]
  def do_count(self, _):
    paint, rows, (wide, high) = self.paint(), self.rows(), self.w.size
    ground, ink = paint.PAPER[self.light], paint.INK[self.light]
    lines, inks = ["".join(c[0] or " " for c in row).rstrip() for row in rows], {}
    for y, row in enumerate(rows):
      for m in re.finditer(r"\w+", "".join(c[0] or " " for c in row)):
        cell = row[m.start()]
        pair = tuple(other if one == "default" else f"#{one}" for one, other in ((cell[1], ink), (cell[2], ground)))
        inks.setdefault(pair[::-1] if cell[4] else pair, []).append((m[0], y + 1))
    def light(color): return sum(k * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for k, v in zip((0.2126, 0.7152, 0.0722), (one / 255 for one in paint.rgb(color))))
    def contrast(a, b): return (max(light(a), light(b)) + 0.05) / (min(light(a), light(b)) + 0.05)
    edges, ends, plates, short = {}, {}, {}, []
    for y, (line, row) in enumerate(zip(lines, rows), 1):
      if m := re.search(r"[^\s▕▄▀▐│]", line): edges[m.start() + 1] = edges.get(m.start() + 1, 0) + 1; at = len(line.rstrip(" ▐▄▀")); ends[at] = ends.get(at, 0) + 1
      grounds = [x for x, cell in enumerate(row, 1) if cell[2] != "default" or cell[0] in "▄▀" and cell[0]]
      if grounds: side = grounds[0], grounds[-1]; plates[side] = plates.get(side, 0) + 1
      if (x := line.find("▕")) >= 0 and rows[y - 2][x][0] != "▕":  # a bar begins here
        end = next((n for n in range(y, high) if rows[n][x][0] != "▕"), high)
        over, under = rows[y - 2][x + 1][0] == "▄", end < high and rows[end][x + 1][0] == "▀"
        if over or under: short.append((x + 1, y, end, over, under))
    listed = lambda of, name: f"{name} as column (rows): " + ", ".join(f"{x if isinstance(x, int) else f'{x[0]}-{x[1]}'} ({n})" for x, n in sorted(of.items(), key=lambda one: -one[1])[:8]) + (f" and {len(of) - 8} more" if len(of) > 8 else "")
    part = lambda x, y, over=1, more=60: f"zoom=24 area={max(0, min(x - 8, wide - more))},{max(0, y - 1 - over)},{min(wide, max(0, min(x - 8, wide - more)) + more)},{min(high, y + 3)}"
    empty = [y for y, line in enumerate(lines, 1) if not line.strip(" ▄▀▐▕")]
    longest = max((sum(1 for _ in run) for blank, run in itertools.groupby(lines, lambda line: not line.strip(" ▄▀▐▕")) if blank), default=0)
    self.told += [f"{wide}x{high}: {high - len(empty)} rows with text, {len(empty)} empty, {longest} of them in one piece",
      listed(edges, "left edges of text"), listed(ends, "right edges of text"), listed(plates, "plates from and to"),
      f"{len({a for a, _ in inks})} colors of text on {len({b for _, b in inks})} grounds, {sum(cell[3] and bool(cell[0].strip()) for row in rows for cell in row)} bold cells"]
    weak = sorted((contrast(a, b), a, b, those) for (a, b), those in inks.items() if contrast(a, b) < 4.5)
    self.told += [f"  contrast {c:.1f} of {a} on {b}: {len(those)} words, such as {those[0][0]!r} in row {those[0][1]}: {part(lines[those[0][1] - 1].find(those[0][0]) + 1, those[0][1])}" for c, a, b, those in weak]
    self.told += [f"  the bar at column {x}, rows {y} to {end}, is shorter than its plate by half a row {' and '.join(['above'] * over + ['below'] * under)}: {part(x, y)}" for x, y, end, over, under in short[:4]]
    self.resize(wide + 80, high); more = [" ".join(line.split()) for line in ("".join(c[0] or " " for c in row) for row in self.rows())]; self.resize(wide, high)
    for y, line in enumerate(lines, 1):
      last = re.split(r" {2,}", line.strip())[-1]
      if len(last) > 7 and len(line) > wide - 6 and "…" not in last[-2:] and (whole := next((m[0] for other in more if (m := re.search(re.escape(last) + r"[\w,.:;/-]+", other))), None)) and not any(other.startswith(last) for other in more): self.told.append(f"  FAULT row {y} is cut and does not say so: {last[-40:]!r} is {whole[-50:]!r}")
  def do_png(self, out): self.told.append("LOOK " + self.paint().saved(self.drawn(), out)); self.keep()
  def do_panel(self, name):
    """One state among several of one image: the part of it that differs from the panel before, or all of the first."""
    paint, rows = self.paint(), self.rows()
    was = self.panels[-1][1] if self.panels and self.panels[-1][2] == self.w.size else None
    area = self.area or (paint.around(paint.parts(was, rows), *self.w.size, least=(60, 6)) if was else (0, 0, *self.w.size))
    tile = paint.view(rows, self.light, paint.em() if self.zoom == 15 else self.zoom, area, self.caret(), self.at and (self.at[0] - 1, self.at[1] - 1, False))
    self.panels.append((paint.captioned(tile, name + (f": columns {area[0] + 1} to {area[2]}, rows {area[1] + 1} to {area[3]}" if was else "")), rows, self.w.size))
  def do_panels(self, out):
    self.told += self.paint().pages([tile for tile, *_ in self.panels], out); self.panels = []
  def do_small(self, what): self.paint().small = what == "1"
  def do_sheet(self, out):
    paint, size, light, tiles = self.paint(), self.w.size, self.light, []
    many = [tuple(map(int, one.split("x"))) for one in self.sizes.split(",")]
    for paper in (light, not light):
      self.paper(paper)
      for one in many if paper == light else many[::-1]:  # the last size stays for the other paper
        self.resize(*one); self.keep()
        tiles.append((paper, one, paint.captioned(self.drawn(11 if self.zoom == 15 else self.zoom), f"{one[0]}x{one[1]} {'light' if paper else 'dark'}")))
    self.paper(light); self.resize(*size)
    tiles = [tile for _, _, tile in sorted(tiles, key=lambda one: (one[0], one[1]))]
    self.told.append("LOOK " + paint.saved(paint.sheet(tiles, max(tile.width for tile in tiles) if len(many) == 1 else sum(tile.width + 6 for tile in tiles[:len(many)])), out))
  def do_diff(self, out):
    paint, old, new = self.paint(), self.saw.get((self.w.size, self.light)), self.rows()
    if not old: self.keep(); self.told.append("this is the first one of this size and paper: the next diff= tells what differs from it"); return
    self.keep()
    if not (areas := paint.parts(old, new)): self.told.append("nothing differs"); return
    area = self.area or paint.around(areas, *self.w.size)
    caption = lambda word, rows: paint.captioned(paint.boxed(paint.image(rows, self.light, self.zoom, area), areas, area), f"{word}: columns {area[0] + 1} to {area[2]}, rows {area[1] + 1} to {area[3]}")
    self.told.append(f"{len(areas)} parts differ")
    line = lambda row: "".join(c[0] for c in row).rstrip()
    for y, (a, b) in enumerate(zip(old, new), 1):
      if a != b: self.told.append(f"{y:>3} " + (f"{line(a).strip()[:90]!r} -> {line(b).strip()[:90]!r}" if line(a) != line(b) else f"{line(b).strip()[:90]!r} in another look"))
    if out != "1": self.told += paint.pages([caption("before", old), caption("after", new)], out)
  def do_film(self, out):
    import motion
    if self.film_: self.filmed()
    self.film_ = motion.Film(self.w), out if out != "1" else None
  def filmed(self):
    (film, out), self.film_ = self.film_, None
    self.w.rest(0.35)
    frames, keys = film.cut(); self.w.film = None
    self.told += told(frames, keys, self.light, out, self.at, self.frames)

  def shape(self):
    """The shape of the pointer that the window asked for last: pointer over what takes a press."""
    found = re.findall(rb"\x1b\]22;(\w*)", self.w.raw[-200000:])
    return found[-1].decode() if found else ""
  def things(self):
    """Each thing that takes a press or lights, as [where the pointer met it, its cells, its text, whether it lights, whether the pointer shows it]."""
    self.point(self.w.size[0], 1); self.rest()
    base, found, seen, glows = self.rows(), [], set(), set()
    changed = lambda now: [(a, b, one, two) for b, (old, new) in enumerate(zip(base, now)) if old != new for a, (one, two) in enumerate(zip(old, new)) if one != two]
    for _ in range(15): self.rest(0.1); glows |= {(a, b) for a, b, *_ in changed(self.rows())}  # a light goes over a word of work by itself
    for y, row in enumerate(base):
      signs = "".join(c[0] or " " for c in row)
      spots = sorted({m.start() for m in re.finditer(r"\S+", signs)} | {len(signs) // 2, max(0, len(signs) - 6)})
      for x in spots:
        if (x, y) in seen: continue
        self.point(x + 1, y + 1)
        for long in 0.012, 0.15:  # the shape and the light come one after the other, so one without the other gets more time
          end = time.monotonic() + long
          while time.monotonic() < end or self.w.raw.rfind(b"\x1b[?2026h") > self.w.raw.rfind(b"\x1b[?2026l"): self.w.read(0.004)
          hand, now = self.shape() == "pointer", self.rows()
          # the ground changes under each cell of a plate, also where a spinner or the seconds draw another sign meanwhile
          lit = [(a, b) for a, b, one, two in changed(now) if one[2:5] != two[2:5] or (a, b) not in glows and one[0] == two[0]]
          here = {a for a, b in lit if b == y}
          lit = lit if here and min(here) <= x <= max(here) else []
          if hand == bool(lit): break
        if hand or lit:
          cells = lit or [(a, y) for a in range(x, next((a for a in range(x, len(signs)) if signs[a] == " "), len(signs)))] or [(x, y)]
          text = " ".join("".join(row[a][0] for a, b in cells if b == y).split())
          found.append([(x + 1, y + 1), cells, text, bool(lit), hand]); seen |= {*cells}
    self.point(self.w.size[0], 1); self.rest()
    return found
  def do_map(self, out):
    paint, things = self.paint(), self.things()
    area, tile = (0, 0, *self.w.size), self.drawn(area=(0, 0, *self.w.size))
    for at, cells, text, lit, hand in things:
      box = min(a for a, _ in cells), min(b for _, b in cells), max(a for a, _ in cells) + 1, max(b for _, b in cells) + 1
      paint.boxed(tile, [box], area, (90, 220, 120) if lit and hand else (255, 60, 60))
    self.told.append(f"{len(things)} things take a press")
    self.told += [f"  {at[0]},{at[1]} {text[:70]!r}" + ("" if lit and hand else " FAULT it takes a press and does not light" if hand else " FAULT it lights, and the pointer stays an arrow") for at, _, text, lit, hand in things]
    if out != "1": self.told.append("LOOK " + paint.saved(tile, out))

def told(frames, keys, light, out, at=None, most=8):
  """What a film says: its verdict, then its numbers, and one image of the frames that tell it. With no file for it, only a film that breaks a law gets an image."""
  import motion, paint
  zero, numbers = frames[0].at, motion.steps(frames, keys)
  if len(frames) < 2: return ["the film holds no frame: nothing moved"]
  waits = sorted(one[5] for one in numbers if one[5] is not None)
  bad = [f"JUMP {rows} rows go {'down' if down > 0 else 'up'} {abs(down)} at {t} s, such as {one!r}" for t, down, rows, one in motion.jumps(frames)[:6]]
  bad += [f"FLASH {cells} cells change and come back at {t} s, in {row!r}" for t, cells, row in motion.flashes(frames, keys)[:6]]
  bad += [f"LATE {one[5]:.0f} ms from {one[4]} to its frame" for one in numbers if one[5] and one[5] > 1000 * motion.LATE][:6]
  made = bad or [f"HOLDS nothing jumps, flashes or comes late in {len(frames)} frames and {frames[-1].at - zero:.2f} s"]
  if waits: made.append(f"  from an input to its frame: {waits[len(waits) // 2]:.0f} ms at the median, {waits[-1]:.0f} ms at most")
  own = [one for one in numbers if not one[4] and 0 < one[2] < 60 and not one[3]]  # a spinner, the seconds
  if len(own) > 2: made.append(f"  by itself: {len(own)} frames change {sorted(one[2] for one in own)[len(own) // 2]} cells at the median, {len(own) / (own[-1][0] - own[0][0] or 1):.1f} times a second, the last at {own[-1][0]:.2f} s of {frames[-1].at - zero:.2f}")
  main = [one for one in numbers if one[4] or one[2] >= 60]
  made += ["  at s   +ms  cells  rows moved  after"] + [f"  {t:5.2f} {ms:5.0f} {cells:6} {moved or '':>6}  {did}" + (f" +{late:.0f} ms" if did else "") for t, ms, cells, moved, did, late in main[:16]]
  if main[16:]: made.append(f"  and {len(main) - 16} frames more that change 60 cells")
  if not out and not bad: return made
  acts = [n for n, one in enumerate(numbers, 1) if one[4]]
  take = {0, len(frames) - 1}
  for n in acts[-most:]: take |= {n, max(n, next((m for m in acts if m > n), len(frames)) - 1)}  # what an act shows first, and what it left
  for n in sorted(range(1, len(frames)), key=lambda n: -numbers[n - 1][2]):  # then where most changed
    if len(take) >= most or numbers[n - 1][2] < 60: break
    if all(abs(frames[n].at - frames[m].at) > 0.03 for m in take): take.add(n)
  changes = lambda n, m: sum(one != two for a, b in zip(frames[n].rows, frames[m].rows) if a is not b for one, two in zip(a, b)) if frames[n].size == frames[m].size else 999
  chosen = []
  for n in sorted(take):  # a frame that shows nearly what the one before it shows tells nothing
    if not chosen or changes(chosen[-1], n) > 6: chosen.append(n)
  if len(chosen) > most: chosen = sorted(sorted(chosen, key=lambda n: -numbers[n - 1][2] if n else -9999)[:most])
  area, points, same = None, motion.pointers(keys), len({frames[n].size for n in chosen}) == 1
  if same:
    areas = [a for n, m in itertools.pairwise(chosen) for a in paint.parts(frames[n].rows, frames[m].rows)]
    area = paint.around(areas + [[x, y, x + 2, y + 2] for _, x, y, _ in points if x < frames[0].size[0] - 1], *frames[0].size)
  keep, tiles = area and paint.kept([frames[n].rows for n in chosen], area), []
  for n in chosen:
    f, did = frames[n], numbers[n - 1] if n else None
    spot = next(((x, y, down) for t, x, y, down in reversed(points) if t <= f.at), at and (at[0] - 1, at[1] - 1, False))
    tile = paint.view(f.rows, light, paint.em(), area, f.caret, spot, keep)
    tiles.append(paint.captioned(tile, f"{f.at - zero:.2f} s" + (f"  {did[4]} +{did[5]:.0f} ms" if did and did[4] else ""), (255, 120, 210) if did and did[4] else (255, 190, 90)))
  return [*made, f"  {len(chosen)} frames tell it" + (f", at columns {area[0] + 1} to {area[2]}, rows {area[1] + 1} to {area[3]}" if area else ""), *paint.pages(tiles, out or str(BEDS / "film.png"))]

# A window that stays, and one that ends with its steps.

def scene(name):
  """The file of a flow of xtask/check/flows/, by its name, or None: it brings what answers and the steps that lead to its state."""
  path = pathlib.Path(__file__).resolve().parent / "flows" / f"{name}.toml"
  return path if re.fullmatch(r"\w+", name) and path.exists() else None
def script(program):
  """What answers in place of a model: the words of a file, or those of scenarios."""
  window = windows()
  if not program.startswith("words:") and not scene(program): return pathlib.Path(program).read_text(), False
  if path := scene(program): return tomllib.loads(path.read_text())["model"].strip("\n"), False
  names = program[6:].split(",")
  if lost := [name for name in names if name not in window.WORDS]: sys.exit(f"no script has the name {lost[0]!r}: {', '.join(sorted(window.WORDS))}")
  return "\n---\n".join(window.WORDS[name] for name in names), any(name in window.BARE for name in names)

def staged(program, size=(120, 40), plant="", outside=True):
  """A new window on a script, once it can take keys. plant is the window.py of one more kit, and with no outside each kit is off that has a program of its own which can reach an account, the network or a microphone, but for those that outside names."""
  words, bare = script(program) if isinstance(program, str) else program
  window, os.environ["FURB_OPENED"] = windows(), f"{BEDS}/bin/opened.{os.getpid()}"
  window.WORDS["eye"] = words
  if bare: window.BARE = {*window.BARE, "eye"}
  base = window.stage("eye")
  if plant:
    (kit := base / "home/kits/zz").mkdir()
    (kit / "window.py").write_text(plant); (kit / "kit.toml").write_text('about = "one more"\ndefault = true\n')
  if outside is not True and not bare:
    calm = {"collections", "datetime", "fcntl", "functools", "glob", "hashlib", "json", "os", "pathlib", "re", "sqlite3", "subprocess", "sys", "time", "uuid"}  # and of commands git and the furb of the bed alone, so the kit agents stays on with its look at the past
    takes = lambda one: [n.name for n in one.names] if isinstance(one, ast.Import) else [one.module or "sys"] if isinstance(one, ast.ImportFrom) else []
    reaches = lambda said, beside: {name.split(".")[0] for one in ast.walk(ast.parse(said)) for name in takes(one)} - calm - beside or re.search(r"""os\.system|subprocess\.(?:run|Popen|call|check_\w+)\((?!\[(?:["']git["']|furb_\b))""", said)
    looks = lambda kit: {name for one in ast.walk(ast.parse((kit / "look.py").read_text())) for name in takes(one)} if (kit / "look.py").exists() else set()  # a file that look.py imports only reads too
    own = lambda kit: [p for p in kit.glob("*.py") if p.stem not in {"agent", "check", "window", "look"} | looks(kit) and not p.stem.startswith("try") and reaches(p.read_text(), {q.stem for q in kit.glob("*.py")})]
    with open(base / "home/furb.toml", "a") as to: to.write("".join(f"kits.{p.parent.name}.on = false\n" for p in ROOT.glob("kits/*/kit.toml") if p.parent.name not in (outside or ()) and own(p.parent)))
  w = window.Window(base, *size)
  w.until("to main +script", 60)
  return w

def opened():
  """What windows gave to the program that opens a page or a file: a stand-in writes it down, since a walk must open nothing on the screen of a person."""
  return pathlib.Path(name).read_text() if os.path.exists(name := f"{BEDS}/bin/opened.{os.getpid()}") else ""

HELD = """(version 1)(allow default)(deny device-microphone)(deny network-outbound (remote ip))(deny signal)(allow signal (target same-sandbox))(deny file-write*)
(allow file-write* (subpath "{bed}") (subpath "{beds}/snapshots") (subpath "{home}/.cache/furb-v2") (subpath "/dev"))"""

def hold(bed):
  """Let nothing of a copied session act: its agents would go on with their work beside the real ones, on the accounts of the person and in his folders. Each command and each reply of
  the copy runs for ever and does nothing, and a wall keeps all else that it writes, sends or ends inside of the bed."""
  (still := bed / "still").mkdir()
  for name in "bash", "sh", "python3", "git", "claude":  # the daemon asks git for the files each 10 s, and one that never answered left 50 of these behind, each of which began a program every 2 s
    lists = '*ls-files*) exec /usr/bin/git "$@";; ' if name == "git" else ""
    (one := still / name).write_text(f'#!/bin/sh\ncase "$*" in {lists}*" who") exit 1;; esac\n: > {still}/held.$$\nwhile [ -d {still} ]; do /bin/sleep 20; done\n'); one.chmod(0o755)
  wall = HELD.format(bed=bed, beds=BEDS, home=pathlib.Path.home())
  (bed / "furb").write_text(f"#!/bin/sh\nPATH={still}:$PATH exec /usr/bin/sandbox-exec -p '{wall}' {os.environ['FURB_BIN']} \"$@\"\n"); (bed / "furb").chmod(0o755)

def make(bed, session, room):
  """A copy of a real session in a folder of its own. Its log names no folder, so it stands there, and hold() keeps it from acting."""
  window, session, room = windows(), pathlib.Path(session).expanduser(), pathlib.Path(room).expanduser()
  if not (session / "main/log").exists(): sys.exit(f"{session} holds no log of its agent main, so it is no session that this furb reads")
  (bed / "home").mkdir(parents=True)
  subprocess.run(["cp", "-R", str(room), str(bed / "room")], check=True)
  (bed / "home/furb.toml").write_text('model = "sonnet"\n'); (bed / "home/snapshots").symlink_to(os.environ["SNAPSHOTS"])
  hold(bed)
  w = window.Window(bed, 120, 40)
  w.until("/ commands")
  own = w.session(); w.kill(); ends(bed); time.sleep(0.3)
  for part in [p for p in session.iterdir() if (p / "log").exists()]:
    shutil.rmtree(own / part.name, ignore_errors=True); (own / part.name).mkdir()
    if (part / "jobs").exists(): subprocess.run(["cp", "-R", str(part / "jobs"), str(own / part.name / "jobs")])
    old, new = sqlite3.connect(f"file:{part / 'log'}?mode=ro", uri=True), sqlite3.connect(own / part.name / "log")
    old.backup(new); new.close(); old.close()

def attends(bed, session, room):
  """The folder of a window on a real session. What it keeps stands in the bed. A wall keeps it from all that the session holds, so when the daemon
  ends this window can never begin the next one, on the texts of a tree that is tried, and no window of the person meets a file of it."""
  session, room = pathlib.Path(session).expanduser(), pathlib.Path(room).expanduser().resolve()
  if not (session / "main/log").exists(): sys.exit(f"{session} holds no log of its agent main, so it is no session that this furb reads")
  if subprocess.run(["pgrep", "-af", f"serve {room}"], stdout=subprocess.DEVNULL).returncode: sys.exit(f"nothing serves {room} now")
  windows(); (bed / "slots").mkdir(parents=True); (bed / "room").symlink_to(room); (bed / "live").touch()
  wall = f'(version 1)(allow default)(deny device-microphone)(deny file-write* (subpath "{session.resolve()}"))(allow file-write* (literal "{session.resolve()}/socket"))'
  (bed / "furb").write_text(f"#!/bin/sh\nunset FURB_HOME\nexport FURB_SLOTS={bed}/slots\nexec /usr/bin/sandbox-exec -p '{wall}' {os.environ['FURB_BIN']} --agent main\n"); (bed / "furb").chmod(0o755)

def ends(bed): subprocess.run(["pkill", "-KILL", "-f", f"serve {bed}/room"])

def took(began, steps):
  """The seconds of a call, and whether they are more than a round may take from a save to an image or a film."""
  its, most = time.monotonic() - began, 10 if any(step.startswith("film=") for step in steps) else 5
  if its <= most or any(step.split("=")[0] in ("wait", "until", "gone", "told", "roll") for step in steps): return f"{its:.2f} s"
  return f"{its:.2f} s, SLOW: this may take {most}. The load is {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores: with a load below them repair this way first"

def serve(name, size):
  """Keep the window of a bed open, and play the steps of each call."""
  window, bed, door, os.environ["FURB_OPENED"] = windows(), BEDS / name, BEDS / f"{name}.sock", f"{BEDS}/bin/opened.{os.getpid()}"
  w, ear = window.Window(bed, *map(int, size.split("x"))), socket.socket(socket.AF_UNIX)
  hand, w.live = Hand(w), (bed / "live").exists()
  w.until(r"(?m)^ *┃.* to \S" + r"|esc ×" * w.live, 60)  # a live one also opens on the view that stands open there. The foot shows other keys while a draft or a question stands there
  ear.bind(str(door)); ear.listen(); ear.settimeout(0)
  signal.signal(signal.SIGTERM, lambda *_: sys.exit())
  parent, asked = pathlib.Path(bed), time.monotonic()
  try:
    while w.fd in window.OPEN and parent.exists() and time.monotonic() - asked < RESTS:
      w.read(0.03)
      try: line, _ = ear.accept()
      except (BlockingIOError, TimeoutError): continue
      line.setblocking(True)
      steps, began = json.loads(line.makefile().readline()), time.monotonic()
      if steps is None: line.sendall(b"0it is gone\n"); break
      bad = False
      try: hand.play(steps)
      except (AssertionError, ValueError, SyntaxError, OSError, re.error) as why: bad = True; hand.told.append(f"it did not do that: {why}")
      line.sendall((str(int(bad)) + "\n".join([*hand.told, took(began, steps)]) + "\n").encode()); line.close(); asked = time.monotonic()
  finally:
    door.unlink(missing_ok=True); w.kill(); ends(bed)
    if parent.exists(): os.utime(parent)  # it is kept from now on

def up(name, size=""):
  """Open the window of a bed, in the size that it had."""
  door, log, had = BEDS / f"{name}.sock", BEDS / f"{name}.log", BEDS / name / "size"
  size = size or (had.read_text() if had.exists() else "120x40")
  had.write_text(size)
  if door.exists(): sys.exit(f"{name} is open already")
  with open(log, "w") as to: subprocess.Popen([sys.executable, "-B", __file__, "serve", name, size], start_new_session=True, stdin=subprocess.DEVNULL, stdout=to, stderr=to)
  end = time.monotonic() + 70  # longer than serve() waits, so its log says what stood there
  while not door.exists() and time.monotonic() < end and not log.read_text(): time.sleep(0.02)
  if not door.exists(): sys.exit(log.read_text() or "it did not open in a minute")
  print(f"{name} is open")

def ask(name, steps):
  one = socket.socket(socket.AF_UNIX); one.settimeout(300); one.connect(str(BEDS / f"{name}.sock")); one.sendall((json.dumps(steps) + "\n").encode())
  said = one.makefile().read()
  print(said[1:], end="")
  return said[:1] != "0"

def main(who, *rest):
  if who == "beside":
    windows()
    import beside
    if "small=1" in rest: beside.paint_small(); rest = [one for one in rest if one != "small=1"]
    return beside.main(pathlib.Path(rest[0]).expanduser().resolve(), rest[1:])
  if who in ("flow", "odd", "each", "states", "chaos"):
    windows()
    import flows
    named = dict(one.split("=", 1) for one in rest if re.match(r"(out|sizes|steps|but|small)=", one)); rest = [one for one in rest if not re.match(r"(out|sizes|steps|but|small)=", one)]
    import paint; paint.small = named.get("small") == "1"
    out = str(pathlib.Path(named.get("out", BEDS / who)).expanduser().resolve())
    every = sorted(p.stem for p in flows.HERE.glob("*.toml"))
    match who:
      case "flow":
        if "out" in named: os.makedirs(out, exist_ok=True)
        return not all([flows.play(name, f"{out}/{pathlib.Path(name).stem}.png" if "out" in named else None)[0] for name in rest or every])
      case "odd": return bool(flows.odd(rest or every, out))
      case "each": return bool(flows.each(script(rest[0]), rest[1:], out if "out" in named else None))
      case "states":
        if rest and {*rest} <= {*every}: return flows.states(out, rest, named.get("sizes", "120x40"))
        import states
        return states.states(f"{out.removesuffix('.png')}.png", rest, named.get("sizes", ""))
      case "chaos":
        first, _, last = (rest or ["1-6"])[0].partition("-")
        return bool(flows.chaos(range(int(first), int(last or first) + 1), int(named.get("steps", 40)), out, but=named.get("but", "").split(",")))
  rest = [re.sub(r"^(png|sheet|diff|film|map|panels)=(?!1$)(.+)", lambda m: f"{m[1]}={pathlib.Path(m[2]).expanduser().resolve()}", one) for one in rest]
  bed = BEDS / (rest[0] if rest else who)
  match who:
    case "live":
      if bed.exists(): sys.exit(f"{bed} stands already: eye.py down {rest[0]}")
      attends(bed, *rest[1:3]); up(rest[0], *(rest[3:] or ["66x55"]))
    case "words" | "bed":
      if bed.exists(): sys.exit(f"{bed} stands already: eye.py down {rest[0]}")
      if who == "bed": make(bed, *rest[1:3])
      else:
        window = windows(); window.WORDS["eye"], bare = script(rest[1])
        if bare: window.BARE = {*window.BARE, "eye"}
        shutil.move(window.stage("eye"), bed)
      up(rest[0], *rest[2 + (who == "bed"):])
      if who == "words" and (path := scene(rest[1])): return ask(rest[0], tomllib.loads(path.read_text())["steps"])
    case "serve": serve(*rest)
    case "up": up(*rest)
    case "down":
      if (BEDS / f"{rest[0]}.sock").exists():
        with contextlib.suppress(ConnectionRefusedError): ask(rest[0], None)  # what kept it open was killed
      time.sleep(0.1); ends(bed); shutil.rmtree(bed, ignore_errors=True); (BEDS / f"{rest[0]}.log").unlink(missing_ok=True); (BEDS / f"{rest[0]}.sock").unlink(missing_ok=True)
    case _ if (BEDS / f"{who}.sock").exists(): return ask(who, rest)
    case _ if (BEDS / who / "home").exists(): up(who); return ask(who, rest)  # it ended since nobody asked for it
    case _ if who.endswith(".py") or who.startswith("words:") or scene(who):
      began, w = time.monotonic(), staged(who)
      hand = Hand(w)
      try: hand.play([*(tomllib.loads(scene(who).read_text())["steps"] if scene(who) else ()), *rest])
      except (AssertionError, ValueError, SyntaxError, re.error) as why: hand.told.append(f"it did not do that: {why}"); return True
      finally: print("\n".join([*hand.told, took(began, rest)])); w.over()
    case _: sys.exit(f"{who} is not open. " + (f"eye.py up {who} opens it" if (BEDS / who).exists() else f"eye.py words {who} a.py makes it"))

if __name__ == "__main__": sys.exit(main(*sys.argv[1:]) if len(sys.argv) > 2 or sys.argv[1:] in (["flow"], ["odd"], ["chaos"]) else __doc__)
