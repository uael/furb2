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
  return [(short_model(one.get("model")) or "no model", ""), (f"  begun by {by}" if by not in ("", "main") else "", "dim"), (f"  read {one['used']:,} tokens for its last answer" if one.get("used") else "", "dim"), ("   press shows its work" if name != view.agent else "", "faint")]
