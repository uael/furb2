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
# builds = true
# ///
import array, base64, http.server, importlib.util, io, json, math, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, wave

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get("FURB_ROOT", HERE.parent.parent))
sys.path.insert(0, str(HERE.parent.parent / "check"))
spec = importlib.util.spec_from_file_location("drive", HERE.parent.parent / "check/window.py")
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
    self.delays, self.asked, self.fails, self.hears, self.key = delays, [], None, lambda text: text, "no secret"  # key: the only one that it takes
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
    if self.headers["authorization"] != "Bearer " + fake.key: return self.give(401, {"error": {"message": "User not found."}})
    fake.asked.append((time.monotonic(), body))
    if fake.fails: return self.give(*fake.fails)
    time.sleep(fake.delays[not heard])
    if heard: self.give(200, {"text": fake.hears(" ".join(words(body)))})
    else: self.give(200, {"choices": [{"message": {"content": body["messages"][-1]["content"].upper()}}]})
  def give(self, status, said):
    said = json.dumps(said).encode()
    self.send_response(status); self.send_header("content-length", str(len(said))); self.end_headers(); self.wfile.write(said)

# What a person does.

def ready(w): w.until("to main +script"); w.type("\x1b[97;1:3u"); w.until("hold space dictates")
def hold(w, seconds):
  """The bar is down for so long, and a terminal repeats it."""
  w.type(" "); end = time.monotonic() + seconds; w.rest(min(0.24, seconds))
  while time.monotonic() < end: w.type(" "); w.rest(0.04)
def done(w):
  """The words that he ended stand in the draft."""
  w.until("dictates")
  end = time.monotonic() + 20
  while "writes what you said" in w.text():
    assert time.monotonic() < end, "his words never came:\n" + w.text()
    w.read(0.02)
def input_(w):
  """The text of the input, without what the window says of the context at its right."""
  rows = re.findall(r"(?:^ *┃.*\n?)+", w.text(), re.M)  # his messages in the room have the same bar, and the input is the last of them
  return " ".join(re.sub(r" {2,}(Context ▸.*|━+|\$[\d.,]+.*|no answer yet|(≈ )?[\d.,]+[kM]? read|(≈ )?[\d.]+% used) *$", "", re.sub(r"(?m)^ *┃ (to|answers) .*", "", rows[-1]).replace("┃", " "), flags=re.M).split()) if rows else ""
def all_(text, least):
  """Each word from the first on stands once, up to the last that was said."""
  got = re.findall("|".join(WORDS), text.lower())
  assert got == WORDS[:len(got)] and len(got) >= least, (least, text)
def holds(w, sought, wait=8): return w.until(sought, wait)

def case_hold(w, fake):
  """The words come while he holds, stand at the caret, and what he typed stays before and after them."""
  ready(w)
  w.type("before after" + "\x1b[D" * 5); w.rest(0.1)
  w.type("  "); hold(w, 3)  # the first repeat can come with the press
  assert re.search(r"before ALPHA .*BRAVO.* after", input_(w)), w.text()
  assert "let go to end" in w.text() and "●" in w.text(), w.text()
  w.type(UP); done(w)
  text = input_(w)
  all_(text, 4)
  assert re.fullmatch(r"before [A-Z ]+ after", text), text
  w.type("X\r"); w.until("heard")
  assert re.fullmatch(r"before [A-Z]+( [A-Z]+)+X after", w.said()[-1]), w.said()

def case_types(w, fake):
  """A space that is typed is a space, also twice, also when the next key goes down before it went up. Nothing is heard then."""
  ready(w)
  for word in "one", "two", "", "three": w.type(word + " "); w.rest(0.07); w.type(UP); w.rest(0.03)
  w.type("four "); w.rest(0.05); w.type("five"); w.type(UP); w.rest(0.5)
  w.type(" "); w.rest(0.05); w.type(FOCUS); w.rest(0.5); w.type("\x1b[Isix\r"); w.until("heard")
  assert w.said()[-1] == "one two  three four five six", w.said()
  assert not fake.asked and not list(w.base.glob("home/state/dictation/takes/*.pcm")), fake.asked

