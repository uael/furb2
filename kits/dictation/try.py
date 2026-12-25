"""Plays a person who dictates into the window of furb, with a WAV file as his microphone and a server in the place of OpenRouter. It asks no model.

  uv run --no-project --with pyte python -B kits/dictation/try.py             each case, and each planted fault, which must fail
  uv run --no-project --with pyte python -B kits/dictation/try.py hold kill   some of them, by name
  uv run --no-project --with pyte python -B kits/dictation/try.py hear <folder> <language or ""> <file.wav>...
                                                                             real speech, heard by this Mac alone. The folder keeps its model

Each word of the file is a tone of its own, and the server hears which ones came, so a word that is lost or said twice shows."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte"]
# [tool.furb.dictation]
# when = "after"
# on = "mac"
# builds = true
# split = 18
# ///
import array, base64, http.server, importlib.util, io, json, math, os, pathlib, random, re, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, wave

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get("FURB_ROOT", HERE.parent.parent))
sys.path.insert(0, str(HERE.parent.parent / "xtask/check"))
spec = importlib.util.spec_from_file_location("drive", HERE.parent.parent / "xtask/check/window.py")
drive = importlib.util.module_from_spec(spec); spec.loader.exec_module(drive)
drive.ROOT = ROOT
RATE, WORD, GAP = 16000, 0.35, 0.15
WORDS = "alpha bravo carla delta edgar fargo gamma hotel india julia kilos limas mango nadia oscar paris quito romeo sofia tango ultra vista wales xenon yucca zebra".split()
UP, FOCUS = "\x1b[32;1:3u", "\x1b[O"

def tone(at): return array.array("h", (int(8000 * math.sin(2 * math.pi * (300 + 60 * at) * n / RATE)) for n in range(int(RATE * WORD))))
def quiet(seconds): return array.array("h", (n * 7 % 23 - 11 for n in range(int(RATE * seconds))))
def speech(path, pauses=(), lead=0.4):
  """All the words, half a second each, with a longer pause after some of them."""
  sound = quiet(lead)
  for at in range(len(WORDS)): sound += tone(at) + quiet(1.0 if at in pauses else GAP)
  write(path, sound)
def keyboard(seconds):
  """Keys that somebody types beside the microphone: a click of 15 ms, eight times a second, in a room that is not quite still."""
  chance = random.Random(1); step = RATE // 8
  return array.array("h", (int(chance.gauss(0, 1500 if n % step < RATE * 0.015 else 90)) for n in range(int(RATE * seconds))))
def write(path, sound):
  with wave.open(str(path), "wb") as file: file.setparams((1, 2, RATE, 0, "NONE", "")); file.writeframes(sound.tobytes())

def words(body):
  """The words that a sound holds. A tone that was cut short is one too."""
  with wave.open(io.BytesIO(base64.b64decode(body["input_audio"]["data"]))) as file: sound = array.array("h", file.readframes(file.getnframes()))
  step, found, run = 160, [], []
  for at in range(0, len(sound) + step, step):
    piece = sound[at:at + step]
    if len(piece) and max(piece) > 2000: run.append(at)
    elif run:
      lo, hi = run[0] + step, run[-1]
      if hi - lo > RATE * 0.05:
        ups = sum(a < 0 <= b for a, b in zip(sound[lo:hi], sound[lo + 1:hi]))
        found.append(WORDS[min(max(round((ups * RATE / (hi - lo) - 300) / 60), 0), 25)])
      run = []
  return found

class Fake(http.server.ThreadingHTTPServer):
  daemon_threads = True
  def __init__(self, delays=(0.15, 0.1)):
    super().__init__(("127.0.0.1", 0), Answer)
    self.delays, self.asked, self.fails, self.hears, self.key, self.refused = delays, [], None, lambda text: text, "no secret", 0  # key: the only one that it takes
    threading.Thread(target=self.serve_forever, daemon=True).start()
  @property
  def url(self): return f"http://127.0.0.1:{self.server_address[1]}/api/v1"
  def handle_error(self, *_): pass

class Answer(http.server.BaseHTTPRequestHandler):
  protocol_version, disable_nagle_algorithm = "HTTP/1.1", True
  def log_message(self, *_): pass
  def do_GET(self):
    """The page on which he allows a key, and that goes back to furb by itself."""
    back = urllib.parse.parse_qs(self.path.partition("?")[2])["callback_url"][0]
    self.send_response(302); self.send_header("location", back + "?code=allowed"); self.send_header("content-length", "0"); self.end_headers()
  def do_POST(self):
    body = json.loads(self.rfile.read(int(self.headers["content-length"])))
    fake, heard = self.server, "input_audio" in body
    if self.path == "/api/v1/auth/keys":  # each sign-in gives another key, and takes the one before away
      fake.key = f"key-{time.monotonic_ns()}"; return self.give(200, {"key": fake.key})
    if self.headers["authorization"] != "Bearer " + fake.key: fake.refused += 1; return self.give(401, {"error": {"message": "User not found."}})
    fake.asked.append((time.monotonic(), body))
    if fake.fails: return self.give(*fake.fails)
    time.sleep(fake.delays[not heard])
    if heard:  # where nobody speaks a model writes on in what it was told, or describes the sound
      said = " ".join(words(body)); self.give(200, {"text": fake.hears(said) if said else body.get("prompt", "")[-12:] or "[typing]", "usage": {"cost": 0.0003}})
    else: self.give(200, {"choices": [{"message": {"content": body["messages"][-1]["content"].upper()}}]})
  def give(self, status, said):
    said = json.dumps(said).encode()
    self.send_response(status); self.send_header("content-length", str(len(said))); self.end_headers(); self.wfile.write(said)

# What a person does.

def keys(w, text):
  """He types on a keyboard that tells each release, where type() alone tells none, as a phone."""
  w.type(text); w.type(f"\x1b[{ord(text[-1])};1:3u")

def ready(w): w.until("to main +script", 60); w.until("hold space dictates")
def hold(w, seconds):
  """The bar is down for so long, and a terminal repeats it. A second and more is that of the sound that his take holds, since a machine that is full of work begins late and hears slowly. A take that a fault ends goes by the clock."""
  takes = lambda: {*w.base.glob("home/state/dictation/takes/*.pcm")}
  old = takes(); w.type("\x1b[97;1:3u"); w.type(" "); end = time.monotonic() + (seconds if seconds < 1 else seconds + 20); w.rest(min(0.24, seconds))
  typed = 0
  while time.monotonic() < end or typed < 8:  # a slow machine types fewer in that time, and eight are a bar that is held
    typed += 1
    if seconds >= 1 and "dictation:" in w.text(): end, seconds = time.monotonic() + seconds - 0.3, 0
    if seconds >= 1 and any(one.stat().st_size >= (seconds - 0.3) * RATE * 2 for one in takes() - old): break
    w.type(" "); w.rest(0.04)
def done(w):
  """The words that he ended stand in the draft."""
  w.until("dictates")
  end = time.monotonic() + 20
  while "writing what you said" in w.text():
    assert time.monotonic() < end, "his words never came:\n" + w.text()
    w.read(0.02)
def input_(w):
  """The text of the input, without what the window says of the context at its right."""
  rows = re.findall(r"(?:^ *┃.*\n?)+", w.text(), re.M)  # his messages in the room have the same bar, and the input is the last of them
  rows = [re.sub(r"(?m)(?<=\S) {4,}\S.*$", "", re.sub(r"(?m)^ *┃ +(Prompt|to|answers) .*", "", one)) for one in rows]  # what stands at its right, as what is used of an account
  return " ".join(re.sub(r" {2,}(Context ▸.*|━+|\$[\d.,]+.*|no answer yet|(≈ )?[\d.,]+[kM]? read|(≈ )?[\d.]+% used) *$", "", rows[-1].replace("┃", " "), flags=re.M).split()) if rows else ""
def all_(text, least):
  """Each word from the first on stands once, up to the last that was said."""
  got = re.findall("|".join(WORDS), text.lower())
  assert got == WORDS[:len(got)] and len(got) >= least, (least, text)
def holds(w, sought, wait=8): return w.until(sought, wait)

def case_hold(w, fake):
  """The words come while he holds, stand at the caret, and what he typed stays before and after them."""
  ready(w)
  w.type("before after" + "\x1b[D" * 5); w.rest(0.1)
  for _ in range(2): w.type("  "); w.rest(1.2)  # a bar that a busy machine heard with such gaps: furb took it for one that went up, so its spaces stood
  w.type("  "); hold(w, 3); end = time.monotonic() + 20  # the first repeat can come with the press
  while "BRAVO" not in w.text() and time.monotonic() < end: bar(w, 0.2)
  assert re.search(r"before ALPHA .*BRAVO.* after", input_(w)), w.text()
  assert "let go to end" in w.text() and "◎" in w.text(), w.text()
  w.type(UP); done(w)
  text = input_(w)
  all_(text, 4)
  assert re.fullmatch(r"before [A-Z ]+ after", text), text
  w.type("X\r"); w.until("(?<!was )heard")
  assert re.fullmatch(r"before [A-Z]+( [A-Z]+)+X after", w.said()[-1]), w.said()

def case_types(w, fake):
  """A space that is typed is a space, also twice, also when the next key goes down before it went up. Nothing is heard then."""
  ready(w)
  keys(w, "slow"); w.until("slow"); w.type(" "); w.rest(0.8); assert "◎ 0:" not in w.text(), "a space whose release comes late was heard\n" + w.text(); w.type(UP); w.type("space"); w.until("slow space"); w.type("\x15"); w.rest(0.1)  # its release comes late, as on a busy machine
  for word in "one", "two", "", "three": word and keys(w, word); w.until(word); w.type(" "); w.rest(0.07); w.type(UP); w.rest(0.03)
  keys(w, "four"); w.until("four"); w.type(" "); w.rest(0.05); keys(w, "five"); w.rest(1.2); assert "◎ 0:" not in w.text(), "a bar that he typed over was heard\n" + w.text(); w.type(UP); w.rest(0.5)
  w.type(" "); w.rest(0.05); w.type(FOCUS); w.rest(1.2); w.type("\x1b[Isix\r"); w.until("(?<!was )heard")
  assert w.said()[-1] == "one two  three four five six", w.said()
  assert not fake.asked and not list(w.base.glob("home/state/dictation/takes/*.pcm")), fake.asked
  w.type("/model "); w.until(r"esc close {3,}hold space dictates {3,}no price known")  # what else the foot says at its right keeps its distance

def case_lost(w, fake):
  """A terminal that tells releases loses one, as a phone does. No take that he does not see holds his message, and one that opened by itself goes as soon as he types or sends. Words that never come hold it for some seconds alone."""
  def sends(text):
    w.type("\r"); end, once = time.monotonic() + 20, True
    while (w.said() or [""])[-1].split() != text.split():
      assert time.monotonic() < end, (f"{text!r} was not sent", w.said(), w.text()); w.read(0.05)
      if once and re.search("no voice was heard", w.text()): w.rest(1); once = False; (w.said() or [""])[-1].split() != text.split() and w.type("\r")  # on a machine that stood still he saw a take, whose end takes the first enter
  write(w.base / "speech.wav", quiet(8)); ready(w); w.resize(60, 30)
  keys(w, "one"); w.until("one"); w.type(" "); w.rest(0.3); w.type("two"); w.until("one two"); w.rest(0.3); sends("one two")
  keys(w, "three"); w.until("three"); w.type(" "); w.rest(0.05); w.type("  "); w.rest(0.1); sends("three")  # it repeated twice, so the microphone is open and he sees nothing of it yet
  keys(w, "four"); w.until("four"); hold(w, 0.8); w.until("let go"); w.type("five"); w.until("four five"); assert "let go" not in w.text(), w.text(); sends("four five")
  keys(w, "seven"); w.until("seven"); w.type(" "); w.rest(1.6); assert not list(w.base.glob("home/state/dictation/takes/*.pcm")), "it hears on after a release that was lost"
  w.type(" "); w.type(UP); keys(w, "eight"); w.until("seven  eight"); sends("seven  eight")  # both spaces stand, and sends() counts none
  assert not fake.asked, "a space was sent as speech"
  speech(w.base / "speech.wav"); fake.delays = [60, 60]
  hold(w, 2); w.type(UP); w.until("writing"); w.type("six"); w.type("\r"); w.until("sent with your last words"); w.rest(9.5); sends("six"); w.until("went without it")

def case_sends(w, fake):
  """One enter sends a message whose last words are still being written, as soon as they stand. A key after it keeps the message in the input."""
  def speaks(): hold(w, 1.6); w.type(UP); w.until("writing what you said"); w.type("\r"); w.until("sent with your last words")
  ready(w); fake.delays = [2, 2]; keys(w, "first"); w.until("first"); speaks(); assert not w.said(), w.said()
  w.until("(?<!was )heard", 20); assert re.fullmatch("first ALPHA[A-Z ]*", w.said()[-1]) and "ALPHA" not in input_(w), (w.said(), w.text())
  speaks(); w.type("x"); done(w); w.rest(1); assert len(w.said()) == 1 and "ALPHA" in input_(w) and "sent with your" not in w.text(), (w.said(), w.text())

def case_line(w, fake):
  """Long messages, typed fast and slowly in a narrow window, with a bar whose repeats come in one piece, and releases that never come. Each goes at the first enter, as he typed it."""
  ready(w); w.resize(60, 30)
  for turn in range(2):
    sent = ""
    for n, word in enumerate("the red door opens when the blue gate closes and nobody waits for it".split()):
      keys(w, word); spaces, seconds, up = [(1, 0.04, True), (1, 0.5, False), (3, 0.05, True), (1, 1.2, True), (1, 1.2, False)][(n + turn) % 5]
      w.type(" " * spaces + UP * (up and spaces > 1)); w.rest(seconds)  # the repeats and the release in one, since a busy machine makes a hold of them else. The half second is longer than a hold and shorter than SLOW, so a bar that a letter did not end shows
      if up and spaces == 1: w.type(UP)
      sent += word + " " * spaces; assert "let go" not in w.text(), "a space that he typed was taken for a hold\n" + w.text()
    keys(w, "now"); w.type("\r"); end = time.monotonic() + 8
    while (w.said() or [""])[-1] != sent + "now": assert time.monotonic() < end, (sent + "now", w.said(), w.text()); w.read(0.05)
  assert not fake.asked, "a space was sent as speech"

def case_rests(w, fake):
  """Where nobody ever dictated the window says how, and no program stands beside it. The first hold brings it with no word lost, and from then on it stands ready beside each window."""
  def beside(): return any(int(up) == w.pid and "hear.py" in said for up, said in (line.split(None, 1) for line in subprocess.run(["ps", "-axo", "ppid=,command="], capture_output=True, text=True).stdout.splitlines() if " " in line.strip()))
  def until(yes, why):
    end = time.monotonic() + 20
    while beside() != yes: assert time.monotonic() < end, why; w.rest(0.2)
  ready(w); until(False, "it stands beside a window in which nobody dictates"); w.rest(1.5); assert not beside(), "it came back unasked"
  hold(w, 2.5); w.type(UP); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 3); assert beside(); w.rest(1.5)
  w.kill(); w.open(); ready(w); w.rest(1); until(True, "who dictated waits for it at his next hold")

def case_off(w, fake):
  """Turned off while the window is open, dictation offers nothing and the bar types. Turned on again it dictates."""
  ready(w); w.type("/config kits.dictation.on false\r"); end = time.monotonic() + 30
  while "hold space dictates" in w.text(): assert time.monotonic() < end, "it is off and still offered\n" + w.text(); w.read(0.1)
  w.type("\x15"); w.rest(0.3); w.type("one"); hold(w, 0.9); w.type(UP); w.type("two\r"); w.until("(?<!was )heard")
  assert re.fullmatch("one {5,}two", w.said()[-1]) and not fake.asked, w.said()
  w.type("/config kits.dictation.on true\r"); w.until("hold space dictates", 30); w.type("\x15"); w.rest(0.3); hold(w, 2.5); w.type(UP); w.until("ALPHA BRAVO"); done(w)

def watched(w):
  """Each take that ever stood on the disk from here on, by a look of its own each 5 ms: what waits for the window looks too seldom on a busy machine, and missed a microphone that was open for half a second."""
  seen = set()
  def looks():
    while w.base.exists(): seen.update(w.base.glob("home/state/dictation/takes/*.pcm")); time.sleep(0.005)
  threading.Thread(target=looks, daemon=True).start()
  return seen

def case_phone(w, fake):
  """Somebody types from a phone, whose keyboard tells no release and repeats nothing. A space is a space however long he waits after it, a second one too, and no microphone opens."""
  ready(w); opened = watched(w)
  def waits(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end: w.rest(0.03); assert "let go" not in w.text(), "a space from a phone was taken for a hold\n" + w.text()
  w.type("one"); w.until("one"); w.type(" "); waits(2); w.type("two"); w.until("one two"); w.type(" "); waits(1.2)
  for pause in 0.05, 0.05, 0.05, 0.2: w.type(" "); waits(pause)  # as fast as a held bar repeats, and still spaces
  waits(1.2); w.type("three\r"); w.until("(?<!was )heard")
  assert w.said()[-1] == "one two     three" and not opened and not fake.asked, (w.said(), opened, fake.asked)

def case_both(w, fake):
  """He typed on the Mac, whose keyboard tells releases, and goes on from his phone in the same window, where the first sign is a space."""
  ready(w); opened = watched(w)
  def waits(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end: w.rest(0.03); assert "let go" not in w.text(), "a space from a phone was taken for a hold\n" + w.text()
  keys(w, "one"); w.until("one"); w.rest(0.3); w.type(" "); waits(2); w.type("two"); w.until("one two"); w.type(" "); waits(1.2); w.type("three\r"); w.until("(?<!was )heard")
  assert w.said()[-1] == "one two three" and not fake.asked, (w.said(), fake.asked)
  assert not opened, f"a space from a phone opened the microphone {len(opened)} times"

def case_noise(w, fake):
  """He holds the bar and says nothing while keys sound, then in a room that is not quite still. What stood in the input stands there, with no word that nobody said."""
  ready(w); w.type("fix the red door\r"); w.until("(?<!was )heard")
  w.type("before after" + "\x1b[D" * 5); w.rest(0.1); w.type(" ")
  for sound in keyboard(12), array.array("h", (n // 2 for n in keyboard(12))):
    write(w.base / "speech.wav", sound); asked = len(fake.asked)
    hold(w, 2.5); assert not re.search(r"typing\]|red door", input_(w)), w.text()
    w.type(UP); done(w); w.rest(0.3)
    assert len(fake.asked) > asked, "the sound was never sent, so this shows nothing"
    assert input_(w) == "before after", w.text()

def case_slow(w, fake):
  """A bar that he leaves a moment too late while he types is a space again, since nobody spoke, and what he typed meanwhile stands behind it."""
  write(w.base / "speech.wav", quiet(8))
  ready(w); w.type("one"); w.until("one"); hold(w, 0.8); w.type(UP); w.type("two"); w.until("one two"); w.type("\r"); w.until("(?<!was )heard")
  assert w.said()[-1] == "one two" and not fake.asked, (w.said(), fake.asked)

def case_turn(w, fake):
  """A terminal that tells no release: one press starts, the next one ends. What he types on stands after his words."""
  w.kill(); w.releases = False; w.open(); w.until("to main +script", 60); w.until("⌃space dictates")
  w.type("   "); w.rest(1); w.type("\x15")  # longer than a hold, so a bar that is taken for one shows
  assert not re.search(r"◎ \d", w.text()) and not fake.asked, w.text()
  w.type("a \x00"); w.until("enter or ⌃space ends"); w.until("ALPHA BRAVO"); w.type(" and b"); w.until("and b")
  w.type("\r"); done(w)
  text = input_(w)
  assert re.fullmatch(r"a [A-Z ]+ and b", text), text
  all_(text, 2)
  assert not w.said(), w.said()

def case_click(w, fake):
  """A click on the key of the hint starts and the next one ends, one on its words opens the settings, and a release that is lost to another window ends a hold."""
  ready(w)
  def click(sought):
    row, line = next((at, line) for at, line in enumerate(w.text().split("\n"), 1) if sought in line)
    w.type("\x1b[<0;{0};{1}M\x1b[<0;{0};{1}m".format(line.index(sought) + 1, row))
  row = lambda: next((line for line in w.text().split("\n") if "hold space" in line), "")
  while (was := row()) != (w.rest(0.6) and row()) or not was: pass  # the words of other kits come into this row one by one, and move what stands at their right
  click("hold space"); w.until("⌃space ends"); w.until("ALPHA"); click("⌃space ends"); done(w)
  click("dictates"); w.until(r"(?s)Settings +\d+ +esc ×.*› kits\.dictation"); w.type("\x1b"); w.until("ALPHA")
  hold(w, 1); w.until("let go"); w.until("ALPHA.*ALPHA BRAVO"); w.type(FOCUS); done(w)  # a window that is slow has not begun to hear by then
  twice = re.split(" (?=ALPHA)", input_(w))
  assert len(twice) == 2, w.text()
  for one, least in zip(twice, (1, 2)): all_(one, least)

def case_parts(w, fake):
  """A long speech is written part by part while he speaks, so at the release little is left, and no word is lost or said twice at a cut."""
  ready(w); hold(w, 10.6)
  finals = [b for _, b in fake.asked if b["model"] == "elevenlabs/scribe-v2"]
  assert finals, "no part was written before the release"
  went = time.monotonic(); w.type(UP); done(w)
  all_(input_(w), 15)
  print(f"    from the release to the text: {time.monotonic() - went:.2f} s, of which the server takes 0.25")

def case_kill(w, fake):
  """furb and its program are killed while he speaks: what he said comes back with the next window, at its place in the draft."""
  ready(w); w.type("so  end" + "\x1b[D" * 4); hold(w, 3)
  subprocess.run(["pkill", "-KILL", "-f", f"{w.base}.*hear.py|hear.py {w.base}"]); subprocess.run(["pkill", "-KILL", "-P", str(w.pid)]); w.kill(); fake.asked.clear(); w.rest = drive.Window.rest.__get__(w)
  w.open(); w.until("so ALPHA"); done(w)
  all_(input_(w), 4)
  assert re.fullmatch(r"so [A-Z ]+ end", input_(w)), input_(w)

def case_alone(w, fake):
  """The window alone is killed while he speaks: he is heard on to his next silence, and the next window writes all of it."""
  ready(w); hold(w, 2); w.kill(); time.sleep(3); w.open()
  w.until("ALPHA"); done(w)
  all_(input_(w), 8)

def case_crash(w, fake):
  """The program dies while he speaks: the window says so and starts it again, and the words come."""
  ready(w); hold(w, 3.5)
  subprocess.run(["pkill", "-KILL", "-P", str(w.pid)]); w.until("hear.py of dictation ended"); w.type(UP)
  w.until("dictates"); done(w); all_(input_(w), 3)

def case_away(w, fake):
  """No network: the window says that the words are kept, he types on, and they come when it is back."""
  ready(w); fake.fails = 503, {"error": {"message": "down"}}
  hold(w, 2.2); w.type(UP); w.until("your words are kept, and it tries again"); w.type("typed on"); w.rest(1)
  fake.fails = None
  w.until("ALPHA"); done(w)
  assert re.fullmatch(r"ALPHA [A-Z ]+typed on", input_(w)), input_(w)
  all_(input_(w), 3)

def case_refused(w, fake):
  """A fault that no later try cures is told, what was guessed stays, and /dictate again writes it anew."""
  ready(w); hold(w, 1.6); fake.fails = 402, {"error": {"message": "no credit left"}}; w.type(UP)
  w.until("no credit left"); w.until("/dictate again")
  fake.fails = None; w.type("\x15"); w.rest(0.2); assert "ALPHA" not in input_(w), w.text()
  w.type("/dictate again\r"); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 2)

def case_mute(w, fake):
  """A microphone that gives only silence is told while he speaks, and nothing is asked for it."""
  write(w.base / "speech.wav", array.array("h", bytes(RATE * 8)))
  ready(w); w.type("kept"); hold(w, 1.5)
  w.until("only silence: it is muted"); w.type(UP); done(w); w.until("dictation: the microphone gives only silence")
  assert input_(w) == "kept" and not fake.asked, (input_(w), fake.asked)

def case_deaf(w, fake):
  """A microphone that does not open says why, and the draft stays."""
  (w.base / "speech.wav").unlink()
  ready(w); w.type("kept"); hold(w, 1.6); w.type(UP); w.until(r"dictation: [\s\S]*does\s+not\s+play"); assert input_(w) == "kept", input_(w)

def case_keyless(w, fake):
  """With no key nothing is offered, a bar that is held types spaces, and /dictate says what is missing."""
  w.until("to main +script", 60); w.type("\x1b[97;1:3u"); w.rest(1.2)
  assert "dictates" not in w.text(), w.text()
  w.type("a"); hold(w, 0.6); w.type(UP + "b"); w.until(r"a {5,}b")
  w.type("\x15\x00"); w.until("dictation needs a key of OpenRouter: sign in")

def case_signs(w, fake):
  """With no key a held bar says what is missing. A press on it signs him in, and the next hold dictates in the same window. So it does after he signed in anew, which leaves another key at the same place, and once OpenRouter refused the key that he had."""
  def dictates():
    w.type("\x1b"); w.until("hold space dictates"); w.type("\x15"); w.rest(0.3)
    hold(w, 1.6); w.type(UP); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 2)
  toml = w.base / "home/furb.toml"
  signed = lambda: re.findall(r'signed = "(.*?)"', toml.read_text())
  w.until("to main +script", 60); hold(w, 0.6); w.type(UP)
  w.until("dictation needs a key of OpenRouter"); w.shown("needs"); assert not fake.asked, fake.asked
  w.press(*w.find("(?<=OpenRouter: )sign in")); w.until("OpenRouter +signed in"); w.shown("signed")  # the first page has a row with the same words for each account
  assert (w.base / "home/openrouter.key").read_text() == fake.key and signed(), toml.read_text()
  dictates()
  first, old = fake.key, signed(); w.type("\x15/openrouter_login\r"); w.until("Sign in again"); w.press(*w.find("Sign in again"))
  end = time.monotonic() + 30
  while fake.key == first or signed() == old: assert time.monotonic() < end, w.text(); w.rest(0.05)
  w.until("OpenRouter +signed in"); dictates(); assert not fake.refused, "a hold after he signed in anew asked with the key of before"
  first, fake.key = fake.key, "another"; w.type("\x15"); w.rest(0.3); hold(w, 1.6); w.type(UP)  # the key was taken away at OpenRouter
  w.until("OpenRouter refuses your key: sign in"); w.until("then /dictate again"); w.shown("refused"); assert "401" not in w.text(), w.text(); w.press(*w.find("(?<=your key: )sign in"))
  end = time.monotonic() + 30
  while fake.key == "another": assert time.monotonic() < end, w.text(); w.rest(0.05)
  w.until("OpenRouter +signed in"); w.type("\x1b"); w.until("hold space dictates"); w.type("/dictate again\r"); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 2)

def bar(w, seconds):
  """The bar goes on being down, as the terminal repeats it."""
  end = time.monotonic() + seconds
  while time.monotonic() < end: w.type(" "); w.rest(0.04)
def newer(w):
  """The same furb, as one that landed a moment ago, takes the place of the window."""
  pids = lambda: {*subprocess.run(["pgrep", "-P", str(w.pid)], capture_output=True, text=True).stdout.split()}
  old, end = pids(), time.monotonic() + 60
  os.utime(w.base / "furb", (time.time() - 5,) * 2)
  return lambda: not old & pids() or time.monotonic() > end and sys.exit("no newer furb took over")

def case_first(w, fake):
  """The first hold dictates, with no key before it: in a window that just opened, in one that opened again after a kill, and after a newer furb took over."""
  def dictates(why):
    w.until("to main +script", 60); w.until("hold space dictates"); hold(w, 2.5); w.type(UP); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 2)
    w.type("\x15"); w.until("Describe a task|Message main|to main"); w.rest(0.3); assert "ALPHA" not in w.text(), why + w.text()
  dictates("opened"); w.kill(); w.open(); dictates("again")
  took = newer(w)
  while not took(): w.rest(0.1)
  dictates("newer")

VIEWS = ("/changes\r", r"one\.txt"), ("/spending\r", "Spending"), ("/config\r", "Settings"), ("\x10", "Change the model"), ("/context\r", "■ Engine")
def case_views(w, fake):
  """The bar dictates into the input while another view is open, whose last row then says so, and the view stays. A bar that goes up at once is a space of that view."""
  git = lambda *x: subprocess.run(["git", "-C", str(w.base / "room"), "-c", "user.name=a", "-c", "user.email=a@b", *x], capture_output=True, check=True)
  git("init"); (w.base / "room/one.txt").write_text("one\n"); git("add", "."); git("commit", "-m", "one"); (w.base / "room/one.txt").write_text("two\n")
  ready(w)
  for keys, mark in VIEWS:
    w.type(keys); w.until(mark); hold(w, 2.5); w.until("◎ 0:0\\d.*in English"); w.shown("view" + re.sub(r"\W", "", keys))
    assert re.search(mark, w.text()), f"the view went at {keys!r}\n{w.text()}"
    w.type(UP)
    if keys[:4] in ("/cha", "/spe", "/con") and keys != "/context\r": w.until("in your input: ALPHA BRAVO")  # the palette has no room for it
    assert re.search(mark, w.text()), f"the view went after {keys!r}\n{w.text()}"
    w.type("\x1b" if keys != "/context\r" else ""); w.until("┃ +ALPHA BRAVO"); done(w); all_(input_(w), 2); w.type("\x15"); w.rest(0.3)
  w.type("\x10"); w.until("Change the model"); w.type("the"); w.until("› the"); w.type(" "); w.rest(0.08); w.type(UP); w.type("model"); w.until("› the model")
  hold(w, 1); w.until("◎ 0:0"); w.type("\x1b"); w.until("enter run"); assert "◎ 0:" not in w.text() and "› the model" in w.text(), "esc closed the view and not the take\n" + w.text()

def case_goes(w, fake):
  """The window is killed while he speaks and the bar stays down: the next one writes what he said and hears on, with no new press."""
  takes = lambda: {*w.base.glob("home/state/dictation/takes/*.pcm")}
  ready(w); hold(w, 1.6); w.kill(); old = takes(); w.open(); end = time.monotonic() + 60  # the bar repeats from the first moment on, before anything hears it
  while not re.search("◎ \\d:\\d\\d", w.text()): assert time.monotonic() < end, "it does not hear on\n" + w.text(); bar(w, 0.1)
  while not any(one.stat().st_size >= 1.6 * RATE * 2 for one in takes() - old): assert time.monotonic() < end, "it hears nothing\n" + w.text(); bar(w, 0.1)  # by the sound of the new take, since a busy machine hears late
  w.type(UP); done(w)
  while not re.search("ALPHA.*ALPHA BRAVO", input_(w)): assert time.monotonic() < end + 30, "what he said after the kill is lost\n" + w.text(); w.rest(0.1)
  assert not re.search("(?:[A-Z]{2} {2,}|┃ {3,})[A-Z]{2}", w.text()), "the spaces of the bar stand between his words\n" + w.text()

def case_takes(w, fake):
  """A newer furb waits until he ended it, and no word is lost. No key goes down meanwhile, since the window waits for one by itself."""
  ready(w); w.type("\x00"); w.until("◎ \\d"); took = newer(w); w.rest(9)
  assert re.search("◎ \\d:\\d\\d", w.text()) and not took(), "the newer furb ended what he says\n" + w.text()
  w.type("\x00"); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 6)
  while not took(): w.rest(0.1)
  w.until("ALPHA BRAVO")

def case_left(w, fake):
  """One press leaves it on, also while he types, with a sign in the foot all that time, and a press on that sign ends it."""
  ready(w); w.type("\x00"); w.until("◎ \\d")
  for n in range(8):
    w.rest(0.5); assert re.search("◎ \\d:\\d\\d", w.text()), f"no sign after {n / 2} s\n{w.text()}"
    if n == 3: w.type("typed")
  w.press(*w.find("◎ 0:")); w.until("dictates"); assert not re.search("◎ \\d:\\d\\d", w.text()), w.text()
  done(w); w.until("ALPHA"); assert "typed" in input_(w), w.text(); all_(input_(w).replace("typed", ""), 4)

def case_tongue(w, fake):
  """While he speaks the foot names the language in which his words will stand. A press on it changes that, also for what he says just then."""
  asks = lambda: [body["messages"][0]["content"] for _, body in fake.asked if "messages" in body]
  ready(w); w.type("\x00"); w.until("◎ 0:0.*in English"); w.until("ALPHA"); w.press(*w.find("in English")); w.until("In which language"); w.shown("tongue")
  w.type("Fren\r"); w.until("◎ 0:.*in French"); w.type("\x00"); done(w); w.until("ALPHA BRAVO")
  assert "in English" in asks()[0] and "in French" in asks()[-1], asks()
  w.type("\x00"); w.until("◎ 0:.*in French"); w.press(*w.find("in French")); w.until("In which language"); w.type("as you\r"); w.until("◎ 0:.*as you speak"); w.rest(1); w.type("\x00"); w.until("ALPHA.*ALPHA"); done(w)
  assert "that he speaks" in asks()[-1], [one[150:260] for one in asks()]

def case_pays(w, fake):
  """Each request that he pays is one line for /spending, with its price, or with none where none was told."""
  ready(w); hold(w, 1.6); w.type(UP); w.until("ALPHA BRAVO"); done(w); w.rest(0.5)
  lines = [json.loads(line) for line in (w.base / "home/state/paid/dictation.jsonl").read_text().splitlines()]
  assert sorted((one["model"], str(one["usd"])) for one in lines if time.time() - 600 < one["at"] <= time.time()) == sorted((body["model"], "0.0003" if "input_audio" in body else "None") for _, body in fake.asked), lines

def case_drops(w, fake):
  """esc drops what he says, and /dictate back brings it back."""
  ready(w); w.type("kept"); hold(w, 1.6); w.type("\x1b"); w.until("dropped"); w.type(UP); w.rest(0.6)
  assert input_(w) == "kept", input_(w)
  w.type(" /dictate back" + "\x1b[1~" + "\x0b"); w.type("/dictate back\r"); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 2)

def case_back(w, fake):
  """What he said in three takes with no network, and then dropped, comes back whole and in its order by one /dictate back. The next one brings back what he dropped before that."""
  write(w.base / "speech.wav", quiet(0.4) + tone(6) + quiet(GAP) + tone(7))  # words of its own, since a busy machine hears more of a sound than it was held for
  ready(w); hold(w, 1.6); w.type("\x1b"); w.until("dropped"); w.type(UP); w.rest(0.3)
  fake.fails = 503, {"error": {"message": "down"}}
  for name, at in ("alpha", 0), ("carla", 2), ("edgar", 4):
    write(w.base / "speech.wav", quiet(0.4) + tone(at) + quiet(GAP) + tone(at + 1)); hold(w, 1.6); w.type(UP); w.until("tries again")
  w.type("\x1b"); w.until(r"(?s)\A(?!.*tries again)"); w.until("dropped"); w.rest(0.3); fake.fails = None  # the word of the first time can still stand there, and a slash right behind the escape is one key with it
  w.type("/dictate back\r"); w.until("EDGAR FARGO"); done(w); assert input_(w) == "ALPHA BRAVO CARLA DELTA EDGAR FARGO", w.text()
  w.type("\x15"); w.rest(0.3); w.type("/dictate back\r"); w.until("GAMMA"); done(w); assert input_(w) == "GAMMA HOTEL", w.text()

def alone(w, code):
  """A program that has hear.py of this tree as a module, with no window, and what it prints as JSON."""
  code = "import sys, json, os, time, threading; sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[2]); os.makedirs('takes', exist_ok=True); import hear, ear\n" + code
  try: got = subprocess.run([sys.executable, "-B", "-c", code, str(ROOT / "kits/dictation"), str(w.base)], capture_output=True, text=True, timeout=50)
  except subprocess.TimeoutExpired: raise AssertionError("it did not end in 50 s") from None
  assert not got.returncode, got.stderr[-1500:]
  return json.loads(got.stdout.splitlines()[-1])

def case_full(w, fake):
  """The disk takes no more in the middle of what he says: he reads that, all of his words are written from the memory, and once there is room all of it stands on the disk."""
  speech(w.base / "speech.wav")
  got = alone(w, f"""
