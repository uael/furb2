"""agents in the window: a pointer on a row of the list tells the model of that agent, and who began it when that is not main."""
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

@tip("agent")
def _(name):
  one, by = agents.get(name, {}), made(name)
  return [(short_model(one.get("model")) or "no model", ""), (f"  started by {by}" if by not in ("", "main") else "", "dim"), (f"  {one['used']:,} tokens in its context" if one.get("used") else "", "dim"), ("   click to open it" if name != view.agent else "", "faint")]

@wrap("gave")
def _(below, agent):
  """The logs know it, and they are asked once in a minute, while an agent works for long: a look alone is made again after ten seconds."""
  said = {"gave": True}
  got = look(kit="agents", said=said) or {}
  if (one := seen.get(json.dumps({"kit": "agents", "said": said}))) and one["at"] == me.now: one["at"] += no_result.every - 10
  return got.get(agent, below)