def case_turn(w, fake):
  """A terminal that tells no release: one press starts, the next one ends. What he types on stands after his words."""
  w.until("to main +script"); w.until("⌃space dictates")
  w.type("   "); w.rest(0.4); w.type("\x15")
  assert not re.search(r"● \d", w.text()) and not fake.asked, w.text()
  w.type("a \x00"); w.until("enter or ⌃space ends"); w.until("ALPHA BRAVO"); w.type(" and b"); w.until("and b")
  w.type("\r"); done(w)
  text = input_(w)
  assert re.fullmatch(r"a [A-Z ]+ and b", text), text
  all_(text, 2)
  assert not w.said(), w.said()

def case_click(w, fake):
  """A click on the sign of the hint starts and the next one ends, one on its words opens the settings, and a release that is lost to another window ends a hold."""
  ready(w)
  def click(sought):
    row, line = next((at, line) for at, line in enumerate(w.text().split("\n"), 1) if sought in line)
    w.type("\x1b[<0;{0};{1}M\x1b[<0;{0};{1}m".format(line.index(sought) + 1, row))
  w.until(r"\$ skills")  # the last word that comes into this row, and it moves what stands at its right
  click("● hold"); w.until("⌃space ends"); w.until("ALPHA"); click("⌃space ends"); done(w)
  click("dictates"); w.until("Settings +kits.dictation"); w.type("\x1b"); w.until("ALPHA")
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
  w.until("ALPHA", 20); done(w)
  all_(input_(w), 8)

def case_crash(w, fake):
  """The program dies while he speaks: the window says so and starts it again, and the words come."""
  ready(w); hold(w, 3.5)
  subprocess.run(["pkill", "-KILL", "-P", str(w.pid)]); w.until("hear.py of dictation ended"); w.type(UP)
  w.until("dictates", 10); done(w); all_(input_(w), 3)

def case_away(w, fake):
  """No network: the window says that the words are kept, he types on, and they come when it is back."""
  ready(w); fake.fails = 503, {"error": {"message": "down"}}
  hold(w, 2.2); w.type(UP); w.until("your words are kept, and it tries again"); w.type("typed on"); w.rest(1)
  fake.fails = None
  w.until("ALPHA", 12); done(w)
  assert re.fullmatch(r"ALPHA [A-Z ]+typed on", input_(w)), input_(w)
  all_(input_(w), 3)

def case_refused(w, fake):
  """A fault that no later try cures is told, what was guessed stays, and /voice again writes it anew."""
  ready(w); hold(w, 1.6); fake.fails = 402, {"error": {"message": "no credit left"}}; w.type(UP)
  w.until("no credit left"); w.until("/voice again")
  fake.fails = None; w.type("\x15"); w.rest(0.2); assert "ALPHA" not in input_(w), w.text()
  w.type("/voice again\r"); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 2)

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
  """With no key nothing is offered, a bar that is held types spaces, and /voice says what is missing."""
  w.until("to main +script"); w.type("\x1b[97;1:3u"); w.rest(1.2)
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
  w.until("to main +script"); w.type("\x1b[97;1:3u"); hold(w, 0.6); w.type(UP)
  w.until("dictation needs a key of OpenRouter"); w.shown("needs"); assert not fake.asked, fake.asked
  w.press(*w.find("sign in")); w.until("OpenRouter +signed in"); w.shown("signed")
  assert (w.base / "home/openrouter.key").read_text() == fake.key and signed(), toml.read_text()
  dictates()
  first, old = fake.key, signed(); w.type("\x15/openrouter\r"); w.until("Sign in anew"); w.press(*w.find("Sign in anew"))
  end = time.monotonic() + 30
  while fake.key == first or signed() == old: assert time.monotonic() < end, w.text(); w.rest(0.05)
  w.until("OpenRouter +signed in"); dictates()
  first, fake.key = fake.key, "another"; w.type("\x15"); w.rest(0.3); hold(w, 1.6); w.type(UP)  # the key was taken away at OpenRouter
  w.until("OpenRouter refuses your key: sign in"); w.until("then /voice again"); w.shown("refused"); assert "401" not in w.text(), w.text(); w.press(*w.find("sign in on a page"))
  end = time.monotonic() + 30
  while fake.key == "another": assert time.monotonic() < end, w.text(); w.rest(0.05)
  w.until("OpenRouter +signed in"); w.type("\x1b"); w.until("hold space dictates"); w.type("/voice again\r"); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 2)

