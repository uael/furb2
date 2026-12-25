#!/usr/bin/env python3
"""try: a phone made of code talks with a real session through the server of this kit. Nothing is paid and no model is asked: `say` of macOS speaks for
the person, and stand-ins write down what he says, read aloud, answer in the place of the agents, and serve in the place of Tailscale.

  uv run kits/voice/try.py               each case, then each planted fault, which its case must see
  uv run kits/voice/try.py over lost     some cases by name, with no planted fault
  uv run kits/voice/try.py over+         a case with the faults that are planted for it: what to run after a change of either
  uv run kits/voice/try.py real          a talk in French with Sonnet as the voice and as the agent that works, by the accounts of tmp/furb-accounts:
                                         what the rules of agent.py make of a real model, and after how many seconds he hears it
  uv run kits/voice/try.py view          a talk in French with the same models: a question for its own view goes to nobody else, and an idea does. Then
                                         the same talk with a rule that says otherwise, which must fail
  uv run kits/voice/try.py page [folder] the page itself in real browsers that hear speech, with a model on this Mac that writes the words down:
                                         2 GB, and pictures in the folder
  uv run kits/voice/try.py app [folder]  the app on an iPhone of the simulator, which Xcode builds, with the same model, and pictures too

It leaves unproven what only the real services and a real phone show: how well he is understood, how the voice sounds, how fast both are, how an
iPhone gives and takes its microphone, and Tailscale itself."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["aiohttp", "playwright==1.65.0"]
# [tool.furb.voice]
# when = "after"
# on = "mac"
# builds = true
# split = 12
# [tool.furb.voice-page]
# when = "asked"
# builds = true
# args = ["page"]
# [tool.furb.voice-app]
# when = "asked"
# builds = true
# args = ["app"]
# [tool.furb.voice-real]
# when = "asked"
# builds = true
# args = ["real"]
# [tool.furb.voice-view]
# when = "asked"
# builds = true
# args = ["view"]
# ///
import array, asyncio, base64, contextlib, contextvars, functools, getpass, json, math, os, pathlib, re, shutil, signal, socket, sqlite3, struct, subprocess, sys, time, uuid, wave

import aiohttp
from aiohttp import web

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT / "xtask/check")]
import kills, sound
from kills import FURB, TMP

BASE = TMP / f"furb-voice/{os.getpid()}"
SECOND = array.array("h", [int(3000 * math.sin(i / 9)) for i in range(24000)]).tobytes()
STORY = " ".join(f"In month {n} the team added part {n} and tested it." for n in range(1, 12))
FRAME = 1600
APP = "dev.furb.voice"
KEPT = {"Je n'ai plus": 22050, "Ton Mac": 22100, "C'est bon, la": 22000}  # what the page keeps has a rate each, so its sound tells which one it is
SCRIPT = '''#!/usr/bin/env python3
"""The reply after n replies of an agent is part n of its file, and what follows the last part says nothing."""
import json, pathlib, sys, time
ask = json.loads(pathlib.Path("ask.json").read_text())
words = pathlib.Path(sys.argv[0]).resolve().with_name("words.json")
words = json.loads(words.read_text()).get(ask["agent"], [])
n = sum(name.startswith("reply") for name, _ in ask["history"])
said, past = words[n] if n < len(words) else "pass", " ".join(text for _, text in ask["history"])
if isinstance(said, dict):  # what it says once these words are in its past, and has not said yet: a reply beside another one counts the same
  said = next((then for heard, then in said.items() if heard in past and then[1] not in past), "pass")
if isinstance(said, list):  # a model that says nothing until the case makes this file
  while not pathlib.Path(sys.argv[0]).resolve().with_name(said[0]).exists(): time.sleep(0.05)
  said = said[1]
print(json.dumps({"text": said}), flush=True)
print(json.dumps({"done": {"used": 1000 + n}}), flush=True)
'''
TAILSCALE = '''#!/bin/bash
cd "$(dirname "$0")"
[ "$1" = status ] && echo '{"Self": {"DNSName": "mac.tail.ts.net.", "UserID": 7}, "User": {"7": {"LoginName": "ada@example.com"}}}' && exit
echo "$@" >> served
[ -s serving ] && kill -0 "$(cat serving)" 2> /dev/null && echo "listener already exists" && exit 1
bash -c 'echo $$ > serving; exec -a "$0" sleep 600' "$0 $*"  # as on a Mac: a shell around the program, so a signal to the shell leaves the program
'''


UV = '''#!/bin/sh
[ "$1 $2 $3" = "run -q --script" ] || exec %s "$@"
shift 3; exec %s "$@"
'''


def free():
  with socket.socket() as one:
    one.bind(("127.0.0.1", 0))
    return one.getsockname()[1]


def processes(folder, word=""):
  """The processes that name a folder and a word in their command. With no word also all that they started, which may name neither."""
  lines = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True).stdout.splitlines()
  rows = [(int(pid), int(parent), command) for pid, parent, command in (line.split(None, 2) for line in lines if len(line.split(None, 2)) == 3)]
  names = {pid: command for pid, _, command in rows}  # a child bears the words of its parent until it runs its own program, and is none yet
  found = {pid for pid, parent, command in rows if f"{folder}/" in command and word in command and names.get(parent) != command}
  while not word and (more := {pid for pid, parent, _ in rows if parent in found} - found):
    found |= more
  return found


def kill(folder, word=""):
  """End the processes of a folder, and give those that were there."""
  found = processes(folder, word)
  for pid in found:
    with contextlib.suppress(ProcessLookupError):
      os.kill(pid, signal.SIGKILL)
  return found


def remove(folder):
  """Delete a folder with each process that still works in it."""
  for _ in range(100):
    kill(folder)
    shutil.rmtree(folder, ignore_errors=True)
    if not folder.exists():
      return
    time.sleep(0.1)
  print(f"{folder} cannot be deleted", flush=True)


@functools.cache
def programs():
  """uv, and the Python that it makes for voice.py. It would make another one for each copy of that file, which takes a busy machine a minute."""
  uv = shutil.which("uv")
  subprocess.run([uv, "sync", "-q", "--script", HERE / "voice.py"], check=True)
  return uv, subprocess.run([uv, "python", "find", "--script", HERE / "voice.py"], check=True, capture_output=True, text=True).stdout.strip()


PLANTED = contextvars.ContextVar("planted", default=False)  # whether this play has a planted fault: what it takes away never comes, so nothing waits a minute for it


async def until(what, holds, most=60):
  end = time.monotonic() + (min(most, 20) if PLANTED.get() else most)
  while not (got := holds()):
    assert time.monotonic() < end, f"this never came: {what}"
    await asyncio.sleep(0.05)
  return got


def speech(text, who="Samantha", level=1):
  """Somebody says a text, as samples at 16 kHz with no quiet around it."""
  path = BASE / f"{uuid.uuid4()}.wav"
  subprocess.run(["say", "-v", who, "-o", path, "--file-format=WAVE", "--data-format=LEI16@16000", text], check=True)
  with wave.open(str(path)) as said:
    pcm = array.array("h", said.readframes(said.getnframes()))
  loud = [at for at, one in enumerate(pcm) if abs(one) > 300]
  return array.array("h", [int(one * level) for one in pcm[loud[0]:loud[-1]]]).tobytes()


def stays_private(asked):
  """Whether a request goes only to a service that says it collects nothing."""
  return asked.get("provider") == {"data_collection": "deny"}


class Services:
  """The two models of speech. The first one writes the next text of its list for each piece, or asks `model` for it."""

  def __init__(self, texts, model=None):
    self.texts, self.model, self.heard, self.read, self.priced, self.port = [*texts], model, [], [], [], free()

  async def start(self):
    app = web.Application(client_max_size=1 << 26)
    app.router.add_post("/audio/transcriptions", self.hears)
    app.router.add_post("/audio/speech", self.reads)
    app.router.add_get("/generation", self.costs)
    self.runner = web.AppRunner(app, access_log=None)
    await self.runner.setup()
    await web.TCPSite(self.runner, "127.0.0.1", self.port).start()

  async def hears(self, request):
    asked = await request.json()
    if request.headers.get("Authorization") != "Bearer fake" or len(asked.get("keyterms", [])) > 300 or not stays_private(asked):
      return web.json_response({"error": {"message": "a wrong request"}}, status=401)
    if self.model:
      async with aiohttp.ClientSession() as client, client.post(self.model, json=asked, headers={"Authorization": "Bearer fake"}) as got:
        text = (await got.json())["text"]
    else:
      text = self.texts.pop(0) if self.texts else "One more."
    pcm = array.array("h", base64.b64decode(asked.pop("input_audio")["data"])[44:])
    asked["seconds"], asked["edge"] = len(pcm) / 16000, sum(map(abs, pcm[-800:])) / 800
    self.heard.append({**asked, "text": text})
    return web.json_response({"text": text, "usage": {"cost": 0.0003}})

  async def reads(self, request):
    asked = await request.json()
    if not stays_private(asked):
      return web.json_response({"error": {"message": "it may be kept"}}, status=401)
    for start, rate in KEPT.items():
      if asked["input"].startswith(start):
        return web.Response(body=SECOND[:rate * 2], headers={"Content-Type": f"audio/pcm;rate={rate};channels=1", "X-Generation-Id": f"phrase {rate}"})
    self.read.append([asked["voice"], asked["input"]])
    return web.Response(body=SECOND * (30 if len(asked["input"]) > 300 else 1), headers={"Content-Type": "audio/pcm;rate=24000;channels=1", "X-Generation-Id": f"answer {len(self.read)}"})

  async def costs(self, request):
    """The price of what was read aloud stands there some time after the sound: at the second question, and for the second answer never."""
    id = request.query["id"]
    self.priced.append(id)
    if request.headers.get("Authorization") != "Bearer fake" or id == "answer 2" or self.priced.count(id) < 2:
      return web.json_response({"error": {"message": "not found"}}, status=404)
    return web.json_response({"data": {"id": id, "total_cost": 0.0002}})


class Yard:
  """A session of its own with the kit on, and all that stands around it."""

  def __init__(self, name, texts, voice, main=(), plants=(), model=None, real=False):
    self.base, self.port, self.services = BASE / name, free(), Services(texts, model)
    self.room, self.home, kit = self.base / "room", self.base / "h", self.base / "h/kits/voice"
    for path in self.room, self.base / "bin", self.home / "kits/scripted":
      path.mkdir(parents=True)
    shutil.copytree(BASE / "texts/kits/voice", self.base / "voice1")
    kit.symlink_to(self.base / "voice1")  # a session has its kits behind a link, which each landing leads to another folder
    subprocess.run(["git", "init", "-q", self.room], check=True)  # else a kit that keeps the files works on the repository above, which sounds of work
    for file, old, new in plants:
      (kit / file).write_text((kit / file).read_text().replace(old, new))
    shutil.copy(ROOT / "xtask/check/scripted/kit.toml", self.home / "kits/scripted")
    (self.home / "kits/scripted/words.json").write_text(json.dumps({"voice": voice, "main": main}))
    for path, text in (self.home / "kits/scripted/script.py", SCRIPT), (self.base / "bin/tailscale", TAILSCALE), (self.base / "bin/uv", UV % programs()):
      path.write_text(text)
      path.chmod(0o755)
    (self.home / "furb.toml").write_text(f'model = "scripted"\nkits.scripted.on = true\nkits.projects.names = false\nkits.choose.on = true\nkits.voice.on = true\nkits.voice.model = "scripted"\nkits.voice.port = {self.port}\n'
      f'kits.voice.url = "http://127.0.0.1:{self.services.port}"\nkits.openai.services = [{{ name = "openrouter", key = {{ env = "FAKE_KEY" }} }}]\n')
    if real:
      (self.home / "furb.toml").write_text((TMP / "furb-accounts/furb.toml").read_text() + f'\n[kits.voice]\non = true\nport = {self.port}\n'
        f'url = "http://127.0.0.1:{self.services.port}"\n[kits.openai]\nservices = [{{ name = "openrouter", key = {{ env = "FAKE_KEY" }} }}]\n')
    # The program stands in a build with its texts beside it, behind a link that a landing moves, as with the furb that a person starts.
    self.ready = self.base / "ready"
    self.builds("build", "crates", "kits")
    self.program = self.ready / "furb"
    self.env = {**{name: value for name, value in os.environ.items() if name != "FURB_ROOT"}, "FURB_HOME": str(self.home), "FAKE_KEY": "fake", "USER": "ada", "LOGNAME": "ada", "PATH": f"{self.base / 'bin'}:{os.environ['PATH']}"}

  async def __aenter__(self):
    await self.services.start()
    self.serve()
    try:
      self.session = (await until("a session", lambda: next(self.home.glob("sessions/*/socket"), None))).parent
      await until("the page", self.stands)
    except BaseException:
      await self.__aexit__()
      raise
    return self

  async def __aexit__(self, *_):
    await until("the end of its programs", lambda: not kill(self.base))  # one that is ended can have started another one just before
    await self.services.runner.cleanup()

  def serve(self):
    subprocess.Popen([self.program, "serve", self.room], env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

  def stands(self):
    with socket.socket() as one:
      return one.connect_ex(("127.0.0.1", self.port)) == 0

  async def ends(self):
    """Kill the server of the page, and wait until that one is gone. Another one can take its port within a second, so the port alone does not say it."""
    old = kill(self.base, "voice.py")
    await until("the end of the server", lambda: not old & processes(self.base, "voice.py"))

  def furb(self, *words):
    return subprocess.run([self.program, *words], cwd=self.room, env=self.env, capture_output=True, text=True, timeout=60).stdout

  def builds(self, name, *parts):
    """A build of furb with these texts beside it, to which the link leads from here on."""
    (build := self.base / name).mkdir()
    shutil.copy(FURB, build / "furb")
    for part in parts:
      (build / part).symlink_to(BASE / "texts" / part)
    self.ready.unlink(missing_ok=True)
    self.ready.symlink_to(build)

  def lands(self):
    """The link leads to another build from here on, whose texts are not there yet. On a Mac that program keeps the commands of the session, and none of them can ask it anything."""
    self.builds("next")

  def told(self, name="told"):
    """Up to which entry the server is done with the log, once it took something that the agent said. With "got <client>": the last packet of that phone that it has."""
    with contextlib.suppress(sqlite3.OperationalError), contextlib.closing(sqlite3.connect(f"file:{self.session / '.voice/kept.db'}?mode=ro", uri=True)) as db:
      return json.loads((db.execute("select value from one where name = ?", [name]).fetchone() or ["0"])[0])
    return 0  # a server that begins or ends at this moment makes the files beside it, and nobody else opens it then

  async def beside(self, name):
    """Another session of this person, in a folder of that name. No voice speaks there."""
    room, known = self.base / name, {*self.home.glob("sessions/*/socket")}
    (room / ".furb").mkdir(parents=True)
    (room / ".furb/furb.toml").write_text("kits.voice.on = false\n")
    subprocess.run(["git", "init", "-q", room], check=True)
    subprocess.Popen([self.program, "serve", room], env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return (await until("another session", lambda: {*self.home.glob("sessions/*/socket")} - known)).pop().parent

  def log(self, kind, cause=False, agent="voice", session=None):
    """The words of each entry of a kind of an agent: what it heard, or with cause what it did."""
    with contextlib.closing(sqlite3.connect(f"file:{(session or self.session) / agent / 'log'}?mode=ro", uri=True)) as db:
      rows = db.execute("select said from entry where kind = ? and (cause > 0) = ? and undone is null order by row", [kind, cause])
      return [json.loads(said)[1:] for said, in rows]

  def last(self, kind):
    """The newest entry of a kind of the voice."""
    with contextlib.closing(sqlite3.connect(f"file:{self.session / 'voice/log'}?mode=ro", uri=True)) as db:
      return db.execute("select max(row) from entry where kind = ?", [kind]).fetchone()[0]

  def times(self, which):
    """When the entries of the voice came that a condition of SQL picks."""
    with contextlib.closing(sqlite3.connect(f"file:{self.session / 'voice/log'}?mode=ro", uri=True)) as db:
      return [at for at, in db.execute(f"select at from entry where ({which}) and kind in ('ask', 'message') and undone is null order by row")]

  def waits(self):
    """For each thing that he said: its text, the seconds until a model was asked, and from there those until the voice spoke, or None where that never came."""
    with contextlib.closing(sqlite3.connect(f"file:{self.session / 'voice/log'}?mode=ro", uri=True)) as db:
      rows = db.execute("select at, kind, said from entry where kind in ('message', 'reply', 'say') and undone is null order by row").fetchall()
    found = []
    for at, kind, said in rows:
      if kind == "message" and json.loads(said)[3].startswith("voice"):
        found.append([json.loads(said)[4], at, None, None])
      elif found and kind == "reply" and found[-1][2] is None:
        found[-1][2] = at
      elif found and kind == "say" and found[-1][2] and found[-1][3] is None:
        found[-1][3] = at
    return [(text, asked and asked - at, spoke and spoke - asked) for text, at, asked, spoke in found]


class Phone:
  """The page in few words: it numbers what it sends, keeps it until the server has it, and goes on from there."""

  def __init__(self, yard):
    self.yard, self.client, self.queue, self.count, self.epoch, self.got = yard, uuid.uuid4().hex[:8], [], 0, "", 0
    self.events, self.states, self.seconds, self.socket, self.rate, self.still = [], [], 0, None, 24000, False
    self.left = None  # gives the seconds that still wait to sound, for a phone that says so
    self.sound = array.array("h")  # all that the voice said

  async def call(self):
    self.http = aiohttp.ClientSession()
    words = {"client": self.client, "page": "p", "call": "1", "epoch": self.epoch, "got": str(self.got)}
    self.socket = await self.http.ws_connect(f"http://127.0.0.1:{self.yard.port}/live", params=words)
    self.reads = asyncio.ensure_future(self.read())

  async def drop(self):
    if not self.socket:
      return
    self.reads.cancel()
    await self.socket.close()
    await self.http.close()
    self.socket = None

  async def cut(self):
    """The phone is gone while sound of it is on its way. The server stands still until then, so it always finds that sound and nobody to answer."""
    server = processes(self.yard.base, "voice.py")
    for pid in server:
      os.kill(pid, signal.SIGSTOP)
    await asyncio.sleep(0.5)  # what the server sent before is read by then: a socket that closes on unread bytes takes the sound along
    self.reads.cancel()
    for _ in range(10):
      await self.send(bytes(2 * FRAME))
    self.socket._writer.transport.abort()
    await self.http.close()
    self.socket = None
    await asyncio.sleep(0.2)
    for pid in server:
      os.kill(pid, signal.SIGCONT)

  async def read(self):
    async for message in self.socket:
      if message.type == aiohttp.WSMsgType.BINARY:
        number, kind = struct.unpack_from("<IB", message.data)
        if number > self.got:
          self.got = number
          if kind == 1:
            event = json.loads(message.data[5:])
            self.events.append((time.monotonic(), event))
            self.rate = event.get("rate", self.rate)
          else:
            self.sound += (pcm := sound.unpack(message.data[5:]))
            self.seconds += len(pcm) / self.rate
        await self.ack()
        continue
      state = message.json()
      self.states.append((time.monotonic(), state))
      if state.get("is_") == "beat":
        await self.ack()
      if state.get("is_") == "ready":
        if state["epoch"] != self.epoch:
          self.epoch, self.got = state["epoch"], 0
        self.queue = [one for one in self.queue if one[0] > state["got"]]
        for one in self.queue:
          await self.socket.send_bytes(one[1])
      if "ack" in state:
        self.queue = [one for one in self.queue if one[0] > state["ack"]]

  async def ack(self):
    if not self.still:
      await self.socket.send_json({"ack": self.got, **({"left": self.left()} if self.left else {})})

  async def acks(self):
    """As the page does while its voice sounds."""
    while True:
      await asyncio.sleep(0.5)
      await self.ack()

  async def tap(self, **event):
    await self.send(json.dumps(event).encode(), 1)

  async def send(self, data, kind=0):
    self.count += 1
    packet = struct.pack("<IB", self.count, kind) + (data if kind else sound.pack(array.array("h", data))[0])
    self.queue.append((self.count, packet))
    if self.socket:
      with contextlib.suppress(ConnectionError):
        await self.socket.send_bytes(packet)

  async def speak(self, pcm, quiet=3):
    """Send sound at the pace of a microphone, with some quiet after it."""
    pcm += bytes(int(quiet * 32000))
    for at in range(0, len(pcm) - 2 * FRAME, 2 * FRAME):
      await self.send(pcm[at:at + 2 * FRAME])
      await asyncio.sleep(0.1)

  def stands(self):
    """What its connection says of itself, for who repairs a case that broke."""
    if not self.socket:
      return "it has no connection"
    last = f"{self.count} packets sent, {len(self.queue)} of them with no ack, the last word came {time.monotonic() - max([0, *[at for at, _ in self.states + self.events]]):.1f} s ago"
    if not self.reads.done():
      return f"it is connected, {last}"
    return f"its connection ended by {self.reads.exception() or self.socket.close_code!r}, {last}"

  def told(self, kind):
    return [event for _, event in self.events if event["is_"] == kind]

  def texts(self, kind):
    return [event["text"] for event in self.told(kind)]

  def pulses(self):
    return [at for at, state in self.states if state.get("is_") == "works"]


async def answers(yard, phone):
  """What he says reaches the session once and whole, in his name, and its answer comes back as sound, in the voice that he chose."""
  said = speech("Please count all the files of the project.")
  await phone.speak(said)
  await until("the voice", lambda: phone.told("rests"))
  assert yard.log("message") == [[f"@{getpass.getuser()}", "", "voice", "Count the files."]], yard.log("message")
  assert phone.texts("furb") == ["There are forty two files."] and phone.seconds == 1, (phone.texts("furb"), phone.seconds)
  assert yard.services.read == [["fr_marie_neutral", "There are forty two files."]], yard.services.read
  assert yard.services.heard[0]["seconds"] > len(said) / 32000 - 0.5, "a part of what he said is lost"
  await phone.speak(speech("And how many folders are there?"))
  await until("the second answer", lambda: len(phone.told("rests")) == 2)
  await until("the server to know that he heard both", lambda: yard.told() >= yard.last("say"))
  await phone.drop()
  await yard.ends()
  await until("another server", yard.stands)
  await phone.call()
  await asyncio.sleep(2)
  assert len(yard.services.read) == 2, f"an answer is read twice: {yard.services.read}"


async def quick(yard, phone):
  """When his voice and his words both say that he finished, his message goes soon, with no wait for a longer quiet: here that one is a minute, so
  a slow machine changes nothing."""
  await phone.speak(speech("Please count all the files of the project."))
  await until("his words, before the longer quiet", lambda: phone.told("sent"), 30)


async def pays(yard, phone):
  """Each request that he pays is one line for /spending, with its price, or with none where it was never told. The price of an answer is asked for also by the next server."""
  def lines(price):
    path = yard.home / "state/paid/voice.jsonl"
    return [one["model"].partition("/")[0] for one in map(json.loads, path.read_text().splitlines())
      if one["usd"] == price and time.time() - 600 < one["at"] <= time.time()] if path.exists() else []
  await phone.speak(speech("Please count all the files of the project."))
  await until("the voice", lambda: phone.told("rests"))
  await phone.drop()
  await yard.ends()
  await until("another server", yard.stands)
  await phone.call()
  await phone.speak(speech("And how many folders are there?"))
  await until("the second answer", lambda: len(phone.told("rests")) == 2)
  await until("a line without a price", lambda: lines(None))
  told = lambda: {id for id in yard.services.priced if yard.services.priced.count(id) > 1} - {"answer 2"}  # with the phrases that the page keeps, once it has them
  await until("the price of the first answer", lambda: "answer 1" in told() and len(lines(0.0002)) >= len(told()))
  assert len(lines(0.0003)) == len(yard.services.heard) == 2 and lines(None) == [lines(0.0002)[0]], (yard.home / "state/paid/voice.jsonl").read_text()


async def sounds(yard, phone):
  """He asks for another voice and a faster one by speaking, and hears both in the next sentence, at the height that the voice had. The page shows that voice, and one that he picks there speaks next."""
  page = await (await phone.http.get(f"http://127.0.0.1:{yard.port}/")).text()
  names = re.findall("<option[^>]*>([^<]+)</option>", page)
  assert f'type = "{" or ".join(names)}"' in (HERE / "kit.toml").read_text() and f"one of {'; '.join(names)}." in (HERE / "agent.py").read_text(), f"the page offers {names}, and the setting or the rules of the voice name others"
  shown = lambda: [state["voice"] for _, state in phone.states if state.get("is_") == "life"][-1:]
  height = lambda pcm: sum(a < 0 <= b for a, b in zip(pcm, pcm[1:])) / len(pcm)
  await phone.speak(speech("Please count all the files of the project."))
  await until("the voice", lambda: phone.told("rests"))
  assert shown() == ["Marie"] and phone.seconds == 1, (shown(), phone.seconds)
  await phone.speak(speech("Speak with another voice and a bit faster."))
  await until("the other voice", lambda: len(phone.told("rests")) == 2)
  first, second = phone.sound[:24000], phone.sound[24000:]
  assert yard.services.read[-1] == ["Camille", "Is it better so?"] and shown() == ["Camille"], (yard.services.read, shown())
  assert abs(len(second) / 24000 - 0.8) < 0.05, f"a second of sound, a quarter faster, lasts {len(second) / 24000} s"
  assert abs(height(second) / height(first) - 1) < 0.02, f"the voice stands at {height(second) / height(first):.2f} of its height"
  assert (least := min(max(second[at:at + 60]) for at in range(0, len(second) - 60, 60))) > 2900, f"where two pieces of the voice meet, {least} of 3000 are left"
  await phone.tap(voice="Marie, curious")
  await until("the voice that he picked", lambda: shown() == ["Marie, curious"])
  await until("the setting that keeps it", lambda: any("Marie, curious" in one.read_text() for one in (yard.home / "furb.toml", *yard.home.glob("sessions/*/furb.toml"))))
  await phone.speak(speech("And how many folders are there?"))
  await until("the third answer", lambda: len(phone.told("rests")) == 3)
  assert yard.services.read[-1][0] == "fr_marie_curious", yard.services.read


async def pauses(yard, phone):
  """What he says with a pause in the middle of a phrase is one message, and gets one answer. His voice alone would end it: the voices of `say`
  sound finished at each pause."""
  await phone.speak(speech("Count the files of the project."), 1)
  await until("the first words", lambda: phone.told("words"))  # from here on nothing but the phrase that is open holds the message
  await phone.speak(bytes(32000) + speech("Then run all the tests."))
  await until("the voice", lambda: phone.told("rests"))
  assert [one[3] for one in yard.log("message")] == ["Count the files and then run the tests."], yard.log("message")
  assert phone.texts("furb") == ["Both are done."], phone.texts("furb")


async def works(yard, phone):
  """He is answered at once while another agent works. Until that one is done a sound comes back, and none after it. The other agent works until the
  case lets it end, and the sounds count only while nothing else runs."""
  await phone.speak(speech("Please count all the files of the project."))
  await until("the first answer", lambda: phone.told("rests"))
  assert phone.texts("furb") == ["I count them."], phone.texts("furb")
  await phone.speak(speech("And how are you today my friend?"))
  await until("a second answer beside the work", lambda: len(phone.told("rests")) == 2)
  assert phone.texts("furb")[1] == "Very well.", phone.texts("furb")
  await until("the work of the other agent alone", lambda: any(words[0].startswith("reply") for words in yard.log("done", agent="main")))
  before = len(phone.pulses())
  await until("a sound of work", lambda: len(phone.pulses()) > before + 1)
  (yard.room / "go").touch()
  await until("what came of it", lambda: len(phone.told("rests")) == 3)
  assert phone.texts("furb")[2] == "There are forty two.", phone.texts("furb")
  await asyncio.sleep(1)
  many = len(phone.pulses())
  await asyncio.sleep(6)
  assert len(phone.pulses()) == many, "it sounds of work and nothing works"


async def elsewhere(yard, phone):
  """He has something said to another session: it gets his words with where and when he said them, and he hears its answer with no word more of his.
  Of two folders that hold the name, the one that has just this name is meant. A landing came since the session began."""
  there, near = await yard.beside("Big-Shop"), await yard.beside("big-shop-old")
  yard.lands()
  await phone.speak(speech("Ask the big shop how far it is."))
  await until("what the other session says", lambda: len(phone.told("rests")) == 2)
  assert phone.texts("furb") == ["I ask it.", "All four parts are done."], phone.texts("furb")
  asks = yard.log("ask", agent="main", session=there)
  assert len(asks) == 1 and not yard.log("ask", agent="main", session=near), (asks, yard.log("ask", agent="main", session=near))
  text, today = json.dumps(asks[0]), time.strftime("%Y")
  assert all(one in text for one in ("How far are you, and what's \\\"left\\\"?", str(yard.room), today)), text
  assert len(yard.log("message")) == 1, yard.log("message")


async def news(yard, phone):
  """He was away while others told people what they did. When he is there again he hears of it with no question, once. With his next words stands what came since, and what he typed at the window says that he has seen all of before."""
  brought = lambda: [words for words in yard.log("message") if words[2] == "news" or "has not heard" in words[2]]
  await phone.speak(speech("Please count all the files of the project."))
  await until("the answer", lambda: "There are forty two." in phone.texts("furb"))
  assert not brought(), f"news of a moment ago are brought: {brought()}"
  await phone.cut()
  await asyncio.sleep(4)
  await phone.call()
  await until("the news", lambda: "The door is red." in phone.texts("furb"))
  assert [words[2] for words in brought()] == ["news"] and "main: The red door is painted." in brought()[0][3], brought()
  yard.furb("say", "And the gate?")
  told = lambda what: any(what in words[3] for words in yard.log("say", True, agent="main"))
  await until("what is new", lambda: told("blue gate"))
  yard.furb("say", "And the fence?")
  await until("what came since", lambda: told("green fence"))
  await asyncio.sleep(4)
  await phone.speak(speech("So, how are you today my friend?"))
  await until("his words", lambda: len(brought()) == 2)
  assert "green fence" in brought()[1][2] and not re.search("red door|blue gate", brought()[1][2]) and "fence" not in brought()[1][3], brought()
  await phone.speak(speech("And what else is there to say?"))
  await until("his next words", lambda: sum(words[2].startswith("voice") for words in yard.log("message")) == 3)
  assert len(brought()) == 2, f"news are brought again: {brought()}"


def lates(phone): return [at for at, state in phone.states if state.get("is_") == "late"]


async def late(yard, phone):
  """An answer is late: a small sound says so and no sentence, so no model is asked and nothing is read aloud. It comes again only after three times as long."""
  await phone.speak(speech("Please count all the files of the project."))
  await until("a second sound for what he waits for", lambda: len(lates(phone)) == 2)
  first, second = lates(phone)
  assert second - first >= 7, f"it comes again after {second - first} s"
  (yard.room / "go").touch()
  await until("the answer", lambda: "There are forty two." in phone.texts("furb"))
  assert phone.texts("furb") == ["I count them.", "There are forty two."], phone.texts("furb")
  assert len(yard.log("message")) == 1, yard.log("message")


async def known(yard, phone):
  """Work that waits for his own decision alone is not late: he has the question, and nobody tells him that he waits."""
  await phone.speak(speech("Please clean the whole folder now."))
  await until("the question", lambda: any(one[2].startswith("question") for one in yard.log("message")))
  await asyncio.sleep(12)
  abouts = [one[2] for one in yard.log("message")]
  assert len(abouts) == 2 and abouts[-1].startswith("question"), abouts
  assert not lates(phone), "he hears that his own decision is late"


async def over(yard, phone):
  """He speaks over the voice: it stops, and the agent reads what he did not hear with his next words."""
  await phone.speak(speech("Tell me the whole story of the project."))
  await until("the voice", lambda: phone.seconds > 1)
  await phone.speak(speech("Stop now. That is enough for today."))
  await until("the next answer", lambda: "I stop." in phone.texts("furb") and phone.told("rests"))
  about = yard.log("message")[1][2]
  assert about.startswith('voice, he cut you before: "') and "month 1 the" not in about and "month 5 the" in about, about


def cases_of(yard): return [text for _, text in yard.services.read]


async def nods(yard, phone):
  """A word such as "oui, d'accord" in the middle of an answer is no cut: the voice goes on, and the agent gets no message."""
  await phone.speak(speech("Tell me the whole story of the project."), 2)
  await until("the voice", lambda: phone.seconds > 1)
  await asyncio.sleep(1.5)
  await phone.speak(speech("Yes, of course, my friend."), 2)
  await until("the voice goes on", lambda: phone.told("goes") or len(phone.told("cut")) > 1)
  await asyncio.sleep(3)
  assert len(phone.told("cut")) == 1 and len(yard.log("message")) == 1, yard.log("message")


async def beside(yard, phone):
  """What a child or a television says beside him, in another voice and weaker than his, is no word of his: it stands on the page alone, and a tap
  there says that it was he. His own weak words count."""
  await until("the model of voices", lambda: yard.told("mine"))
  quiet = bytes(32000)
  await phone.speak(quiet.join(speech(one) for one in ("Please count all the files of the project and", "then run all of the tests that we have and", "tell me at the end how long it took.")))
  await until("the first answer", lambda: phone.told("rests"))
  await phone.speak(speech("And how are you today my friend?", level=0.3))
  await until("the answer to weak words", lambda: len(phone.told("rests")) == 2)
  await phone.speak(speech("I got you a very nice little present.", "Fred", 0.3))
  await until("what somebody beside him said", lambda: phone.told("beside"))
  assert phone.texts("beside") == ["I got you."], phone.texts("beside")
  await phone.tap(mine="I got you.")
  await until("the answer after the tap", lambda: len(phone.told("rests")) == 3)
  assert [one[3] for one in yard.log("message")] == ["Count the files and run the tests and tell me.", "How are you?", "I got you."], yard.log("message")


async def behind(yard, phone):
  """What came of a work reaches the voice while he asks something else: he hears the answer to his last words first, and then the other thing."""
  scripted = yard.home / "kits/scripted"
  await phone.speak(speech("Please count all the files of the project."))
  await until("the first answer", lambda: phone.told("rests"))
  await until("the reply on what came of it", lambda: len(yard.log("reply", True)) == 2)
  await phone.speak(speech("And how are you today my friend?"))
  await until("a reply beside it", lambda: len(yard.log("reply", True)) == 3)
  (scripted / "result").touch()
  await until("what came of it on the screen", lambda: "There are forty two." in phone.texts("furb"))
  await asyncio.sleep(2)
  assert cases_of(yard) == ["I count them."], cases_of(yard)
  (scripted / "answer").touch()
  await until("both", lambda: len(phone.told("rests")) == 3)
  assert cases_of(yard) == ["I count them.", "Very well.", "There are forty two."], cases_of(yard)


async def long(yard, phone):
  """Who speaks for longer than one piece holds is written down in parts, cut where he is quiet and never in a word, with nothing lost between them."""
  said = speech(" and ".join(f"in month {n} the team added part {n}, and tested it" for n in range(1, 17)))
  for at in range(0, len(said) + 96000, 2 * FRAME):
    await phone.send((said + bytes(96000))[at:at + 2 * FRAME])
    await asyncio.sleep(0.01)
  await until("his words", lambda: yard.log("message"))  # the page has them a moment before the log
  heard = yard.services.heard
  assert len(said) / 32000 > 31 and len(heard) == 2 and heard[0]["seconds"] < 30.1, [len(said) / 32000, heard]
  assert abs(sum(one["seconds"] for one in heard) - len(said) / 32000) < 1.5, "a part of what he said is lost or stands twice"
  assert heard[0]["edge"] < 100, f"it is cut in a word: {heard[0]['edge']}"
  assert [words[3] for words in yard.log("message")] == ["In the first months and in the last ones."], yard.log("message")


async def again(yard, phone):
  """The server ends while the voice speaks, and another one comes: he hears the rest from the phrase that was cut, and the screen shows the answer
  once. He once heard the same thing again from its start."""
  await phone.speak(speech("Tell me the whole story of the project."), 2)
  await until("the voice in the middle of it", lambda: "month 3" in STORY[:len(STORY) - (yard.told("left") or [0, len(STORY)])[1]])
  await yard.ends()
  await phone.drop()
  await until("another server", yard.stands)
  await phone.call()
  await until("the rest of it", lambda: len(cases_of(yard)) == 2)
  told = cases_of(yard)[1]
  assert STORY.endswith(told) and "month 1 the" not in told and "month 9 the" in told, told
  assert len({event["n"] for event in phone.told("furb")}) == 1, phone.told("furb")


async def ends(yard, phone):
  """He ends the call in the middle of an answer and starts one again: he hears the rest from the phrase that was cut, once. The page threw away the sound that it had."""
  await phone.speak(speech("Tell me the whole story of the project."), 2)
  await until("the voice in the middle of it", lambda: "month 3" in STORY[:len(STORY) - (yard.told("left") or [0, len(STORY)])[1]])
  await phone.drop()
  phone.epoch = ""  # as start() of the page does
  await phone.call()
  await until("the rest of it", lambda: len(cases_of(yard)) == 2)
  told, n = cases_of(yard)[1], phone.told("furb")[0]["n"]
  assert STORY.endswith(told) and "month 1 the" not in told and "month 9 the" in told, told
  assert yard.told("told") < n, "the rest counts as heard before it was read"
  await until("the end of it", lambda: yard.told("told") >= n)
  assert len(cases_of(yard)) == 2, cases_of(yard)


async def echo(yard, phone):
  """A loudspeaker brings the voice back into the microphone: what sounds goes to the page alone, where a tap takes it, and the voice goes on. His answer to a question goes to the agent, though all of its words stand in the question."""
  first, voice, stops, takes = map(speech, ("Tell me the whole story of the project.", "In month one the team built one more part.", "Stop now. That is enough for today.", "I want the long story now."))  # `say` takes seconds on a busy machine, and the voice would end meanwhile
  await phone.speak(first, 2)
  await until("the voice", lambda: phone.seconds > 1)
  await phone.speak(voice, 2)
  await until("what the loudspeaker said", lambda: phone.told("beside") and phone.told("goes"))
  await phone.speak(stops, 2)
  await until("the question", lambda: len(cases_of(yard)) == 2)
  await phone.speak(takes, 2)
  await until("the answer", lambda: "Here it is." in phone.texts("furb"))
  assert [one[3] for one in yard.log("message")] == ["Tell me the story.", "Stop now.", "The long story."], yard.log("message")


async def slow(yard, phone):
  """The phone has the sound and has not played it, as on a network that brought it late: what counts as heard is what the phone says. The server ends
  then, and the next one reads from the beginning, which he never heard."""
  phone.left = lambda: phone.seconds
  says = asyncio.ensure_future(phone.acks())
  await phone.speak(speech("Tell me the whole story of the project."), 2)
  await until("the voice", lambda: phone.seconds > 25)
  await asyncio.sleep(8)
  await yard.ends()
  says.cancel()
  await phone.drop()
  await until("another server", yard.stands)
  await phone.call()
  await until("the answer again", lambda: len(cases_of(yard)) == 2)
  assert cases_of(yard)[1] == STORY, cases_of(yard)[1]


async def taps(yard, phone):
  """He taps to end the voice, and to say that he is done: the first stops the sound with no word of his, the second sends his words with no wait."""
  await phone.speak(speech("Tell me the whole story of the project."), 1)
  await phone.tap(done=True)
  await until("the voice", lambda: phone.seconds > 1)
  await phone.tap(stop=True)
  await until("the end of the voice", lambda: phone.told("goes"))
  assert phone.told("cut")[-1]["left"] > 100 and len(yard.log("message")) == 1, phone.told("cut")
  await until("the end of it", lambda: phone.told("rests"))
  await phone.speak(speech("Stop now. That is enough for today."), 1)
  await phone.tap(done=True)
  await until("the next answer", lambda: "I stop." in phone.texts("furb"))
  assert yard.log("message")[1][2].startswith('voice, he cut you before: "'), yard.log("message")[1]


async def comes(yard, phone):
  """He speaks while his phone comes back, and an answer waits for him: his sentence ends first, with nothing said into it."""
  await phone.speak(speech("Tell me the whole story of the project."), 2)
  await until("the voice", lambda: phone.seconds > 1)
  await yard.ends()
  await phone.drop()
  said = speech("Stop now. That is enough for today, and tell me about the other one of them tomorrow morning.")
  await phone.speak(said[:len(said) // 6400 * 3200], 0)
  await until("another server", yard.stands)
  await phone.call()
  await phone.speak(said[len(said) // 6400 * 3200:])
  await until("the next answer", lambda: "I stop." in phone.texts("furb") and phone.told("rests"))
  assert cases_of(yard) == [STORY, "I stop."], cases_of(yard)


async def asked(yard, phone):
  """Another agent needs his decision: he hears the question, and his next words answer it, in the type that was asked. Nothing answers before him."""
  await phone.speak(speech("Please clean the folder of the project."))
  await until("the question", lambda: "May I delete the old file?" in phone.texts("furb"))
  await asyncio.sleep(3)
  assert not yard.log("answered", agent="main"), "the question is answered and he said nothing"
  await phone.speak(speech("Yes, you can delete it now."))
  await until("what came of it", lambda: "It is gone." in phone.texts("furb"))
  assert [words[2] for words in yard.log("answered", agent="main")] == [True], yard.log("answered", agent="main")
  told = [words[3] for words in yard.log("say", True) if words[1:2] == ["main"]]
  assert len(told) == 2 and "Not given" in told[0] and "His answer is given." in told[1], yard.log("say", True)


async def chosen(yard, phone):
  """Another agent lets him choose: the voice knows what each answer does, which one is recommended and until when he can say another one."""
  await phone.speak(speech("Please pick a store for the project."))
  await until("the question", lambda: "Files or a table?" in phone.texts("furb"))
  text = next(words[3] for words in yard.log("message") if words[2].startswith("question"))
  assert "- files (recommended): a person can read them\n- table: fast with many rows\nWhen he says nothing, files holds at " in text, text
  assert any(time.strftime("holds at %H:%M.", time.localtime(time.time() + 3600 - late)) in text for late in range(0, 300, 60)), text
  await phone.speak(speech("Take the table for this one."))
  await until("what came of it", lambda: "It is the table." in phone.texts("furb"))
  assert [words[2] for words in yard.log("answered", agent="main")] == ["table"], yard.log("answered", agent="main")


async def lost(yard, phone):
  """The connection is cut in his sentence, the server is killed, and then the daemon: his words come once and whole, and so does the answer."""
  said = speech("Please count all the files of the project, and tell me which one of them is the largest.")
  half = len(said) // 6400 * 3200
  await phone.speak(said[:half], 0)
  await phone.drop()
  await yard.ends()
  await phone.speak(said[half:])
  await until("another server", yard.stands)
  await phone.call()
  await until("his words", lambda: phone.told("sent") or phone.told("waits"))
  kill(yard.base, " serve ")
  await until("the voice", lambda: phone.told("rests"))
  assert [one[3] for one in yard.log("message")] == ["Count the files."], yard.log("message")
  assert yard.services.heard[-1]["seconds"] > len(said) / 32000 - 0.5, f"a part of what he said is lost: {yard.services.heard}"
  assert [text for _, text in yard.services.read] == ["There are forty two files."], yard.services.read


async def cut(yard, phone):
  """furb ends within a line that it sends, as when a newer build takes the session. The server of the page goes on, and hears the furb that comes then."""
  old, door, sent = processes(yard.base, "voice.py"), yard.session / "socket", asyncio.Event()

  async def half(reader, writer):
    asks = await reader.readline()  # others come to this door too, such as a command of the kit: only the server of the page asks for the entries
    if b'"entries"' in asks:
      writer.write(b'{"entries": {"voice"')
      writer.write_eof()
      sent.set()
      await reader.read()  # until that one closes too: what it writes to a door that is shut already ends its link before it reads the half line, so the planted fault was seen by chance
    writer.close()

  while not sent.is_set():  # the server of the page can have started a furb just before, which takes the door
    kill(yard.base, " serve ")
    door.unlink(missing_ok=True)
    server = await asyncio.start_unix_server(half, door)
    with contextlib.suppress(asyncio.TimeoutError):
      await asyncio.wait_for(sent.wait(), 2)
    server.close()
    door.unlink(missing_ok=True)
  await phone.speak(speech("Please count all the files of the project."))
  await until("the voice", lambda: phone.told("rests"))
  assert processes(yard.base, "voice.py") == old, "the server of the page ended"
  assert phone.texts("furb") == ["There are forty two files."], phone.texts("furb")


async def away(yard, phone):
  """His phone is gone before the answer comes, with sound on its way, and then the server ends. The answer is read to nobody, and waits for his next
  call."""
  await phone.speak(speech("Please count all the files of the project."), 2.5)
  await until("his words", lambda: yard.log("message"))
  await phone.cut()
  # Its answer to the first of these finds nobody, and with that the phone is gone for it.
  await until("the server to take what the phone sent last", lambda: yard.told(f"got {phone.client}") > phone.count - 10)
  (yard.room / "go").touch()  # only now the agent answers, so on a slow machine too he is gone by then
  await until("an answer", lambda: yard.log("say", True))
  await until("the server to read it", yard.told)
  await asyncio.sleep(1)
  await yard.ends()
  await until("another server", yard.stands)
  assert not yard.services.read, "it speaks to nobody"
  await phone.call()
  await until("the voice", lambda: phone.told("rests"))
  assert phone.texts("furb")[-1] == "There are forty two files.", phone.texts("furb")


async def still(yard, phone):
  """His phone says nothing for so long that the server takes it for gone, and the connection stands. Then he speaks, and he hears the answer: he once
  heard nothing more, since the page saw no loss and never called again."""
  beats = lambda: [at for at, state in phone.states if state.get("is_") == "beat"]
  await until("a sign of the server", beats)
  phone.still = True
  await until("the server to take it for gone", lambda: time.monotonic() - beats()[-1] > 2)
  assert not phone.reads.done(), "the connection is gone, so this proves nothing"
  calls = lambda: [line for _, line, *_ in yard.log("command") if "in_call" in line]
  await until("the agent to know that the call is over", lambda: calls()[-1:] == ["/in_call no"])  # a model waits ready while one stands
  phone.still = False
  await phone.speak(speech("Please count all the files of the project."))
  await until("the voice", lambda: phone.told("rests"))
  assert calls()[0] == "/in_call yes" and calls().count("/in_call yes") > 1, calls()  # a machine that stood still for a second ended one more
  assert phone.texts("furb") == ["There are forty two files."], phone.texts("furb")


async def twice(yard, phone):
  """His phone comes back over a new line after the server took it for gone, and the old line gives late what the new one gave: his words count once."""
  beats = lambda: [at for at, state in phone.states if state.get("is_") == "beat"]
  await until("a sign of the server", beats)
  phone.still = True
  await until("the server to take it for gone", lambda: time.monotonic() - beats()[-1] > 2)
  old, http = phone.socket, phone.http
  phone.reads.cancel()
  phone.still, phone.socket = False, None
  said = speech("Please count all the files of the project.")
  await phone.speak(said)
  late = [packet for _, packet in phone.queue]
  await phone.call()
  acks = asyncio.ensure_future(phone.acks())  # so a machine that stands still for a while does not end the call
  try:
    await until("the server to have it all", lambda: not phone.queue)
    for packet in late:
      await old.send_bytes(packet)
    await until("the voice", lambda: phone.told("rests"))
  finally:
    acks.cancel()
    await http.close()
  assert [one[3] for one in yard.log("message")] == ["Count the files."], yard.log("message")
  assert sum(one["seconds"] for one in yard.services.heard) < 1.6 * len(said) / 32000, f"he was heard twice: {yard.services.heard}"


async def typed(yard, phone):
  """What came for him by another way than his voice, with no call open, is read to him once he calls."""
  await phone.drop()
  reader, writer = await asyncio.open_unix_connection(yard.session / "socket")
  writer.write(b'{"key": "k", "to": "voice", "say": "How many files?"}\n')
  await until("an answer", lambda: yard.log("say", True))
  await until("the server to read it", yard.told)  # it is read aloud to who is in a call by then
  await phone.call()
  await until("the voice", lambda: phone.told("rests"))
  writer.close()
  assert [text for _, text in {(event["n"], event["text"]) for event in phone.told("furb")}] == ["There are forty two files."] and len(yard.services.read) == 1, phone.events  # the page shows each by its number once


async def ready(yard, phone):
  """The model takes long over his last words: what stands ready of something else is read after ten seconds, so he never sits before a text with no voice."""
  scripted = yard.home / "kits/scripted"
  await phone.speak(speech("Please count all the files of the project."))
  await until("the first answer", lambda: phone.told("rests"))
  await until("the reply on what came of it", lambda: len(yard.log("reply", True)) == 2)
  await phone.speak(speech("And how are you today my friend?"))
  await until("a reply beside it", lambda: len(yard.log("reply", True)) == 3)
  (scripted / "result").touch()
  await until("the voice on what came of it", lambda: len(phone.told("rests")) == 2)
  (scripted / "answer").touch()
  await until("both", lambda: len(phone.told("rests")) == 3)
  assert cases_of(yard) == ["I count them.", "There are forty two.", "Very well."], cases_of(yard)


async def pieces(yard, phone):
  """He goes on before the model said a word to his first piece: he gets one answer to all of it, and not one to each."""
  await phone.speak(speech("Please count all the files of the project."))
  await until("the first reply", lambda: len(yard.log("reply", True)) == 1)
  await phone.speak(speech("Then run all of the tests that we have."))
  await until("a reply to both", lambda: len(yard.log("message")) == 2 and len(yard.log("reply", True)) >= 2)
  await asyncio.sleep(1)
  for name in "one", "both": (yard.home / "kits/scripted" / name).touch()
  await until("the voice", lambda: phone.told("rests"))
  await asyncio.sleep(4)
  assert phone.texts("furb") == ["Both are done."], phone.texts("furb")


async def stranger(yard, phone):
  """Only the owner of the machine speaks here, also in a network that he shares, and only through this page."""
  mine = {"X-Forwarded-For": "100.64.0.9", "X-Forwarded-Host": f"mac.tail.ts.net:{yard.port}"}
  served = await until("Tailscale", lambda: (yard.base / "bin/served").exists() and (yard.base / "bin/served").read_text())
  assert served == f"serve --https={yard.port} http://127.0.0.1:{yard.port}\n", served
  for heads, wants in (
    ({}, 200), ({**mine, "Tailscale-User-Login": "ada@example.com"}, 200), ({**mine, "Tailscale-User-Login": "bob@example.com"}, 403), (mine, 403),
    ({"Origin": "https://evil.example"}, 403), ({"Host": "evil.example"}, 403), ({"Origin": f"http://127.0.0.1:{yard.port}"}, 200),
  ):
    async with phone.http.get(f"http://127.0.0.1:{yard.port}/", headers=heads) as got:
      assert got.status == wants, f"{heads} gets {got.status}"
  words = {"client": "far", "page": "far", "call": "1", "epoch": "", "got": "0"}
  async with phone.http.ws_connect(f"http://127.0.0.1:{yard.port}/live", params=words, headers={**mine, "Tailscale-User-Login": "ada@example.com"}) as far:
    await far.receive()
    async with phone.http.ws_connect(f"http://127.0.0.1:{yard.port}/live", params={**words, "client": "near", "page": "near"}) as near:
      got = [await asyncio.wait_for(near.receive(), 20) for _ in range(2)]
      assert got[1].type == aiohttp.WSMsgType.CLOSE and got[1].data == 4000, f"a program of this machine takes the call of the phone: {got}"
    assert not far.closed
  told = yard.furb("say", "/voice")
  assert told.startswith(f"Open https://mac.tail.ts.net:{yard.port}") and "ada@example.com" in told and told.count("█▀") > 5, told


async def newer(yard, phone):
  """A landing leads the link of the kits to another folder and changes no file of the older one: the new page and its server run between two calls,
  and the page has its place in the network again, with the address that /voice shows."""
  serves, opened = yard.base / "bin/serving", yard.session / ".voice/open"
  old = await until("Tailscale", lambda: serves.exists() and serves.read_text().strip())
  await phone.drop()
  reader, writer = await asyncio.open_unix_connection(yard.session / "socket")
  writer.write(b'{"key": "k", "to": "voice", "say": "How many files?"}\n')
  await until("an answer that waits for his next call", lambda: yard.log("say", True))
  await until("the server to have it", yard.told)
  await asyncio.sleep(1)
  kit, new = yard.home / "kits/voice", yard.base / "voice2"
  shutil.copytree(kit.resolve(), new)
  (new / "page.html").write_text((new / "page.html").read_text().replace("<title>furb", "<title>newer"))
  (yard.base / "link").symlink_to(new)
  os.replace(yard.base / "link", kit)
  await until("its place in the network anew", lambda: serves.read_text().strip() not in ("", old))
  await asyncio.sleep(1)
  assert opened.read_text().startswith("Open https://"), opened.read_text()
  assert subprocess.run(["kill", "-0", old], capture_output=True).returncode, "the older program of Tailscale goes on"
  servers = {str(pid) for pid in processes(yard.base, "voice.py")}
  dead = lambda: [row for row in subprocess.run(["ps", "-axo", "ppid=,stat=,pid="], capture_output=True, text=True).stdout.splitlines() if row.split()[0] in servers and "Z" in row.split()[1]]
  await until("the end of what the server of before the landing had started, which stands dead in the list", lambda: not dead(), 20)
  async with aiohttp.ClientSession() as client, client.get(f"http://127.0.0.1:{yard.port}/") as got:
    assert "<title>newer" in await got.text(), "the page of before the landing is served"
  phone.epoch = ""
  await phone.call()
  writer.close()


async def swept(yard, phone):
  """The build from which the server began goes some landings later, and nothing starts the server anew when their text is the same. It serves all that it did: a page gave a fault at each request until somebody ended it."""
  await phone.drop()
  kit, new = yard.home / "kits/voice", yard.base / "voice2"
  old = kit.resolve()
  shutil.copytree(old, new)  # with the times of its files, as a landing that changes nothing of the voice
  (yard.base / "link").symlink_to(new)
  os.replace(yard.base / "link", kit)
  await asyncio.sleep(3)
  shutil.rmtree(old)
  async with aiohttp.ClientSession() as client:
    for path in "", "worker.js", "typing.m4a":
      async with client.get(f"http://127.0.0.1:{yard.port}/{path}") as got:
        assert got.status == 200 and await got.read(), f"/{path} gives {got.status} once the older build is gone"
  phone.epoch = ""
  await phone.call()


async def off(yard, phone):
  """The kit turned off takes the page and its place in the network along. Turned on again, the same agent speaks."""
  serves = yard.base / "bin/serving"
  await until("Tailscale", lambda: serves.exists() and serves.read_text().strip())  # its file stands for a moment before the number in it
  serving = int(serves.read_text())
  window = await asyncio.open_unix_connection(yard.session / "socket")  # with nobody there, furb looks for new settings once a minute
  window[1].write(b'{"entries": {}, "last": 0}\n')
  yard.furb("config", "kits.voice.on", "false")
  await until("the end of the page", lambda: not yard.stands(), 20)
  await until("the end of its place in the network", lambda: subprocess.run(["kill", "-0", str(serving)], capture_output=True).returncode, 5)
  yard.furb("config", "kits.voice.on", "true")
  await until("the page again", yard.stands)
  window[1].close()
  await phone.drop()
  phone.epoch = ""
  await phone.call()
  await phone.speak(speech("Please count all the files of the project."))
  await until("the voice", lambda: phone.told("rests"))
  assert len(yard.log("message")) == 1, yard.log("message")


FILES = ['say("There are forty two files.")']
GIVE = 'got = await bash(re.search(r"curl [^\\"]+", [text for name, text in history if "about question" in name][-1])[0], "true")\n'
CASES = {  # each with what is written down, and the programs of the agent that speaks and of the main one
  answers: (["Count the files.", "And the folders?"], [*FILES, 'say("There are six folders.")']), quick: (["Count the files."], FILES), pays: (["Count the files.", "And the folders?"], [*FILES, 'say("There are six folders.")']), sounds: (["Count the files.", "Another voice, faster.", "And the folders?"], [*FILES, 'await config("kits.voice.voice", "Camille")\nawait config("kits.voice.pace", 1.25)\nsay("Is it better so?")', 'say("There are six folders.")']), long: (["In the first months", "and in the last ones."], FILES), nods: (["Tell me the story.", "Oui, d'accord."], [f"say({STORY!r})"]),
  beside: (["Count the files and", "run the tests and", "tell me.", "How are you?", "I got you."], ['say("It is done.")', 'say("Very well.")', 'say("Thank you.")']),
  **dict.fromkeys([behind, ready], (["Count the files.", "How are you?"], ['say("I count them.")\nask(str, "count the files", "main")', {"How are you?": ["answer", 'say("Very well.")'], "": ["result", 'say("There are forty two.")']}], ['answer("42")'])),
  pieces: (["Count the files.", "Run the tests."], [{"Run the tests.": ["both", 'say("Both are done.")'], "": ["one", 'say("The files are counted.")']}] * 3),
  pauses: (["Count the files and", "then run the tests."], ['say("Both are done.")']),
  works: (["Count the files.", "How are you?"], ['say("I count them.")\nask(str, "count the files", "main")', 'say("Very well.")', 'say("There are forty two.")'], ['await bash("until [ -e go ]; do sleep 0.2; done")\nanswer("42")']),
  asked: (["Clean the folder.", "Yes."], ['say("I look.")\nask(str, "clean the folder", "main")', 'say("May I delete the old file?")\n' + GIVE + 'say(got, "main")',
    GIVE + 'say(got, "main")', 'say("It is gone.")'], ['answer(str(await ask(bool, "May I delete `old.csv`?", "@people")))']),
  chosen: (["Pick a store.", "The table."], ['say("I look.")\nask(str, "pick a store", "main")', 'say("Files or a table?")', GIVE.replace('"true"', "'\"table\"'") + 'say(got, "main")', 'say("It is the table.")'],
    ['answer(await choose("Which store?", {"files": "a person can read them", "table": "fast with many rows"}, best="files", within=3600))']),
  elsewhere: (["Ask the big shop how far it is."], ['say("I ask it.")\ntell_session("big shop", "How far are you, and what\'s \\"left\\"?")', 'say(re.search("All .+ done[.]", "\\n".join(text for name, text in history if name.startswith("bash")))[0])'],
    ['answer("All four parts are done.")']),
  late: (["Count the files."], ['say("I count them.")\nask(str, "count the files", "main")', 'say("There are forty two.")'],
    ['await bash("until [ -e go ]; do sleep 0.2; done")\nanswer("42")']),
  news: (["Count the files.", "How are you?", "What else?"], ['say("I count them.")\nask(str, "count the files", "main")', 'say("There are forty two.")', 'say("The door is red.")', 'say("Very well.")'],
    ['say("The red door is painted.")\nanswer("42")', 'say("The blue gate is open.")', 'say("The green fence stands.")']),
  known: (["Clean the folder."], ['say("I look.")\nask(str, "clean the folder", "main")', 'say("May I delete the old file?")'], ['a = call("ask", "@people", "None", "main begins work by itself: job1", [{"state": "jobs", "goes": True}])\na.by = None\nanswer(str(await ask(bool, "May I delete `old.csv`?", "@people")))']),
  over: (["Tell me the story.", "Stop now."], [f"say({STORY!r})", 'say("I stop.")']), again: (["Tell me the story."], [f"say({STORY!r})"]),
  ends: (["Tell me the story."], [f"say({STORY!r})"]), slow: (["Tell me the story."], [f"say({STORY!r})"]), taps: (["Tell me the story.", "Stop now."], [f"say({STORY!r})", 'say("I stop.")']),
  echo: (["Tell me the story.", "Month 1 the team added part 1.", "Stop now.", "The long story."], [f"say({STORY!r})", 'say("Shall I tell you all of the long story once more from its beginning, or only the short one of today?")', 'say("Here it is.")']),
  comes: (["Tell me the story.", "Stop now."], [f"say({STORY!r})", 'say("I stop.")']), lost: (["Count the files."] * 3, FILES), cut: (["Count the files."], FILES),
  newer: ([], FILES), swept: ([], []), still: (["Count the files."], FILES), twice: (["Count the files."], FILES), away: (["Count the files."], ['await bash("until [ -e go ]; do sleep 0.2; done")\n' + FILES[0]]), typed: ([], FILES), stranger: ([], []), off: (["Count the files."], FILES),
}
SOON = ("voice.py", "STILL = 15", "STILL = 1")
SET = {twice: [("voice.py", "BEAT, GONE = 3, 12", "BEAT, GONE = 0.2, 1")], still: [("voice.py", "BEAT, GONE = 3, 12", "BEAT, GONE = 0.2, 1"), ("voice.py", "AWAY = 60", "AWAY = 1")],
  taps: [("voice.py", "SURE, SHORT, LONG = 1.4, 2.2, 3.5", "SURE, SHORT, LONG = 60, 60, 60")],
  pauses: [("voice.py", "LONG = 1.4, 2.2, 3.5", "LONG = 1.4, 2.2, 12")],
  pays: [("voice.py", "PRICED, UNPRICED = 20, 600", "PRICED, UNPRICED = 1, 15")],
  quick: [("voice.py", "SHORT, LONG = 1.4, 2.2, 3.5", "SHORT, LONG = 1.4, 60, 60")],  # what a case changes in the kit
  news: [("room.py", "NEWS = 600", "NEWS = 3")], behind: [("room.py", "DUE = 10", "DUE = 60")],
  late: [("room.py", "LATE, MORE = 30, 3", "LATE, MORE = 4, 3"), SOON], known: [("room.py", "LATE, MORE = 30, 3", "LATE, MORE = 3, 3"), SOON]}
NEVER = ("room.py", "LATE, MORE = 30, 3", "LATE, MORE = 9999, 3")  # on a slow machine no other case hears that something is late
PLANTS = [
  (twice, "voice.py", "if number > got():", "if number > got() or phone.socket is not socket:"),
  (newer, "voice.py", "new = texts(pathlib.Path(__file__).parent)", "new = texts(HERE)"),
  (newer, "voice.py", "not talk.phone.here or not (talk.mouth or talk.queue) and", "not (talk.mouth or talk.queue) and not talk.phone.here or not (talk.mouth or talk.queue) and"),
  (newer, "voice.py", "          await self.frees()\n", ""),
  (newer, "voice.py", "  takes()\n", ""),
  (swept, "voice.py", "    text = (self.holds /", "    text = (HERE /"),
  (beside, "who.py", "return round(near, 2) if count else None, far and faint, mine", "return round(near, 2) if count else None, False, mine"),
  (beside, "who.py", "return round(near, 2) if count else None, far and faint, mine", "return round(near, 2) if count else None, count >= KNOWN and faint, mine"),
  (answers, "voice.py", 'self.store["told"] = min(self.owed) - 1 if self.owed else self.room.rows.get(self.room.agent, 0)', 'self.store["told"] = 1'),
  (quick, "voice.py", "FINISHED, UNFINISHED = 0.97, 0.5", "FINISHED, UNFINISHED = 2, 0.5"),
  (pauses, "voice.py", "return LONG - QUIET", "return SURE - QUIET"),
  (long, "ears.py", " + int(level[LONGEST * 2 // 3:].argmin()) + 3", " + int(level[LONGEST * 2 // 3:].argmax()) + 3"),
  (nods, "voice.py", "NODS.issuperset(said)", "False"),
  (sounds, "voice.py", "      part = self.paces(part, last)\n", ""),
  (sounds, "pace.py", "int((np.correlate(around, self.tail, \"valid\") / loud).argmax())", "0"),
  (sounds, "voice.py", ", why=why, voice=self.voice)", ', why=why, voice="Marie")'),
  (sounds, "voice.py", '      self.room.sets("kits.voice.voice", event["voice"])\n', "      pass\n"),
  (sounds, "room.py", '    self.put(key="voice-" + secrets.token_hex(8), to=self.agent, command=f"/config {key} {value}")\n', ""),
  (pays, "voice.py", '.get("cost")', '.get("price")'),
  (pays, "voice.py", "if usd is None and time.time() - at < UNPRICED:", "if usd is None:"),
  (pays, "voice.py", "talk.speech.prices(), ", ""),
  (typed, "voice.py", 'json={**body, "provider": {"data_collection": "deny"}}', 'json={**body, **({"provider": {"data_collection": "deny"}} if "input_audio" in body else {})}'),
  (quick, "voice.py", 'json={**body, "provider": {"data_collection": "deny"}}', 'json={**body, **({"provider": {"data_collection": "deny"}} if "input" in body else {})}'),
  (behind, "voice.py", "if n in self.aside and self.room.answering():", "if False:"),
  (works, "room.py", 'return any(self.open[name][0] != "ask"', 'return True or any(self.open[name][0] != "ask"'),
  (works, "room.py", "waited + own + replies if", "own + replies if"),
  (asked, "room.py", 'if self.spoke <= self.put_at.get(f"question {agent}/{name}", 0):', "if False:"),
  (asked, "voice.py", "        room.passes()\n", "        pass\n"),
  (chosen, "room.py", "in said.get(\"looks\", {}).items()", "in ()"),
  (elsewhere, "agent.py", '--in "$id" ask "He said', '--in "$id" say "He said'),
  (elsewhere, "agent.py", "in the session of $PWD, on", "on"),
  (elsewhere, "agent.py", "to and to in names", "0"),
  (late, "voice.py", "        if self.room.late():\n", "        if False:\n"),
  (late, "room.py", "int(math.log(gone / LATE, MORE))", "int(gone / LATE)"),
  (news, "voice.py", "      talk.back()\n", ""),
  (news, "voice.py", '* bool(news), text)\n    if news:\n      self.store["news"] = []', "* bool(news), text)"),
  (news, "room.py", 'not about.startswith(("voice", "question", "news"))', "False"),
  (known, "room.py", 'if to[:1] != "@" and to not in (*seen, agent) and', 'if to[:1] == "@" or'),
  (known, "room.py", 'if said.get("state"):', "if False:"),
  (over, "voice.py", "    while (left := self.until - time.monotonic()) > 0:\n", "    while False:\n"),
  (over, "voice.py", "    return round(len(text) * min(max((whole", "    return len(text) or round(len(text) * min(max((whole"),
  (again, "voice.py", "        self.store[\"left\"] = now\n", "        pass\n"),
  (ends, "voice.py", "        talk.anew()\n", "        pass\n"),
  (ends, "voice.py", "if n not in self.queue else ()", ""),
  (echo, "voice.py", "other or self.echoes(text, piece)", "other"),
  (echo, "voice.py", "not self.behind and not asks and", "not self.behind and"),
  (slow, "voice.py", "            talk.plays(said[\"left\"])\n", "            pass\n"),
  (taps, "voice.py", 'if event.get("stop") and', "if False and"),
  (comes, "voice.py", "time.monotonic() < self.calm or self.store.sounds(self.fed)", "False"),
  (lost, "voice.py", 'folder / "kept.db"', '":memory:"'),
  (lost, "agent.py", "    await asyncio.sleep(wait)\n", "    return\n"),
  (elsewhere, "agent.py", "furb=$session/.build/furb;", "furb=;"),
  (cut, "room.py", 'if line[-1:] != b"\\n":', "if False:"),
  (away, "voice.py", "min(self.owed) - 1 if self.owed else self.room.rows.get(self.room.agent, 0)", "self.room.rows.get(self.room.agent, 0)"),
  (away, "voice.py", "with contextlib.suppress(ConnectionError):  # he can be gone", "with contextlib.nullcontext():  # he can be gone"),
  (still, "voice.py", '"call" in given and phone.comes(socket)', "False"),
  (still, "voice.py", "        self.room.calls(self.phone.here)\n", "        pass\n"),
  (typed, "voice.py", "typed and time.time() - at > OLD", "typed"),
  (ready, "room.py", "DUE = 10", "DUE = 600"),
  (pieces, "agent.py", "stop(old.id)", "pass"),
  (stranger, "voice.py", "phone.here and phone.far and not far", "False"),
  (stranger, "voice.py", "or login != self.owner", ""),
  (stranger, "voice.py", 'head.get("Origin", "//" + host).partition("//")[2] != host', "False"),
]


# Each sound that the page plays, as its kind, its seconds and what the page says of itself then.
PLAYED = """window.played = [];
for (const node of [AudioBufferSourceNode, OscillatorNode]) {
  const start = node.prototype.start;
  node.prototype.start = function (...given) {
    const kind = { 24000: "voice", 22050: "lost", 22100: "down", 22000: "back", 16000: "late", 16100: "listen", 16200: "taken", 16300: "gone", 16400: "again", 16500: "end" }[this.buffer?.sampleRate] ?? "soft";
    played.push([kind, this.buffer?.duration ?? 0]);
    return start.apply(this, given);
  };
}"""
# WebKit takes no file for its microphone, so there the page gets a stream that plays the speech. A call of the phone does what WebKit does on iOS:
# it mutes the microphone and stops each sound, and at its end it brings back all that the page did not stop.
MICROPHONE = """{
  const Sound = AudioContext, sounds = [], tracks = [];
  let busy = false, talk;
  window.AudioContext = class extends Sound {
    constructor(...given) { super(...given); sounds.push(this); }
    suspend() { this.back = false; return super.suspend(); }
    resume() { this.back = true; return busy ? new Promise(() => {}) : super.resume(); }
  };
  const play = async () => {
    const audio = new Sound(), source = audio.createBufferSource(), stream = audio.createMediaStreamDestination();
    source.buffer = await audio.decodeAudioData(await (await fetch("/talk.wav")).arrayBuffer());
    source.connect(stream); source.start(); await audio.resume();
    return stream.stream;
  };
  // On the prototype, since WebKit can drop the object of navigator.mediaDevices, and what a page wrote on it, between two uses.
  MediaDevices.prototype.getUserMedia = async () => {
    const stream = (await (talk ??= play())).clone(), [track] = stream.getAudioTracks();
    Object.defineProperty(track, "muted", { get: () => busy });
    track.enabled = !busy;
    tracks.push(track);
    return stream;
  };
  window.phone = taken => {
    busy = taken;
    for (const one of sounds.filter(one => one.state !== "closed")) {
      if (taken) { one.back = one.state === "running"; Sound.prototype.suspend.call(one); }
      else if (one.back) Sound.prototype.resume.call(one);
    }
    for (const one of tracks.filter(one => one.readyState === "live")) {
      one.enabled = !taken;
      one.dispatchEvent(new Event(taken ? "mute" : "unmute"));
    }
  };
}"""


class Network:
  """What stands between the page and the server, and can be gone."""

  def __init__(self, to):
    self.port, self.to, self.up, self.open = free(), to, True, set()

  async def start(self):
    self.server = await asyncio.start_server(self.join, "127.0.0.1", self.port)

  def turn(self, up):
    self.up = up
    for one in () if up else [*self.open]:
      one.transport.abort()

  async def join(self, reader, writer):
    if not self.up:
      return writer.transport.abort()
    try:
      there = await asyncio.open_connection("127.0.0.1", self.to)
    except OSError:  # the server ended before its phone
      return writer.transport.abort()
    self.open |= {writer, there[1]}

    async def carry(source, target):
      with contextlib.suppress(OSError):
        while data := await source.read(1 << 16):
          target.write(data)
          await target.drain()
      target.close()

    await asyncio.gather(carry(reader, there[1]), carry(there[0], writer))
    self.open -= {writer, there[1]}


async def seen(yard, browser, talk, folder, webkit):
  """The page itself, with a microphone that plays a talk."""
  network, errors = Network(yard.port), []
  await network.start()
  page = await browser.new_page(viewport={"width": 393, "height": 852}, device_scale_factor=2, service_workers="block")
  page.on("pageerror", lambda one: errors.append(str(one)))
  await page.add_init_script(PLAYED)
  if webkit:
    await page.add_init_script(MICROPHONE)
    await page.route("**/talk.wav", lambda route: route.fulfill(path=talk, content_type="audio/wav"))
  state = lambda word: page.wait_for_function("word => document.querySelector('#state').textContent.includes(word)", arg=word, timeout=60000)
  sounds = lambda kind: page.wait_for_function("kind => played.some(one => one[0] === kind)", arg=kind, timeout=60000)
  says = lambda text: page.wait_for_function("text => [...document.querySelectorAll('#feed .furb')].some(one => one.innerText.includes(text))", arg=text, timeout=60000)
  shot = lambda name: page.screenshot(path=folder / f"{name}.png")
  await page.goto(f"http://127.0.0.1:{network.port}/")
  await shot("start")
  await page.click("#main")
  if webkit:
    await says("forty two")
    await sounds("voice")
    await page.evaluate("phone(true)")
    await state("Paused")
    assert await page.evaluate("document.querySelector('#out').srcObject === null"), "a paused page keeps the sound of the phone"
    await shot("call")
    await page.evaluate("phone(false)")
    await asyncio.sleep(1)
    await state("Paused")  # a page that went on by itself would hear what he says to others
    await page.click("#main")
    await state("Listening")
  else:
    await state("Hearing you")
    await shot("hearing")
    assert await page.evaluate("document.querySelector('#out').muted"), "while he speaks an iPhone repeats the last moment of the sound, as a key without end"
    await says("I count them.")
    await sounds("soft")
    assert await page.evaluate("(out => !out.paused && !out.muted && call.plays)(document.querySelector('#out'))"), "the voice does not play as a stream, so an iPhone would hear it"
    await shot("works")
    await says("There are forty two.")
    await page.context.set_offline(True)
    network.turn(False)
    await page.evaluate("void (window.room = IDBObjectStore.prototype.put, IDBObjectStore.prototype.put = function () { this.transaction.abort(); })")  # a phone with no room
    await sounds("lost")
    await state("No connection")
    await page.wait_for_function("document.querySelector('#life').textContent.includes('It cannot store them')", timeout=60000)
    await shot("full")
    await page.evaluate("void (IDBObjectStore.prototype.put = window.room)")
    await page.wait_for_function("(async () => (await stored('line', 'readonly', store => store.count())) >= line.queue.length - 20 && line.queue.length > 20)()", timeout=60000)  # each second brings some more, and what was refused is there too
    await page.wait_for_function("document.querySelector('#life').textContent.includes('s wait on this phone')", timeout=60000)
    await asyncio.sleep(4)
    await shot("lost")
    await page.context.set_offline(False)
    network.turn(True)
    await sounds("back")
    await says("The tests pass.")
    await state("Listening")
    await shot("back")
    network.turn(False)  # the phone has its network, and the Mac is gone
    await sounds("down")
    await state("Your Mac does not answer")
    await shot("down")
    network.turn(True)
    await state("Listening")
    await page.emulate_media(color_scheme="dark")
    await page.evaluate("hear(call, { is_: 'beside', text: 'Can I have some more juice, please?' })")
    await asyncio.sleep(1)
    await shot("dark")
    await page.click("#set")
    await asyncio.sleep(1)
    await shot("sheet")
    await page.click("#only")
    await until("that each voice counts", lambda: yard.told("all"))
    await page.click("#sheet .wide")
    said = [one[3].lower() for one in yard.log("message")]
    assert len(said) == 2 and "count all the files of the project" in said[0] and "run all the tests again" in said[1], said
  played, whole = await page.evaluate("played"), len(yard.services.read)
  voice = sum(seconds for kind, seconds in played if kind == "voice")
  assert abs(voice - whole) < 0.05, f"{voice} s of the voice sound, and {whole} s were read"
  await page.evaluate("() => { $('voice').value = 'Camille'; $('voice').onchange(); }")
  await until("the voice that he picked", lambda: any('"Camille"' in one.read_text() for one in (yard.home / "furb.toml", *yard.home.glob("sessions/*/furb.toml"))))
  await page.evaluate("() => { $('voice').value = 'Marie'; }")  # as a page that knows nothing yet of what he asked for by speaking
  await page.wait_for_function("$('voice').value === 'Camille'", timeout=20000)
  assert not errors and not await page.query_selector("#feed .error"), errors or await page.text_content("#feed")
  network.server.close()


async def pages(folder):
  from playwright.async_api import async_playwright
  folder.mkdir(parents=True, exist_ok=True)
  hears = free()
  model = await asyncio.create_subprocess_exec("uv", "run", "-q", "--script", HERE / "fake_hearing.py", str(hears), stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)
  try:
    assert await model.stdout.readline() == b"ready\n", "the model that writes speech down does not start"
    quiet = lambda seconds: bytes(int(seconds * 16000) * 2)
    talk = quiet(3) + speech("Please count all the files of the project.") + quiet(32) + speech("And now run all the tests again.") + quiet(60)
    with wave.open(str(BASE / "talk.wav"), "wb") as file:
      file.setparams((1, 2, 16000, 0, "NONE", None))
      file.writeframes(talk)
    async with async_playwright() as play:
      for name, webkit in ("Chromium", False), ("WebKit", True):
        words = FILES if webkit else ['say("I count them.")\nask(str, "count the files", "main")', 'say("There are forty two.")', 'say("The tests pass.")']
        flags = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={BASE / 'talk.wav'}%noloop", "--autoplay-policy=no-user-gesture-required"]
        browser = await (play.webkit.launch() if webkit else play.chromium.launch(args=flags))
        async with Yard(name, [], words, ['await bash("sleep 9")\nanswer("42")'], model=f"http://127.0.0.1:{hears}/") as yard:
          await seen(yard, browser, BASE / "talk.wav", folder, webkit)
        await browser.close()
        print(f"the page in {name}: holds", flush=True)
  finally:
    os.killpg(model.pid, signal.SIGTERM)
    await model.wait()
  print(f"pictures: {folder}")


async def phoned(folder):
  """The app itself on an iPhone of the simulator, with a talk in the place of its microphone. The network goes in the middle of it, and then the app ends with words that nobody had."""
  folder.mkdir(parents=True, exist_ok=True)

  async def run(*words):
    one = await asyncio.create_subprocess_exec(*map(str, words), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    said = (await one.communicate())[0].decode()
    assert not one.returncode, f"{' '.join(map(str, words))[:200]}: {said[-2000:]}"
    return said.strip()

  sim, built, hears = functools.partial(run, "xcrun", "simctl"), TMP / "furb-voice-app", free()
  await run("xcodebuild", "-quiet", "-project", HERE / "app/Voice.xcodeproj", "-scheme", "Voice", "-destination", "generic/platform=iOS Simulator", "-derivedDataPath", built, "build")
  phone = (await sim("create", f"furb voice {os.getpid()}", "iPhone 18 Pro")).splitlines()[-1]
  # A simulator holds 11 GB. This one ends it once this program is gone, also by a kill.
  ends = subprocess.Popen(["sh", "-c", 'cat; xcrun simctl shutdown "$0"; xcrun simctl delete "$0"', phone], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
  model = await asyncio.create_subprocess_exec("uv", "run", "-q", "--script", HERE / "fake_hearing.py", str(hears), stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)
  try:
    await sim("bootstatus", phone, "-b")
    await sim("install", phone, built / "Build/Products/Debug-iphonesimulator/Voice.app")
    await sim("privacy", phone, "grant", "microphone", APP)
    await sim("ui", phone, "appearance", "light")
    assert await model.stdout.readline() == b"ready\n", "the model that writes speech down does not start"
    quiet = lambda seconds: bytes(int(seconds * 16000) * 2)
    first, second, third = map(speech, ("Please count all the files of the project.", "And now run all the tests again.", "Then close the old branch."))
    for name, talk in ("talk", quiet(4) + first + quiet(45) + second + quiet(45) + third + quiet(60)), ("quiet", quiet(60)):
      with wave.open(str(BASE / f"{name}.wav"), "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", None))
        file.writeframes(talk)
    words = ['say("I count them.")\nask(str, "count the files", "main")', 'say("There are forty two files in it.")', 'say("The tests pass.")', 'say("The branch is closed.")']
    async with Yard("App", [], words, ['await bash("sleep 9")\nanswer("42")'], model=f"http://127.0.0.1:{hears}/") as yard:
      network = Network(yard.port)
      await network.start()
      shot = lambda name: sim("io", phone, "screenshot", folder / f"app-{name}.png")
      opens = lambda talk, *more: sim("launch", "--terminate-running-process", phone, APP, *more, *["-sound", BASE / f"{talk}.wav", "-talks", "YES"] * bool(talk))
      kept = pathlib.Path(await sim("get_app_container", phone, APP, "data")) / "Library/Application Support/line"

      async def keeps():
        """What he says with no connection stands on the phone. The clock of the simulator is no witness: under load the talk came four seconds late."""
        size = lambda: kept.stat().st_size if kept.exists() else 0
        await until("his words on the phone", size, 90)
        sizes, began = {size(): time.monotonic()}, time.monotonic()
        while time.monotonic() - max(sizes.values()) < 3:
          sizes.setdefault(size(), time.monotonic())
          await asyncio.sleep(0.03)
        long = max(sizes.values()) - began
        assert len(sizes) > 1.5 * long + 2, f"what he said was written down {len(sizes)} times in {long:.1f} s, so an app that ends loses the last second"

      said, told = lambda: [one[3].lower() for one in yard.log("message")], lambda: [one[2] for one in yard.log("say", True)]
      await opens("", "-address", f"http://127.0.0.1:{network.port}/")  # it keeps the address from here on
      await asyncio.sleep(3)
      await shot("start")
      await opens("talk")
      await asyncio.sleep(8)
      await shot("hearing")
      await until("his first words", said)
      await asyncio.sleep(5)
      await shot("works")
      await until("the answer", lambda: len(told()) > 1)
      await asyncio.sleep(2)
      await shot("answered")
      network.turn(False)
      await keeps()
      assert len(said()) == 1, said()
      await shot("lost")
      network.turn(True)
      await until("what he said with no network", lambda: len(said()) == 2)
      await until("its answer", lambda: len(told()) > 2)
      await sim("ui", phone, "appearance", "dark")
      await asyncio.sleep(3)
      await shot("dark")
      network.turn(False)
      await keeps()
      await sim("terminate", phone, APP)
      network.turn(True)
      await opens("quiet")
      await until("what he said before the app ended", lambda: len(said()) == 3)
      await asyncio.sleep(6)
      await shot("again")
      heard = said()
      assert len(heard) == 3 and all(one in text for one, text in zip(("count all the files", "run all the tests", "close the old branch"), heard)), heard
      network.server.close()
    print("the app: holds")
  finally:
    os.killpg(model.pid, signal.SIGTERM)
    await model.wait()
    ends.stdin.close()
    await asyncio.to_thread(ends.wait)
  print(f"pictures: {folder}")


async def tells(yard, phone, sound_of, text, what, most):
  """He says a text. Gives what the voice says next, and after how many seconds."""
  yard.services.texts.append(text)
  sent, known = len(phone.told("sent")), len(phone.texts("furb"))
  await phone.speak(sound_of, 2.5)
  await until("his words", lambda: len(phone.told("sent")) > sent)
  at = [at for at, event in phone.events if event["is_"] == "sent"][-1]
  if what:
    await until(what, lambda: len(phone.texts("furb")) > known, most)
    return phone.texts("furb")[known], [at for at, event in phone.events if event["is_"] == "furb"][known] - at


def talked(phone, start):
  for at, event in phone.events:
    if event["is_"] in ("sent", "furb"):
      print(f"{at - start:6.1f} s  {'he   ' if event['is_'] == 'sent' else 'voice'}  {event['text']}")


async def views(name, plants=()):
  """One talk in which he asks for the view of the voice and gives ideas. What is wrong with it."""
  async with Yard(name, [], [], plants=plants, real=True) as yard:
    phone, start, faults = Phone(yard), time.monotonic(), []
    says = functools.partial(tells, yard, phone, speech("Please look at this folder and tell me about it."))
    # What the voice itself gave to another agent or session. A kit that looks for itself has nobody as its author.
    given = lambda: [words for kind in ("ask", "say", "bash") for words in yard.log(kind, True) if words[0] and (words[1].startswith("to=") if kind == "bash" else words[1] not in ("", "@people"))]
    await phone.call()
    try:
      await says("J'ai une idée pour ce projet : un seul agent par dossier, et pas de chef. Fais-en un plan dans plan.md.", "what begins", 90)
      await until("his idea in other hands", given, 60)
      for text in ("Et pendant qu'il y travaille, toi, qu'est-ce que tu penses de mon idée ?", "Et à ton avis, il vaut mieux des tests rapides ou des tests complets ?"):
        before = len(given())
        said, late = await says(text, "its view", 90)
        await until("the end of its reply", lambda: yard.log("reply", True) and len(yard.log("reply", True)) == sum(words[0].startswith("reply") for words in yard.log("done")))
        faults += [f"it answers late: {said} after {late:.1f} s"] * (late > 20)
        faults += [f"a question for its own view goes to somebody else: {given()[before:]}"] * (len(given()) > before)
      before = len(given())
      await says("Autre idée : mets aussi un schéma dans le plan. Dis-moi aussi ce que tu en penses.", "its view", 90)
      await until("the second idea in other hands", lambda: len(given()) > before, 60)
    except AssertionError as why:
      faults.append(str(why))
    await phone.drop()
    talked(phone, start)
  return faults


async def view():
  """A question for its own view is answered at once by the voice alone, while an idea is passed on. With a rule that hands it on, the same talk fails."""
  rule = next(line for line in (HERE / "agent.py").read_text().splitlines(True) if line.startswith("- When he asks what you think"))
  bad = await views("view")
  print("\n".join(bad) or "view: holds", flush=True)
  seen = await views("viewplant", [("agent.py", rule, '- When he asks what you think, ask(str, his question, "main") with no await, and say what comes of it.\n')])
  print(f"view: planted, and seen: {seen[0][:300]}" if any("goes to somebody else" in one for one in seen) else f"view: planted, and NOT SEEN: {seen}")
  return bool(bad) or not any("goes to somebody else" in one for one in seen)


async def real():
  """A talk in French with a real model. What it says is judged by laws, and told whole with its seconds, for a person to judge."""
  made = Yard("real", [], [], real=True)
  for n in range(3):
    (made.room / f"part{n}.csv").write_text("name,age\nada,36\n")  # before furb begins, which reads the folder then
  async with made as yard:
    phone, start, sound_of = Phone(yard), time.monotonic(), speech("Please look at this folder and tell me about it.")
    await phone.call()
    says = functools.partial(tells, yard, phone, sound_of)
    works = lambda: len(yard.log("ask", True)) > sum(words[0].startswith("ask") for words in yard.log("done"))
    faults = []
    try:
      first, late = await says("Salut, tu peux me dire combien il y a de fichiers dans ce dossier ?", "a first answer", 90)
      faults += [f"it answers late: {first} after {late:.1f} s"] * (late > 20)
      await until("the count", lambda: any("3" in one or "trois" in one.lower() for one in phone.texts("furb")), 60)
      known = len(phone.texts("furb"))
      await says("Attends, je cherche un truc, dis rien.", None, 0)
      await asyncio.sleep(12)
      faults += [f"it speaks while he looks for something: {phone.texts('furb')[known:]}"] * (len(phone.texts("furb")) > known)
      first, late = await says("Écris-moi un module Python qui lit ces fichiers et calcule l'âge moyen, avec des tests complets, et lance-les.", "what begins", 90)
      await until("the work in other hands", lambda: yard.log("ask", True), 30)
      faults += [f"what begins comes late: {late:.1f} s"] * (late > 20)
      first, late = await says("Et au fait, c'est quoi la capitale de l'Australie ?", "an answer beside the work", 90)
      faults += [f"no quick answer beside the work: {first} after {late:.1f} s"] * ("canberra" not in first.lower() or late > 20)
      known = len(phone.texts("furb"))
      await says("D'accord, merci.", None, 0)
      await asyncio.sleep(12)
      faults += [f"it answers a thank you: {phone.texts('furb')[known:]}"] * (works() and len(phone.texts("furb")) > known)
      await until("the end of the work", lambda: not works(), 400)
      known = len(phone.texts("furb"))  # what he heard while its answer was late is not what came of it
      await until("what came of it", lambda: len(phone.texts("furb")) > known, 60)
      known = len(phone.texts("furb"))
      yard.furb("say", 'Ask me with ask(bool, "May I delete part2.csv?", "@people"), and do what the answer says.')
      await until("the question", lambda: len(phone.texts("furb")) > known, 90)
      await says("Oui, vas-y, supprime-le.", None, 0)
      await until("his answer", lambda: yard.log("answered", agent="main"), 60)
      faults += [f"his answer is {yard.log('answered', agent='main')}"] * (yard.log("answered", agent="main")[0][2] is not True)
      await until("the end of the file", lambda: not (yard.room / "part2.csv").exists(), 60)
      await asyncio.sleep(8)
    except AssertionError as why:
      faults.append(str(why))
    await phone.drop()
    talked(phone, start)
    for text, asked, spoke in yard.waits():
      print(f"  {asked or 0:5.1f} s until the model was asked, {f'then {spoke:.1f} s until the voice spoke' if spoke else 'and the voice stayed quiet'}: {text[:60]}")
      faults += [f"something held his words for {asked:.1f} s before a model was asked: {text}"] * bool(asked and asked > 3)
    faults += [f"he says tu, and it says vous: {text}" for text in phone.texts("furb") if "vous" in text.lower()]
    for text in phone.texts("furb"):
      faults += [f"it begins with a word that says nothing: {text}"] * bool(re.match(r"(d'accord|ok|okay|très bien|ça marche|compris|noté|parfait)\b", text.lower().replace("’", "'")))
      faults += [f"not made to be heard: {text}"] * (len(text) > 350 or bool(re.search(r"`|http|/|\*\*|\n-|\bmain\b", text)))
    faults += [f"it raises: {text[-600:]}" for text in {words[-1] for words in yard.log("say", True) if "Traceback" in str(words[-1])}]
  print("\n".join(faults) or "real: holds")
  return bool(faults)


def past(base):
  """What the server of the page printed last, and what each agent heard, said, asked and ran, for who repairs a case that broke."""
  lines = [f"  the server: {path.read_text()[-600:].strip()}" for path in (base / "h/sessions").glob("*/voice/jobs/*/out")]
  for path in sorted(path for path in (base / "h/sessions").rglob("log") if path.is_file()):
    with contextlib.suppress(sqlite3.Error), contextlib.closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as db:
      rows = db.execute("select said from entry where kind in ('message', 'say', 'ask', 'answered', 'bash', 'stop') or kind = 'done' and said like '%raceback%' order by at desc, row desc limit 16")
      lines += [f"  {path.parent.name[-12:]}: {said[:260]}" for said, in rows][::-1]
  return "\n".join(lines)


async def played(case, name, plant=None):
  """Play a case, and give why it broke, and whether it came to its first step: a planted fault is not seen by a case that never began."""
  began = False
  try:
    async with Yard(name, *CASES[case], plants=[*SET.get(case, ()), *[NEVER] * (case not in (late, known)), *[plant] * bool(plant)]) as yard:
      phone = Phone(yard)
      await phone.call()
      began = True
      PLANTED.set(bool(plant))
      try:
        await case(yard, phone)
      except Exception as why:
        raise AssertionError(f"{why}\n  the phone: {phone.stands()}. The case itself stood still for {max(STALLS, default=0):.1f} s at most") from why
      finally:
        await phone.drop()
  except Exception as why:
    return f"{type(why).__name__} {why}"[:900], began
  return None, True


STALLS = []  # for how long the loop of this program did not run, when that was over a second: a phone that is silent for 12 s is gone for the server


async def watch():
  while True:
    began = time.monotonic()
    await asyncio.sleep(0.1)
    if (gone := time.monotonic() - began) > 1:
      STALLS.append(gone)


async def main(names):
  known = {case.__name__: case for case in CASES}
  plants = [plant for plant in PLANTS if not names or f"{plant[0].__name__}+" in names]
  names = [*dict.fromkeys(name.rstrip("+") for name in names)]  # a case that is named twice would play twice in one folder
  if wrong := set(names) - {*known}:
    return f"no case {sorted(wrong)}: they are {[*known]}"
  if gone := [old for _, file, old, _ in PLANTS if (HERE / file).read_text().count(old) != 1]:
    return f"the place of these planted faults is gone: {gone}"
  for _, file, old, new in PLANTS:  # one that is no program ends the server before its case began, which says nothing on the case
    try:
      file.endswith(".py") and compile((HERE / file).read_text().replace(old, new), file, "exec")
    except SyntaxError as why:
      return f"a planted fault in {file} is no program: {new!r}: {why}"
  other = HERE.parent / "dictation/terms.py"  # each kit can stand alone, so both hold it
  if other.exists() and other.read_text() != (HERE / "terms.py").read_text():
    return "terms.py is not the one of the kit dictation: a change of one belongs into both"
  few, bad, watcher = asyncio.Semaphore(max(2, min(5, os.cpu_count() // 2))), 0, asyncio.ensure_future(watch())

  async def one(case, name, plant=None):
    nonlocal bad
    async with few:
      began, (why, ran) = time.monotonic(), await played(case, name, plant)
    good = bool(why) == bool(plant) and ran
    bad += not good
    label = f"planted in {plant[0]}: {plant[2].strip()[:60] or 'nothing'!r}" if plant else "holds" if good else why
    print(f"{case.__name__}: {label}{'' if good or not plant else ' IS NOT SEEN'} ({time.monotonic() - began:.1f} s)", flush=True)
    if why and not (plant and ran):
      print(why, past(BASE / name), flush=True)
    if good:
      await asyncio.to_thread(remove, BASE / name)

  those = [*[(known[name], name) for name in names or known], *[(case, f"plant{at}", plant) for at, (case, *plant) in enumerate(plants)]]
  await asyncio.gather(*[one(*this) for this in (those if names else kills.share(those))])
  watcher.cancel()
  return f"{bad} faults, see {BASE}" if bad else 0


if __name__ == "__main__":
  if not os.path.exists(FURB):
    sys.exit(f"{FURB} is not built")
  for old in BASE.parent.glob("[0-9]*"):  # what broke stays until the next run. The name is the process of the run, so one that goes on keeps its folder
    if old == BASE or subprocess.run(["ps", "-p", old.name], capture_output=True).returncode:
      remove(old)
  # A session takes each new text of a kit at once, and begins its programs again: with the tree itself, a save of another agent brought back what a
  # planted fault had kept away. So all of a run stands on the texts of its first moment.
  for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "kits":
    shutil.copytree(ROOT / part, BASE / "texts" / part, ignore=shutil.ignore_patterns("__pycache__"))
  if shows := {"page": pages, "app": phoned}.get(sys.argv[1] if sys.argv[1:] else ""):
    bad = asyncio.run(shows(pathlib.Path(sys.argv[2] if sys.argv[2:] else TMP / "furb-voice-pictures")))
  else:
    bad = asyncio.run(real() if "real" in sys.argv else view() if "view" in sys.argv else main(sys.argv[1:]))
  if not bad:
    remove(BASE)
  sys.exit(bad)
