"""headroom in the window: a command that stands still or runs slowly for the sake of the machine says so where it runs, with the reason. While the processors are full, the last row of the side says which agent and which of its commands takes the most of them. Where no side stands, the top says that they are full, and a press there opens the side."""
NOW = "~/.local/state/furb/headroom/now.json"  # what headroom.py writes at each look

def guarded():
  """What the guard of this machine says now, or nothing when it is gone."""
  try: now = json.loads((look(files=[NOW], most=200_000) or [["", "{}"]])[0][1])
  except ValueError: return {}
  return now if me.now - me.offset - now.get("at", 0) < 60 else {}

@wrap("queued")
def _stands(below, b):
  if below or b.end is not None: return below
  mine = lambda folder: folder.endswith(f"/jobs/{b.name}") and f"/{me.session}/" in folder and (folder.split("/")[-3] == b.agent or folder.split("/")[-3] not in agents)
  now = guarded()
  held = next((how["why"] for folder, how in now.get("held", {}).items() if mine(folder)), "")
  return {"memory is short": "standing still while memory is short"}.get(held, "waiting for another large command") if held else "making room for another project" if any(map(mine, now.get("slowed", ()))) else below

@wrap("hides")
def housekeeping(below, a):
  """The program that guards the machine runs as long as the session, for nobody in particular: an agent at rest read as working for hours."""
  return below or not a.by and a.kind == "bash" and str(a.words[0]).startswith("args=$(ps -o args= -p $PPID); session=")

its = types.SimpleNamespace(got=None, at=0.0, last=None)  # what the last look at a full machine found, and when

@once
def full():
  """Who fills the machine, for two minutes after a look that found it full, so that the row does not come and go. A look a minute, and none before a command has run for 10 s."""
  if any(a.kind == "bash" and me.now - a.at >= 10 and not housekeeping(None, a) for a in running()):
    got = look(kit="headroom", said={})
    if (one := seen.get(json.dumps({"kit": "headroom", "said": {}}))) and one["at"] == me.now: one["at"] += 50
    if got and got is not its.last:
      its.last = got
      if got.get("full"): its.got, its.at = got, me.now
  if not its.got or me.now - its.at >= 120: return None
  again(its.at + 120 - me.now)
  return its.got

def takes(got):
  """Who takes the most, how many cores, and what a press opens."""
  those = [one for one in got["those"] if one[2] >= 1]
  if got["others"] > (those[0][2] if those else 1): return "another session", got["others"], "tell headroom"
  if not those: return "not by furb", got["used"], "tell headroom"
  agent, name, n = those[0]
  a = calls.get((agent, name))
  words = re.sub(r"^(cd \S+ *(&&|;) *|\w+=\S+ +)+", "", str(a.words[0]).strip()) if a and a.kind == "bash" else ""
  return ", ".join([agent, *[short(words, 40)] * bool(words)]), n, f"agent {agent}"

@wrap("work")
def _(below, wide, most):
  if not (got := full()): return below
  who, n, on = takes(got)
  row_ = text(("CPU full", "dim"), (f"  {who}", "faint"), right=(f"  {min(round(n), got['cores'])} of {got['cores']}", "faint"), cut=True, on=on)
  return column(below, row_) if below else row_

@wrap("top")
def _(top):
  if me.beside or not top or top[0] != "t" or not full(): return top
  return ["t", {**top[1], "right": pieces([("CPU full   ", "dim", "key ctrl+b"), *(top[1].get("right") or [])])}, *top[2:]]

@tip("headroom")
def _(_): return [(f"{round(its.got['used'])} of {its.got['cores']} cores are in use", "faint")] if its.got else []
