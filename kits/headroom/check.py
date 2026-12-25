"""The first agent of a session keeps the program that looks after the machine, and the window says who fills it. try.py plays that program with real commands."""
import contextlib, os

PLANTS = [
  ("each agent begins one", 'if "by" in (getattr(me, "given", None) or {}): return', "pass"),
  ("one that ended stays away", "  while me.guards is line:", "  for _ in range(1):"),
  ("it is begun again at once, for ever", "wait = min(wait * 2, 600)", "wait = 0"),
  ("one with the older settings goes on", "if a.what[1][0] != command: a.cancel()", "pass"),
  ("one of an older text goes on", 'a.kit == "headroom" and "/headroom.py" in a.what[1][0]', "a.what[1][0].startswith(_START)"),
  ("each text of a kit begins one more", "next((a for a in mine if a.what[1][0] == command), None)", "None"),
  ("a command that the agent holds is not found", 'getattr(name, "id", name)', "name"),
  ("a run begins it again for ever", "if ended is not None and not ended.code: return", "pass"),
]

def laws(walk):
  faults = [t for t in walk.furb.history + walk.furb.inbox if t[0] == "_guards"]
  walk.law(not faults, "headroom", "a hook fails:", faults)
  walk.law(sum(a[0] == "bash" and "headroom.py" in a[2][0] for a in walk.open.values()) < 2, "headroom", "two of its programs run in one session")

def guards(texts, Walk):
  """One program runs with the settings of the person. It comes again after its end, each time later, begins anew with other settings, and stays away in a `furb run`."""
  def begun(*given):
    w = Walk(texts, []); w.step("created", "main", "script", *given)
    w.comes = lambda *first, reserve=25: w.step("kit", "headroom", texts["headroom"] + "\n" * len(first), {"first": [*first], "reserve": reserve, "folder": "/kits/headroom"})
    w.runs = lambda: [n for n, a in w.open.items() if a[0] == "bash"]
    w.comes("~/src/a shop"); return w
  if begun({"by": "main"}).runs(): return "an agent that another one made begins it too"
  w = begun()
  if len(w.runs()) != 1 or not w.open[w.runs()[0]][2][0].endswith("/kits/headroom/headroom.py \"${FURB_SESSION%/*}\" 25 '~/src/a shop'"): return f"there run {w.open}"
  w.comes("~/src/a shop")
  if len(w.runs()) != 1: return f"with the same settings there run {w.open}"
  w.step("kit", "headroom", texts["headroom"].replace("a run guards", "a run  guards"), {"first": ["~/src/a shop"], "reserve": 25, "folder": "/kits/headroom"})
  if len(w.runs()) != 1 or "a run  guards" not in w.open[w.runs()[0]][2][0]: return f"beside a newer text there run {w.open}"
  pauses = []
  for n in range(9):
    w.give(w.runs()[0], [1, "no python3"])
    if w.runs() or w.clock is None: return f"after its end {n} there runs {w.open}, and the clock is {w.clock}"
    pauses.append(w.clock - w.now); w.tick()
    if len(w.runs()) != 1: return f"it does not come again after its end {n}"
  if pauses != [5, 10, 20, 40, 80, 160, 320, 600, 600]: return f"it waits {pauses}"
  w.comes("~/src/a shop", "~/src/b", reserve=30); now = [w.open[n][2][0] for n in w.runs()]
  if len(now) != 1 or not now[0].endswith("30 '~/src/a shop' '~/src/b'"): return f"with new settings there run {now}"
  w.give(w.runs()[0], [0, "a run guards no machine"])
  if w.runs() or w.clock is not None: return "it comes again in a run"

def goes_first(texts, Walk):
  """A command that a person waits for goes first, named by the agent or held by it: its folder gets the mark that the guard reads."""
  w = Walk(texts, ["headroom"]); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["a = bash('make')\nfull_pace('bash77')\nfull_pace(a)", 100])
  made = next(n for n, a in w.open.items() if a[0] == "bash" and a[2][0] == "make")
  marks = [a[2][0] for a in w.open.values() if a[0] == "bash" and a[2][0].startswith("touch ")]
  if marks != [f'touch "$TMPDIR/../jobs/{name}/ahead"' for name in ("bash77", made)]: return f"it marks {marks}"

SCENES = {"the program that looks after the machine runs once": guards, "a command goes first": goes_first}

@contextlib.contextmanager
def alone(w):
  """The kit is on, and gives the folder of its guard, whose lock is taken, so that no real one works there."""
  import fcntl
  (state := w.base / "person/.local/state/furb/headroom").mkdir(parents=True)
  with open(state / "lock", "w") as lock: fcntl.flock(lock, fcntl.LOCK_EX); yield state

def says_why(w):
  """A command that stands still or is slowed for the sake of the machine says so where it runs, with the reason, and nothing of it once it goes on."""
  import json, time
  def says(**now): (state / "new").write_text(json.dumps({"at": time.time() + 600, "held": {}, "slowed": [], **now})); (state / "new").replace(state / "now.json")
  with alone(w) as state:
    says(); w.until("to main +script"); w.rest(1); w.type("go\r"); w.until("Running")
    mine = next(str(one.parent) for one in (w.base / "home/sessions").glob("*/main/jobs/*/job.json") if "until test" in one.read_text())
    for now, words in ({"held": {mine: {"why": "memory is short"}}}, "Standing still while memory is short"), ({"held": {mine: {"why": "one large command at a time"}}}, "Waiting for another large command"), ({"slowed": [mine]}, "Making room for another project"), ({}, "Running"):
      says(**now); w.until(words)
  (w.room / "end").touch(); w.until("It is done")

def full(w):
  """The side names the agent and the command that fills the machine, and in a window with no side the foot says that it is full."""
  bin_ = w.base / "bin"
  bin_.mkdir(exist_ok=True)
  (bin_ / "ps").write_text(f"""#!/bin/sh
/bin/ps "$@" | sed -E -e 's/^( *[0-9]+ +[0-9]+ +)[0-9.,]+/\\10.0/' -e 's/^( *[0-9]+ +[0-9]+ +)0.0( +sleep 41)$/\\1{100 * os.cpu_count()}.0\\2/'
"""); (bin_ / "ps").chmod(0o755)
  with alone(w):
    w.until("to main +script"); w.kill()
    w.size, w.env = (170, 45), {"PATH": f"{bin_}:{os.environ['PATH']}"}; w.daemon(); w.open()
    w.until("to main +script"); w.type("go\r"); w.until("CPU full +main, sleep 41 +\\d+ of \\d+", 25)
    w.kill(); w.size = (70, 40); w.open(); w.until("CPU full", 25)

WINDOWS = {"says_why": ('await bash("until test -e end; do sleep .1; done")\nsay("It is " + "done")', says_why, {".keep": ""}), "full": ('await bash("sleep 41")', full, {".keep": ""})}
WINDOW_PLANTS = {"says_why": ("def _stands(below, b):", "def _stands(below, b):\n  return below"), "full": ("me.now - a.at >= 10", "me.now - a.at >= 9999")}
