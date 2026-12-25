#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["aiohttp", "huggingface-hub", "numpy", "onnxruntime", "segno", "silero-vad-lite"]
# ///
"""voice: a person talks with a session from his phone. agent.py starts it: voice.py <folder of the session> <folder of the work> <furb> <agent>

The page sends the sound of the phone. ears.py finds the speech in it here, a model of OpenRouter writes it down, and each thought goes to the
agent as one message about "voice". Another model reads aloud what that agent says, in one voice.

Nothing waits on a connection. The phone and this server number what they send, keep it until the other side has it, and go on from there. What he
said stands in .voice/kept.db of the session from before the phone forgets it until the log of the session holds it, and what the agent said is
read from that log. So a kill of any part loses no word and says none twice."""
import asyncio, base64, contextlib, difflib, io, json, os, pathlib, re, secrets, shutil, sqlite3, struct, subprocess, sys, threading, time, unicodedata, wave
from array import array
from collections import deque
from dataclasses import dataclass

import aiohttp, segno
from aiohttp import web

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent  # the text that runs, whole, also once a landing leads the folder of the kit to another one
sys.path.insert(0, str(HERE))
import sound, terms
from ears import QUIET, Ears
from pace import Pace
from room import Room
from turn import Turn
from who import NOBODY, Who

MARIE, INWORLD = "mistralai/voxtral-mini-tts-3-1", "inworld/inworld-tts-2-flash"
# The page shows these, by name, and so do the setting `voice` in kit.toml and the rules in agent.py, which `try.py sounds` holds equal.
VOICES = {
  "Marie": (MARIE, "fr_marie_neutral"), "Marie, happy": (MARIE, "fr_marie_happy"), "Marie, curious": (MARIE, "fr_marie_curious"),
  "Hélène": (INWORLD, "Hélène"), "Camille": (INWORLD, "Camille"), "Chloé": (INWORLD, "Chloe"), "Céleste": (INWORLD, "Celeste"),
}
# His turn ends after this quiet, in seconds: when his voice says that he finished, when nothing says so, and when he stopped in the middle of a phrase.
# Of 35 pieces that turn.py was sure of, he went on after 17: after 14 of them within 1.4 s, so none goes at once. Of 33 that it found likely he went on
# after 22, and after 20 of them within 2.2 s. heard.jsonl holds what it found for each piece, as turn, and the quiet from the end of the
# piece before, which is QUIET after his last word, as after.
SURE, SHORT, LONG = 1.4, 2.2, 3.5
FINISHED, UNFINISHED = 0.97, 0.5
OPEN = set("euh hum et mais que qui de du des le la les un une donc alors pour si ou parce a en dans avec je tu il elle on ce cette mon ma mes "
  "um uh and but the an to of so because or if with my".split())
# What he says beside a voice that goes on, as one nods. It ends no answer, but in its first and its last second, or once it asked something, where it is one.
NODS = set("oui ouais ok okay d accord voila mm mmh mhm ah bon tres bien super parfait exact exactement yes yeah yep right sure good".split())
NOISES = "euh", "hum", "hmm", "mm", "mmm", "ah", "eh", "oh", "uh", "um", "heu", "hm"
FIRST_PULSE, PULSE = 2, 4  # the seconds from his words to the first soft sound of work, then from one to the next
AWAY = 60  # the seconds without a phone after which a call is over, since one that changes its network is there again soon
BEAT, GONE = 3, 12  # each side says that it is there once in so many seconds, and a phone that said nothing for so long is gone
STILL = 15  # how long nobody has spoken before he is told of an answer that is late
CALM = 1  # how long the voice waits once a phone is there again, since what he says at that moment comes only now
LAST = 30  # so few letters at the end of an answer are not said again, and are no news to the agent
SLOWEST, FASTEST = 0.6, 2  # the bounds of the pace, past which nobody can follow the words
REST = 20  # a new text of this kit waits in a call until nobody has spoken for so long
OLD = 3600  # the seconds for which an answer to words that he typed is still read to him when he calls. An older one only shows
STUCK = 6  # how long the session may give no proof of its work before the page says so
# The page keeps these in the voice of the talk, and says them when no voice can come from here.
PHRASES = {
  "lost": "Je n'ai plus de réseau. Continue, je garde ce que tu dis.",
  "down": "Ton Mac ne répond pas. Continue, je garde ce que tu dis.",
  "back": "C'est bon, la connexion est revenue.",
}
PRICED, UNPRICED = 20, 600  # OpenRouter tells the price of an answer read aloud some seconds after its sound: how often it is asked, and when it counts as never told
SOUND, EVENT, BEHIND = 0, 1, 2  # the kinds of a message. BEHIND is a sound after which the phone has more to send at once
AGAIN = aiohttp.ClientError, OSError, TimeoutError, ValueError, KeyError  # what a later try can cure


def plain(text):
  """The words of a text alone, to compare what was heard with what was said."""
  bare = unicodedata.normalize("NFD", text.lower())
  return re.findall(r"[a-z0-9]+", "".join(one for one in bare if not unicodedata.combining(one)))


def words(text):
  return [one for one in plain(text) if one not in NOISES]


