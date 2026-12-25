"""room: the session as its voice sees it. It is a client of the socket like any window: it reads the log, and says what a person said in his name."""
import asyncio, json, math, os, pwd, re, secrets, subprocess, threading, time

DONE = "say", "answer", "stop", "forget", "first_programs", "commands", "bound"  # what is over once the log holds it
# After how many seconds an answer is late, and how many times as long he waits before he hears of it again: 30 s, 90 s, 4.5 min, 13 min. A person
# asked after 3 and after 4 minutes whether his question had gone out.
LATE, MORE = 30, 3
DUE = 10  # the seconds after his last words in which their answer goes before what came of something else. With 45, on a busy Mac whose reply took 77 s, a text that was ready stood there with no voice
NEWS = 600  # the seconds that the oldest word of the others waits before he hears the news of it, so ten things that end at once are one talk


def ago(seconds):
  return f"{seconds:.0f} s" if seconds < 90 else f"{seconds / 60:.0f} min" if seconds < 5400 else f"{seconds / 3600:.1f} h"


class Room:
  def __init__(self, session, folder, furb, agent, store, says):
    self.session, self.folder, self.furb, self.agent, self.store, self.says = session, folder, furb, agent, store, says
    self.who, self.rows, self.asked = "@" + pwd.getpwuid(os.getuid()).pw_name, {}, False  # the name that the session gives the owner of its socket, and the last row that came of each agent
    self.at = {}  # since when each open call runs
    self.open, self.waits, self.why, self.halted, self.config = {}, {}, {}, {}, {}
    self.down, self.out, self.proof, self.began = "furb starts", None, None, 0
    self.changed, self.known = asyncio.Event(), asyncio.Event()
    self.passed, self.put_at, self.spoke, self.given = set(), {}, 0, {}  # the questions of others: which the voice has, since which entry, and his last words
    self.his, self.fresh, self.due = {}, False, 0  # which replies his words began, whether the next one is such, and until when an answer to his last words is due

  async def live(self):
    """Read the session for as long as it stands, across each end of its daemon."""
    while self.session.exists():
      try:
        reader, self.out = await asyncio.open_unix_connection(self.session / "socket", limit=1 << 26)
      except OSError:
        self.start()
        await asyncio.sleep(0.3)
        continue
      try:
        told = self.store["told"]
        self.put(entries=self.rows or ({self.agent: told} if told else {}), last=0)
        self.flush()
        self.passed.clear()
        async for line in reader:
          if line[-1:] != b"\n":  # furb ended within it. The next one sends it whole
            break
          self.down = None
          self.take(json.loads(line))
          self.changed.set()
      except OSError:
        pass
      finally:
        self.out.close()
        self.out, self.down = None, "furb starts again"
        self.changed.set()

  def start(self):
    """Nobody else may be there to start a daemon. One that finds another at work ends by itself."""
    if time.monotonic() - self.began > 5:
      self.began = time.monotonic()
      with open(self.session / "daemon.log", "a") as log:
        daemon = subprocess.Popen([self.furb, "serve", self.folder], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log, start_new_session=True)
      threading.Thread(target=daemon.wait, daemon=True).start()  # or it stays as a dead child once it ends

  def put(self, **line):
    if self.out:
      self.out.write(json.dumps(line).encode() + b"\n")

  def calls(self, now):
    """Tell the voice that a call stands, or that it is over, so a model waits ready for his words. No model is asked for it."""
    if self.out and bool(self.store["call"]) != now:
      self.store["call"] = now
      self.put(key="voice-" + secrets.token_hex(8), to=self.agent, command=f"/in_call {'yes' if now else 'no'}")

  def sets(self, key, value):
    """Set something in his name, as a command that he types. It holds here at once, so that no phone is told the old value meanwhile."""
    self.config[key] = value
    self.put(key="voice-" + secrets.token_hex(8), to=self.agent, command=f"/config {key} {value}")

  def flush(self):
    """Say what the log does not hold yet. A key counts once, so a line that is said again changes nothing."""
    for key, about, text in self.store.box():
      self.put(key=key, to=self.agent, say=text, about=about)

  def passes(self):
    """Give the voice each open question of another agent to him, so he hears it. A key counts once, so a question that is given again changes nothing."""
    for (agent, name), (kind, _, to, *words) in [*self.open.items()]:
      if kind == "ask" and agent != self.agent and to in ("@people", self.who) and self.out and (agent, name) not in self.passed:
        self.passed.add((agent, name))
        # What choose() says of each answer stands beside the question, for any client.
        said = next((one for one in words[2:3] and words[2] if isinstance(one, dict)), {})
        if said.get("state"):
          continue  # it says how its agent stands, such as which jobs it has, and nobody is asked anything
        best, until = said.get("best", []), said.get("until")
        looks = "".join(f"\n- {one}{' (recommended)' * (one in best)}{f': {does}' * bool(does)}" for one, (does, _) in said.get("looks", {}).items())
        if until:
          looks += f"\nWhen he says nothing, {' and '.join(best)} holds at {time.strftime('%H:%M', time.localtime(until))}."
        give = f'await bash("curl -s 127.0.0.1:{self.config["kits.voice.port"]}/answer/{agent}/{name} -d @-", VALUE)'
        self.put(key=f"voice-{agent}-{name}", to=self.agent, about=f"question {agent}/{name}", say=f"{words[1]}{looks}\n[Ask him this now, in your words{', with its answers and the one that is recommended' * bool(looks)}. "
          f"Once he decided, and never before, give it with {give}, where VALUE is the JSON of {words[0]}. It returns what came of it.]")

  @property
  def own(self):
    """What the voice itself waits for. What a kit runs there for itself has no author, such as the server of the page or a copy of the files."""
    return {name: said for (agent, name), said in self.open.items() if agent == self.agent and (said[1] is not None or said[0] == "reply")}

  def busy(self, agent, seen=()):
    """Whether something goes on for those who wait for an agent, through each agent that it asked. What waits for a person alone, who knows it, is nothing."""
    names = {name for those in self.waits.get(agent, {}).values() for name in those} | {name for who, name in self.open if who == agent and name.startswith("reply")}
    for name in names:
      match self.open.get((agent, name)):
        case ["ask", _, to, *_]:
          if to[:1] != "@" and to not in (*seen, agent) and self.busy(to, (*seen, agent)):
            return True
        case [_, *_]: return True
    return False

  def late(self):
    """Whether he has now waited too long for something, for the first time or for three times as long. What he was told of a wait is kept, so a new start tells it once too."""
    own = self.own
    if not self.out or self.ill or any(name.startswith("reply") for name in own):
      return False
    waited = {name: time.time() - self.at[self.agent, name] for name, said in own.items() if said[0] != "ask" or self.busy(said[2])}
    steps = {name: int(math.log(gone / LATE, MORE)) for name, gone in waited.items() if gone >= LATE}
    told = self.store["late"] or {}
    if all(step <= told.get(name, -1) for name, step in steps.items()):
      return False
    self.store["late"] = steps
    return True

  def news(self):
    """What the others told people in the room and he never heard, once the oldest of it has waited long enough. Who gives it to the voice empties it."""
    rows = self.store["news"] or []
    return "\n".join(f"- {time.strftime('%H:%M', time.localtime(at))} {who}: {text}" for at, who, text in rows) if rows and time.time() - rows[0][0] >= NEWS else ""

  async def answers(self, agent, name, text):
    """Answer in his name what another agent asked. He must have spoken since the voice has the question, so no agent decides for him."""
    if self.spoke <= self.put_at.get(f"question {agent}/{name}", 0):
      return "Not given: he said nothing since this question came. Ask him with say(), and end your program: his words wake you."
    values = [text]
    try:
      values.insert(0, json.loads(text))
    except ValueError:
      pass
    for value in values:
      key = "voice-" + secrets.token_hex(8)
      self.given[key] = asyncio.get_running_loop().create_future()
      self.put(key=key, to=agent, answer=name, value=value)
      try:
        why = await asyncio.wait_for(self.given[key], 10)
      except TimeoutError:
        return "Not given: furb does not answer now. Give it again."
      finally:
        del self.given[key]
      if not why:
        return "His answer is given."
    return f"Not given: {why}"

  def take(self, line):
    match line:
      case {"entry": entry}: self.entry(**entry)
      case {"open": entries}:
        self.open = {(one["agent"], f"{one['said'][0]}{one['row']}"): one["said"] for one in entries}
        self.at = {(one["agent"], f"{one['said'][0]}{one['row']}"): one["at"] for one in entries}
      case {"waits": now}: self.waits.update(now)
      case {"agents": now}:
        for name in [name for name, about in now.items() if about is None]: self.waits.pop(name, None)
      case {"flow": [agent, name, text]} if name.startswith("reply"):
        for said in text.splitlines():
          if said.startswith('{"waits"'): self.why[agent, name] = json.loads(said)["waits"]
          elif said.startswith('{"text"'): self.why.pop((agent, name), None)
      case {"halted": now}: self.halted = dict(now)
      case {"config": now}:
        self.config = {one["key"]: one["value"] for one in now["keys"]}
        self.known.set()
      case {"kept": key} | {"refused": key} if key in self.given: self.given[key].done() or self.given[key].set_result(line.get("why", ""))
      case {"kept": key}: self.store.sent(key)
      case {"past": _} if self.proof and not self.proof.done(): self.proof.set_result(True)

  def answering(self):
    """Whether the answer to his last words is still to come. A model that a limit holds up keeps nothing else from him for long."""
    return self.due > time.time()

  def entry(self, agent, row, cause, said, at=0, undone=None, line=None, **_):
    self.rows[agent], (kind, *w) = row, said
    if undone:
      self.open.pop((agent, f"{kind}{row}"), None)  # it never was, so nobody waits for it
      return
    if cause and kind not in DONE:
      self.open[agent, f"{kind}{row}"], self.at[agent, f"{kind}{row}"] = said, at
    ends = {"done": 0, "answered": 1, "stop": 1 if cause else 0}.get(kind)
    if ends is not None:
      self.open.pop((agent, w[ends]), None)
      self.at.pop((agent, w[ends]), None)
      self.why.pop((agent, w[ends]), None)
    if agent != self.agent:
      match kind, w:
        case "say", [by, to, _, text] if cause and to in ("", "@people", self.who) and not str(by).startswith("command"):
          self.store["news"] = [*(self.store["news"] or []), [at, agent, text[:600]]][-30:]
        case "message", [who, _, about, _] if not cause and who == self.who and not about.startswith(("voice", "question", "news")):
          self.store["news"] = []  # he types, so he sits at the window that shows all of it
      return
    match kind, w:
      case "message", [_, _, "news", _] if not cause: self.asked = True  # the server said it, so it is no word of his
      case "message", [who, to, about, _] if not cause and who[0] == "@" and to != "@people":
        if about.startswith("question "):
          self.put_at[about] = row
        else:
          self.asked, self.store["spoken"] = True, about.startswith("voice")
          self.spoke, self.fresh, self.due = row, True, at + DUE
      case ("say", [by, to, _, text]) | ("ask", [by, to, _, text, *_]) if cause and to in ("", "@people", self.who)[kind == "ask":] and not str(by).startswith("command"):
        self.asked = False
        reply = int((re.match(r"reply(\d+)", line or "") or [0, 0])[1])
        if reply > self.spoke:
          self.due = 0
        self.says(row, text, 0 < reply < self.spoke and not self.his.get(reply, True), at)
      case "reply", _ if cause:
        self.his[row], self.fresh = self.fresh, False
      case "done", [name, *_] if name.startswith("reply") and int(name[5:]) > self.spoke:
        self.due = min(self.due, at + 2)  # what it says stands in the log just behind its end, and it can say nothing

  @property
  def works(self):
    """Whether an agent thinks or works for him. What waits for a person, or for a moment, is no work, and neither is what was left to run,
    such as a server of his project."""
    waited = [(agent, one) for agent, those in self.waits.items() for names in those.values() for one in names]
    own = [(self.agent, name) for name in self.own]
    replies = [name for name in self.open if name[1].startswith("reply")]
    # An ask is the work of who was asked, whose own calls stand here too.
    return any(self.open[name][0] != "ask" for name in waited + own + replies if name in self.open)

  @property
  def ill(self):
    """Why nothing goes on, in words for him."""
    return self.down or self.halted.get(self.agent)

  async def proves(self):
    """Whether the session answers now. Only then does what it last said of its work count."""
    if not self.out:
      return False
    self.proof = asyncio.get_running_loop().create_future()
    self.put(view="main", before={}, most=1)
    try:
      return await asyncio.wait_for(self.proof, 3)
    except TimeoutError:
      return False
