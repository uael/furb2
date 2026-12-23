"""agents in the window: each card of the list says also the model of its agent, and who began it when that is not main."""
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

@wrap("card")
def _(card, agent, how):
  head = card
  while head[0] != "t": head = head[2] if head[0] == "b" else head[2][0]
  by = made(agent)
  head[2] += pieces([("  " + short_model(agents[agent].get("model")), "faint"), (f" by {by}" if by not in ("", "main") else "", "faint")])
  return card