import resource
said, sizes = [], []
hear.emit = lambda **line: said.append(line)
resource.setrlimit(resource.RLIMIT_FSIZE, (40000, resource.RLIM_INFINITY))
ask = {{"settings": {{"microphone": "speech.wav", "live": "", "final": "exact", "translator": "", "key": {{"env": "DICTATION_KEY"}}, "url": {fake.url!r}}}, "folder": "."}}
for name, room in ("one", False), ("two", True):
  resource.setrlimit(resource.RLIMIT_FSIZE, (40000, resource.RLIM_INFINITY))
  take = hear.Take(name, ask); take.open(); time.sleep(3)
  if room: resource.setrlimit(resource.RLIMIT_FSIZE, (resource.RLIM_INFINITY, resource.RLIM_INFINITY)); time.sleep(0.3)
  take.stop(); sizes.append([os.path.getsize(take.path), len(take.sound)])
sys.__stdout__.write(json.dumps([[one.get("text") for one in said if "text" in one], [one["waits"] for one in said if one.get("waits")], sizes]) + chr(10)); sys.stdout.flush(); os._exit(0)""")
  texts, waits, (cut, whole) = got
  assert len(texts) == 2 and any("disk" in one for one in waits), got
  for text in texts: all_(text, 5)
  assert cut[0] < cut[1] and whole[0] == whole[1], got

def case_still(w, fake):
  """He leaves it on and says nothing for five minutes, in a room that is not quite still: after his words nothing is asked for, and no part of the quiet grows."""
  got = alone(w, """
