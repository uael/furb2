#!/usr/bin/env python3
"""acp agent: furb in each editor that speaks the Agent Client Protocol. The editor starts this file and talks JSON lines with it.

It is a client of the door and no more: the work is in the daemon of the folder, which it starts when none runs. So the work goes on when
the editor ends, the window shows it too, and session/load brings it back. Each session of the editor is one agent of the folder.
  A program of the model is a thought, bash, read and write are tool calls, and what the agent tells and answers is a message.
  A question to a person is a form where the editor has forms, else a choice, else a message whose answer is the next ask.
  A line such as /model opus is a command of furb.
"""
import ast, base64, hashlib, itertools, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time, uuid

# An editor keeps this program for days, and an update of furb leads a folder link in this path to the next build and takes the first one away: only a link of the file itself is followed.
ROOT = os.environ.get("FURB_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname((os.path.realpath if os.path.islink(__file__) else os.path.abspath)(__file__))))
# Calls that say nothing to who looks on.
STILL = {"answered", "bound", "created", "commands", "config", "first_programs", "files", "forget", "kit", "model", "reload", "send", "set", "take"}
TAIL = 20_000
# What gives the servers of the editor to an agent. No model is asked before it ends, so the first reply knows them.
GIVES = '/run await call("kit", "mcp", before_reply=True); await kits["mcp"]._given('

# Makes an image one that each model takes, and prints the line by which a turn names it.
SEES = os.path.join(ROOT, "kits/sight/see.py")
IMAGE = re.compile(r"^\[image ([0-9a-f]{64}\.(png|jpeg|gif|webp))\]$", re.M)


class Wrong(Exception):
  """What the editor asked cannot be: a code of JSON-RPC, a text and its data."""


class Editor:
  """The other side of stdin and stdout."""
  def __init__(self):
    self.lock, self.ids, self.waiting, self.can, self.begun = threading.Lock(), itertools.count(1), {}, {}, False

  def send(self, line):
    with self.lock:
      sys.stdout.write(json.dumps({"jsonrpc": "2.0", **line}, ensure_ascii=False) + "\n")
      sys.stdout.flush()

  def answer(self, id, result): self.send({"id": id, "result": result})

  def refuse(self, id, code, why, data=None): self.send({"id": id, "error": {"code": code, "message": why, **({"data": data} if data else {})}})

  def ask(self, method, params, then):
    """Ask the editor. then hears its result, or nothing when it gave none."""
    id = f"furb{next(self.ids)}"
    self.waiting[id] = then
    self.send({"id": id, "method": method, "params": params})
    return id


def place(cwd):
  """The folder of the session that furb keeps for this folder."""
  home = os.environ.get("FURB_HOME") or os.path.expanduser("~/.furb")
  return os.path.join(home, "sessions", hashlib.sha256(os.fsencode(os.path.realpath(cwd))).hexdigest()[:12])


def program():
  """The furb of this folder, else the one of the PATH."""
  for one in ("furb", "target/release/furb", "target/debug/furb"):
    if os.path.isfile(os.path.join(ROOT, one)): return os.path.join(ROOT, one)
  return shutil.which("furb") or "furb"


def door(cwd, closed=lambda: False):
  """A connection to the daemon of a folder, which is started when none answers."""
  home, child, starts = place(cwd), None, 0
  while not closed():
    try:
      one = socket.socket(socket.AF_UNIX)
      one.connect(os.path.join(home, "socket"))
      if child: threading.Thread(target=child.wait, daemon=True).start()  # or it stays as a dead child once it ends
      return one
    except OSError: one.close()
    if child is None or child.poll() is not None:
      if starts == 20:
        with open(os.path.join(home, "daemon.log"), errors="replace") as log: raise Wrong(-32603, "the daemon of furb does not start: " + log.read()[-2000:].strip())
      os.makedirs(home, exist_ok=True)
      with open(os.path.join(home, "daemon.log"), "ab") as log:
        # One that finds another daemon ends at once, so this never makes two.
        child = subprocess.Popen([program(), "serve", cwd], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log, start_new_session=True)
      starts += 1
    time.sleep(0.05)
  raise Wrong(-32603, "the session was closed")


def fault(why):
  """A fault of this program itself, with the line that made it, or nobody finds one that came once."""
  at = why.__traceback__
  while at.tb_next: at = at.tb_next
  return Wrong(-32603, f"{type(why).__name__}: {why} ({os.path.basename(at.tb_frame.f_code.co_filename)} line {at.tb_lineno})")

def lines(stream):
  with stream.makefile("rb") as whole:
    try:
      for line in whole:
        if line[-1:] == b"\n": yield json.loads(line)  # a daemon that ends cuts one in its middle, and the next one gives it whole
    except OSError: pass


def first(text, most=100):
  line = IMAGE.sub("", text).strip().split("\n")[0] or "An image"
  return line if len(line) <= most else line[:most] + "..."


def choices(answer_type):
  """The values that a question offers, or nothing when it takes any."""
  if answer_type == "bool": return [True, False]
  found = re.fullmatch(r"(?:typing\.)?Literal\[(.*)\]", answer_type, re.S)
  try: return list(ast.literal_eval(f"[{found[1]}]")) if found else []
  except (ValueError, SyntaxError): return []


def named(value): return {True: "yes", False: "no"}[value] if isinstance(value, bool) else str(value)


def typed(text, answer_type):
  """What a person wrote, as a value of the answer_type. The door refuses what is none."""
  said = text.strip()
  if answer_type == "str": return text
  for one in choices(answer_type):
    if said.lower() == named(one).lower(): return one
  for reads in json.loads, ast.literal_eval:
    try: return reads(said)
    except (ValueError, SyntaxError): pass
  return text


def seen(data):
  """The line that names an image of the editor, which stands from now on where the programs that ask a model find it."""
  with tempfile.NamedTemporaryFile() as file:
    try: file.write(base64.b64decode(data, validate=True))
    except (TypeError, ValueError): raise Wrong(-32602, "the data of the image is no base64")
    file.flush()
    ran = subprocess.run([sys.executable, "-B", SEES, file.name], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
  if ran.returncode: raise Wrong(-32602, "the image cannot be taken: " + ran.stderr.strip()[-300:])
  return IMAGE.search(ran.stdout)[0]


def blocks_of(text):
  """What a person said, for the editor that shows it again: each image that still stands there is one."""
  out, at = [], 0
  for one in IMAGE.finditer(text):
    try:
      with open(os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "furb/images", one[1]), "rb") as file: data = base64.b64encode(file.read()).decode()
    except OSError: continue
    out += [{"type": "text", "text": text[at:one.start()].strip("\n")}, {"type": "image", "mimeType": "image/" + one[2], "data": data}]
    at = one.end()
  return [one for one in [*out, {"type": "text", "text": text[at:].strip("\n") if at else text}] if one.get("text") != ""]


def flat(blocks):
  """The ask of an editor as one text."""
  out = []
  for one in blocks:
    kind = one.get("type") if isinstance(one, dict) else None
    if kind == "text" and isinstance(one.get("text"), str): out.append(one["text"])
    elif kind == "resource_link" and isinstance(one.get("uri"), str): out.append(one["uri"].replace("file://", "", 1))
    elif kind == "resource" and isinstance(one.get("resource"), dict) and isinstance(one["resource"].get("text"), str):
      out.append(f"\n{str(one['resource'].get('uri', '')).replace('file://', '', 1)}:\n{one['resource']['text']}\n")
    elif kind == "image" and os.path.exists(SEES): out.append(f"\n{seen(one.get('data'))}\n")
    else: raise Wrong(-32602, f"furb takes text, an image, a link and a text resource, and not {kind}")
  text = "".join(out).lstrip("\n") if any(IMAGE.search(one) for one in out) else "".join(out)
  if not text.strip(): raise Wrong(-32602, "the prompt is empty")
  return text


def named_servers(params):
  """The MCP servers that the editor names, in the form of .mcp.json, or None when it says nothing of them."""
  if "mcpServers" not in params: return None
  if not isinstance(params["mcpServers"], list): raise Wrong(-32602, "mcpServers is no list")
  found = {}
  for one in params["mcpServers"]:
    if not isinstance(one, dict) or not isinstance(one.get("name"), str) or not isinstance(one.get("command", one.get("url")), str): raise Wrong(-32602, "an MCP server has a name, and a command or a url")
    if one["name"] in found: raise Wrong(-32602, f"two MCP servers have the name {one['name']}")
    found[one["name"]] = {key: one[key] for key in ("type", "command", "args", "url") if key in one} | {key: {each["name"]: each["value"] for each in one[key]} for key in ("env", "headers") if one.get(key)}
  return found


class Turn:
  """An ask of the editor that waits for its end."""
  def __init__(self, rpc, text): self.rpc, self.text, self.id, self.cancelled = rpc, text, None, False


class Session:
  """One agent of a folder, as the editor sees it. One thread reads its door, and all else holds the lock."""
  def __init__(self, editor, cwd, agent="", show=True, servers=None):
    self.editor, self.cwd, self.agent, self.show, self.new, self.servers = editor, cwd, agent, show, not agent, servers
    self.lock, self.closed, self.ready, self.stream, self.sought, self.muted = threading.RLock(), False, False, None, False, False
    self.rows, self.until, self.seen, self.family = {}, None, False, {agent} - {""}
    self.unkept = {}  # key -> the event that the door did not confirm yet, and who hears its row
    self.turns, self.commands, self.works, self.models, self.model, self.titled, self.why, self.usage = [], {}, {}, None, "", False, "", None
    self.questions, self.asked, self.pending = {}, {}, []  # name -> (agent, answer_type, text, how the agent stands when it is no question), name -> the id of a request, names that wait for a text
    self.tools, self.texts, self.flows, self.spoke, self.held, self.calls = {}, {}, {}, False, [], {}

  @property
  def id(self): return f"{os.path.basename(place(self.cwd))}.{self.agent}"

  def tell(self, kind, /, **words):
    """One update of the session. Those of a new session wait until the editor knows its name."""
    if self.closed or self.muted or not (self.ready or self.show): return
    # Each message is a paragraph of its own, whatever came between, since an editor may join those of one turn.
    if kind == "agent_message_chunk" and self.spoke: words["content"]["text"] = "\n\n" + words["content"]["text"]
    if kind.endswith("message_chunk"): self.spoke = kind[0] == "a"
    update = {"sessionUpdate": kind, **words}
    if self.new and not self.ready: self.held.append(update)
    else: self.editor.send({"method": "session/update", "params": {"sessionId": self.id, "update": update}})

  def chunk(self, who, text):
    if text: self.tell(f"{who}_chunk", content={"type": "text", "text": text})

  def said(self, text):
    """Words of a person that another place wrote, or that were said before."""
    for one in blocks_of(text): self.tell("user_message_chunk", content=one)

  # The door.

  def run(self, begun):
    """Read the door until the session is closed. begun hears once that it stands, or why it cannot."""
    self.begun = begun
    try:
      while not self.closed:
        stream = door(self.cwd, lambda: self.closed)
        with self.lock:
          self.stream = stream
          if self.rows: self.put({"entries": self.rows})
          elif self.agent: self.put({"entries": {}}, {"view": self.agent, "before": {self.agent: 1 << 53}, "most": 1})
          else:
            self.put({"entries": {}, "last": 0})
            # A main that begins knows no command yet, and one that never tells any refuses, which says why.
            late = threading.Timer(20, self.locked(lambda _: self.seek()), [None])
            late.daemon = True
            late.start()
          self.put({"look": "models", "models": True}, *(event for event, _ in self.unkept.values()))
        for line in lines(stream):
          with self.lock: self.hear(line)
          if self.closed: break
    except Wrong as why: self.fail(why)
    except Exception as why: self.fail(fault(why))

  def fail(self, why):
    with self.lock:
      begun, self.begun, self.closed = self.begun, None, True
      if begun: begun(why)
      for turn in self.turns: self.editor.refuse(turn.rpc, *why.args)
      self.turns = []

  def put(self, *lines):
    try: self.stream.sendall("".join(json.dumps(line) + "\n" for line in lines).encode())
    except (OSError, AttributeError): pass  # The next connection says what this one did not confirm.

  def event(self, words, kept, refused=None):
    key = uuid.uuid4().hex
    event = {"key": key, "to": self.agent, **words}
    self.unkept[key] = event, (kept, refused)
    self.put(event)

  def seek(self):
    """Ask the first agent for that of a new session, once. `main` leads to it, whatever its name is by now."""
    if self.sought or self.closed: return
    self.sought = True
    self.event({"to": "main", "command": "/start_agent editor"}, lambda row: self.calls.__setitem__(f"command{row}", self.named), lambda why: self.fail(Wrong(-32603, why)))

  def named(self, text):
    """The agent that was made for this session has its name, or there is none."""
    if not re.fullmatch(r"editor\d*", text): raise Wrong(-32603, f"furb made no agent for this session: {text}")
    self.agent, self.seen = text, True
    self.family.add(text)
    self.takes()
    self.stand()

  def stand(self):
    """Tell the editor once that the session stands."""
    if not self.begun or not self.agent or self.models is None or not (self.works.get(self.agent) if self.new else self.until is not None and self.rows.get(self.agent, 0) >= self.until): return
    if not self.seen: raise Wrong(-32002, "Resource not found", {"sessionId": self.id})
    self.give()
    begun, self.begun = self.begun, None
    begun(None)
    self.ready = True
    for update in self.held: self.editor.send({"method": "session/update", "params": {"sessionId": self.id, "update": update}})
    self.offer_commands()
    if self.usage: self.tell("usage_update", **self.usage)
    for name in [*self.questions]: self.question(name)

  def takes(self):
    """Take what the daemon says of this agent. For one that it says nothing of, such as an ended one, the model of another stands."""
    own = self.works.get(self.agent)
    one = own or next(filter(None, self.works.values()), {})
    if own and own.get("window"):
      self.usage = {"used": own["used"], "size": own["window"]}
      if self.ready: self.tell("usage_update", **self.usage)
    if one.get("model") not in (None, "", self.model):
      self.model = one["model"]
      if self.ready: self.tell("config_option_update", configOptions=self.options())

  def give(self):
    """Give the servers of the editor to the kit mcp, for this agent alone. They hold secrets, and the log keeps each word, so they stand in a file that this person alone can read.
    The file outlives the editor, as the work does. An agent that has these very servers hears nothing."""
    if self.servers is None: return
    path, text, had = os.path.join(place(self.cwd), f"{self.agent}.mcp.json"), json.dumps({"mcpServers": self.servers}), ""
    if os.path.exists(path):
      with open(path) as file: had = file.read()
    if not (self.servers or had) or had == text and not self.new: return
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as file: file.write(text)
    def told(text):
      if not text.startswith("Servers"): self.chunk("agent_message", f"The MCP servers of the editor do not run: {text}")
    if self.servers: self.event({"command": f"{GIVES}{path!r})"}, lambda row: self.calls.__setitem__(f"command{row}", told), told)

  def options(self):
    if not self.model: return []
    model, effort = self.parts()
    pick = lambda id, name, kind, now, all_: {"id": id, "name": name, "category": kind, "type": "select", "currentValue": now, "options": [{"value": one, "name": one} for one in all_]}
    efforts = (self.models or {}).get(model)
    return [pick("model", "Model", "model", model, dict.fromkeys([model, *(self.models or [])])), *([pick("effort", "Effort", "thought_level", effort, dict.fromkeys(["default", effort, *efforts]))] if efforts else [])]

  def parts(self):
    """The model and its effort. A name of a model can hold a / too."""
    model, _, effort = self.model.rpartition("/")
    return (model, effort) if self.model not in (self.models or {}) and effort in (self.models or {}).get(model, ()) else (self.model, "default")

  def offer_commands(self):
    found = self.commands.get(self.agent)
    if self.ready and found is not None:
      hint = lambda one: " ".join(word["name"] if word.get("must") else f"[{word['name']}]" for word in one.get("words", []))
      self.tell("available_commands_update", availableCommands=[{"name": one["name"], "description": one.get("about") or one["name"], **({"input": {"hint": hint(one)}} if one.get("words") else {})} for one in found])

  def hear(self, line):
    if "entry" in line: self.entry(line["entry"])
    elif "flow" in line: self.flow(*line["flow"])
    elif "kept" in line and line["kept"] in self.unkept:
      _, (kept, _) = self.unkept.pop(line["kept"])
      kept(line["row"])
    elif "refused" in line and line["refused"] in self.unkept:
      _, (_, refused) = self.unkept.pop(line["refused"])
      if not refused: raise Wrong(-32603, line["why"])
      refused(line["why"])
    elif "past" in line: self.until = max([one["row"] for one in line["past"]], default=0)
    elif line.get("seen") == "models": self.models = {one["name"]: one.get("efforts") or [] for one in line.get("models") or [] if one["ready"] and "*" not in one["name"]}
    elif "commands" in line:
      self.commands.update(line["commands"])
      if not self.agent and any(one["name"] == "start_agent" for those in line["commands"].values() for one in those): self.seek()
      if self.agent in line["commands"]: self.offer_commands()
    elif "agents" in line:
      self.works.update(line["agents"])
      if not self.ready or self.agent in line["agents"]: self.takes()
    elif "halted" in line:
      for agent, why in line["halted"]:
        if agent == self.agent:
          for turn in self.turns: self.editor.refuse(turn.rpc, -32603, f"the agent cannot go on: {why}")
          self.turns = []
    self.stand()

  # What the log says.

  def entry(self, one):
    self.rows[one["agent"]] = one["row"]
    kind, *words = one["said"]
    if kind == "created":
      if len(words) > 2 and words[2].get("by") in self.family: self.family.add(one["agent"])
    if kind == "say" and one["cause"] and words[0] == words[2] and words[0] in self.calls: return self.calls.pop(words[0])(words[3])
    if one["agent"] not in self.family: return
    self.seen = True
    if one.get("undone"): return self.chunk("agent_thought", f"A step was undone: {one['undone']}\n")
    name, own = f"{kind}{one['row']}", one["agent"] == self.agent
    if words[:1] == ["setup"]: return  # what furb runs at the start of an agent, which nobody in the editor asked for
    if one["cause"]: return self.call(one["agent"], own, kind, name, words)
    if kind == "done": self.done(own, *words[:3])
    elif kind == "answered": self.settled(words[1])
    elif not own: return
    elif kind == "stop": self.end(words[0], "cancelled")
    elif kind == "ask" and not any(turn.id in (None, name) and turn.text == words[2] for turn in self.turns): self.said(words[2])
    elif kind == "command" and words[1].startswith(GIVES): self.calls.setdefault(name, lambda _: None)  # no person wrote it
    elif kind == "command" and not any(turn.id in (None, name) and turn.text == words[1] for turn in self.turns) and name not in self.calls: self.chunk("user_message", words[1])
    elif kind == "message": self.chunk("agent_message", f"{words[0]}: {words[3]}")

  def call(self, agent, own, kind, name, words):
    """Something that a program of an agent did."""
    if kind == "ask" and words[1][:1] == "@":
      how = words[4][0] if len(words) > 4 and isinstance(words[4], list) and words[4] else None
      self.questions[name] = agent, words[2], words[3], how if isinstance(how, dict) and how.get("state") else None
      return self.question(name) if self.ready else None
    if kind == "stop": return self.settled(words[1]) or self.done(own, words[1], None, "it was stopped")
    if not own or kind in STILL: return
    if kind == "reply": self.flows[name] = ["", ""]
    elif kind == "say": self.chunk("agent_message", f"To {words[1]}: {words[3]}" if words[1] and words[1][0] != "@" else words[3])
    elif kind == "answer":
      self.chunk("agent_message", words[2] if isinstance(words[2], str) else json.dumps(words[2], ensure_ascii=False))
      self.end(words[1], "end_turn")
    elif words[0] is not None:  # what a kit does for itself has no author, and is no work that he asked for
      what = {"bash": "execute", "read": "read", "write": "edit", "ask": "think"}.get(kind, "other")
      more = {}
      if kind in ("read", "write"):
        path = os.path.normpath(os.path.join(self.cwd, os.path.expanduser(words[3 if kind == "write" else 2]), os.path.expanduser(words[1])))
        self.tools[name] = path
        more["locations"] = [{"path": path}]
        if kind == "write":
          more["content"] = [{"type": "diff", "path": path, "oldText": self.texts.get(path), "newText": words[2]}]
          self.texts[path] = words[2]
      elif kind == "bash": more["rawInput"] = {"command": words[1], "cwd": words[4]}
      self.tools.setdefault(name, kind)
      title = {"bash": f"$ {first(str(words[1]))}", "ask": f"Ask {words[1]}: {first(str(words[3]))}"}[kind] if kind in ("bash", "ask") else f"{kind} {first(str(words[1])) if len(words) > 1 else ''}".strip()
      self.tell("tool_call", toolCallId=name, title=title, name=kind, kind=what, status="in_progress", **more)

  def done(self, own, name, value=None, why=None):
    """Something ended that ran outside."""
    if name in self.questions: return self.settled(name)
    tool = self.tools.pop(name, None)
    if not own: return
    if name in self.flows:
      _, told = self.flows.pop(name)
      self.why = ""
      code = value[0] if value and isinstance(value[0], str) else ""
      rest = code[len(told):] if code.startswith(told) else ""
      self.chunk("agent_thought", ("" if told or not rest else "```python\n") + rest + ("\n```\n" if told or rest else ""))
      if why: self.chunk("agent_message", f"The model gave no reply: {why}")
      return
    if tool is None: return
    text, code = why, 0
    if not why and name.startswith("bash"): code, text = value[0], value[1]
    elif not why and name.startswith("read") and isinstance(value, str): self.texts[tool] = value
    elif not why and name.startswith("ask"): text = named(value)
    if code: text = f"{text}\nexit {code}"
    self.tell("tool_call_update", toolCallId=name, status="failed" if why or code else "completed", **self.shown(text))

  def shown(self, text): return {"content": [{"type": "content", "content": {"type": "text", "text": text[-TAIL:]}}]} if text else {}

  def flow(self, agent, name, text):
    """What a call wrote since the last time."""
    if agent != self.agent: return
    if name in self.flows:
      rest, told = self.flows[name]
      *whole, rest = (rest + text).split("\n")
      more = ""
      for line in whole:
        try: said = json.loads(line)
        except ValueError: continue
        if not isinstance(said, dict): continue
        if isinstance(said.get("text"), str): more += said["text"]
        if said.get("waits"): self.late(said["waits"], said.get("until"))
      self.flows[name] = [rest, told + more]
      if more: self.chunk("agent_thought", ("" if told else "```python\n") + more)
    elif self.tools.get(name) is not None:
      self.texts[name] = (self.texts.get(name, "") + text)[-TAIL:]
      self.tell("tool_call_update", toolCallId=name, status="in_progress", **self.shown(self.texts[name]))

  def late(self, why, until):
    """What the reply waits for. The person reads each reason once, since a provider says it again at each try. One with no next try is the model at work, and no message."""
    if why == self.why: return
    self.why = why
    if isinstance(until, (int, float)): self.chunk("agent_message", f"No model answers yet. {why}\nThe next try is at {time.strftime('%H:%M', time.localtime(until))}.")
    else: self.chunk("agent_thought", f"{why}\n")

  # What the editor says, and what it is asked.

  def end(self, id, why):
    for turn in [turn for turn in self.turns if turn.id == id]:
      self.turns.remove(turn)
      if turn.rpc is not None: self.editor.answer(turn.rpc, {"stopReason": "cancelled" if turn.cancelled else why})
    if self.muted and not self.turns: self.leave()

  def ask(self, rpc, blocks):
    text = flat(blocks)
    turn, self.spoke = Turn(rpc, text), False
    held = min((name for name, (*_, how) in self.questions.items() if how and how.get("wake") == text.strip()), key=lambda name: self.questions[name][0] != self.agent, default="")
    if not self.titled:
      self.titled = True
      self.tell("session_info_update", title=first(text))
    if self.pending and not held: return self.reply(turn)
    self.turns.append(turn)
    def refused(why):
      self.turns.remove(turn)
      self.editor.refuse(rpc, -32603, why)
    order = re.match(r"/(\S+)", text)
    if order and any(one["name"] == order[1] for one in self.commands.get(self.agent, [])):
      def told(row):
        turn.id = f"command{row}"
        def answer(text):
          self.chunk("agent_message", text)
          loose = [one for one in self.turns if one.rpc is None]
          if held and held not in self.questions and loose: loose[-1].rpc, turn.rpc = turn.rpc, None  # it ends with the work that goes on
          self.end(turn.id, "end_turn")
        self.calls[turn.id] = answer
        if turn.cancelled: self.stop(turn)
      return self.event({"to": self.questions[held][0] if held else self.agent, "command": text}, told, refused)
    def kept(row):
      turn.id = f"ask{row}"
      if turn.cancelled: self.stop(turn)
    self.event({"ask": text, "answer_type": "str"}, kept, refused)

  def reply(self, turn):
    """The next ask answers the question that was put as a message, and waits for the end of what asked."""
    name = self.pending[0]
    agent, answer_type, *_ = self.questions[name]
    def kept(_):
      self.settled(name)
      loose = [one for one in self.turns if one.rpc is None]
      for one in loose: one.rpc = turn.rpc if one is loose[-1] else None
      if not loose: self.editor.answer(turn.rpc, {"stopReason": "end_turn"})
    def refused(why):
      if name in self.questions: self.chunk("agent_message", f"{why}\nIt still waits for {answer_type}.")
      self.editor.answer(turn.rpc, {"stopReason": "end_turn"})
    self.event({"to": agent, "answer": name, "value": typed(turn.text, answer_type)}, kept, refused)

  def question(self, name):
    """Put a question to the person in the best way that the editor has."""
    agent, answer_type, text, how = self.questions[name]
    if how: return self.stands(agent, text, how)
    offers = choices(answer_type)
    def said(value):
      self.asked.pop(name, None)
      if name in self.questions: self.event({"to": agent, "answer": name, "value": value}, lambda _: None, lambda why: self.write(name, why))
    def lost():
      self.asked.pop(name, None)
      if name in self.questions and not any(turn.cancelled for turn in self.turns): self.write(name)
    plain = {"str": {"type": "string"}, "int": {"type": "integer"}, "float": {"type": "number"}, "bool": {"type": "boolean"}}.get(answer_type) or offers and all(isinstance(one, str) for one in offers) and {"type": "string", "enum": offers}
    if plain and ((self.editor.can.get("elicitation") or {}).get("form")) is not None:
      def filled(got):
        content = (got or {}).get("content") if (got or {}).get("action") == "accept" else None
        said(content["answer"]) if isinstance(content, dict) and "answer" in content else lost()
      self.asked[name] = self.editor.ask("elicitation/create", {"sessionId": self.id, "mode": "form", "message": text, "requestedSchema": {"type": "object", "properties": {"answer": plain}, "required": ["answer"]}}, self.locked(filled))
    elif offers and any(turn.rpc is not None for turn in self.turns):
      def chosen(got):
        outcome = (got or {}).get("outcome") or {}
        at = [str(n) for n in range(len(offers))]
        said(offers[at.index(outcome["optionId"])]) if outcome.get("outcome") == "selected" and outcome.get("optionId") in at else lost()
      options = [{"optionId": str(n), "name": named(one), "kind": "reject_once" if one is False else "allow_once"} for n, one in enumerate(offers)]
      call = {"toolCallId": name, "title": first(text), "kind": "other", "status": "pending", **self.shown(text)}
      self.asked[name] = self.editor.ask("session/request_permission", {"sessionId": self.id, "toolCall": call, "options": options}, self.locked(chosen))
    else: self.write(name)

  def write(self, name, why=""):
    """Put a question as a message. The turn ends, so the person can answer it with the next ask."""
    _, answer_type, text, _ = self.questions[name]
    offers = " or ".join(map(named, choices(answer_type))) or ("" if answer_type == "str" else answer_type)
    self.chunk("agent_message", "\n".join(filter(None, [why, text, offers and f"Answer with {offers}."])))
    if name not in self.pending: self.pending.append(name)
    self.rests()

  def stands(self, agent, text, how):
    """How an agent stands, such as paused or with no model that answers, is told once and asks nothing. What only bounds its work, as a plan, is no message, nor is one that is held with the agent of this session."""
    above = agent != self.agent and any(one == self.agent and how and not how.get("goes") for one, _, _, how in self.questions.values())
    if how.get("goes") or above: return self.chunk("agent_thought", f"{text}\n")
    wake = how.get("wake") or ""
    self.chunk("agent_message", text if wake in text else f"{text}\nSend {wake} to {how.get('does') or 'go on'}.")
    self.rests()

  def rests(self):
    """End the request of the editor, so that the person can speak, while what he asked stays open."""
    for turn in self.turns:
      if turn.rpc is not None: self.editor.answer(turn.rpc, {"stopReason": "end_turn"})
      turn.rpc = None

  def settled(self, name):
    """A question has its answer, from here or from another place."""
    if name in self.pending: self.pending.remove(name)
    if self.questions.pop(name, None) and name in self.asked: self.editor.send({"method": "$/cancel_request", "params": {"requestId": self.asked.pop(name)}})

  def locked(self, then):
    def safe(got):
      with self.lock: then(got)
    return safe

  def stop(self, turn): self.event({"stop": turn.id}, lambda _: self.end(turn.id, "cancelled"), lambda _: self.end(turn.id, "cancelled"))

  def cancel(self):
    for turn in [*self.turns]:
      if not turn.cancelled:
        turn.cancelled = True
        if turn.id: self.stop(turn)

  def option(self, rpc, key, value):
    if key not in ("model", "effort") or not isinstance(value, str): raise Wrong(-32602, f"no option {key} has the value {value}")
    def told(text):
      model = self.parts()[0]
      if text != (value if key == "model" else model if value == "default" else f"{model}/{value}"): return self.editor.refuse(rpc, -32602, text)
      self.model = text
      self.editor.answer(rpc, {"configOptions": self.options()})
    self.event({"command": f"/{key} {value}"}, lambda row: self.calls.__setitem__(f"command{row}", told), lambda why: self.editor.refuse(rpc, -32602, why))

  def close(self):
    """End what runs, and say nothing more."""
    self.muted = True
    for turn in self.turns:
      if turn.rpc is not None: self.editor.answer(turn.rpc, {"stopReason": "cancelled"})
      turn.rpc = None
    self.cancel()
    if not self.turns: self.leave()

  def leave(self):
    """Read the door no more. The agent goes on."""
    self.closed = True
    try: self.stream.shutdown(socket.SHUT_RDWR)
    except (OSError, AttributeError): pass


def listed(cwd):
  """Each agent of a folder that a person asked something, the last one first. A folder where furb never ran starts no daemon. Once its first agent was deleted, `main` is a file."""
  if not os.path.exists(os.path.join(place(cwd), "main")): return []
  found, ends, rows = {}, None, {}  # ends are the last rows of all agents, once each is known
  with door(cwd) as stream:
    stream.sendall(b'{"entries": {}}\n{"look": "all", "agents": true}\n')
    for line in lines(stream):
      if line.get("seen") == "all":
        ends = {one["name"]: None for one in line["agents"]}
        stream.sendall("".join(json.dumps({"view": name, "before": {name: 1 << 53}, "most": 1}) + "\n" for name in ends).encode())
      if "past" in line: ends[line["view"]] = max([one["row"] for one in line["past"]], default=0)
      if "entry" in line:
        one = line["entry"]
        rows[one["agent"]] = one["row"]
        if not one["cause"] and one["said"][0] == "ask": found.setdefault(one["agent"], [first(one["said"][3]), 0])
        if one["agent"] in found: found[one["agent"]][1] = one["at"]
      if ends and all(end is not None and rows.get(name, 0) >= end for name, end in ends.items()): break
  at = lambda seconds: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(seconds))
  return [{"sessionId": f"{os.path.basename(place(cwd))}.{agent}", "cwd": cwd, "title": title, "updatedAt": at(last)} for agent, (title, last) in sorted(found.items(), key=lambda one: -one[1][1])]


