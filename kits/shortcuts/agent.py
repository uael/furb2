"""shortcuts: messages for after the work."""
# What follows is in no text that you read at your start. await read("furb://kits/shortcuts/agent.py", span()) shows it.
COMMANDS = {"queue": "Leave a message for later. The agent gets it once nothing runs any more", "unqueue": ""}
WORDS = {"queue": {"message": ""}, "unqueue": {"id": "", "now": ""}}

# those wait, the oldest first. held is set from a stop until the next reply, since who stops an agent wants no more work of it at once
_own = vars(me).setdefault("followups", {"of": me.name, "count": 0, "those": [], "held": False})

def queue(message: str):
  """Leave a message of a person for after the work."""
  p = asking.get()
  if not p or not p.who: raise Refused("a message for after the work is of a person. What you want to do later stands in your own program")
  if not message.strip(): raise Refused("write what the agent shall get after its work: /queue <message>")
  _own.update(of=me.name, count=_own["count"] + 1, held=False)
  _own["those"].append({"id": _own["count"], "who": p.who, "text": message})
  _unread()
  _shows()
  if asks["room"].state == "rests": start(_gives)  # a command of a person is no work, so no rest follows it

def unqueue(id: int, now=False):
  """Take back a message that waits for the end of the work. now=True gives it to the agent at once."""
  one, p = next((one for one in _own["those"] if one["id"] == id), None), asking.get()
  if not one: raise Refused("Too late: the agent has this message already, or somebody took it back")
  if (p and p.who or me.name) != one["who"]: raise Refused(f"{one['who']} wrote this message, so only {one['who']} takes it back")
  _own["those"].remove(one)
  _unread()
  start(_sends, one) if now else _shows()

def _unread():
  """The agent reads no line of this command: it would begin the message during its work and get it once more after it, or do what was taken back."""
  inbox[:] = [t for t in inbox if t[0] != program.get()]

def _shows(gave=None):
  """What waits, as one open call that each window reads. It is no question and belongs to no ask, so none waits for it. The one that was just given stands in it, since no line of the session has that as his message."""
  if (old := getattr(me, "queued", None)) in calls.values(): old.cancel()
  me.queued, those = None, _own["those"]
  if not those and not gave: return
  told = f"{me.name} gets after its work: {' | '.join(one['text'][:80] for one in those)}" if those else f"{me.name} got a message that waited for the end of its work"
  me.queued = call("ask", "@people", "None", told, [{"state": "queue", "goes": True, "held": _own["held"], "those": [{**one} for one in those], **({"gave": gave} if gave else {})}])
  me.queued.by = None

def _sends(one):
  _shows(one)
  receive("message", one["who"], "", "", one["text"])

@on("rest")
def _gives():
  """One at a time: the next one waits for what comes of this one."""
  room = asks.get("room")
  if not _own["those"] or _own["held"] or not room or room.unread or len(asks) > 1 or any(a.before_reply for a in calls.values()): return
  _sends(_own["those"].pop(0))

def _holds(held):
  if held == _own["held"]: return
  _own["held"] = held
  if _own["those"]: _shows()

@on("stop")
def _stopped(*_): _holds(True)
@on("command")
def _halted(who, line, *_):
  if line.split(None, 1)[:1] == ["/stop"]: _holds(True)
@on("call")
def _asked(kind, *_):
  if kind == "reply": _holds(False)

@on("back")
def _again(to, given=None):
  """The agent is again who it was, so what was given since waits again, and each window shows it. The message to which he goes back stands in his input, to be said in other words, so it waits no more."""
  said = (given or {}).get("said")
  if one := next((one for one in _own["those"] if said and " ".join(one["text"].split())[:200] == said), None): _own["those"] = [x for x in _own["those"] if x is not one]
  _shows()

@on("created")
def _copied(name, *_):
  """A copy leaves to its source what people left there."""
  if name != _own["of"]: _own.update(of=name, those=[], held=False)

if _own["those"]: _shows()  # the kit was off, or this is a newer text of it