def case_drops(w, fake):
  """esc drops what he says, and /voice back brings it back."""
  ready(w); w.type("kept"); hold(w, 1.6); w.type("\x1b"); w.until("dropped"); w.type(UP); w.rest(0.6)
  assert input_(w) == "kept", input_(w)
  w.type(" /voice back" + "\x1b[1~" + "\x0b"); w.type("/voice back\r"); w.until("ALPHA BRAVO"); done(w); all_(input_(w), 2)

def case_teaches(w, fake):
  """A word that he taught is written his way and goes to the models, and a word that he mends is offered."""
  fake.hears = lambda text: text.replace("bravo", "cubectl")
  ready(w); w.type("/voice kubectl: cubectl\r"); w.until("kits.dictation.words was"); w.rest(0.3)
  hold(w, 1.8); w.type(UP); w.until("ALPHA KUBECTL"); done(w)
  assert any("kubectl" in b.get("keyterms", []) for _, b in fake.asked), fake.asked[-1]
  w.type("\x15"); fake.hears = lambda text: "ask cloud"
  hold(w, 1.4); w.type(UP); done(w); w.until("ASK CLOUD"); w.type("\x7f" * 5 + "Claude\r")
  w.until("always write Claude where CLOUD is heard")
  w.type("/voice Claude: cloud\r"); w.until(r"words was [\s\S]*and is [\s\S]*Claude: cloud")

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
  ("hold", "window.py", "me.now, len(said)", "me.now, 1"),
  ("hold", "window.py", "if draft.caret >= at: draft.caret += len(said.rstrip())", "pass"),
  ("types", "window.py", "if its.down == since and not its.take", "if not its.take"),
  ("types", "window.py", "if said.strip(\" \") or", "if"),
  ("turn", "window.py", "or not its.tells: its.down", ": its.down"),
  ("click", "window.py", "if not here: let_go()", "pass"),
  ("parts", "hear.py", "self.parts.append(Part(at))", "self.parts.append(Part(at + 30))"),
  ("kill", "hear.py", "    os.write(self.file, sound)\n", "    pass\n"),
  ("alone", "hear.py", "end = time.monotonic() + 10", "end = 0"),
  ("crash", "window.py", "if name not in its.asked: ask(\"text\", name)", "pass"),
  ("away", "hear.py", "except Later as why:\n        if self.gone:", "except Later as why:\n        if True:"),
  ("away", "window.py", "if at < one[\"at\"]:", "if at <= one[\"at\"]:"),
  ("refused", "hear.py", 'os.replace(self.path, self.path + ".old")', "os.remove(self.path)"),
  ("mute", "hear.py", "elif not any(self.levels) and", "elif False and"),
  ("keyless", "window.py", "if not its.ready:  # a bar", "if False:  # a bar"),
  ("drops", "window.py", 'ask("text", name)\n  else: teach', 'pass\n  else: teach'),
  ("signs", "window.py", "and keyless(its.why), me.now)", "and False, me.now)"),
  ("signs", "window.py", 'return order("/openrouter" +', 'return str("/openrouter" +'),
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
    (base / "home/furb.toml").write_text(f'model = "script"\nkits.script.on = true\nkits.dictation.local = true\nkits.dictation.language = "{language}"\nkits.dictation.microphone = "{pathlib.Path(file).resolve()}"\n')
    with wave.open(file) as sound: long = sound.getnframes() / sound.getframerate()
    w = drive.Window(base, 150)
    try:
      w.until("to main +script"); w.type("\x1b[97;1:3u")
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
  (base / "home/furb.toml").write_text(f'model = "script"\nkits.script.on = true\nkits.dictation.microphone = "{base}/speech.wav"\nkits.openai.services = [{{ name = "openrouter", url = "{fake.url}", key = {{ env = "DICTATION_KEY" }} }}]\n')
  os.environ.pop("DICTATION_KEY", None)
  if name == "local": apple(base); (base / "home/furb.toml").open("a").write("kits.dictation.local = true\n")
  elif name not in ("keyless", "signs"): os.environ["DICTATION_KEY"] = "no secret"
  (base / "browser").write_text(f"#!{sys.executable} -B\nimport sys, urllib.request\nurllib.request.urlopen(sys.argv[1], timeout=20).read()\n"); (base / "browser").chmod(0o700)
  began, w = time.monotonic(), drive.Window(base, 110, env={"BROWSER": f"{base}/browser %s"})
  try: CASES[name](w, fake); print(f"{name}: holds ({time.monotonic() - began:.1f} s)", flush=True); return 0
  except (AssertionError, LookupError, OSError) as why: print(f"{name}: FAULT {str(why)[:3500]}", flush=True); return 1
  finally:
    try: w.kill()
    except OSError: pass
    subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"])
    time.sleep(0.2); shutil.rmtree(base, ignore_errors=True)

