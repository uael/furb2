"""A text on trial and a new one, and the loop in which furb repairs itself. xtask/check/changes.py plays the first two on the real daemon."""
import json

LINES = {"/test_on_past x = 1": {"text": "x = 1"}, "/replace_code x = 1": {"text": "x = 1"}, "/repair_furb on=no": {"on": False}}
COMMANDS = ["/repair_furb", "/repair_furb on=no"]
PROGRAMS = ["await replace_code(furb.source)", "print(await test_on_past('x = 1', 'memory'))", "try: print(await repair_furb())\nexcept Refused as why: print(why)", "try: await repair_furb(on=False)\nexcept Refused: pass"]
PLANTS = [
  ("the loop holds the ask that began it open for days", "made=_ended).by = None", "made=_ended)"),
  ("a second loop begins beside the first", '  if _loop(): raise Refused("furb repairs', '  if 0: raise Refused("furb repairs'),
  ("it looks for faults where no source of furb is", "  if not there: raise", "  if 0: raise"),
  ("a loop that ended is told to nobody", '  send("say", "@people"', '  if 0: send("say", "@people"'),
  ("an end that he asked for ends nothing", "    stop(a)\n", ""),
]

def _open(w, kind, word=""): return [n for n, a in w.open.items() if a[0] == kind and word in str(a[2][:1])]
def _begin(texts, Walk, there=0):
  """An agent that a person asked in the room, and that began the loop."""
  w = Walk(texts, ["improve"]); w.told_, step = [], w.kernel.step
  def hears(data): got = step(data); w.told_.extend(c[4] for c in json.loads(got)["calls"] if c[0] == "say" and c[2] == "@people"); return got
  w.kernel.step = hears; w.say("")
  w.give(_open(w, "reply")[0], ["print(await repair_furb())\nsay('done')", 100])
  w.give(_open(w, "bash", "test -f")[0], [there, ""])
  return w
def _read(w): return "\n".join(text for _, text in w.furb.history + w.furb.inbox)

def loops(texts, Walk):
  """The loop runs beside the agent and holds nothing open. A second one is refused, and people hear when it ends by itself."""
  w = _begin(texts, Walk)
  if len(runs := _open(w, "bash", "# furb repairs itself")) != 1: return f"there run {w.open}"
  if by := w.furb.calls[runs[0]].by: return f"the loop belongs to {by.id}, which waits for it"
  if "from now on" not in _read(w): return f"the agent reads {_read(w)}"
  w.command("/repair_furb"); w.give(_open(w, "bash", "test -f")[0], [0, ""])
  if len(_open(w, "bash", "# furb repairs itself")) != 1: return "two loops run"
  w.give(runs[0], [1, "no session stands here"])
  if w.told_ != ["furb no longer repairs itself: no session stands here"]: return f"people hear {w.told_}"

def stops(texts, Walk):
  """A person ends it, and nobody is told of an end that he made. With none he reads so."""
  w = _begin(texts, Walk); w.command("/repair_furb on=no")
  if _open(w, "bash", "# furb repairs itself"): return "it goes on"
  if w.told_: return f"people hear {w.told_}"
  w.command("/repair_furb on=no")
  if "runs no loop" not in str(w.asks): return f"he reads {w.asks}"

def elsewhere(texts, Walk):
  """Where no source of furb stands nothing begins, and the reason is read."""
  w = _begin(texts, Walk, there=1)
  if _open(w, "bash", "# furb repairs itself"): return "a loop runs in a folder with no source"
  if "holds the source of furb" not in _read(w): return f"the agent reads {_read(w)}"

SCENES = {"the loop runs beside the agent": loops, "a person ends the loop": stops, "a folder with no source of furb": elsewhere}

LOOP = '''import os, pathlib, sys, time
sys.path.insert(0, {check!r}); del sys.modules["__main__"]
import repair
repair.STEPS = repair.opened(repair.place(pathlib.Path.cwd().resolve()))
def waits(name):
  while not os.path.exists(name): time.sleep(0.1)
repair.tell("watches", "the session")
waits("one"); repair.tell("fault", "KeyError in _first of kits/skills\\nmain, row 12\\nTraceback (most recent call last):\\nKeyError: 'name'")
waits("two"); repair.tell("try", "fix: a skill with no name is passed over"); repair.tell("refuses", "the case still breaks:\\n  Broken: the list is empty")
waits("three"); repair.tell("try", "fix: a skill with no name is told"); repair.tell("holds", "fix"); repair.tell("landing", "it landed"); repair.tell("repaired", "furb met a fault and repaired it: fix: a skill with no name is told.")
time.sleep(600)
'''

def repairs(w):
  """He starts the loop from the window, sees the fault, each try and what the judge says, reads all of one, and stops it. What it did still stands there."""
  import kills
  settings, loop = w.base / "home/furb.toml", w.room / "xtask/check/repair.py"
  w.until("to main +script"); w.kill(); settings.write_text(settings.read_text() + "kits.improve.on = true\n"); w.open(); w.until("to main +script")
  w.type("/repair_furb\r"); w.until("does not repair itself in this session"); w.type("s"); w.until("only in a session whose folder holds")
  loop.parent.mkdir(parents=True); loop.write_text(LOOP.format(check=str(kills.ROOT / "xtask/check")))
  w.type("s"); w.until("met no fault of its own yet"); w.until("s stop")
  (w.room / "one").touch(); w.until("KeyError in _first of kits/skills"); w.until("looks for the cause"); w.until(r"\A[^\n]*repairs furb")
  (w.room / "two").touch(); w.until("the judge refused try 1"); w.shown("repairs")
  w.type("\r"); w.until("the judge refuses it"); w.until("Broken: the list is empty"); w.until("KeyError: 'name'"); w.shown("repair"); w.type("\x1b"); w.until("esc close")
  w.type("s"); w.until("The repair under way is lost"); w.type("\x1b"); w.until("esc close")
  (w.room / "three").touch(); w.until("✓ KeyError"); w.until("met a fault and repaired it"); w.until("s stop")
  w.type("s"); w.until("it is off"); w.until("s start"); w.until("✓ KeyError"); w.type("\x1b"); w.until("to main")

WINDOWS = {"repairs": ("say('hello')", repairs)}
WINDOW_PLANTS = {"repairs": ("elif faults: faults[-1].steps.append((at, kind, said))", "elif faults: pass")}