def delete(home, agent):
  """Take an agent and all that it said away, and what runs for it. One that is gone already stays gone, and no daemon is started for it."""
  folder = os.path.join(os.environ.get("FURB_HOME") or os.path.expanduser("~/.furb"), "sessions", home)
  if not re.fullmatch(r"[0-9a-f]{12}", home) or not re.fullmatch(r"[\w-]+", agent) or not os.path.exists(os.path.join(folder, agent, "log")): return
  with open(os.path.join(folder, "folder")) as file: cwd = file.read().rstrip("\n")
  with door(cwd) as stream:
    stream.sendall(json.dumps({"key": uuid.uuid4().hex, "to": agent, "end": "delete"}).encode() + b"\n")
    for line in lines(stream):
      if "refused" in line: raise Wrong(-32603, line["why"])
      if "kept" in line: break
  until = time.time() + 10  # the log goes once all that ran has ended, and an empty file keeps the name
  while os.path.exists(os.path.join(folder, agent, "log")) and time.time() < until: time.sleep(0.02)
  if os.path.exists(os.path.join(folder, f"{agent}.mcp.json")): os.remove(os.path.join(folder, f"{agent}.mcp.json"))


class Agent:
  def __init__(self): self.editor, self.sessions, self.folders = Editor(), {}, []

  def folder(self, params):
    cwd = params.get("cwd")
    if not isinstance(cwd, str) or not os.path.isabs(cwd) or not os.path.isdir(cwd): raise Wrong(-32602, f"cwd is no folder with an absolute path: {cwd!r}")
    if cwd not in self.folders: self.folders.append(cwd)
    return cwd

  def session(self, params):
    one = self.sessions.get(params.get("sessionId"))
    if not one or one.closed: raise Wrong(-32002, "Resource not found", {"sessionId": params.get("sessionId")})
    return one

  def begin(self, id, params, agent="", show=True):
    one = Session(self.editor, self.folder(params), agent, show, named_servers(params))
    def begun(why):
      if why: return self.editor.refuse(id, *why.args)
      self.sessions[one.id] = one
      self.editor.answer(id, {**({} if agent else {"sessionId": one.id}), **({"configOptions": one.options()} if one.options() else {})})
    threading.Thread(target=one.run, args=[begun], daemon=True).start()

  def call(self, id, method, params):
    """One request or notification of the editor."""
    if method == "initialize":
      if not isinstance(params.get("protocolVersion"), int): raise Wrong(-32602, "protocolVersion is no number")
      self.editor.can, self.editor.begun = params.get("clientCapabilities") or {}, True
      return {"protocolVersion": 1, "agentInfo": {"name": "furb", "title": "furb", "version": "2"}, "authMethods": [], "agentCapabilities": {"loadSession": True, "promptCapabilities": {"embeddedContext": True, "image": os.path.exists(SEES)}, "mcpCapabilities": {"http": True}, "sessionCapabilities": {"list": {}, "resume": {}, "close": {}, "delete": {}}}}
    if not self.editor.begun: raise Wrong(-32600, "the first request is initialize")
    if method == "session/new": return self.begin(id, params)
    if method in ("session/load", "session/resume"):
      cwd, name = self.folder(params), params.get("sessionId")
      home, _, agent = name.partition(".") if isinstance(name, str) else ("", "", "")
      if not agent or home != os.path.basename(place(cwd)) or not os.path.exists(os.path.join(place(cwd), "main")): raise Wrong(-32002, "Resource not found", {"sessionId": name})
      if name in self.sessions: self.sessions.pop(name).leave()
      return self.begin(id, params, agent, method == "session/load")
    if method == "session/list":
      if params.get("cursor") is not None: raise Wrong(-32602, "no page has this cursor")
      folders = [self.folder(params)] if params.get("cwd") is not None else self.folders or [os.getcwd()]
      return {"sessions": [one for cwd in folders for one in listed(cwd)]}
    if method == "session/close":
      one = self.sessions.pop(params.get("sessionId"), None)
      if one:
        with one.lock: one.close()
      return {}
    if method == "session/delete":
      name = params.get("sessionId")
      if name in self.sessions: self.sessions.pop(name).leave()
      home, _, agent = name.partition(".") if isinstance(name, str) else ("", "", "")
      delete(home, agent)
      return {}
    if method == "session/cancel":
      one = self.sessions.get(params.get("sessionId"))
      if one:
        with one.lock: one.cancel()
      return None
    if method in ("session/prompt", "session/set_config_option"):
      one = self.session(params)
      with one.lock:
        if method == "session/set_config_option": return one.option(id, params.get("configId"), params.get("value"))
        if not isinstance(params.get("prompt"), list): raise Wrong(-32602, "prompt is no list of blocks")
        return one.ask(id, params["prompt"])
    raise Wrong(-32601, f"Method not found: {method}")

  def hear(self, line):
    try: said = json.loads(line)
    except ValueError: return self.editor.refuse(None, -32700, "Parse error")
    if not isinstance(said, dict) or not isinstance(said.get("method", ""), str): return self.editor.refuse(None, -32600, "Invalid request")
    id = said.get("id")
    if "method" not in said:
      then = self.editor.waiting.pop(id, None) if isinstance(id, str) else None
      if then: then(said.get("result"))
      elif id is None or "result" not in said and "error" not in said: self.editor.refuse(id, -32600, "Invalid request")
      return
    try:
      params = said.get("params") or {}
      if not isinstance(params, dict): raise Wrong(-32602, "params is no object")
      got = self.call(id, said["method"], params)
      if got is not None and id is not None: self.editor.answer(id, got)
    except Wrong as why:
      if id is not None: self.editor.refuse(id, *why.args)
    except Exception as why:
      if id is not None: self.editor.refuse(id, *fault(why).args)


if __name__ == "__main__":
  agent = Agent()
  for line in sys.stdin.buffer:
    if line.strip(): agent.hear(line)
