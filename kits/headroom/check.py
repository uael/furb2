"""The first agent of a session keeps the program that looks after the machine. try.py plays that program with real commands."""
PLANTS = [
  ("each agent begins one", 'if "by" in (getattr(me, "given", None) or {}): return', "pass"),
  ("one that ended stays away", "  while me.guards is line:", "  for _ in range(1):"),
  ("it is begun again at once, for ever", "wait = min(wait * 2, 600)", "wait = 0"),
  ("one with the older settings goes on", "if a.what[1][0] != command: a.cancel()", "pass"),
  ("each text of a kit begins one more", "next((a for a in mine if a.what[1][0] == command), None)", "None"),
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
  if len(w.runs()) != 1 or not w.open[w.runs()[0]][2][0].endswith("/kits/headroom/headroom.py \"${session%/*}\" 25 '~/src/a shop'"): return f"there run {w.open}"
  w.comes("~/src/a shop")
  if len(w.runs()) != 1: return f"with the same settings there run {w.open}"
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

SCENES = {"the program that looks after the machine runs once": guards}