def main():
  names = [name.rstrip("!") for name in sys.argv[1:]]
  if len(names) == 1 and names[0] in CASES: return one(names[0])
  if names[:1] == ["hear"]: return hear(*names[1:])
  import concurrent.futures as c
  bad, broke = 0, []
  with c.ThreadPoolExecutor(6) as pool, tempfile.TemporaryDirectory(dir="/tmp") as copies:
    program = shutil.copy2(drive.FURB, copies)  # a landing replaces the first one in the middle of a run, and each window then takes the newer
    def run(name, root=ROOT, last=30): return subprocess.run([sys.executable, "-B", __file__, name + "!" * (root != ROOT)], stdout=subprocess.PIPE, text=True, env={**os.environ, "FURB_BIN": program, "FURB_ROOT": str(root), "TRY_LAST": str(last)}).stdout
    for name, said in zip(names or CASES, pool.map(run, names or CASES)):
      print(said, end="", flush=True)
      if "holds (" not in said: bad += 1; broke.append(name)
    def planted(at, name, file, old, new):
      root = pathlib.Path(copies) / str(at)
      for part in "text", "interpreter", "window", "kits": shutil.copytree(ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__", "target", "*.part"))
      path = root / "kits/dictation" / file; code = path.read_text(); assert old in code, f"no place for the fault {old}"
      path.write_text(code.replace(old, new, 1)); return run(name, root)
    those = [(at, *fault) for at, fault in enumerate(FAULTS) if (not names or fault[0] in names) and fault[0] not in broke]  # a case that does not hold proves no fault
    for fault, said in zip(those, pool.map(lambda fault: planted(*fault), those)):
      seen = "FAULT" in said; bad += not seen
      print(f"  the fault {fault[3].strip()[:60]!r} in {fault[2]} is {'seen' if seen else 'NOT SEEN'} by {fault[1]}", flush=True)
    for name in broke:  # last, where the end of a long output is read, and with time enough for a machine that is full of work
      said = run(name, last=90)
      print(f"{name}, once more by itself: " + ("holds, so a busy machine broke it: a bound of the case is too close" if "holds (" in said else said))
  print(f"{len(names or CASES)} cases and {len(those)} faults, {bad} wrong" + f". The faults of {', '.join(broke)} wait until it holds" * bool(broke))
  return bad > 0

if __name__ == "__main__": sys.exit(main())
