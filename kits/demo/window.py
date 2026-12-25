"""demo in the window: with no account /demo opens a session in which one real run plays again, and a card there says each step in plain words."""
view = state("view")
told = types.SimpleNamespace(runs=None, now="", keyed=0.0, to="", config=None, back=None)  # now: what the beginning does. keyed: his last key or press since. to: the session that stands. back: where that of a demo was begun

STEPS = [
  ("Look at what changed", "furb asks git which files are new, as a colleague does first."),
  ("Play the tests", "A test that fails says where a bug is, so it looks before it touches a file."),
  ("Give each file to an agent of its own", "An agent is a helper with a talk of its own. Three of them read three files at the same time."),
  ("Repair the files, all at the same time", "Each agent finds the bug in its file, repairs it and plays the tests."),
  ("Play all tests again and report", "What three repaired apart must also hold together. Then you read what was wrong."),
]

def from_():
  """The session from which this demo was begun, and None in a session that is no demo."""
  if told.config is not me.config:
    told.config, runs = me.config, next((k["value"] for k in me.config["keys"] if k["key"] == "kits.demo.runs"), None)
    told.back = (runs[0].get("back") or "") if runs else None
  return told.back

def step_():
  """Which step is in work, by what the first agent did, and one past the last once it has told its result."""
  own = sorted((a for a in calls.values() if a.agent == me.first), key=lambda a: a.at)
  tests = [a for a in own if a.kind == "bash" and "unittest" in a.words[0]]
  given = [a for a in own if a.kind == "ask" and a.words[0][:1] != "@"]
  if given and all(a.end and not a.error for a in given): return 5 if any(a.kind == "say" and a.at > max(b.end for b in given) and not str(a.words[-1]).startswith("This replay ") for a in own) else 4  # those words answer his, and tell no result
  return 3 if given else 0 if not tests else 2 if tests[0].end else 1

def stands():
  """Whether nothing goes on any more, as after a stop. Between two steps some moments pass too."""
  if any(a.by or a.kind == "reply" for name in living() for a in running(name)): return False
  again(1)
  return me.now - max((a.end or a.at for a in calls.values()), default=me.now) > 6

def way_(*those):
  """What he can press, in one row when it fits."""
  made = [((sign, "accent", on), (f"  {says}", "dim", on)) for sign, says, on in those]
  wide = sum(len(sign) + len(says) + 6 for sign, says, _ in those)
  return text(*[piece for one in made for piece in (*one, ("    ", ""))]) if wide < me.width - 4 else column(*[text(*one) for one in made])

def card():
  at, low = step_(), me.height < 32
  if at == 5:
    return column(text(("That was a real piece of work", "bold")),
      text((f"The agents, their commands, the tests and the changed files are real: they came to be on this machine just now, in {homed(me.folder)}. Only the words of the model were kept, from one run of Claude Sonnet, so this cost nothing.", "dim")), "",
      way_(("/login", "sign in to a model of your own", "demo login"), ("back", "to your session", "demo back")))
  if stands(): return column(text(("The demo stopped here", "bold")), text(("What it did so far stands above.", "dim")), "", way_(("/demo", "play it from the start", "demo"), ("/login", "sign in to a model of your own", "demo login"), ("back", "to your session", "demo back")))
  rows = []
  for n, (what, why) in enumerate(STEPS):
    if low and n != at: continue
    rows.append(text(what if n == at else (what, "dim" if n < at else "faint"), lead=(spin() + " ", "accent") if n == at else icon("done") if n < at else "  ", right=(f"{at + 1} of {len(STEPS)}", "faint") if n == at else None))
    if n == at: rows.append(text((why, "dim"), lead="  "))
  return column(text(("Demo", "bold"), ("  The words of the model are kept from a real run. All else happens now", "dim")), *[""] * (not low), *rows, *[""] * (not low), way_((ICONS["stop"][0], "stop", "demo stop"), ("back", "to your session", "demo back")))

def begins_():
  """How far the beginning is, in one row."""
  if told.to: return text(("The demo stands", "bold"), ("  click to go to it", "accent"), lead="  ", on="demo go")
  return text((told.now, "dim"), lead=(spin() + " ", "accent")) if told.runs else None

@wrap("dialog")
def _(below):
  if mine := begins_(): pass
  elif from_() is not None and not dialogs and me.whole: mine = plate(card(), "quiet")
  else: return below
  return column(mine, below)

@wrap("welcome")
def _(below):
  """The first page has no place for a dialog, so the offer and the beginning stand here."""
  one, mine = ready(agents.get(view.agent, {}).get("model") or ""), begins_()
  if not below or below[0] != "c" or not mine and (not one or one["ready"] or me.far): return below
  return [*below[:2], [*below[2], mine or text(("/demo", "accent"), ("  click to watch a real piece of work first, with no account", "dim"), lead="  ", on="demo")]]

def heard(line):
  if line is None:
    if told.runs and told.runs.why: notice(f"The demo did not begin: {told.runs.why}", "bad")
    told.runs = None
  elif line.get("why"): notice(f"The demo did not begin: {line['why']}", "bad", 20)
  elif line.get("now"): told.now = line["now"]
  elif line.get("begun"):
    told.to = line["begun"]
    if me.now - told.keyed < 9: goes()

def goes(): id, told.to = told.to, ""; do("session", id)

@on("key", "type", "click")
def _(*_):
  """To go to a session needs a key of his, and this one stands some seconds after it: so each key or press meanwhile promises it, for ten seconds."""
  if me.acting and told.runs: told.keyed = me.now; do("promise", {"key": "session"})

@command
def demo():
  """Watch one real piece of work, with each step in plain words and no account needed"""
  if me.far: return notice("This session is on another machine, and the demo runs where you sit: begin it by furb alone", "warn")
  if told.runs: return
  told.now, told.to = "Making a small project for the demo", ""
  told.runs = Program("begin.py", heard, me.session)
  if me.acting: told.keyed = me.now; do("promise", {"key": "session"})

@click("demo")
def _(what=""):
  if what == "go": goes()
  elif what == "stop": order(f"/stop agent={me.first}")
  elif what == "login": order("/login")
  elif what == "back": do("session", from_())
  else: demo()
