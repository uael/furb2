# What went wrong before anything could begin: one sentence, the place, and what helps.

WAYS = "In a terminal, `furb rollback` opens this session with the furb of before."

def failed_at(why):
  """The last line of a trace, which says what failed, and where that was. Any other reason is its own sentence."""
  if "Traceback (most recent call last)" not in why: return why, None
  said = next(line.strip() for line in reversed(why.splitlines()) if line.strip())
  places_ = re.findall(r'File "([^"<]+)", line (\d+)', why)
  return said, ":".join(places_[-1]).replace("furb:", "engine.py:") if places_ else None

def sentence(agent, why):
  said, at = failed_at(why)
  if said == why: return [text((f"{agent} stands still: {why}", "bad"), lead=icon("stuck", "bad"))]
  whole = trouble.whole == agent
  return [text((f"{agent} cannot go on: {said}", "bad"), lead=icon("stuck", "bad")), text((homed(at), "dim"), lead="  ") if at else None, text(*inline(WAYS), lead="  "),
    text(icon("open" if whole else "folded", "dim"), ("all of it", "dim"), lead="  ", on=f"trace {agent}"), text((why.strip(), "dim"), lead="    ") if whole else None]

trouble = types.SimpleNamespace(whole=None)
@click("trace")
def _(agent): trouble.whole = None if trouble.whole == agent else agent
@tip("trace")
def _(agent): return [("Click to fold it again" if trouble.whole == agent else "Click to read each step that led there", "dim")]

@wrap("requests")
def _(below):
  """The agents that stand still, above the input."""
  rows = [line for agent, why in halted for line in sentence(agent, why)]
  return column(*rows, below) if rows else below
# A session that is there and says nothing: what he sent waits, so he reads since when, and one press begins it again. Nothing of it is lost, since all of it stands in its log.
silent = types.SimpleNamespace(runs=None, why="", after=6)
def silent_since():
  """Since when the session owes him a word on what he sent, or None. The time counts from its last word."""
  late = [one["at"] for one in state("sent").values() if not one["got"]] if me.linked else []
  return max(min(late), me.heard, me.tied) if late else None

@wrap("requests")
def quiet_(below):
  since_ = silent_since()
  if since_ is None: silent.why = ""; return below
  if me.now - since_ < silent.after: again(silent.after - me.now + since_); return below
  again(1)
  took = f"  {seconds(int(me.now - since_))}"
  if silent.runs: rows = [text(*shine("Restarting the session", "warn"), lead="  ")]
  elif me.heard < me.tied and me.now - since_ < 60: rows = [text(("The session reads its log", "warn"), (took, "dim"), lead="  ", cut=True)]
  else: rows = [text(("The session does not answer", "warn"), (took, "dim"), *[("   ", ""), ("restart it", "bold accent", "revive")] * (not me.far), lead="  ", cut=True)]
  return column(*rows, text((silent.why, "bad"), lead="  ", most=2) if silent.why else None, below)

def revived(said):
  if said is None: silent.why, silent.runs = silent.runs.why if silent.runs else "", None
@click("revive")
def revive(_name=""):
  if not silent.runs: silent.why, silent.runs = "", Program("restart", revived)
@tip("revive")
def _(_name): return [("End the program that runs this session and begin it again. Its agents go on where they were, and what you sent goes out once", "dim")]

@command
def restart():
  """Restart this session, as when it does not answer. Its agents go on where they were."""
  if me.far: return notice("this session runs on another machine: `furb restart` there does it", "warn")
  revive()

@once
def outages():
  """The replies that wait since one provider gives no answer at all, by the moment since when: one cause, which he reads once."""
  got = {}
  for a in running():
    if a.kind == "reply" and a.agent in living() and (flow := live.get((a.agent, a.name))) and flow.waits and flow.down: got.setdefault(int(flow.down), []).append((a, flow))
  return got
def out_of(a): return any(a is one for those in outages().values() for one, _ in those)

@wrap("requests")
def out_(below):
  """Each provider that gives no answer, once: whom it holds up, since when and why, the next try, and the press that asks another model."""
  rows = []
  for those in [*outages().values()][:3]:
    names_ = [*dict.fromkeys(a.agent for a, _ in those)]
    said, next_ = those[0][1].waits, min((flow.until for _, flow in those if flow.until), default=0)
    why = said[:end] if (end := said.find("). ") + 1) else re.split(r"[.] ", said)[0]
    again(1)
    soon = f"next try in {seconds(int(next_ - me.now))}" if next_ - me.now >= 1 else "trying again" if next_ else ""
    rows += [text((names_[0] if len(names_) == 1 else many(len(names_), "agent"), "bold"), (" waits" if len(names_) == 1 else " wait", "bold"), (f"   {soon}" if soon else "", "dim"), *[("   ", ""), ("change the model", "accent", "key f2")] * (view.agent in names_), lead=icon("stuck"), cut=True), text((why.rstrip("."), "dim"), lead="  ", most=2)]
  return column(*rows, below) if rows else below

@key("f7", over=True)
@command
def refresh():
  """Refresh this window, with your message and your place as they are. f7 does the same."""
  do("anew")
