"""night: does work go on alone while limits, a lost network, hung replies and kills come, and does each item end or name who must act?

The real furb runs with the real kit claude. A stand-in for Claude Code reads the past that it is given, works on the item whose turn it is,
and meets the weather of the moment. Three agents always have open items. Each item is three commands that append a line, then an answer.
Meanwhile the daemon, the keepers and what asks the model are killed. The hours are compressed: a limit lasts 2 seconds, and Claude is
asked again after 2 seconds of silence. A person answers a question 20 seconds after it came: with nobody to answer, six questions once held
all six items after 22 minutes, and the rest of eight hours played nothing. In the morning the weather is clear, and he answers at once.

  python3 xtask/check/night.py [seconds] [seed]
  python3 xtask/check/night.py --plant    the control: furb is told late that Claude is silent, and the check must see it

The laws: at each moment each open ask names what it waits on, and a reply that has nothing says why and until when. In the morning each
item is answered or a question to the people names it. Then each has its one right answer, and each line stands once."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.night]
# when = "after"
# builds = true
# args = ["30", "6"]
# [tool.furb.nightly]
# when = "after"
# builds = true
# args = ["--plant"]
# ///
import collections, json, os, pathlib, re, shutil, signal, socket, subprocess, sys, time

SILENT = 20  # the most seconds for which a reply may have nothing and say nothing: furb itself speaks after 2, and a machine at a load of 230 took 5 to start its two programs
SKIES = ["clear"] * 6 + ["limit", "both", "offline", "busy", "cut", "hang", "out"]

def play(folder):
  """One process of Claude Code."""
  words, sky = sys.argv, json.loads((folder / "sky").read_text())
  with open(folder / "met", "a") as met: met.write(sky + "\n")
  tell = lambda **event: print(json.dumps(event), flush=True)
  fails = lambda why, status=None: tell(type="result", is_error=True, result=why, api_error_status=status)
  if sky == "both" or sky == "limit" and os.environ["CLAUDE_CODE_OAUTH_TOKEN"] == "a":
    window = {"status": "rejected", "resetsAt": int(time.time()) + 2}
    tell(type="rate_limit_event", rate_limit_info={**window, "unifiedWindows": {"five_hour": window}})
    return fails("You have hit your limit")
  if sky == "offline": return fails("API Error: Connection error.")
  if sky == "busy": return fails("API Error: 529", 529)
  if sky == "out": return fails("Please run /login")
  if sky == "hang": return time.sleep(600)
  rows = [json.loads(row)["message"] for row in open(words[words.index("--resume") + 1])] if "--resume" in words else []
  said = "\n\n".join(part["text"] for one in [*rows, json.loads(sys.stdin.read())["message"]] if one["role"] == "user" for part in one["content"])
  turn = re.findall(r"^#turn\n(Your turn.*)", said, re.M)[-1]
  owed, runs = re.search(r"You owe ([\w, ]+?)(?: and \d+ more[^:]*)?: answer", turn), re.findall(r" of (ask\d+) \(", turn)
  whose = next((id for id in reversed(owed[1].split(", ")) if id not in runs), owed[1].split(", ")[-1]) if owed else "nothing"
  item = re.search(rf"^#{re.escape(whose)}\nitem (\d+)$", said, re.M)
  other = f"answer([], '{whose}')" if owed else "say('I read it')"  # what a kit asks an agent itself, as after some minutes of work which step cost the most
  # The count and its command are one statement, so a reply that is lost between two statements never counts a line that it did not write.
  code = f"""at = {item[1]}
try:
  n{item[1]} = globals().get("n{item[1]}", 0) + 1
  await bash(f"sleep 0.1; echo {item[1]}.{{n{item[1]}}} >> out.txt") if n{item[1]} < 4 else answer({int(item[1]) * 7}, "{whose}")
except Refused: await bash(f"grep -qx {item[1]}.{{n{item[1]}}} out.txt || echo {item[1]}.{{n{item[1]}}} >> out.txt")""" if item else other
  stream = lambda **event: tell(type="stream_event", event=event)
  stream(type="message_start", message={"usage": {"input_tokens": 9}})
  for piece in (code[:40], code[40:]):
    stream(type="content_block_delta", delta={"type": "text_delta", "text": piece})
    if sky == "cut": return
  stream(type="message_delta", delta={"stop_reason": "end_turn"}, usage={"output_tokens": 6})
  tell(type="result", is_error=False, total_cost_usd=0.01, modelUsage={"m": {"contextWindow": 200000}})

if sys.argv[1:2] == ["play"] and sys.argv[-1] == "status": sys.exit(print("{}"))
if sys.argv[1:2] == ["play"]: sys.exit(play(pathlib.Path(sys.argv[2])))

from kills import TMP, Session

class Night(Session):
  def __init__(self, seed, plant):
    super().__init__(TMP / f"furb-night/{os.getpid()}", seed)
    quiet = 600 if plant else 0.5
    mine = shutil.copy(__file__, self.folder / "night.py")  # an edit or a landing of this file changes no night that plays
    command = json.dumps([sys.executable, "-B", str(mine), "play", str(self.folder)])
    (self.folder / "h/furb.toml").write_text(f"""model = "haiku"
