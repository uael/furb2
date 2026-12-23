"""room: the session as its voice sees it. It is a client of the socket like any window: it reads the log, and says what a person said in his name."""
import asyncio, json, math, os, pwd, secrets, shlex, subprocess, time

DONE = "say", "answer", "stop", "forget", "first_programs", "commands"  # what is over once the log holds it
# After how many seconds an answer is late, and how many times as long he waits before he hears of it again: 30 s, 90 s, 4.5 min, 13 min. On the day
# from which this comes he asked after 3 and after 4 minutes whether his question had gone out.
LATE, MORE = 30, 3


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
        subprocess.Popen([self.furb, "serve", self.folder], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log, start_new_session=True)

  def put(self, **line):
    if self.out:
      self.out.write(json.dumps(line).encode() + b"\n")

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

  def since(self, agent, name):
    return ago(time.time() - self.at[agent, name])

  def doing(self, agent, seen=()):
    """What an agent does now for those who wait for it, through each agent that it asked. Nothing when it waits for a person alone, who knows it."""
    names = {name for those in self.waits.get(agent, {}).values() for name in those} | {name for who, name in self.open if who == agent and name.startswith("reply")}
    for name in sorted(names):
      match self.open.get((agent, name)):
        case ["ask", _, to, *_]:
          if to[:1] != "@" and to not in (*seen, agent):
            yield from (f"{'' if one.startswith('the agent ') else f'the agent {to}: '}{one}" for one in self.doing(to, (*seen, agent)))
        case ["bash", _, command, *_]: yield f"the command `{command[:200]}` runs, since {self.since(agent, name)}"
        case ["reply", *_]: yield f"it thinks, since {self.since(agent, name)}"
        case [kind, *_]: yield f"{kind} runs, since {self.since(agent, name)}"

  def late(self):
    """Give the voice what he has waited for too long, so he need not ask. What he was told of a wait is kept, so a new start tells it once too."""
    if not self.out or self.ill or any(name.startswith("reply") for name in self.own):
      return
    waited = {name: time.time() - self.at[self.agent, name] for name in self.own}
    steps = {name: int(math.log(gone / LATE, MORE)) for name, gone in waited.items() if gone >= LATE}
    told, lines = self.store["late"] or {}, []
    if all(step <= told.get(name, -1) for name, step in steps.items()):
      return
    for name in steps:
      kind, _, first, *words = self.own[name]
      if kind == "ask":
        if doing := [*self.doing(first)]:
          lines.append(f'"{words[1][:300]}", since {ago(waited[name])}: {"the main agent" if first == "main" else f"the agent {first}"} works on it. Now {", and ".join(doing)}.')
      elif kind == "bash" and first.startswith("to="):
        lines.append(f'"{words[0][:300]}", since {ago(waited[name])}: the session {shlex.split(first.partition("; day=")[0])[0][3:]} was asked, and its answer is not there yet.')
      else:
        lines.append(f"{kind} {first[:200]}, since {ago(waited[name])}: you run it yourself.")
    if lines:
      self.store["late"] = steps
      self.put(key="voice-late-" + "-".join(f"{name}.{step}" for name, step in steps.items()), to=self.agent, about="late", say="He waits for this and has heard nothing for a while:\n- "
        + "\n- ".join(lines) + "\n[Tell him now in one short sentence who works on it and since when, and what goes on there if that means something to him. When he wanted quiet, your program is pass.]")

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
      case {"older": _} if self.proof and not self.proof.done(): self.proof.set_result(True)

  def entry(self, agent, row, cause, said, at=0, undone=None, **_):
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
      return
    match kind, w:
      case "message", [who, to, about, _] if not cause and who[0] == "@" and to != "@people":
        if about.startswith("question "):
          self.put_at[about] = row
        elif about != "late":
          self.asked, self.store["spoken"] = True, about.startswith("voice")
          self.spoke = row
      case ("say", [by, to, _, text]) | ("ask", [by, to, _, text, *_]) if cause and to in ("", "@people", self.who)[kind == "ask":] and not str(by).startswith("command"):
        self.asked = False
        self.says(row, text)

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
    self.put(before=0, most=0)
    try:
      return await asyncio.wait_for(self.proof, 3)
    except TimeoutError:
      return False
