"""strain in the window: while the processors are full, the last row of the side says which agent and which of its commands takes the most of them. Where no side stands, the top says that they are full, and a press there opens the side."""
its = types.SimpleNamespace(got=None, at=0.0, last=None)  # what the last look at a full machine found, and when

@once
def full():
  """Who fills the machine, for two minutes after a look that found it full, so that the row does not come and go. A look a minute, and none before a command has run for 10 s."""
  if any(a.kind == "bash" and me.now - a.at >= 10 for a in running()):
    got = look(kit="strain", said={})
    if (one := seen.get(json.dumps({"kit": "strain", "said": {}}))) and one["at"] == me.now: one["at"] += 50
    if got and got is not its.last:
      its.last = got
      if got.get("full"): its.got, its.at = got, me.now
  if not its.got or me.now - its.at >= 120: return None
  again(its.at + 120 - me.now)
  return its.got

def takes(got):
  """Who takes the most, how many cores, and what a press opens."""
  those = [one for one in got["those"] if one[2] >= 1]
  if got["others"] > (those[0][2] if those else 1): return "another session", got["others"], "tell strain"
  if not those: return "not by furb", got["used"], "tell strain"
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

@tip("strain")
def _(_): return [(f"{round(its.got['used'])} of {its.got['cores']} cores are in use", "faint")] if its.got else []