def spoken(text):
  """A text as it is read aloud: with no mark of Markdown and no address."""
  text = re.sub(r"https?://\S+", "", re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", text))
  return re.sub(r"[`*_#>|]+", " ", text).strip()


def rest(text, left):
  """What he still has to hear of a text of which the last letters are left: from the beginning of that phrase, and nothing when only its last words are."""
  if left >= len(text):
    return text
  if left < LAST:
    return ""
  at = len(text) - left
  phrases = [one.end() for one in re.finditer(r"[.!?…,;:]\s+", text[:at + 1])]
  return text[phrases[-1] if phrases and at - phrases[-1] < 90 else text.rfind(" ", 0, max(at - 30, 0)) + 1:]


def code(url):
  """An address for the camera of a phone, as text. The light parts are drawn, so it reads right on a dark screen, and a camera takes the other way too."""
  rows = [[not dark for dark in row] for row in segno.make(url, error="l").matrix_iter(border=2)]
  rows += [[True] * len(rows[0])] * (len(rows) % 2)
  return "\n".join("".join(" ▄▀█"[2 * high + low] for high, low in zip(*pair)) for pair in zip(rows[::2], rows[1::2]))


class Store:
  """What must outlive this process, in one file: his sound that no message holds yet, his messages that the log lacks, and some single values."""

  def __init__(self, folder):
    folder.mkdir(mode=0o700, exist_ok=True)
    self.db = sqlite3.connect(folder / "kept.db", isolation_level=None)
    self.db.executescript("""pragma journal_mode = wal; create table if not exists sound(n integer primary key autoincrement, kind, data);
      create table if not exists box(n integer primary key autoincrement, key, about, text); create table if not exists one(name primary key, value);""")

  def __getitem__(self, name):
    got = self.db.execute("select value from one where name = ?", [name]).fetchone()
    return got and json.loads(got[0])

  def __setitem__(self, name, value):
    self.db.execute("insert or replace into one values(?, ?)", [name, json.dumps(value)])

  @contextlib.contextmanager
  def whole(self):
    """All of it stands, or none."""
    self.db.execute("begin immediate")
    try:
      yield
    except BaseException:
      self.db.execute("rollback")
      raise
    self.db.execute("commit")

  def add(self, client, number, kind, data):
    with self.whole():
      self.db.execute("insert into sound(kind, data) values(?, ?)", [kind, data])
      self["got " + client] = number

  def sounds(self, after):
    return self.db.execute("select n, kind, data from sound where n > ? order by n limit 50", [after]).fetchall()

  def forget(self, upto):
    self.db.execute("delete from sound where n <= ?", [upto])

  def turn(self, upto, about, text):
    """The sound becomes a message, in one step, so no kill hears it twice."""
    with self.whole():
      self.forget(upto)
      self.db.execute("insert into box(key, about, text) values(?, ?, ?)", ["voice-" + secrets.token_hex(8), about, text])

  def box(self):
    return self.db.execute("select key, about, text from box order by n").fetchall()

  def sent(self, key):
    self.db.execute("delete from box where key = ?", [key])


class Phone:
  """The phone, across each loss of its connection: what goes to it stands here until it has it."""
  WINDOW = 36000  # the bytes on their way at most, so a slow network holds no old sound that a cut makes useless

  def __init__(self, heard):
    self.heard, self.epoch, self.socket, self.line, self.page, self.seen = heard, secrets.token_hex(4), None, None, None, 0  # line: the last that took the call, also while it says nothing
    self.out, self.last, self.sent, self.wake, self.far = deque(), 0, 0, asyncio.Event(), False

  @property
  def here(self):
    return self.socket is not None

  def put(self, kind, payload, told=()):
    self.last += 1
    self.out.append((self.last, kind, payload, told))
    self.wake.set()

  def tell(self, told=(), **event):
    """told are the entries of the log that he has heard once the phone has this."""
    self.put(EVENT, json.dumps(event).encode(), told)

  def hush(self):
    """Drop the sound that did not leave. The page drops what is on its way."""
    self.out = deque(one for one in self.out if one[1] == EVENT or one[0] <= self.sent)

  def anew(self):
    """A page that has nothing of what sounded comes: what it gets of an answer is told anew."""
    self.out = deque(one for one in self.out if one[1] == EVENT and not one[3])

  def has(self, number):
    while self.out and self.out[0][0] <= number:
      if told := self.out.popleft()[3]:
        self.heard(told)
    self.wake.set()

  def join(self, socket, page, epoch, got):
    if self.socket and not self.socket.closed:
      # Two windows would speak at once, so the last one that calls has the call.
      asyncio.ensure_future(self.socket.close(code=1000 if page == self.page else 4000))
    if epoch == self.epoch:
      self.has(got)
    self.sent = got if epoch == self.epoch else 0
    self.socket = self.line = socket
    self.page, self.seen = page, time.monotonic()
    self.wake.set()

  def leave(self, socket):
    if self.socket is socket:
      self.socket = None

  def comes(self, socket):
    """A phone that stood still for a while, and was taken for gone, speaks on over the same connection. Its page sees no loss, so it never calls again.
    What an older line gives late takes the call from nobody."""
    if not self.socket and socket is self.line:
      self.socket = socket
      self.wake.set()
      return True

  async def say(self, **state):
    """What stands only now, which needs no number."""
    if self.socket:
      with contextlib.suppress(ConnectionError, RuntimeError):
        await self.socket.send_json(state)

  async def pump(self):
    while True:
      await self.wake.wait()
      self.wake.clear()
      flying = sum(len(one[2]) for one in self.out if one[0] <= self.sent)
      for number, kind, payload, _ in [one for one in self.out if one[0] > self.sent]:
        if not self.socket or flying > self.WINDOW:
          break
        flying += len(payload)
        self.sent = number
        with contextlib.suppress(ConnectionError, RuntimeError):
          await self.socket.send_bytes(struct.pack("<IB", number, kind) + payload)

  async def beat(self):
    """A phone that changes its network can leave a dead socket open, so each side counts these."""
    while True:
      await self.say(is_="beat")
      await asyncio.sleep(BEAT)
      if self.socket and time.monotonic() - self.seen > GONE:
        self.leave(self.socket)


@dataclass
class Piece:
  """What he said between two quiets: its sound, then its words."""
  pcm: bytes
  upto: int  # the last sound of the store that holds a part of it
  about: dict  # its length and its levels
  echo: list  # the words that sounded as he began, of an answer that asked nothing
  amid: bool  # whether he began in the middle of an answer that asked nothing
  text: str | None = None


class Song:
  """The sound of one text on its way to the phone, in packets of 200 ms."""

  def __init__(self, phone, pace=1):
    self.phone, self.held, self.index, self.begun, self.rate, self.pace, self.paces = phone, b"", 0, False, 24000, pace, None

  def add(self, part, rate, last=False):
    """Send what makes whole packets, and give its seconds."""
    if self.pace != 1:
      self.paces = self.paces or Pace(self.pace, rate)
      part = self.paces(part, last)
    self.held += part
    # A rate above 24 kHz is halved, over a filter that takes out what the lower rate cannot hold.
    seconds, half = 0, 2 if rate > 24000 else 1
    size = rate // 5 // 2 * 4
    if not self.begun:
      self.rate = rate // half
      self.phone.tell(is_="item", rate=self.rate)
      self.begun = True
    while len(self.held) >= size or last and len(self.held) > 7 * half:
      pcm, self.held = array("h", self.held[:min(size, len(self.held)) & ~7]), self.held[size:]
      if half == 2:
        pcm = array("h", [(pcm[max(0, i - 1)] + 2 * pcm[i] + pcm[min(len(pcm) - 1, i + 1)]) // 4 for i in range(0, len(pcm), 2)])
      seconds += len(pcm) * half / rate
      packet, self.index = sound.pack(pcm, self.index)
      self.phone.put(SOUND, packet)
    return seconds


class Tape:
  """Keeps a sound for later, in the place of the phone."""

  def __init__(self):
    self.rate, self.packets = 24000, []

  def tell(self, is_, rate):
    self.rate = rate

  def put(self, _, packet):
    self.packets.append(base64.b64encode(packet).decode())


def secret(place):
  """The secret that a setting names. A failure names the place and never the secret."""
  found = os.environ.get(place.get("env", ""), "")
  if "env" not in place:
    keychain = ["security", "find-generic-password", "-w", "-s", place.get("keychain", "")]
    found = subprocess.run(["cat", os.path.expanduser(place["file"])] if "file" in place else keychain, capture_output=True, text=True).stdout
  if not found.strip():
    raise ValueError(f"no key of OpenRouter in {json.dumps(place)}: /config kits.openai.services says where it stands, in the service openrouter")
  return found.strip()


class Speech:
  """The two models of OpenRouter: one writes down what he says, the other one reads aloud."""

  def __init__(self, room, folder, store, tell):
    self.room, self.folder, self.store, self.tell, self.taping = room, folder, store, tell, asyncio.Lock()
    self.client = aiohttp.ClientSession()  # its lines stay open, so no sentence waits for a new one

  def service(self):
    """The address of OpenRouter, and what names him there."""
    config = self.room.config
    own = next((one for one in config.get("kits.openai.services") or [] if one.get("name") == "openrouter"), {})
    url = config.get("kits.voice.url") or own.get("url") or "https://openrouter.ai/api/v1"
    return url.rstrip("/"), {"Authorization": "Bearer " + secret(own.get("key") or {"env": "OPENROUTER_API_KEY"})}

  def post(self, path, body, **late):
    """Ask a model of speech, and only at a service that says it collects nothing: what he says and what is read to him can be private."""
    url, head = self.service()
    return self.client.post(url + path, json={**body, "provider": {"data_collection": "deny"}}, headers=head, timeout=aiohttp.ClientTimeout(sock_connect=10, **late))

  def paid(self, model, usd, at=None):
    """One line for each request that was paid, which /spending adds up. No price is null. A fault of this write stops no word."""
    path = self.room.session.parents[1] / "state/paid/voice.jsonl"
    with contextlib.suppress(OSError):
      path.parent.mkdir(parents=True, exist_ok=True)
      file = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
      try:
        os.write(file, (json.dumps({"at": at or time.time(), "model": model, "usd": usd if isinstance(usd, (int, float)) else None}) + "\n").encode())
      finally:
        os.close(file)

  async def prices(self):
    """Ask for the price of each answer that was read aloud. What waits for one stands in the store, so the next server asks on."""
    while True:
      await asyncio.sleep(PRICED)
      for id, (at, model) in (self.store["prices"] or {}).items():
        usd = None
        with contextlib.suppress(*AGAIN, TypeError):
          url, head = self.service()
          async with self.client.get(url + "/generation", params={"id": id}, headers=head, timeout=aiohttp.ClientTimeout(total=20)) as got:
            usd = (await got.json())["data"]["total_cost"] if got.status == 200 else None
        if usd is None and time.time() - at < UNPRICED:
          continue
        self.paid(model, usd, at)
        self.store["prices"] = {one: said for one, said in self.store["prices"].items() if one != id}

  async def surely(self, work, what):
    """Do it until it works, more and more rarely, and say so when it does not work at once."""
    failed = 0
    while True:
      try:
        return await work()
      except AGAIN as no:
        failed += 1
        print(f"{what}: {type(no).__name__} {no}", file=sys.stderr, flush=True)
        if failed == 2:
          self.tell(is_="error", text=f"{what}. It tries again: {no}")
        await asyncio.sleep(min(2 ** failed, 60))

  async def words(self, piece, talk):
    """The words of a piece, with the names of his work and the end of the talk as its context."""
    rules, names = await asyncio.to_thread(self.names, talk)
    before = "\n\n".join(text for _, text in talk)[-1500:]
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
      file.setparams((1, 2, 16000, 0, "NONE", None))
      file.writeframes(piece.pcm)
    body = {"model": self.room.config["kits.voice.hearing"], "input_audio": {"data": base64.b64encode(out.getvalue()).decode(), "format": "wav"}, **({"prompt": before} if before else {})}

    async def ask():
      nonlocal names
      while True:
        async with self.post("/audio/transcriptions", {**body, **({"keyterms": names} if names else {})}, total=90) as got:
          if got.status == 200:
            told = await got.json()
            self.paid(body["model"], (told.get("usage") or {}).get("cost"))
            return told["text"]
          why = f"{got.status} {(await got.text())[:200]}"
          if got.status != 400:
            raise aiohttp.ClientError(why)
          if not names:
            # It refuses this sound for good, and what he says next must not wait behind it.
            self.tell(is_="error", text=f"A piece of what you said could not be written down: {why}")
            return ""
          # It can refuse a glossary by its size, or by the length of a term.
          names = [one for one in names if len(one) <= 30][:100] if len(names) > 100 else []

    text = await self.surely(ask, "What you say is kept, but not written down now")
    # The model writes a sound that is no word in brackets, as (laughter).
    return terms.respell(re.sub(r"\([^)]*\)|\[[^]]*\]", " ", text).strip(), rules, [])

  def names(self, talk):
    """A term that he said can be an error of hearing, which would teach itself, so only what the agent wrote gives terms."""
    rules = terms.glossaries(self.folder)
    return rules, terms.terms([[True, text] for who, text in talk if who == "furb"], rules, [], terms.files(self.folder))

  async def read(self, text, name, song, sings=lambda seconds: None):
    """Read a text aloud into a song. What a fault cut is read again from its start."""
    model, voice = VOICES[name]

    async def ask():
      async with self.post("/audio/speech", {"model": model, "voice": voice, "input": text, "response_format": "pcm"}, sock_read=20) as got:
        if got.status != 200:
          raise aiohttp.ClientError(f"{got.status} {(await got.text())[:200]}")
        if id := got.headers.get("X-Generation-Id"):
          self.store["prices"] = {**(self.store["prices"] or {}), id: [time.time(), model]}
        else:
          self.paid(model, None)
        rate = int((re.search(r"rate=(\d+)", got.headers.get("Content-Type", "")) or [0, 24000])[1])
        async for part in got.content.iter_any():
          sings(song.add(part, rate))
        sings(song.add(b"", rate, True))

    if text:
      await self.surely(ask, "The voice cannot speak now")

  async def phrases(self, name):
    """The sentences that the page keeps in a voice. They are paid once."""
    kept = "phrases " + json.dumps([VOICES[name], PHRASES])
    async with self.taping:
      if not self.store[kept]:
        held = {}
        for phrase, text in PHRASES.items():
          tape = Tape()
          await self.read(text, name, Song(tape))
          held[phrase] = {"rate": tape.rate, "packets": tape.packets}
        self.store[kept] = held
    return self.store[kept]


def home(session):
  """Where the page keeps what it holds. The dot keeps it out of the folder of an agent, which goes with that agent. What an older version left there moves along."""
  old, new = session / "voice", session / ".voice"
  new.mkdir(mode=0o700, exist_ok=True)
  if not (new / "kept.db").exists():
    for name in "heard.jsonl", "kept.db-wal", "kept.db":  # the file itself last, so a kill between two moves the rest at the next start
      if (old / name).exists():
        (old / name).rename(new / name)
  return new


class Talk:
  """The talk: his sound becomes messages, and what the agent says becomes sound. Each part goes on by itself."""

  def __init__(self, session, folder, furb, agent):
    self.kept = home(session)
    self.store = Store(self.kept)
    self.room, self.phone = Room(session, folder, furb, agent, self.store, self.says), Phone(self.heard)
    self.speech = Speech(self.room, folder, self.store, self.phone.tell)
    self.talk = deque(self.store["talk"] or [], 40)  # the last things that were said, as [who, text]
    self.wake, self.ready, self.pieces, self.waits = asyncio.Event(), asyncio.Event(), [], asyncio.Queue()
    self.ears, self.fed, self.fed_at, self.behind, self.ended, self.began, self.amid = Ears(), 0, 0, False, 0, set(), False
    self.queue, self.mouth, self.owed, self.missed = deque(), None, {}, []  # owed is what he did not hear yet, by its entry
    self.typed = {}  # when each answer came that waits for a call, though he did not speak
    self.stopped, self.calm = "", 0  # the rest of what he spoke over, and until when a phone that is just there again may still bring his words
    self.aloud, self.until, self.due = [], 0, 0  # the words that sound now and until when, and when the next sound of work may come
    self.first, self.aside = 0, set()  # when what sounds now began, and what came of something else than his last words
    self.sounds, self.sung, self.broke = None, 0, 0  # the entry that sounds now, its seconds that left, and when he last began to speak
    self.who = None  # the model of who.py, once it is there
    self.after, self.hurry = 0, False  # the quiet before what he says now, and whether he told by a tap that he is done

  @property
  def voice(self):
    name = self.room.config.get("kits.voice.voice")
    return name if name in VOICES else next(iter(VOICES))

  def said(self, who, text):
    self.talk.append([who, text[:1500]])
    self.store["talk"] = [*self.talk]

  # His words.

  @property
  def hears_him(self):
    """Whether he speaks, or said what is not written down yet."""
    return self.ears.speaks or any(one.text is None for one in self.pieces)

  async def tunes(self):
    """The models that hear the end of a turn, and whose voice it is, come from the network once. Until they are there, the quiet and his words
    alone tell the end, and each voice is his."""
    while not self.ears.turn or not self.who:
      try:
        self.ears.turn = self.ears.turn or await asyncio.to_thread(Turn)
        self.who = await asyncio.to_thread(Who)
        self.store["mine"] = self.store["mine"] or NOBODY
      except Exception as why:  # whatever keeps them away must not stop the talk
        print(f"a model that hears his voice is not there: {type(why).__name__} {why}", file=sys.stderr, flush=True)
        await asyncio.sleep(60)

  async def hear(self):
    while True:
      self.wake.clear()
      while new := self.store.sounds(self.fed):
        for self.fed, kind, data in new:
          self.behind, self.fed_at = kind == BEHIND, time.monotonic()
          self.listen(sound.unpack(data).tobytes())
          await asyncio.sleep(0)
      quiet, left = time.monotonic() - self.fed_at, 1
      if self.ears.speaks and quiet > 60:
        self.listen(bytes(32000))  # the phone died in the middle of a word. A shorter gap is the network, and the rest comes
      if self.pieces and not self.hears_him and (not self.behind or quiet > 3):
        left = 0 if self.hurry else self.ended + self.patience() - time.monotonic()
        if left <= 0:
          self.send()
          continue
      elif not self.pieces and self.ears.idle:
        self.store.forget(self.fed - 50)
      with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(self.wake.wait(), min(left, 1))

  def listen(self, pcm):
    for found in self.ears.hear(pcm):
      if found is True:
        self.broke = time.monotonic()
        self.after = self.broke - self.ended if self.ended else 0
        asks = "?" in self.owed.get(self.sounds, "?")
        self.began = self.aloud if not self.behind and not asks and self.broke < self.until else []
        self.amid = bool(self.began) and self.first + 1 < self.broke < self.until - 1
        if not self.behind:
          self.phone.tell(is_="hears")  # the voice only pauses: a noise lets it go on from there, and words of his end it
      else:
        self.ended = time.monotonic()
        self.pieces.append(Piece(found[0], self.fed, {**found[1], "after": round(self.after, 1)}, self.began, self.amid))
        self.waits.put_nowait(self.pieces[-1])
        self.phone.tell(is_="writes")

  def patience(self):
    """How long he may be quiet after a piece before it goes to the agent. A full stop tells nothing, since the model of speech closes each piece
    with one, but a piece that ends in the middle of a phrase does, and his voice tells the rest."""
    text, turn = self.pieces[-1].text, self.pieces[-1].about["turn"]
    if re.search(r"(\.\.\.|…|,)$", text) or (plain(text) or [""])[-1] in OPEN or turn is not None and turn < UNFINISHED:
      return LONG - QUIET
    return (SHORT if turn is None or turn <= FINISHED else SURE) - QUIET

  async def whose(self, piece):
    """Whether somebody beside him said it, as a child or a television."""
    if not self.who:
      return False
    piece.about["who"], other, self.store["mine"] = await asyncio.to_thread(self.who.beside, piece.pcm, piece.about["peak"], self.store["mine"])
    return other and not self.store["all"]

  async def write(self):
    """Write down each piece in its turn."""
    while True:
      piece, began = await self.waits.get(), time.monotonic()
      text, other = await asyncio.gather(self.speech.words(piece, [*self.talk, *[["person", one.text] for one in self.pieces if one.text]]), self.whose(piece))
      with open(self.kept / "heard.jsonl", "a") as file:  # read it first when he was heard wrong
        file.write(json.dumps({"at": time.time(), "said": text, **piece.about, "took": round(time.monotonic() - began, 2), "aloud": bool(piece.echo)}, ensure_ascii=False) + "\n")
      noise, other = self.noise(text, piece), other or self.echoes(text, piece)
      if noise or other:
        self.pieces.remove(piece)
        if not noise:
          self.phone.tell(is_="beside", text=text)
        if not self.hears_him:
          self.phone.tell(is_="goes")
          self.until += (time.monotonic() - self.broke) * (self.until > self.broke)
      else:
        piece.text = text
        self.hush()  # it tells the page
        self.phone.tell(is_="words", text=text)
        if self.hears_him:
          self.phone.tell(is_="hears")
      self.ready.set()
      self.wake.set()

  def noise(self, text, piece):
    """A sound with no word, or a nod in the middle of an answer."""
    said = words(text)
    return not said or piece.amid and len(self.pieces) == 1 and NODS.issuperset(said)

  def echoes(self, text, piece):
    """Whether it is the voice itself, which a microphone hears where nothing takes it out: most of it is one run of what sounded as he began. One or
    two words can be his answer, as "oui", and words that he takes from an answer stand in another order. The page says its own sentences with no
    word to this server."""
    said = words(text)
    run = difflib.SequenceMatcher(None, said, piece.echo, autojunk=False).find_longest_match(0, len(said), 0, len(piece.echo)).size
    return run > 2 and run > 0.7 * len(said) or said in map(words, PHRASES.values())

  def send(self):
    """Give the agent what he said, as one message, with what he did not hear since he spoke on."""
    self.hurry = False
    text, upto, self.pieces = " ".join(one.text for one in self.pieces), self.pieces[-1].upto, []
    stopped, self.stopped, missed, self.missed = self.stopped, "", " ".join(one[:300] for one in self.missed), []
    news = self.room.news()
    self.store.turn(upto, "voice" + f', he cut you before: "{stopped[:300]}"' * bool(stopped) + f', he never heard: "{missed}"' * bool(missed) + f", and he has not heard what the others told since:\n{news}\n" * bool(news), text)
    if news:
      self.store["news"] = []
    self.said("person", text)
    self.room.flush()
    self.due = time.monotonic() + FIRST_PULSE
    self.phone.tell(is_="waits" if self.room.ill else "sent", text=text)
    self.ready.set()

  def back(self):
    """He is there again, so he hears what became of his things meanwhile, with no question of his."""
    old = [n for n in self.queue if time.time() - self.typed.get(n, time.time()) > OLD]
    self.queue = deque(n for n in self.queue if n not in old)
    self.heard(old)
    if news := self.room.news():
      self.store.turn(0, "news", news)
      self.store["news"] = []
      self.room.flush()

  # What he hears.

  def says(self, n, text, aside=False, at=0):
    """The agent said something. What answers words that he typed, or that came for him by another way, waits for his next call too. Of what an earlier server
    began to read he hears the rest alone. aside says that it came of something else than his last words, so their answer goes first."""
    begun, left = self.store["left"] or (0, 0)
    more = rest(text, left) if begun == n else text
    typed = not (self.store["spoken"] or self.phone.here)
    if more.strip() and n not in self.owed and not (typed and time.time() - at > OLD):
      self.typed |= {n: at} if typed else {}
      self.owed[n] = more
      self.queue.append(n)
      if aside:
        self.aside.add(n)
      if begun != n:
        self.said("furb", text)
      self.phone.tell(is_="furb", n=n, text=text)
      self.ready.set()
    self.heard(())

  def anew(self):
    """A call begins on a page that has nothing of what sounded, as after an end of the call in the middle of an answer: what he did not hear is read again, and
    of the answer that broke off the rest."""
    begun, left = self.store["left"] or (0, 0)
    if self.mouth:
      self.mouth.cancel()
    if begun == self.sounds in self.owed:
      self.owed[begun] = rest(self.owed[begun], left)
    self.phone.anew()
    self.sounds, self.sung, self.until = None, 0, 0
    self.heard([n for n, text in self.owed.items() if not text.strip()])
    self.queue = deque(self.owed)
    for n, text in self.owed.items():
      self.phone.tell(is_="furb", n=n, text=text)

  def left(self, at):
    """How many letters of what sounds now he had not heard at a moment, by the clock."""
    text = self.owed.get(self.sounds, "")
    whole = max(self.sung, len(text) / 18, 0.1)  # its seconds, by its letters when a part of it has no sound yet
    return round(len(text) * min(max((whole - self.sung + max(self.until - at, 0)) / whole, 0), 1))

  async def marks(self):
    """Keep how far he heard, so a server that begins now goes on from there: one that did not know it said the same thing again from its start."""
    while True:
      await asyncio.sleep(0.5)
      if self.mouth and self.sung and self.phone.here and (now := [self.sounds, self.left(self.phone.seen)]) != self.store["left"]:  # what sounded since its last word nobody knows
        self.store["left"] = now

  def plays(self, left):
    """The phone says how many seconds of what it has still wait to sound. Those on their way come behind them. While he speaks the voice stands."""
    if self.mouth and self.sung:
      coming = sum((len(payload) - 4) * 2 / self.rate for _, kind, payload, _ in self.phone.out if kind == SOUND)
      self.until = (self.broke if self.hears_him else time.monotonic()) + left + coming

  def taps(self, event):
    """What he did on the page: another voice, an end of the answer that sounds, a word that he is done, whether each voice counts, or that he
    himself said what was taken for somebody beside him."""
    if event.get("voice") in VOICES:
      self.room.sets("kits.voice.voice", event["voice"])
    if event.get("stop") and (self.mouth or self.queue):
      self.broke = time.monotonic()
      self.hush()
      if not self.hears_him:
        self.phone.tell(is_="goes")
    if "all" in event:
      self.store["all"] = event["all"]
    if event.get("mine"):
      self.store["mine"] = NOBODY  # his voice is learned anew
      self.pieces.insert(0, Piece(b"", 0, {"turn": 1}, [], False, event["mine"][:4000]))
      self.hurry = not self.hears_him
      self.wake.set()
    if event.get("done"):
      self.hurry = bool(self.pieces or self.ears.speaks)
      self.wake.set()

  def heard(self, told):
    """He heard these entries. Each start reads the log from the first one that he did not."""
    for n in told:
      self.owed.pop(n, None)
    self.store["told"] = min(self.owed) - 1 if self.owed else self.room.rows.get(self.room.agent, 0)

  def hush(self):
    """He speaks over the voice: it stops at once, and the agent learns what he cut, and what waited behind it. The page shows it all."""
    n, left = self.sounds, 0
    if self.mouth:
      self.mouth.cancel()
      text, left = self.owed.get(self.sounds, ""), self.left(self.broke)
      if left < len(text):
        self.stopped = text[len(text) - left:].partition(" ")[2] if left > LAST else ""
        self.owed.pop(self.sounds)
    else:
      self.owed.pop(self.sounds, None)  # it was read to its end, and the phone has only not said so yet
    self.phone.hush()
    self.phone.tell(is_="cut", n=n, left=left)
    self.until = 0
    self.missed += self.owed.values()
    self.queue.clear()
    self.heard([*self.owed])

  async def speak(self):
    while True:
      self.ready.clear()
      if self.ears.speaks or self.pieces or not self.queue or not self.phone.here:
        await self.ready.wait()
        continue
      if time.monotonic() < self.calm or self.store.sounds(self.fed):  # he can be in the middle of a sentence that is not here yet
        await asyncio.sleep(0.2)
        self.ready.set()
        continue
      n = min(self.queue, key=lambda n: n in self.aside)
      if n in self.aside and self.room.answering():
        await asyncio.sleep(0.2)
        self.ready.set()
        continue
      self.queue.remove(n)
      self.sounds, self.sung = n, 0
      text = spoken(self.owed[n])
      self.aloud = words(text)
      self.mouth = asyncio.ensure_future(self.utter(text))
      await asyncio.wait([self.mouth])
      if not self.mouth.cancelled():
        self.mouth.result()
      self.mouth = None
      self.phone.tell([n] if n not in self.queue else (), is_="rests")  # a new call reads it again

  async def utter(self, text):
    """Read a text aloud, up to when he heard its end: the phone has the sound long before that."""
    song = Song(self.phone, min(max(self.room.config.get("kits.voice.pace") or 1, SLOWEST), FASTEST))

    def sings(seconds):
      self.rate = song.rate
      self.sings(seconds)

    await self.speech.read(text, self.voice, song, sings)
    while (left := self.until - time.monotonic()) > 0:
      await asyncio.sleep(left)

  def sings(self, seconds):
    if not self.sung:
      self.first = time.monotonic()
    self.until = max(self.until, time.monotonic()) + seconds
    self.sung += seconds

  # What the page shows and sounds.

  async def shows(self):
    while True:
      await self.room.changed.wait()
      self.room.changed.clear()
      room = self.room
      if self.phone.here:
        room.passes()
      why = next(iter(room.why.values()), None)
      await self.phone.say(is_="life", down=room.ill, works=room.works, owes=room.asked and room.works, waits=len(self.store.box()), why=why, voice=self.voice)

  async def late(self):
    """He need not ask whether his question went out: a small sound says that its answer is late and known, never into other talk. No model is asked for it."""
    while True:
      await asyncio.sleep(1)
      if self.phone.here or time.monotonic() - self.phone.seen > AWAY:
        self.room.calls(self.phone.here)
      talks = self.hears_him or self.pieces or self.queue or self.mouth
      if self.phone.here and not talks and time.monotonic() - max(self.until, self.ended, self.broke) > STILL:
        if self.room.late():
          await self.phone.say(is_="late")

  async def pulse(self):
    """While the session works for him, tell the page so each few seconds, and only when the session just answered. The page has no other reason to
    sound, so a quiet page means that something stopped, and the small sound says so."""
    since = told = None  # when the session was first asked and gave no answer, and whether the page said so
    while True:
      await asyncio.sleep(0.25)
      now, box = time.monotonic(), self.store.box()
      if not (self.room.works or box) or not self.phone.here:
        since = told = None
      elif now >= self.due:
        if await self.room.proves() and not self.room.ill and not box:
          since = told = None
          if self.room.works:
            self.due = now + PULSE
            await self.phone.say(is_="works", owes=self.room.asked)
        else:
          self.room.flush()  # one that was refused, as by an agent that could not go on, is said again
          since, self.due = since or now, time.monotonic() + 1
          if not told and self.due - since > STUCK:
            told = True
            await self.phone.say(is_="stuck")


class Site:
  """The page, on this machine, and by Tailscale to the phones of the one whose machine this is."""

  def __init__(self, talk):
    self.talk, self.name, self.owner = talk, "", ""
    self.port = int(talk.room.config["kits.voice.port"])
    self.holds = talk.kept / "served"  # this server outlives the folder of its build, which goes some landings later
    self.holds.mkdir(exist_ok=True)
    for name in "page.html", "worker.js", "typing.m4a":
      shutil.copy2(HERE / name, self.holds)

  def tell(self, text):
    """Say where the page stands, or what keeps it away: /voice reads this."""
    (self.talk.kept / "open").write_text(text)
    print(text.partition("\n")[0], flush=True)

  async def serve(self):
    app = web.Application(middlewares=[self.guard])
    app.router.add_get("/", self.page)
    app.router.add_get("/live", self.live)
    app.router.add_get("/worker.js", lambda _: self.file("worker.js"))
    app.router.add_get("/typing.m4a", lambda _: self.file("typing.m4a"))
    app.router.add_get("/phrases/{name}", self.phrases)
    app.router.add_post("/answer/{agent}/{name}", self.answer)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    while True:
      try:
        await web.TCPSite(runner, "127.0.0.1", self.port, shutdown_timeout=0.5).start()
        break
      except OSError:
        self.tell(f"The voice waits: another program has the port {self.port}. /config kits.voice.port takes another one.")
        await asyncio.sleep(5)
    await self.reach()

  async def frees(self):
    """End what serves this port for this page. `tailscale` is a shell around the real program on a Mac, so a signal to the one that began here
    ends the shell alone, and one that a killed server left holds the port too."""
    for _ in range(50):
      if await (await asyncio.create_subprocess_exec("pkill", "-f", f"serve --https={self.port} http://127.0.0.1:{self.port}")).wait():
        break
      await asyncio.sleep(0.1)

  async def reach(self):
    """Tailscale serves the page as long as its program runs, so nothing of it stays when this server ends."""
    local = f"http://127.0.0.1:{self.port}"
    program = shutil.which("tailscale") or shutil.which("/Applications/Tailscale.app/Contents/MacOS/Tailscale")
    while True:
      why = "install Tailscale on it and on your phone"
      if program:
        asked = await asyncio.create_subprocess_exec(program, "status", "--json", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = (await asked.communicate())[0].decode(errors="replace")
        why = "Tailscale says: " + out.strip()[-300:]
        with contextlib.suppress(ValueError, KeyError):
          state = json.loads(out)
          own = state["Self"]
          self.name, self.owner = own["DNSName"].rstrip("."), state["User"][str(own["UserID"])]["LoginName"]
          await self.frees()
          serving = await asyncio.create_subprocess_exec(program, "serve", f"--https={self.port}", local, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
          url = f"https://{self.name}:{self.port}"
          self.tell(f"Open {url} on your phone, signed in to Tailscale as {self.owner}. On this machine: {local}\n\n{code(url)}")
          why = "Tailscale says: " + (await serving.communicate())[0].decode(errors="replace").strip()[-300:]
      self.tell(f"The page stands on this machine alone, at {local}. To reach it from your phone, {why}" if not self.name else f"{why}\nIt is asked again.")
      await asyncio.sleep(10)

  @web.middleware
  async def guard(self, request, handler):
    """Who opens the page speaks as the person of this machine. So another login of the network, or a page of another site, may not."""
    head = request.headers
    host, login = head.get("X-Forwarded-Host", request.host), head.get("Tailscale-User-Login")
    if host.partition(":")[0] not in ("127.0.0.1", "localhost", self.name) or head.get("Origin", "//" + host).partition("//")[2] != host:
      raise web.HTTPForbidden(text="Only the page of this server may talk here.")
    if ("X-Forwarded-For" in head or login) and (not login or login != self.owner):
      raise web.HTTPForbidden(text=f"This is the voice of {self.owner}, and you are {login or 'nobody that Tailscale names'}.")
    return await handler(request)

  async def file(self, name):
    return web.FileResponse(self.holds / name, headers={"Cache-Control": "no-cache"})

  def version(self):
    return str((self.holds / "page.html").stat().st_mtime_ns)

  async def page(self, _):
    names = "".join(f"<option{' selected' * (one == self.talk.voice)}>{one}</option>" for one in VOICES)
    text = (self.holds / "page.html").read_text().replace("{{version}}", self.version()).replace("{{voices}}", names).replace("{{only}}", "" if self.talk.store["all"] else "checked")
    return web.Response(text=text, content_type="text/html", headers={"Cache-Control": "no-store"})

  async def phrases(self, request):
    if request.match_info["name"] not in VOICES:
      raise web.HTTPNotFound
    return web.json_response(await self.talk.speech.phrases(request.match_info["name"]))

  async def answer(self, request):
    about = request.match_info
    return web.Response(text=await self.talk.room.answers(about["agent"], about["name"], await request.text()))

  async def live(self, request):
    """The line to a phone. Two clients speak it: page.html and the app.

    ?client names the phone for good and page this window of it. With call=1 it takes the call, and brings voice and the epoch and got of its last line. With no call
    it only hands in what waited on it.

    A packet, both ways, is a number (uint32, little endian), a kind (one byte) and its bytes. Kind 0 is sound, IMA ADPCM as sound.py packs it: 16 kHz from the
    phone, and the rate of the last `item` to it. Kind 1 is an event in JSON. Kind 2, from the phone alone, is sound with more of the same speech behind it.
    Each side keeps a packet until the other one says that it has it, sends it again on the next line, and passes over a number that it had. The numbers to the
    phone begin anew with each `epoch`, which is this server. Those of the phone never do.

    To the phone in text, true for this moment alone, by "is_":
      ready  epoch, version of the page, got (the last packet that is here), voices, all (each voice counts, and not his alone)
      life   down, works, owes (it works on what he asked), waits (messages that are not in the log yet), why, voice (its name)
      works  owes: an agent works right now, so its sound may play. late: an answer takes long. stuck: furb gives no sign. beat. renews: a new server follows
      and {"ack": n} with no "is_"
    To the phone as an event:
      hears  he speaks, so the voice pauses. goes: that was no word for it, so nothing holds the voice. writes: a piece is being written down
      words  text of a piece. sent, waits: text of his whole message, in the log or kept until furb is there. beside: text of somebody else, or of the voice itself
      furb   n, text of an answer, then item with the rate of the sound that follows, then rests at its end
      cut    n, left: he spoke over that answer, and did not hear so many letters at its end
      error  text
    From the phone in text: {"ack": n, "left": s}, the last packet that it has, and the seconds of the voice that still wait to sound there.
    From the phone as an event: voice (a name), stop (the answer ends), done (his turn is over), mine (the text of a `beside` that was he), all.
    The code 4000 closes a line whose call another window took."""
    socket = web.WebSocketResponse(max_msg_size=1 << 20)
    await socket.prepare(request)
    talk, given, client = self.talk, request.query, request.query["client"]
    phone, got = talk.phone, lambda: talk.store["got " + client] or 0  # asked anew at each packet: after a gap the old line can give late what a new one gave
    await socket.send_json({"is_": "ready", "epoch": phone.epoch, "version": self.version(), "got": got(), "voices": [*VOICES], "all": bool(talk.store["all"])})
    # With no call the page only sends what waited on the phone, and the answer stands in the log for the next call.
    far = "X-Forwarded-For" in request.headers  # it came through Tailscale, as a phone does
    if "call" in given and phone.here and phone.far and not far:
      await socket.close(code=4000)  # a program of this machine once ended a call in the middle of an answer
      return socket
    if "call" in given:
      phone.far = far
      if given["epoch"] != phone.epoch:
        talk.anew()
      phone.join(socket, given["page"], given["epoch"], int(given["got"]))
      talk.calm = time.monotonic() + CALM
      talk.back()
      talk.ready.set()
      talk.room.changed.set()
    with contextlib.suppress(ConnectionError):  # he can be gone before he gets an ack, and his page sends again what got none
      async for message in socket:
        if "call" in given and phone.comes(socket):
          talk.ready.set()
          talk.room.changed.set()
        if phone.socket is socket:
          phone.seen = time.monotonic()
        if message.type == aiohttp.WSMsgType.TEXT:
          said = json.loads(message.data)
          phone.has(said["ack"])
          if "left" in said and phone.socket is socket:
            talk.plays(said["left"])
        elif message.type == aiohttp.WSMsgType.BINARY:
          number, kind = struct.unpack_from("<IB", message.data)
          if number > got():
            if kind == EVENT:
              talk.store["got " + client] = number
              talk.taps(json.loads(message.data[5:]))
            else:
              talk.store.add(client, number, kind, message.data[5:])
              talk.wake.set()
          await socket.send_json({"ack": got()})
    phone.leave(socket)
    return socket


async def renews(site):
  """A new text of this kit runs once he has said what he says. The phone and the log go on where they stood.
  A landing changes no file here: it leads the link in the path of this program to another folder, so that path is followed anew each time."""
  def texts(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir() if path.suffix in (".py", ".html", ".js", ".m4a") and path.name not in ("agent.py", "check.py", "try.py", "fake_hearing.py")}
  old = texts(HERE)
  while True:
    await asyncio.sleep(1)
    try:
      new = texts(pathlib.Path(__file__).parent)
    except OSError:  # the link is on its way to the next folder
      continue
    talk = site.talk
    rests = not (talk.pieces or talk.ears.speaks) and (not talk.phone.here or not (talk.mouth or talk.queue) and time.monotonic() - max(talk.until, talk.ended, talk.broke) > REST)  # what waits for his next call is kept, and holds nothing back: once it did, the text of before ran until he called again
    if talk.room.config.get("kits.voice.port") != site.port or new != old and rests:
      old = new
      try:
        for name in new:
          if name.endswith(".py"):
            compile(new[name], name, "exec")
      except SyntaxError as why:
        print(f"the new text does not run: {why}", flush=True)
        continue
      await talk.phone.say(is_="renews")
      os.execv(sys.executable, [sys.executable, *sys.argv])


def takes():
  """What the text before this one had started stays the child of this process over the exec, and nothing here holds it. Its end is taken, or it stands dead in the list of processes as long as the server lives."""
  with contextlib.suppress(ChildProcessError):  # there is none
    while os.waitpid(-1, os.WNOHANG)[0]:
      pass
    for child in subprocess.run(["pgrep", "-P", str(os.getpid())], capture_output=True, text=True).stdout.split():
      threading.Thread(target=os.waitpid, args=(int(child), 0), daemon=True).start()


async def main():
  takes()
  session, folder, furb, agent = sys.argv[1:]
  talk = Talk(pathlib.Path(session), folder, furb, agent)
  async with asyncio.TaskGroup() as jobs:  # a fault of one ends all, and the agent starts this again
    jobs.create_task(talk.room.live())
    await talk.room.known.wait()
    site = Site(talk)
    for job in talk.marks(), talk.tunes(), talk.hear(), talk.write(), talk.speak(), talk.shows(), talk.pulse(), talk.late(), talk.phone.pump(), talk.phone.beat(), talk.speech.prices(), site.serve(), renews(site):
      jobs.create_task(job)


asyncio.run(main())