import array, math, random
P, sent, fed = ear.PIECE, [], [0]
tone = array.array("h", [int(2300 * math.sin(2 * math.pi * 150 * n / 16000)) for n in range(P // 2)]).tobytes()
room = [array.array("h", [int(random.gauss(0, 130)) for _ in range(P // 2)]).tobytes() for _ in range(50)]
hear.emit = lambda **line: None
hear.web.post = lambda settings, path, body, late: (sent.append(fed[0] * 0.05), {"text": "words"})[1]
take = hear.Take("t", {"settings": {"live": "guess", "final": "exact", "key": {}, "url": ""}, "folder": "."}); take.known.wait()
take.hears, take.file = True, os.open(os.devnull, os.O_WRONLY)
real = time.sleep
def feeds(_):  # the clock of follow() is that of the sound
  for _ in range(2): take.heard(tone if fed[0] < 180 else room[fed[0] % 50]); fed[0] += 1
  while take.guessing: real(0.0005)
  if fed[0] >= 6000: take.hears = False
hear.time.sleep = feeds; take.follow()
sys.__stdout__.write(json.dumps([sum(at > 60 for at in sent), sum(at < 60 for at in sent), max((one.stop or fed[0]) - one.start for one in take.parts) * 0.05]) + chr(10)); sys.stdout.flush(); os._exit(0)""")
  late, soon, longest = got
  assert soon > 5 and not late and longest < 30, f"{late} requests after a minute of quiet, {soon} before, the longest part {longest} s"

def case_teaches(w, fake):
  """A word that he taught is written his way and goes to the models, and a word that he mends is offered."""
  fake.hears = lambda text: text.replace("bravo", "cubectl")
  ready(w); w.type("/dictate kubectl: cubectl\r"); w.until("kits.dictation.words was"); w.rest(0.3)
  hold(w, 1.8); w.type(UP); w.until("ALPHA KUBECTL"); done(w)
  assert any("kubectl" in b.get("keyterms", []) for _, b in fake.asked), fake.asked[-1]
  w.type("\x15"); fake.hears = lambda text: "ask cloud"
  hold(w, 1.4); w.type(UP); done(w); w.until("ASK CLOUD"); w.type("\x7f" * 5 + "Claude\r")
  w.until("always write Claude where CLOUD is heard")
  w.type("/dictate Claude: cloud\r"); w.until(r"words was [\s\S]*and is [\s\S]*Claude: cloud")

def case_spells(w, fake):
  """What each model writes for a word of this craft is mended, a name of his glossary gets its capitals, and it goes to the models before plain English."""
  (w.base / "room/AGENTS.md").write_text("## Glossary\n\n- **layer**: a part of an image.\n- **zorBlax**: a program.\n")
  fake.hears = lambda text: text.replace("alpha", "ZORBLAX").replace("bravo", "démon")
  ready(w); hold(w, 1.8); w.type(UP); w.until("ZORBLAX DAEMON"); done(w)
  heard, written = ([b for _, b in fake.asked if key in b] for key in ("input_audio", "messages"))
  assert "zorBlax daemon" in written[-1]["messages"][-1]["content"], written[-1]
  assert heard[-1]["keyterms"].index("zorBlax") < heard[-1]["keyterms"].index("layer"), heard[-1]["keyterms"]

def apple(base):
  """What makes and is the speech of this Mac, in the place of swift and of the model. It fails while the file broken stands."""
  (base / "bin").mkdir(); (base / "broken").touch()
  swift, listen = base / "bin/swift", base / "listen"
  swift.write_text(f"#!/bin/sh\nmkdir -p listen/.build/release && cp {listen} listen/.build/release/listen\n")
  listen.write_text(f"""#!/usr/bin/env python3
import json, os, sys, time
def out(**line): print(json.dumps(line), flush=True)
out(waits="gets the speech model")
if os.path.exists("{base}/broken"): out(fault="no room for it"); sys.exit(1)
if os.path.exists("{base}/slow"): time.sleep(5)
out(ready=True)
for line in sys.stdin:
  ask = json.loads(line)
  out(text="alpha bravo" if "sound" in ask else ask["text"].upper())
""")
  swift.chmod(0o755); listen.chmod(0o755)
  os.environ["PATH"] = f"{base}/bin:" + os.environ["PATH"]

def case_local(w, fake):
  """The speech of this Mac: why it does not start is told, ctrl+space tries again, and then his words come with no server."""
  w.until("dictation: the speech of this Mac does not start: no room for it")
  (w.base / "broken").unlink(); w.type("\x00"); ready(w)
  hold(w, 1.6); w.type(UP); w.until("ALPHA BRAVO"); done(w)
  assert input_(w) == "ALPHA BRAVO" and not fake.asked, (input_(w), fake.asked)
  (w.base / "slow").touch(); subprocess.run(["pkill", "-KILL", "-f", f"release/listen .*{w.base.name}"])  # its model loads for long: that is told, and no word is lost
  w.type("\x15"); hold(w, 1.6); w.type(UP); w.until("fits the speech model"); w.until("ALPHA BRAVO"); done(w)

CASES = {name[5:]: f for name, f in globals().items() if name.startswith("case_")}
FAULTS = [
  ("rests", "hear.py", "    os._exit(0)\n  if not settings", "    pass\n  if not settings"),
  ("rests", "hear.py", '    open(USED, "a").close()\n', ""),
  ("hold", "window.py", 'word + (" " if len(word) < start_ and word[-1:] not in "\\n" else "")', "draft.text[:start_]"),
  ("hold", "window.py", "if draft.caret >= at: draft.caret += len(said if draft.caret > at else said.rstrip())", "pass"),
  ("lost", "window.py", 'went_up(); give_back()', "give_back()"),
  ("lost", "window.py", "if its.held and not its.shown and went_up()", "if False"),
  ("lost", "window.py", 'if its.shown: kept.takes[its.take]["bar"] = True', "pass"),
  ("lost", "window.py", "loop.call_later(SLOW, lapses, me.now)", "pass"),
  ("sends", "window.py", "its.goes = promise(to=view.agent), me.now + 10", "pass"),
  ("both", "window.py", "  loop.call_later(HELD, held, me.now);", "  loop.call_later(0.12, start, True); loop.call_later(HELD, held, me.now);"),
  ("phone", "window.py", "or not tells() or", "or"),
  ("phone", "window.py", "if not tells(): its.typed", "if False: its.typed"),
  ("lost", "window.py", "one.get(\"ended\", int(name, 16) / 1000) > LATE", "0 > LATE"),
  ("types", "window.py", "its.beats < BEATS or ", ""),
  ("line", "window.py", "its.beats < BEATS or ", ""),
  ("noise", "hear.py", "known = self.terms if self.spoken(lo, hi) else None", "known = self.terms"),
  ("noise", "hear.py", 'SOUNDS.sub(" ", text or "")', '(text or "")'),
  ("slow", "window.py", 'one.get("bar")', "False"),
  ("line", "window.py", "give_back(); its.down = 0.0; return False", "return False"),
  ("turn", "window.py", "if not me.releases or not its.ready:", "if not its.ready:"),
  ("click", "window.py", "if not here: let_go()", "pass"),
  ("parts", "hear.py", "self.parts.append(Part(at))", "self.parts.append(Part(at + 30))"),
  ("kill", "hear.py", "      self.sound += sound\n      self.store()\n", "      self.sound += sound\n"),
  ("pays", "hear.py", 'usage.get("cost")', 'usage.get("price")'),
  ("back", "window.py", "for name in names: ask(\"text\", name)", "ask(\"text\", names[-1])"),
  ("full", "hear.py", "    except OSError as why:\n      self.full = why.strerror", "    except ZeroDivisionError as why:\n      self.full = why.strerror"),
  ("still", "hear.py", "sorted(self.loud)[-min(many - int(many * 0.9), len(self.loud))]", "sorted(self.levels)[int(many * 0.9)]"),
  ("alone", "hear.py", "end = time.monotonic() + 10", "end = 0"),
  ("crash", "window.py", "if name not in its.asked: ask(\"text\", name)", "pass"),
  ("away", "hear.py", "except Later as why:\n        if self.gone:", "except Later as why:\n        if True:"),
  ("away", "window.py", "if at < one[\"at\"]:", "if at <= one[\"at\"]:"),
  ("refused", "hear.py", 'os.replace(self.path, self.path + ".old")', "os.remove(self.path)"),
  ("mute", "hear.py", "elif not any(self.loud) and", "elif False and"),
  ("keyless", "window.py", "if not me.releases or not its.ready:", "if not me.releases:"),
  ("drops", "window.py", 'ask("text", name)\n  else: teach', 'pass\n  else: teach'),
  ("first", "window.py", "if not me.releases or not its.ready:", "if 'space' not in its.asked or not its.ready:"),
  ("views", "window.py", '@key("type", over=True)', '@key("type")'),
  ("views", "window.py", "give_back(); let_go()", "let_go()"),
  ("views", "window.py", "if not dialogs or not (now := going()): return below", "return below"),
  ("goes", "window.py", 'word + (" " if len(word) < start_ and word[-1:] not in "\\n" else "")', "draft.text[:start_]"),
  ("takes", "hear.py", "    emit(busy=now)\n", "    pass\n"),
  ("left", "window.py", '(bars + "  ", "bad"), on="dictate")', '(bars + "  ", "bad"))'),
  ("tongue", "hear.py", "    self.settings = settings\n", "    pass\n"),
  ("tongue", "window.py", 'if its.take and now["language"]', 'if False and now["language"]'),
  ("signs", "window.py", "and keyless(its.why), me.now)", "and False, me.now)"),
  ("signs", "window.py", 'return order("/openrouter_login" +', 'return str("/openrouter_login" +'),
  ("signs", "window.py", '" anew=yes" * ("refuses" in its.lacks)', '""'),
  ("signs", "hear.py", 'json.dumps([place, settings.get("signed")])', "json.dumps(place)"),
  ("local", "hear.py", 'tell(got["waits"])', 'say(got["waits"])'),
  ("local", "hear.py", "while not ready.wait(3):", "while False:"),
  ("local", "window.py", 'and given("kits.dictation.local")', "and False"),
  ("teaches", "terms.py", "for term, forms in taught(words).items() for form in forms]", "for term, forms in taught(words).items() for form in []]"),
  ("spells", "terms.py", "for term, forms in taught(HEARD).items() for form in forms]", "for term, forms in taught(HEARD).items() for form in []]"),
  ("spells", "terms.py", ", *names.items()]", "]"),
  ("spells", "terms.py", "add(term, 2 if", "add(term, 10 if"),
]

def script(base):
  """A folder to work in, and a program in the place of the model."""
  (base / "room").mkdir()
  kit = base / "home/kits/script"; kit.mkdir(parents=True)
  (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
  (kit / "script.py").write_text(drive.SCRIPT); (kit / "script.py").chmod(0o755); (kit / "words").write_text('say("heard")')

def hear(place, language, *files):
  """Speak each file into the window with the speech of this Mac in place of the server. place keeps its program and its model between two runs."""
  place = pathlib.Path(place).resolve(); place.mkdir(parents=True, exist_ok=True)
  for file in files:
    base = drive.kills.goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-dictation-", dir="/tmp")).resolve())
    script(base); (base / "home/state").mkdir(); (base / "home/state/dictation").symlink_to(place)
    (base / "home/furb.toml").write_text(f'model = "script"\nkits.script.on = true\nkits.projects.names = false\nkits.dictation.on = true\nkits.dictation.local = true\nkits.dictation.language = "{language}"\nkits.dictation.microphone = "{pathlib.Path(file).resolve()}"\n')
    with wave.open(file) as sound: long = sound.getnframes() / sound.getframerate()
    w = drive.Window(base, 150)
    try:
      w.until("to main +script", 60); w.type("\x1b[97;1:3u")
      began, told = time.monotonic(), ""
      while "hold space dictates" not in w.text():
        now = re.search(r"dictation: (.*)", w.text())
        assert time.monotonic() - began < 280 and (not now or re.match("another window|builds|gets|makes", now[1])), "the speech of this Mac is not ready:\n" + w.text()
        if now and now[1] != told: told = now[1]; print(f"    {time.monotonic() - began:.1f} s: {told}", flush=True)
        w.read(0.1)
      hold(w, long + 0.3); guess = input_(w)
      went = time.monotonic(); w.type(UP); done(w); took = time.monotonic() - went; w.rest(0.2)
      why = re.search(r"dictation: (.*)", w.text())
      print(f"{pathlib.Path(file).stem}: {long:.1f} s of speech, its text {took:.2f} s after the release\n    guessed: {guess}\n    written: {input_(w)}" + (f"\n    told: {why[1]}" if why else ""), flush=True)
    finally:
      w.kill(); subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"]); time.sleep(0.2); shutil.rmtree(base, ignore_errors=True)
  return 0

def one(name):
  base = drive.kills.goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-dictation-", dir="/tmp")).resolve())
  if sys.argv[-1][-1:] != "!": drive.LAST = int(os.environ.get("TRY_LAST", drive.LAST))
  fake = Fake()
  script(base)
  speech(base / "speech.wav", pauses=(13,) if name != "alone" else (9,))
  (base / "home/furb.toml").write_text(f'model = "script"\nkits.script.on = true\nkits.projects.names = false\nkits.dictation.on = true\nkits.dictation.microphone = "{base}/speech.wav"\nkits.openai.services = [{{ name = "openrouter", url = "{fake.url}", key = {{ env = "DICTATION_KEY" }} }}]\n')
  os.environ.pop("DICTATION_KEY", None)
  if name == "local": apple(base); (base / "home/furb.toml").open("a").write("kits.dictation.local = true\n")
  elif name not in ("keyless", "signs"): os.environ["DICTATION_KEY"] = "no secret"
  if name in ("first", "takes"): shutil.copy2(drive.FURB, base / "furb"); os.utime(base / "furb", (time.time() - 900,) * 2)
  (base / "browser").write_text(f"#!{sys.executable} -B\nimport sys, urllib.request\nurllib.request.urlopen(sys.argv[1], timeout=20).read()\n"); (base / "browser").chmod(0o700)
  began, w = time.monotonic(), drive.Window(base, 110, env={"BROWSER": f"{base}/browser %s"})
  try: CASES[name](w, fake); print(f"{name}: holds ({time.monotonic() - began:.1f} s)", flush=True); return 0
  except (AssertionError, LookupError, OSError) as why:
    print(f"{name}: FAULT {str(why)[:3500]}", flush=True)
    for job in base.glob("home/sessions/*/*/jobs/*"):  # the screen tells nothing of a program that waits, such as a sign-in
      if job.name.startswith("bash") and "openai.py" in (job / "job.json").read_text(): print(f"  {job.name}, {'over' if (job / 'end').exists() else 'it runs'}: {(job / 'out').read_text(errors='replace')[-800:]!r}", flush=True)
    return 1
  finally:
    try: w.kill()
    except OSError: pass
    subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"])
    time.sleep(0.2); shutil.rmtree(base, ignore_errors=True)

def main():
  names = [name.rstrip("!") for name in sys.argv[1:]]
  if len(names) == 1 and names[0] in CASES: return one(names[0])
  if names[:1] == ["hear"]: return hear(*names[1:])
  if gone := [fault for fault in FAULTS if fault[2] not in (HERE / fault[1]).read_text()]: return f"no place for these faults: {gone}"  # known before anything plays
  names = names or drive.kills.share(CASES)
  import concurrent.futures as c
  bad, broke = 0, []
  with c.ThreadPoolExecutor(3) as pool, tempfile.TemporaryDirectory(dir="/tmp") as copies:  # a case waits for most of its time, but five of them at once on three cores broke one that holds alone
    program = shutil.copy2(drive.FURB, copies)  # a landing replaces the first one in the middle of a run, and each window then takes the newer
    def run(name, root=ROOT, last=30): return subprocess.run([sys.executable, "-B", __file__, name + "!" * (root != ROOT)], stdout=subprocess.PIPE, text=True, env={**os.environ, "FURB_BIN": program, "FURB_ROOT": str(root), "TRY_LAST": str(last)}).stdout
    for name, said in zip(names, pool.map(run, names)):
      print(said, end="", flush=True)
      if "holds (" not in said: bad += 1; broke.append(name)
    def planted(at, name, file, old, new):
      root = pathlib.Path(copies) / str(at)
      for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "kits": shutil.copytree(ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__", "target", "*.part"))
      path = root / "kits/dictation" / file; code = path.read_text(); assert old in code, f"no place for the fault {old}"
      path.write_text(code.replace(old, new, 1)); return run(name, root, last=15)  # each fault waits for this bound
    those = [(at, *fault) for at, fault in enumerate(FAULTS) if fault[0] in names and fault[0] not in broke]  # a case that does not hold proves no fault
    for fault, said in zip(those, pool.map(lambda fault: planted(*fault), those)):
      seen = "FAULT" in said; bad += not seen
      print(f"  the fault {fault[3].strip()[:60]!r} in {fault[2]} is {'seen' if seen else 'NOT SEEN'} by {fault[1]}", flush=True)
    for name in broke:  # last, where the end of a long output is read, and with time enough for a machine that is full of work
      said = run(name, last=45)
      print(f"{name}, once more by itself: " + ("holds, so a busy machine broke it: a bound of the case is too close" if "holds (" in said else said))
  print(f"{len(names)} cases and {len(those)} faults, {bad} wrong" + f". The faults of {', '.join(broke)} wait until it holds" * bool(broke))
  return bad > 0

if __name__ == "__main__": sys.exit(main())
