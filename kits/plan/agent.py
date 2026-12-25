"""plan: plan() when a person wants no file changed, or to talk first."""
# What follows is in no text that you read at your start. await read("furb://kits/plan/agent.py", span()) shows it.
COMMANDS = {"plan": "Think first and change nothing. The agent only thinks and answers until /plan no"}
# That it is on is one open call, so a restart keeps it, each window reads it, and nothing beside it can say something else. A copy has no calls of its source, so it begins free.
_LOOKS = "read", "files", "reply", "first_programs"  # what only looks. Each other kind of call is refused, also one that a later kit brings

def plan(on=True):
  """Only think and answer, for a person who wants to talk before anything is done: no file changes and no command runs until he takes it back by /plan no."""
  p, a = asking.get(), _on()
  who = p.who if p and p.who else me.name
  if not on:
    if not a: return f"{me.name} may do all"
    if who == me.name != a.of: raise Refused(f"{a.of} wants no more than an answer for now. Say what you would do, and he takes it back with /plan no")
    a.cancel()
    _tell()
    return f"{me.name} may do all again"
  a or _begins(_whose(p))
  runs = [f"{one.id} ({str(one.what[1][0])[:60]})" for one in calls.values() if one.what[0] == "bash" and one.by]
  return f"{me.name} only thinks and answers: no file changes and no command begins. ctrl+t or /plan no ends it" + f". What runs goes on, and /stop ends it: {', '.join(runs)}" * bool(runs)

def _begins(who):
  a = me.plan = call("ask", "@people", "None", f"{me.name} only thinks and answers. ctrl+t or /plan no ends it", [{"state": "plan", "goes": True, "who": who, "wake": "/plan no"}])
  a.by, a.of = None, who  # it belongs to no ask, so none waits for it and no stop of one ends it
  _tell()

@on("leaves")
def _stays(who=None):
  """A going back leaves it on."""
  if not who: return _on() and _on().of
  _on() or _begins(who)

def _whose(p):
  """Who wants it, and so who ends it: the person who commands it, who asked for this work, or who spoke last in what the agent read. The agent itself only when no person said a word."""
  for who in p and p.who, p and p.asker, *(t[0].split(" ")[0] for t in reversed(history + inbox)):
    if who and who[0] == "@": return who
  return me.name

def _on():
  a = getattr(me, "plan", None)
  return a if a in calls.values() else None

def _tell():
  a = _on()
  stand("plan", f"{a.of} wants you to only think and answer for now. Look with read() and files(), and say in your answer what you found and what you would do. No file changes, no command runs and nothing is handed to another agent: such a call is refused until {a.of} takes this back." if a else "")

@on("call")
def _look(kind, *words):
  if not _on(): return
  for a in [*calls.values()]:
    if a.what != (kind, words) or hasattr(a, "looked"): continue
    a.looked = True
    if not a.by or a.by.who or a.kit and a.before_reply or _keeps(a, kind, *words) or _only_looks(kind, *words): continue  # what kits do for themselves, and what a person commands
    del calls[a.id]
    send("stop", a.id)
    finish(a, None, f"{kind} is refused: {_on().of} wants you to only think and answer. Read with read() and files(), and say what you would do")

def _keeps(a, kind, path="", *_):
  """What furb keeps for people, as the list of wishes, is no file of the work. A kit that one makes is code, and no note."""
  return kind == "write" and a.kit in kits and re.match(r"(\.furb|\$FURB_HOME)/(?!(.*/)?kits/)", path)

def _only_looks(kind, to="", said="", *_):
  if kind == "ask": return to[:1] == "@" or to == me.name
  if kind == "config": return said == ""
  if kind == "talk": return "look" in said
  return kind in _LOOKS

@on("done", "stop", "created", "forget")
def _over(*_):
  if "plan" in stays or _on(): _tell()