[kits.claude]
command = {command}
accounts = [{{ name = "a", token = {{ env = "NIGHT_A" }} }}, {{ name = "b", token = {{ env = "NIGHT_B" }} }}]
order = "list"
quiet = {quiet}
stall = {quiet + 1.5}
[kits.learn]
minutes = 0.2
""")
    self.env |= {"XDG_STATE_HOME": str(self.folder / "state"), "NIGHT_A": "a", "NIGHT_B": "b", "ANTHROPIC_BASE_URL": "http://127.0.0.1:9"}
    self.lines, self.items, self.killed, self.asked = [], {}, collections.Counter(), set()
    self.skies, self.strikes = ["hang"] if plant else SKIES, not plant  # a kill would end the planted silence before it is one
    self.sky("clear")

  def sky(self, kind):
    (self.folder / "sky.new").write_text(json.dumps(kind))
    (self.folder / "sky.new").rename(self.folder / "sky")

  def say(self):
    """Say all that was said once more, as a client does after each start, and give the connection."""
    link = socket.socket(socket.AF_UNIX)
    try:
      link.connect(str(self.place / "socket"))
      link.sendall("".join(json.dumps(line) + "\n" for line in [{"who": "abel"}, *self.lines]).encode())
      return link
    except OSError: link.close()

  def send(self, **line):
    self.lines.append(line)
    if link := self.say(): link.close()

  def of_all(self, ask):
    """What the log of each agent says, each row with its name before it."""
    return [(log.parent.name, *row) for log in sorted(self.place.glob("*/log")) for row in self.rows(ask, log.parent.name)]

  def open(self):
    """The open calls as (agent, name, age, call)."""
    return [(agent, name, time.time() - at, json.loads(said)) for agent, name, at, said in self.of_all("select call.name, entry.at, entry.said from call join entry using(row)")]

  def answers(self):
    """The values with which each item was closed."""
    names = {(agent, f"ask{row}"): key for agent, row, key in self.of_all("select row, key from log where key like '%item%' and cause = 0")}
    got = collections.defaultdict(list)
    for agent, said in self.of_all("select said from entry where kind = 'answer' and cause > 0 and undone is null"):
      _, _, name, value, *_ = json.loads(said)
      if key := names.get((agent, name)): got[int(key.rpartition("item")[2])].append(value)
    return got, names

  def look(self):
    """What stands still and does not say why."""
    for agent, said in self.of_all("select waits from life"):
      for name, on in json.loads(said).items():
        if not on: self.wrong.append(f"{name} of {agent} names nothing that it waits on")
    for agent, name, age, call in self.open():
      if call[0] != "reply" or age < SILENT: continue
      out = self.place / f"{agent}/jobs/{name}/out"
      last = out.read_text().splitlines()[-1:] if out.exists() else []
      if not last: self.wrong.append(f"{name} of {agent} has said nothing for {age:.0f} s")
      elif (until := json.loads(last[0]).get("until")) and time.time() > until + SILENT: self.wrong.append(f"{name} of {agent} waits for a time that is over: {last[0]}")

  def strike(self):
    """Kill one thing that runs."""
    table = [line.split(None, 2) for line in subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True).stdout.splitlines()]
    keepers = {pid: command for pid, _, command in table if f" keep {self.place}" in command or " keep " in command and str(self.place) in command}
    asks = [pid for pid, over, _ in table if "/reply" in keepers.get(over, "")]
    kind = self.chance.choice(["daemon", "supervisor", "asks the model"])
    if kind == "daemon": self.end(); self.start(); self.until("socket", 60, self.say).close()  # as a client does
    elif some := {"supervisor": [*keepers], "asks the model": asks}[kind]:
      try: os.kill(int(self.chance.choice(some)), signal.SIGKILL)
      except ProcessLookupError: return
    else: return
    self.killed[kind] += 1

  def more(self, agents):
    """Each agent always has two open items."""
    got, _ = self.answers()
    for agent in agents:
      while sum(k not in got for k, whose in self.items.items() if whose == agent) < 2:
        k = len(self.items) + 1
        self.items[k] = agent
        self.send(key=f"item{k}", to=agent, ask=f"item {k}", answer_type="int")

  def pass_(self, seconds):
    agents, began, sky, blow = ["main", "east", "west"], time.monotonic(), 0, 2
    self.lines = [{"key": f"created {name}", "to": "main", "command": f"/start_agent {name}"} for name in agents[1:]]
    self.start()
    self.until("socket", 120, self.say).close()
    self.until("agents", 60, lambda: len(self.of_all("select 1 from entry where kind = 'created' and cause = 0")) == 3)
    while (now := time.monotonic() - began) < seconds and not self.wrong:
      if now > sky: self.sky(self.chance.choice(self.skies)); sky = now + self.chance.uniform(0.3, 2.5)
      if now > blow and self.strikes: self.strike(); blow = now + self.chance.uniform(0.3, 3)
      self.more(agents); self.person(20); self.look()
      time.sleep(0.1)

  def person(self, after=0):
    """A person answers what was asked of him so many seconds ago. A question names an item, an ask that the agent gave itself, or the agent."""
    for agent, name, age, call in self.open():
      if call[0] != "ask" or call[2] != "@people" or age < after or (agent, name) in self.asked: continue
      self.asked.add((agent, name))
      if not re.match(r"(I|ask\d+) cannot go on: ", call[4]): self.wrong.append(f"a question names no item: {call}")
      self.send(key=f"yes {agent} {name}", to=agent, answer=name, value="Go on.")

  def morning(self):
    """The sky is clear, and a person answers at once."""
    self.sky("clear")
    self.start() if self.daemon.poll() is not None else None
    self.until("socket", 60, self.say).close()
    began = time.monotonic()
    while not self.wrong:
      got, _ = self.answers()
      if len(got) == len(self.items) and not self.open(): break
      self.person(); self.look()
      if time.monotonic() - began > 150: self.wrong.append(f"{len(self.items) - len(got)} items have no end. Open: {[(m, n, f'{age:.0f} s', str(a)[:150]) for m, n, age, a in self.open()]}")
      time.sleep(0.1)

  def judge(self):
    got, _ = self.answers()
    for k in self.items:
      if got[k] != [k * 7]: self.wrong.append(f"item {k} was answered {got[k]}")
    for agent, said in self.of_all("select said from entry where kind = 'wrote' and said like '%at = %at = %'"): self.wrong.append(f"{agent} heard a lost reply and the next one as one program: {said[:300]}")
    for agent, said in self.of_all("select said from entry where kind = 'reply' and said like '%Error: %' and said like '%Traceback%'"): self.wrong.append(f"a program of {agent} broke: {said[:900]}")
    lines, want = collections.Counter((self.work / "out.txt").read_text().split()), {f"{k}.{n}" for k in self.items for n in (1, 2, 3)}
    if set(lines) != want or max(lines.values()) > 1: self.wrong.append(f"lines lost {sorted(want - lines.keys())}, too many {[line for line, n in lines.items() if n > 1 or line not in want]}")

  def retell(self):
    """What the log holds of each item that a fault names, so nobody has to look for it by hand."""
    for k in sorted({int(k) for why in self.wrong for k in re.findall(r"\bitem (\d+)|'(\d+)\.\d'", why) for k in k if k}):
      print(f"item {k}:")
      for agent, row, at, said in self.of_all(f"select row, at, said from entry where said like '%\"item {k}\"%' or said like '%n{k} = %' or said like '%echo {k}.%'"):
        print(f"  {agent} {row} {time.strftime('%T', time.localtime(at))} {said[:240]}")

def main():
  words = [word for word in sys.argv[1:] if word != "--plant"]
  seconds, seed, plant = float(words[0]) if words else 30, int(words[1]) if words[1:] else int(time.time()), "--plant" in sys.argv
  s = Night(seed, plant)
  try:
    s.pass_(seconds); s.morning()
    if not s.wrong: s.judge()
  except Exception as why: s.wrong.append(f"{type(why).__name__}: {why}")
  finally:
    s.daemon.kill(); s.daemon.wait(); s.retell()
    subprocess.run(["pkill", "-KILL", "-f", str(s.folder)])
  met = collections.Counter((s.folder / "met").read_text().split()) if (s.folder / "met").exists() else {}
  missed = [sky for sky in dict.fromkeys(SKIES) if sky not in met]
  print(f"seed {seed}, {seconds:.0f} s: {len(s.items)} items in 3 agents, {sum(met.values())} asks of the model, met {dict(met)}, killed {dict(s.killed)}, {len(s.asked)} questions to a person")
  if missed and seconds >= 300 and not plant: s.wrong.append(f"these never came: {missed}")
  if plant:
    seen = any("has said nothing" in one for one in s.wrong)
    print("the planted silence was seen" if seen else f"NOT SEEN: {s.wrong[:3]}")
    s.wrong = [] if seen else ["not seen"]
  else: print("\n".join([f"{len(s.wrong)} faults in {s.folder}", *s.wrong[:12]]) if s.wrong else "no fault")
  if not s.wrong: shutil.rmtree(s.folder)
  return bool(s.wrong)

if __name__ == "__main__": sys.exit(main())
