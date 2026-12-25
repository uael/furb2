"""improve in the window: the loop in which furb repairs itself, with the fault that it works on, each try and what the judge says."""
import textwrap

own = state("repairs", on=0, open=False, first=0, up=0)
last = types.SimpleNamespace(got=None)  # what was last seen, so that a new look empties nothing

def loops(): return [a for a in running() if a.kind == "bash" and str(a.words[0]).endswith("# furb repairs itself")]

@once
def seen_():
  last.got = look(kit="improve", said={"runs": len(loops())}) or last.got  # a start and an end are looked at anew at once
  return last.got

def runs(): return bool(loops() or (seen_() or {}).get("runs"))

@once
def those():
  """Each fault with its steps, the newest first."""
  faults = []
  for at, kind, said in (seen_() or {}).get("steps", []):
    if kind == "fault": faults.append(types.SimpleNamespace(at=at, name=said.partition("\n")[0], text=said.partition("\n")[2], steps=[], cut=False))
    elif kind == "watches" and faults: faults[-1].cut = True  # another loop began since
    elif faults: faults[-1].steps.append((at, kind, said))
  return faults[::-1]

def last_of(f): return next((one for one in reversed(f.steps) if one[1] not in ("note", "landing")), (f.at, "", ""))
def over(f): return last_of(f)[1] in ("repaired", "left")
def works(f): return not over(f) and not f.cut and runs()

def stands(f):
  """How it stands with a fault, in words and their style."""
  _, kind, said = last_of(f)
  n = sum(kind == "try" for _, kind, _ in f.steps)
  if over(f): return short(said, 300), "dim" if kind == "repaired" or said.lower().startswith("no fault") else "warn"
  if not works(f): return "stopped before its end", "faint"
  return {"": "an agent looks for the cause", "try": f"the judge plays try {n}", "refuses": f"the judge refused try {n}, and the agent works on the next one", "holds": "the judge takes it, and it goes into main"}[kind], "dim"

def sign(f):
  _, kind, said = last_of(f)
  if works(f): return spin() + " ", "accent turns"
  return icon("done") if kind == "repaired" else icon("failed") if kind == "left" and not said.lower().startswith("no fault") else ("  ", "")

def at(rows): return next((n for n, f in enumerate(rows) if f.at == own.on), 0)

def one(f, on=False):
  words, style = stands(f)
  since = seconds(max(1, int(me.now - (last_of(f)[0] if works(f) else f.at))))
  return column(text((f.name, "bold"), lead=sign(f), right=("  " + since + " ago" * (not works(f)) + "  ", "faint"), cut=True), text((words, style), lead="  ", cut=True), fill="mark" if on else "", on=f"repair {f.at}")

def whole(f, high):
  """One fault with all that the agent and its judge said of it, the newest at the end."""
  n, rows, wide = 0, [("the fault", "bold"), *[(line, "dim") for line in f.text.split("\n")]], max(20, me.width - 14)
  for _, kind, said in f.steps:
    n += kind == "try"
    head = {"try": f"try {n}", "refuses": "the judge refuses it", "holds": "the judge takes it", "note": "the judge says", "landing": "the way into main", "repaired": "repaired", "left": "not repaired"}[kind]
    rows += [("", ""), (head, "bold"), *[(line, "warn" if kind == "refuses" else "") for line in ([] if kind == "holds" else said.split("\n"))]]
  rows = [(part, style) for line, style in rows for part in (textwrap.wrap(plain(line), wide, replace_whitespace=False, drop_whitespace=False) or [""])]
  own.up = max(0, min(own.up, len(rows) - high))
  end = len(rows) - own.up
  return [one(f), "", *[text((line, style), lead="  ", cut=True) for line, style in rows[max(0, end - high):end]]]

def turn():
  """What s does now: nothing for a loop that somebody started in a terminal."""
  return "stop" if loops() else None if runs() else "start"

class Repairs(View):
  """Each fault that furb met and how its repair stands. enter shows one with each try and what the judge said."""
  back = property(lambda self: "all repairs" if own.open else "close")
  def sheet(self):
    rows, high, title = those(), max(1, (me.height - 11) // 3), "Repairs of furb"
    if runs(): again(1 - me.now % 1)
    if why := (seen_() or {}).get("why"): return sheet(title, text((str(why), "warn"), measure=READS))
    if not rows and runs(): return sheet(title, text("furb met no fault of its own yet"), text(("The first one stands here with each try to repair it, and what the judge says of that.", "dim"), measure=READS))
    if not rows: return sheet(title, text("furb does not repair itself in this session"), text(("Once you start it, an agent repairs each fault of furb that shows here, in a copy of the source. A judge that it cannot change plays the repair, and only what holds goes into main and into this session. Each repair asks your model.", "dim"), measure=READS))
    here = at(rows)
    if own.open: return sheet(title, *whole(rows[here], me.height - 13))
    own.first = max(0, min(max(own.first, here - high + 1), here, len(rows) - high))
    return sheet(title, *[x for n, f in enumerate(rows[own.first:own.first + high], own.first) for x in [""] * (n > own.first) + [one(f, n == here)]], told="" if runs() else "it is off", count=f"{here + 1} of {len(rows)}")
  def move(self, by):
    rows = those()
    if own.open: own.up = max(0, own.up - by)
    elif rows: own.on = rows[max(0, min(at(rows) + (by > 0) - (by < 0), len(rows) - 1))].at
  def keys(self):
    if own.open: return [("up down", "scroll", "")]
    rows, now_ = those(), turn()
    return [*[("up down", "move", "")] * (len(rows) > 1), *[("enter", "show it", lambda: shows(rows[at(rows)].at))] * bool(rows), *[("s", now_, switch)] * bool(now_)]
  def end(self):
    if own.open: own.open = False
    else: super().end()

async def switch():
  """Start it or stop it. A stop in the middle of a repair loses that one, so it is asked."""
  if not (those_ := loops()): return send(command="/repair_furb on=yes", to=view.agent)
  if any(map(works, those())) and not await sure("Stop it? The repair under way is lost."): return
  send(command="/repair_furb on=no", to=those_[0].agent)

@click("repair")
def shows(which): own.on, own.open, own.up = float(which), True, 0
@wheel("repair")
def _(rows): Repairs().move(-3 if rows < 0 else 3)
@click("repairs")
def _(_): repair_furb()

@wrap("top")
def door(top):
  """While a repair is under way, and only then, the top says so."""
  if not loops() or me.width < 80 or not top or top[0] != "t" or not any(map(works, those())): return top
  return ["t", {**top[1], "right": pieces([("repairs furb   ", "accent", "repairs"), *(top[1].get("right") or [])])}, *top[2:]]

@wrap("hides")
def _(below, a): return below or a.kind == "bash" and str(a.words[0]).endswith(("# furb repairs itself", "test -f xtask/check/repair.py"))

@on("told")
def says(line, said):
  if Repairs.shown() and str(line).startswith("/repair_furb"): notice(said, "", 6)

@command
def repair_furb(on=""):
  """See how furb repairs itself, and start or stop it"""
  if on: return send(command=f"/repair_furb on={on}", to=view.agent)
  if not Repairs.shown(): own.on, own.open, own.first = 0, False, 0; Repairs.open()
known_as("repair_furb", "improve", "repairs", "self_repair")
