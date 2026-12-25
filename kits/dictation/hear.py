#!/usr/bin/env python3
"""hear: turns what a person says into the text that he would have typed. It runs beside his window, since his microphone is there, and it is
started with the window, so nothing loads when he begins to speak.

Each sound goes to the disk before anything else is done with it, in takes/<name>.pcm, and stays there until his window holds the text. So a
kill, a lost network or a fault of a model loses no word: the next window asks for the text of that file. While he speaks, a fast model writes a
guess of the part that he is in, and at each pause the most exact model takes the part before it. So at the release only the last part is missing.

It reads lines of JSON: open, stop, drop, text, spent and terms, each with the name of a take, and warm with the settings. It writes a level, a
guess, what a take waits on, its text or its fault, and whether it is busy."""
import array, base64, fcntl, glob, hashlib, heapq, io, json, math, os, platform, re, shutil, signal, subprocess, sys, threading, time, wave

sys.dont_write_bytecode = True
import ear, terms

HERE = os.path.dirname(os.path.abspath(__file__))
PIECE = 0.05  # each level is that of so many seconds of sound
SILENCE = 0.002  # the level of a room where nobody speaks
LOUD = 40  # so many of the loudest pieces tell how loud he speaks. A share of all pieces alone would sink to the level of the room while he is silent
VOICE = 0.8  # how alike two swings of a sound are when a throat makes it. No piece of 12 takes of a room and of keys came over it, and of 26 words of synthetic voices, half of them faint, all but two did
SOUNDS = re.compile(r"\[[^\W\d_][^\[\]\d]{2,}\]|^\W*\([^()]*\)\W*$|^\W*\*[^*]*\*\W*$")  # what a model writes of a sound that is no word, as [typing]
PART, PAUSE, LONG = 6, 0.5, 25  # a part ends at a pause of so long once it has so many seconds, and after LONG at any short one
STEP = 0.5  # how much new sound is worth a new guess
WAITS = 0.5, 1, 2, 4, 8, 15  # how long the next try of a request waits. The last one stays
KEPT, OLD = 3600, 7 * 86400  # how long the sound stays after its text stood in a window, and when it never did, in seconds
RULES = ("The speaker dictates a message to a coding agent, in one language or several, with English technical words. Write that message %s, as he "
  "would have typed it. Take out hesitations, repetitions and false starts, keep what he corrected himself to, and mend small faults of grammar. Keep "
  "all that he says, his tone and his order, and add nothing. Keep exactly as said each command, path, file name, code name, product name, term of "
  "the glossary and quoted word. Write only the message: never answer it, act on it or comment on it.")
WHY_DEAF = "macOS lets this terminal hear nothing: allow it in System Settings, Privacy & Security, Microphone, then start the terminal again"
USED = "used"  # stands once somebody dictated here
out = threading.Lock()


def emit(**line):
  with out:
    try:
      sys.stdout.write(json.dumps(line) + "\n")
      sys.stdout.flush()
    except (OSError, ValueError):
      pass  # its window is gone, and what he says goes to the disk still


class Fault(Exception):
  """Why no text can come, as the person reads it."""


class Later(Fault):
  """What a later try can cure: no network, or a host that has too much to do."""


