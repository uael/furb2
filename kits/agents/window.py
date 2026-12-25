"""agents in the window: a pointer on a row of the list tells the model of that agent, and who began it when that is not main. ctrl+z holds the agent that he looks at, and lets it go on."""
known_as("recap", "status")
known_as("rename", "name")

def short_model(name):
  """A model as a person says it: opus-4-5/high of anthropic/claude-opus-4-5-20251101/high."""
  return re.sub(r"-20\d{6}\b", "", re.sub(r"^(?:.*/)?claude-", "", name or ""))

def made(name):
  """Who began an agent. The session says it once for each, since it does not change."""
  one = agents.get(name, {})
  if "by" not in one:
    for other in look(agents=True):
      if other["name"] in agents: agents[other["name"]]["by"] = other.get("by") or ""
  return one.get("by") or ""

begun = {}  # what each agent was begun for, and when that was seen
@once
def unknown(): return [name for name in living() if not begun.get(name, ("",))[0] and me.now - begun.get(name, ("", -99))[1] > 60]
@widget("purpose")
def purpose(agent):
  """What an agent is for, in the words of its first task, which its log knows."""
  names = [] if agent in begun else unknown()
  got = look(kit="agents", said={"for": living()}) if names else None
  if got and "why" not in got: begun.update({name: (got.get(name, ""), me.now) for name in living()})
  return begun.get(agent, ("",))[0]

@tip("agent")
def _(name):
  one, by = agents.get(name, {}), made(name)
  return [(f"{name}  ", "bold"), (f"{short(show('purpose', name) or '', 90)}   ".lstrip(), ""), (short_model(one.get("model")) or "no model", ""), (f"  started by {by}" if by not in ("", "main") else "", "dim"), (f"  {one['used']:,} tokens in its context" if one.get("used") else "", "dim"), ("   click to open it" if name != view.agent else "", "faint")]

@wrap("gave")
def _(below, agent):
  """The logs know it, and they are asked once in a minute, while an agent works for long: a look alone is made again after ten seconds."""
  said = {"gave": True}
  got = look(kit="agents", said=said) or {}
  if (one := seen.get(json.dumps({"kit": "agents", "said": said}))) and one["at"] == me.now: one["at"] += no_result.every - 10
  return got.get(agent, below)

pressed_ = {}  # by agent, whether his key held it last and when, which counts until the session has said so
def held(agent):
  how, at = pressed_.get(agent, (None, 0))
  return how if me.now - at < 3 else any((posture(a.words) or {}).get("state") == "paused" for a in asked_here() if a.agent == agent)

@key("ctrl+z")
def holds():
  """Pause this agent. The same key lets it go on"""
  agent = state("view").agent
  if me.may == "read": return notice("you can only read here", "warn", 4)
  if agent not in living(): return notice(f"{agent} has finished", stay=4)
  pressed_[agent] = (now_ := not held(agent), me.now)
  send(command="/pause" if now_ else "/resume", to=agent)

@wrap("offers")
def _(those):
  agent = state("view").agent
  says = f"let {short(agent, 16)} go on" if held(agent) else "hold" if any(a.agent == agent and a.by and me.now - a.at >= 1 for a in running()) else ""
  return [*[("ctrl+z", says, "ctrl+z")] * bool(says), *(those or [])]  # first, since a narrow foot leaves out the last ones

@wrap("deeds")
def _(below):
  for one in below or []:
    if one.slash == ("/resume" if held(state("view").agent) else "/pause"): one.does, one.key = holds, "ctrl+z"
  return below

@wrap("talk")
def _(below, i):
  """A pause is a state, which the top and the foot tell for as long as it holds: neither the command nor its bare end is a message. One that failed says why."""
  if getattr(i, "plain", False) and re.match(r"/(pause|resume|wake)\b", i.text): return None
  if getattr(i, "answers", False) and not getattr(i, "failed", False) and re.match(r"/(pause|resume|wake)\b", i.about or ""): return None
  if getattr(i, "plain", False) and i.text[:12] == "/run pass  #": return column("", text((i.text[12:].strip().partition(" What you asked")[0], "dim"), left=2, cut=True))
  return below