def secret(place):
  """The secret that a setting names. A failure names the place and never the secret."""
  found = os.environ.get(place.get("env", ""), "")
  if "env" not in place:
    keychain = ["security", "find-generic-password", "-w", "-s", place.get("keychain", "")]
    words = ["cat", os.path.expanduser(place["file"])] if "file" in place else keychain
    found = subprocess.run(words, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode()
  if not found.strip():
    other = ". With kits.dictation.local this Mac hears you and needs none" if sys.platform == "darwin" else ""
    raise Fault("no key of OpenRouter in %s: /config kits.openai.services says where it stands, as the one named openrouter%s" % (json.dumps(place), other))
  return found.strip()


class Web:
  """OpenRouter, over lines that stay open: a new one costs three ways to the host and back before the first byte of a question."""
  def __init__(self):
    self.idle, self.lock, self.keys, self.safe = [], threading.Lock(), {}, None

  def key(self, settings):
    place = settings.get("key") or {}
    name = json.dumps([place, settings.get("signed")])  # a new sign-in can leave another key at the same place
    if name not in self.keys:
      self.keys[name] = secret(place)
    return self.keys[name]

  def dial(self, url):
    import http.client, ssl, urllib.parse
    at = urllib.parse.urlsplit(url)
    if at.scheme == "https":
      self.safe = self.safe or ssl.create_default_context()
      line = http.client.HTTPSConnection(at.netloc, timeout=5, context=self.safe)
    else:
      line = http.client.HTTPConnection(at.netloc, timeout=5)
    line.connect()
    return line

  def warm(self, settings, many=2):
    """Have so many lines open before they are needed. What fails here is told when it is needed."""
    try:
      self.key(settings)
      while self.count() < many:
        self.keep(settings["url"], self.dial(settings["url"]))
    except (Fault, OSError):
      pass

  def count(self):
    with self.lock:
      self.idle = [one for one in self.idle if time.monotonic() - one[1] < 45]
      return len(self.idle)

  def keep(self, url, line):
    with self.lock:
      self.idle.append((url, time.monotonic(), line))

  def kept(self, url):
    self.count()
    with self.lock:
      at = next((at for at, one in enumerate(self.idle) if one[0] == url), None)
      return None if at is None else self.idle.pop(at)[2]

  def post(self, settings, path, body, late):
    import http.client, socket
    head = {"authorization": "Bearer " + self.key(settings), "content-type": "application/json"}
    data, url = json.dumps(dict(body, provider={"data_collection": "deny"})).encode(), settings["url"]
    line = self.kept(url)
    while True:
      fresh = line is None
      try:
        line = line or self.dial(url)
        line.sock.settimeout(late)
        line.request("POST", url.split("://")[-1].partition("/")[2].join(("/", path)), data, head)
        got = line.getresponse()
        status, said = got.status, got.read()
        break
      except socket.timeout:
        raise Later("%s gave no answer in %d s" % (body["model"], late))
      except (OSError, http.client.HTTPException) as why:
        if line:
          line.close()
        if fresh:
          raise Later("no network" if isinstance(why, OSError) and not isinstance(why, ConnectionResetError) else "the network cuts")
        line = None  # the host had closed that one, so a new one is worth a try
    self.keep(url, line)
    try:
      told = json.loads(said)
    except ValueError:
      told = None
    if status == 200 and isinstance(told, dict) and not told.get("error"):
      paid(body["model"], told.get("usage"))
      return told
    try:
      why = str(told["error"]["message"])
    except (KeyError, TypeError):
      why = said.decode(errors="replace")[:200]
    if status in (408, 409, 425, 429) or status >= 500:
      raise Later("%s is busy (%d)" % (body["model"], status))
    if status == 401:
      self.keys.clear()
      raise Fault("OpenRouter refuses your key: %s (401)" % why)
    raise Fault("%s: %s (%d)" % (body["model"], why, status))


def paid(model, usage):
  """One line for each request that was paid, which /spending adds up. No price is null. A fault of this write stops no word of his."""
  usd = usage.get("cost") if isinstance(usage, dict) else None
  try:
    os.makedirs("../paid", exist_ok=True)
    file = os.open("../paid/dictation.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
      os.write(file, (json.dumps({"at": time.time(), "model": model, "usd": usd if isinstance(usd, (int, float)) else None}) + "\n").encode())
    finally:
      os.close(file)
  except OSError:
    pass


web = Web()


class Local:
  """The speech and the translation of this Mac: listen/ of this kit, which is built once in the folder where this program runs. It takes no
  memory while nobody speaks: it starts at a press, while his words go to the disk, and ends after a rest."""
  REST = 600
  STILL = 1800  # the longest that it may say nothing while it gets ready: macOS fits the model to this Mac in some minutes, 11 on a busy one
  FITS = "macOS fits the speech model to this Mac, which can take minutes. Your words are kept"

  def __init__(self):
    self.lock, self.child, self.used = threading.RLock(), None, 0

  def source(self):
    """What the program is made from, as one digest."""
    paths = sorted(path for path in glob.glob(os.path.join(HERE, "listen/**"), recursive=True) if os.path.isfile(path))
    return hashlib.sha256(b"".join(open(path, "rb").read() for path in paths)).hexdigest()

  def prepare(self, tell):
    """Build it, and have it get its model and fit that to this Mac. That takes some minutes, once, so what it does is told."""
    if sys.platform != "darwin" or platform.machine() != "arm64":
      raise Fault("kits.dictation.local runs on a Mac with Apple silicon alone")
    source = self.source()
    with self.lock, open("listen.lock", "a") as one:
      tell("another window makes the speech of this Mac ready")
      fcntl.flock(one, fcntl.LOCK_EX)
      try:
        if open("listen/made").read() == source:
          return
      except OSError:
        pass
      tell("builds the speech program of this Mac, once")
      if subprocess.run(["xcode-select", "-p"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        raise Fault("kits.dictation.local needs the tools of Apple: run xcode-select --install, then try again")
      shutil.copytree(os.path.join(HERE, "listen"), "listen", dirs_exist_ok=True)
      try:
        made = subprocess.run(["nice", "swift", "build", "-c", "release", "--package-path", "listen"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=self.STILL)
      except subprocess.TimeoutExpired:
        raise Fault("swift did not build the speech program of this Mac in %d minutes. It gets its packages from github.com" % (self.STILL // 60))
      if made.returncode:
        lines = made.stdout.decode(errors="replace").strip().split("\n")
        raise Fault("the speech program of this Mac does not build: " + next((line for line in lines if "error:" in line), lines[-1]))
      self.start(tell)
      with open("listen/made", "w") as file:
        file.write(source)

  def slow(self, ready):
    """macOS can forget how the model fits this Mac, as when the disk is full, and a start takes minutes again: who speaks reads why."""
    while not ready.wait(3):
      for take in list(takes.values()):
        if take.hears or take.works:
          take.wait(self.FITS)
    for take in list(takes.values()):
      if take.told == self.FITS:
        take.wait("")

  def start(self, tell=lambda why: None):
    ready = threading.Event()
    threading.Thread(target=self.slow, args=(ready,), daemon=True).start()
    try:
      self.load(tell)
    finally:
      ready.set()

  def load(self, tell):
    child = subprocess.Popen(["listen/.build/release/listen", os.path.abspath("models")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    while True:
      line = self.line(child, self.STILL)
      if not line:
        raise Fault("the speech program of this Mac ended before it was ready, or said nothing for %d minutes (%s)" % (self.STILL // 60, child.wait()))
      got = json.loads(line)
      if "fault" in got:
        raise Fault("the speech of this Mac does not start: " + got["fault"])
      if "ready" in got:
        self.child, self.used = child, time.monotonic()
        threading.Thread(target=self.rest, args=(child,), daemon=True).start()
        return
      tell(got["waits"])

  def line(self, child, most):
    """Its next line, or nothing once it ended. One that says nothing for so long is ended."""
    late = threading.Timer(most, child.kill)
    late.start()
    try:
      return child.stdout.readline()
    finally:
      late.cancel()

  def rest(self, child):
    while child is self.child:
      time.sleep(10)
      with self.lock:
        if child is self.child and time.monotonic() - self.used > self.REST:
          self.child = None
          child.stdin.close()
          child.wait()

  def wake(self):
    """Have it load while he speaks. What fails here is told when his words need it."""
    try:
      with self.lock:
        if not self.child:
          self.start()
    except (Fault, OSError):
      pass

  def ask(self, **line):
    with self.lock:
      if not self.child:
        self.start()
      self.used = time.monotonic()
      try:
        self.child.stdin.write(json.dumps(line).encode() + b"\n")
        self.child.stdin.flush()
        got = json.loads(self.line(self.child, 60))
      except (OSError, ValueError):
        self.child = None
        raise Later("the speech program of this Mac ended")
      self.used = time.monotonic()
    if "fault" in got:
      raise Fault(got["fault"])
    return got["text"]


local = Local()


def swings(piece):
  """How alike a piece of sound is to itself a moment later, up to 1, for each pitch from 67 to 400 Hz."""
  low = [sum(piece[at:at + 4]) / 4 for at in range(0, len(piece) - 3, 4)]
  mean = sum(low) / len(low)
  low, best = [one - mean for one in low], 0
  for far in range(10, 60):
    one, two = low[:-far], low[far:]
    both = math.sqrt(sum(a * a for a in one) * sum(b * b for b in two))
    best = max(best, sum(a * b for a, b in zip(one, two)) / both) if both else best
  return best


class Part:
  """What was said between two pauses: from which piece on, up to which, its exact words, and what is shown of it."""
  def __init__(self, start):
    self.start, self.stop, self.text, self.shown, self.fault, self.done = start, None, None, "", None, threading.Event()


class Take:
  """What a person says from one press to its release."""
  def __init__(self, name, ask):
    self.name, self.path = name, os.path.join("takes", name + ".pcm")
    self.settings, self.said, self.folder = ask["settings"], ask.get("said") or [], ask.get("folder") or "."
    self.sound, self.levels, self.loud, self.voices, self.parts = bytearray(), [], [], {}, [Part(0)]
    self.hears = self.works = self.waits = self.gone = self.deaf = False
    self.microphone, self.file, self.stored, self.full, self.guessing, self.told = None, None, 0, "", False, ""
    self.began = self.last = time.monotonic()
    self.stopped, self.known, self.storing = threading.Event(), threading.Event(), threading.Lock()
    self.terms, self.rules = [], ""
    threading.Thread(target=self.learn, daemon=True).start()

  def learn(self):
    """The words of his work, which no guess waits long for."""
    try:
      self.rules = terms.glossaries(self.folder)
      self.terms = terms.terms(self.said, self.rules, self.settings.get("words") or [], terms.files(self.folder))
    finally:
      self.known.set()

  # What it hears.

  def open(self):
    self.file = os.open(self.path, os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
    fcntl.flock(self.file, fcntl.LOCK_EX)
    self.hears = True
    busy()
    self.listen()
    threading.Thread(target=self.follow, daemon=True).start()

  def listen(self):
    self.last = time.monotonic()
    self.microphone = ear.opened(self.settings.get("microphone"), self.heard, spare.pop() if spare else None)
    if not self.hears:  # he ended it while the input opened
      self.close()

  def heard(self, sound):
    with self.storing:
      if self.file is None:
        return
      self.sound += sound
      self.store()
    self.last = time.monotonic()
    self.measure()
    if len(self.levels) % 2 == 0:
      emit(take=self.name, level=min(100, round(math.sqrt(self.levels[-1]) * 200)) if self.levels else 0)

  def store(self):
    """Bring to the disk what is not there yet. One that is full takes a part or nothing, so what is left stays in the memory and is tried with the next sound."""
    try:
      self.stored += os.write(self.file, self.sound[self.stored:self.stored + (1 << 20)])
      self.full = ""
    except OSError as why:
      self.full = why.strerror

  def measure(self):
    while len(self.sound) >= (len(self.levels) + 1) * ear.PIECE:
      at = len(self.levels) * ear.PIECE
      piece = array.array("h", bytes(self.sound[at:at + ear.PIECE]))
      self.levels.append(math.sqrt(sum(one * one for one in piece) / len(piece)) / 32768)
      heapq.heappush(self.loud, self.levels[-1])
      if len(self.loud) > LOUD:
        heapq.heappop(self.loud)

  def quiet(self):
    """The level under which nobody speaks here, by what was heard so far."""
    many = len(self.levels)
    return max(SILENCE, sorted(self.loud)[-min(many - int(many * 0.9), len(self.loud))] * 0.15) if many else SILENCE

  def voiced(self, lo, hi):
    """Whether somebody speaks in these pieces. A model makes up words for a part where nobody does."""
    limit = self.quiet()
    return sum(one > limit for one in self.levels[lo:hi]) > 1

  def spoken(self, lo, hi):
    """Whether a throat made a part of it. Keys and a room have none of that, and a whisper neither, so its words are still asked for."""
    limit = self.quiet()
    for at in range(lo, min(hi, len(self.levels))):
      if self.levels[at] > limit:
        if at not in self.voices:
          self.voices[at] = swings(array.array("h", bytes(self.sound[at * ear.PIECE:(at + 1) * ear.PIECE]))) > VOICE
        if self.voices[at]:
          return True
    return False

  def follow(self):
    """While he speaks: close a part at each pause, guess the open one, and say why nothing comes."""
    seen = 0
    while self.hears:
      time.sleep(PIECE / 2)
      now = len(self.levels)
      try:
        self.look()
      except ear.Deaf as why:
        self.wait(str(why))
      part = self.parts[-1]
      long = (now - part.start) * PIECE
      pause = int((PAUSE if long < LONG else 0.2) / PIECE)
      if long > PART and max(self.levels[now - pause:now]) < self.quiet():
        self.cut(now - pause // 2)
      elif now - seen >= STEP / PIECE and not self.guessing and not state[1] and self.settings.get("live"):
        seen = now
        if self.voiced(part.start, now):
          self.guessing = True
          threading.Thread(target=self.guess, args=(part, now), daemon=True).start()

  def look(self):
    """Say what is wrong with the microphone. One that gives nothing is opened again: another program can have taken it."""
    late = time.monotonic() - self.last
    if late > 1.5:
      old, self.microphone = self.microphone, None
      self.deaf = True
      self.wait("the microphone gives nothing, so it is asked again")
      if old:
        old.close()
      self.listen()
    elif self.full:
      self.deaf = True
      self.wait("your words are heard, but the disk does not take them (%s). Leave this window open until they stand" % self.full)
    elif not any(self.loud) and len(self.levels) * PIECE > 0.6:
      can = ear.allowed() if sys.platform == "darwin" and not self.settings.get("microphone") else "yes"
      self.deaf = True
      self.wait({"no": WHY_DEAF, "asks": "macOS asks whether this terminal may hear you"}.get(can, "the microphone gives only silence: it is muted, or another input is chosen"))
    elif len(self.levels) * PIECE > 4 and sum(one > self.quiet() for one in self.loud) < 2:
      self.deaf = True
      self.wait("no voice yet: the microphone hears only the room")
    elif self.deaf and self.voiced(max(0, len(self.levels) - 20), len(self.levels)):
      self.wait("")
      self.deaf = False

  def wait(self, why):
    """Say once what it waits on."""
    if why != self.told:
      self.told = why
      emit(take=self.name, waits=why)

  def cut(self, at):
    """End the open part there, and have its exact words written while he goes on."""
    part = self.parts[-1]
    part.stop = at
    self.parts.append(Part(at))
    threading.Thread(target=self.exact, args=(part,), daemon=True).start()

  # What it writes.

  def surely(self, work):
    """Do it until it works. What a later try can cure is tried for as long as this program lives, and his window says why it waits."""
    for turn in range(1 << 30):
      try:
        got = work(turn)
        if self.waits:
          self.waits = False
          self.wait("")
          busy()
        return got
      except Later as why:
        if self.gone:
          raise
        self.waits = True
        self.wait("your words are kept, and it tries again: %s" % why)
        busy()
        time.sleep(WAITS[min(turn, len(WAITS) - 1)])

  def transcribe(self, model, lo, hi, before=None):
    if not self.voiced(lo, hi):
      return ""
    self.known.wait(1)
    sound = bytes(self.sound[lo * ear.PIECE:hi * ear.PIECE])
    known = self.terms if self.spoken(lo, hi) else None  # with no voice in it a model writes what it was told of the talk as his words
    written = lambda text: terms.respell(" ".join(SOUNDS.sub(" ", text or "").split()), self.rules, self.settings.get("words") or [], self.terms)
    if self.settings.get("local"):  # a glossary doubles its time, so a guess goes without
      return written(local.ask(sound=base64.b64encode(sound).decode(), **({} if before is None or known is None else {"terms": known})))
    file = io.BytesIO()
    with wave.open(file, "wb") as made:
      made.setparams((1, 2, ear.RATE, 0, "NONE", ""))
      made.writeframes(sound)
    body = {"model": model, "input_audio": {"data": base64.b64encode(file.getvalue()).decode(), "format": "wav"}}
    before = ("\n".join(text for _, text in self.said) + "\n" + (before or ""))[-1500:].strip()
    body.update({"prompt": before} if before and known is not None else {})
    late = 10 + (hi - lo) * PIECE / 4
    try:
      got = web.post(self.settings, "/audio/transcriptions", dict(body, keyterms=known) if known else body, late)
    except Later:
      raise
    except Fault as why:
      if not known or "(400)" not in str(why):
        raise
      # Some models refuse a glossary by its size, or by the length of a term.
      got = web.post(self.settings, "/audio/transcriptions", dict(body, keyterms=[term for term in known if len(term) <= 30][:100]), late)
    return written(str(got.get("text") or ""))

  def written(self, text):
    """The text as he would have typed it, in the language that he chose."""
    model, language = self.settings.get("translator"), self.settings.get("language")
    if self.settings.get("local") and language and text:
      return local.ask(text=text, to=language)
    if self.settings.get("local") or not model or not text:
      return text
    rules = RULES % ("in %s: translate what is in another language, and keep what is in %s" % (language, language) if language else "in the language that he speaks")
    said = web.post(self.settings, "/chat/completions", {"model": model, "temperature": 0, "max_tokens": 200 + len(text), "reasoning": {"effort": "minimal", "exclude": True},
      "messages": [{"role": "system", "content": "%s Glossary: %s." % (rules, ", ".join(self.terms))}, {"role": "user", "content": text}]}, 10 + len(text) / 100)
    try:
      got = said["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError):
      got = ""
    if not got or len(got) > 2 * len(text) + 80:  # it said nothing, or it answered him
      raise Fault("%s wrote no text of it, so it stands as spoken" % model)
    return got

  def guess(self, part, now):
    try:
      said = self.transcribe(self.settings["live"], part.start, now)
      try:
        shown = self.written(said)
      except Later:
        raise
      except Fault:
        shown = said  # the end of the take tells why
      if not part.done.is_set() and shown:
        part.shown = shown
        self.show()
        if not self.deaf:
          self.wait("")
    except Fault as why:
      if self.hears:
        self.wait("your words are kept: %s" % why)
        time.sleep(1.5)
    finally:
      self.guessing = False

  def show(self):
    if self.hears or self.works:
      emit(take=self.name, guess=" ".join(part.shown for part in self.parts if part.shown))

  def exact(self, part):
    """The exact words of a part that is closed. A model that stays busy gives its place to the fast one."""
    models = [self.settings.get("final") or self.settings.get("live")] * 3 + [self.settings.get("live") or self.settings.get("final")]
    before = " ".join(one.text or "" for one in self.parts[:self.parts.index(part)])
    try:
      part.text = self.surely(lambda turn: self.transcribe(models[min(turn, 3)], part.start, part.stop, before))
      part.done.set()
      if self.hears and part.text:
        part.shown = self.written(part.text)
        self.show()
    except Exception as why:  # also a fault of this program: he waits for his words, and reads what stands in their way
      part.fault = str(why) if isinstance(why, Fault) else repr(why)
    finally:
      part.done.set()

  # Its end.

  def close(self):
    """Let go of the microphone. What it holds still goes to the disk first."""
    self.hears = False
    if self.microphone:
      self.microphone.close()
      self.microphone = None
      threading.Thread(target=prepare, daemon=True).start()
    with self.storing:
      if self.file is not None:
        self.store()
        os.close(self.file)
        self.file = None

  def stop(self):
    """The key went up. The end of his last word can still be on its way, so it hears on until he is silent."""
    end, self.works = time.monotonic() + 0.6, True
    time.sleep(0.1)
    while time.monotonic() < end and self.voiced(len(self.levels) - 3, len(self.levels)):
      time.sleep(0.01)
    self.close()
    self.finish()

  def turn(self, settings):
    """He chose another language while he speaks: what stands there already changes too."""
    self.settings = settings
    for part in [part for part in self.parts if part.text]:
      try:
        part.shown = self.written(part.text)
      except Exception:
        continue  # the end of the take writes all of it once more, and tells why it cannot
      self.show()

  def drop(self):
    self.gone = True
    if self.hears:
      self.close()
    self.works = False
    self.spent()
    busy()

  def read(self):
    """Take what an earlier window heard. A program that hears it still ends first."""
    self.works = True
    busy()
    try:
      path = next(path for path in (self.path, self.path + ".old") if os.path.exists(path))
      with open(path, "rb") as file:
        fcntl.flock(file, fcntl.LOCK_SH)
        self.sound += file.read()
    except (StopIteration, OSError):
      self.works = False
      busy()
      return emit(take=self.name, text="", why="nothing was heard before furb ended")
    self.measure()
    now = 0
    while now < len(self.levels):  # as it would have been cut while he spoke
      now += 1
      if (now - self.parts[-1].start) * PIECE > PART and max(self.levels[now - 10:now]) < self.quiet():
        self.cut(now - 5)
    self.finish()

  def finish(self):
    """The text of all that he said."""
    part = self.parts[-1]
    part.stop = len(self.levels)
    if not self.voiced(0, part.stop):
      text, why = "", self.told or "no voice was heard"
    else:
      self.exact(part)
      for one in self.parts:
        one.done.wait()
      why = next((one.fault for one in self.parts if one.fault), "")
      spoken = " ".join(one.shown if one.text is None else one.text for one in self.parts).strip()
      text = spoken
      try:
        text = self.surely(lambda turn: self.written(spoken))
      except Exception as fault:
        why = why or (str(fault) if isinstance(fault, Fault) else repr(fault))
      if not text:
        why = why or ("a voice was heard and no word of it was understood. /dictate again asks once more" if self.spoken(0, part.stop) else "no voice was heard")
    if self.gone:
      return
    emit(take=self.name, text=" ".join(text.split()), why=why, seconds=round(len(self.levels) * PIECE, 1))
    self.works = False
    busy()

  def spent(self):
    """His window holds the text. The sound stays a while, for one who wants it written again."""
    try:
      os.replace(self.path, self.path + ".old")
      os.utime(self.path + ".old")
    except OSError:
      pass


takes, spare = {}, []
state = [False, False]  # what the window was told, and whether it is gone


def busy():
  """Tell the window whether it would cut him now. A take that waits for the network holds nothing: the next window goes on with it."""
  now = any(take.hears or take.works and not take.waits for take in list(takes.values()))
  if state[0] != now:
    state[0] = now
    emit(busy=now)


def prepare():
  """Have a microphone ready, with its light off."""
  try:
    one = ear.ready()
    if one and not spare:
      spare.append(one)
  except (ear.Deaf, OSError):
    pass  # it is told when he speaks


def sweep():
  for path in glob.glob("takes/*"):
    try:
      if time.time() - os.path.getmtime(path) > (KEPT if path.endswith(".old") else OLD):
        os.remove(path)
    except OSError:
      pass


def warmed(settings, rests=False):
  """Tell whether he can dictate here, then have ready what the first words need. Where nobody ever dictated this program ends then, since it takes some 40 MB beside each window, and it is back with the first press."""
  why = ""
  try:
    if settings.get("local"):
      local.prepare(lambda why: emit(ready=False, why=why, soon=True))
    else:
      web.key(settings)
    if sys.platform == "darwin" and not settings.get("microphone") and ear.allowed() == "no":
      why = WHY_DEAF
  except Fault as fault:
    why = str(fault)
  except Exception as fault:  # a fault of this program is told too
    why = repr(fault)
  emit(ready=not why, why=why, rests=rests)
  if rests:
    os._exit(0)
  if not settings.get("local"):
    web.warm(settings)
  terms.dictionary()


def told(ask):
  name = next(name for name in ("warm", "open", "stop", "drop", "text", "spent", "terms", "language") if name in ask)
  take = takes.get(ask[name]) if name not in ("warm", "terms") else None
  if name == "warm":
    rests = ask.get("rests", False) and not os.path.exists(USED)
    if not rests:
      threading.Thread(target=prepare, daemon=True).start()
    threading.Thread(target=warmed, args=(ask["warm"], rests), daemon=True).start()
  elif name in ("open", "text"):
    sweep()
    open(USED, "a").close()
    take = takes[ask[name]] = Take(ask[name], ask)
    if name == "text":
      threading.Thread(target=take.read, daemon=True).start()
      return
    threading.Thread(target=local.wake if take.settings.get("local") else lambda: web.warm(take.settings, 3), daemon=True).start()
    try:
      take.open()
    except (ear.Deaf, OSError) as why:
      take.close()
      busy()
      emit(take=take.name, text="", why=str(why))
  elif name == "stop" and take and take.hears:
    threading.Thread(target=take.stop, daemon=True).start()
  elif name == "drop" and take:
    take.drop()
  elif name == "language" and take:
    threading.Thread(target=take.turn, args=(ask["settings"],), daemon=True).start()
  elif name == "spent":
    (take or Take(ask[name], {"settings": {}})).spent()
    takes.pop(ask[name], None)
  elif name == "terms":
    rules = terms.glossaries(ask["folder"])
    emit(terms=terms.terms(ask.get("said") or [], rules, ask["terms"], terms.files(ask["folder"])))


def main():
  signal.signal(signal.SIGHUP, signal.SIG_IGN)
  signal.signal(signal.SIGINT, signal.SIG_IGN)
  os.makedirs("takes", mode=0o700, exist_ok=True)
  for line in iter(sys.stdin.readline, ""):
    told(json.loads(line))
  state[1] = True
  # Its window is gone. One who speaks still is heard to the end of what he says.
  for take in [take for take in takes.values() if take.hears]:
    end = time.monotonic() + 10
    while time.monotonic() < end and take.voiced(max(0, len(take.levels) - 30), len(take.levels)):
      time.sleep(0.05)
    take.close()
  sys.stdout = None
  os._exit(0)


if __name__ == "__main__":
  main()
