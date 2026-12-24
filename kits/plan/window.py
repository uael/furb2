"""plan in the window: beside the model of the agent that he talks to stands `plan` while it only thinks and answers. ctrl+t begins and ends it."""

def on_(agent): return any((posture(a.words) or {}).get("state") == "plan" for a in asked_here() if a.agent == agent)

@wrap("steers")
def planned(below, agent, person): return [*below, ("   ", ""), ("plan", "accent", "plan")] if not person and on_(agent) else below

@key("ctrl+t")
def turns():
  agent = state("view").agent
  if me.may == "read": return notice("you read along here", "warn", 4)
  send(command="/plan no" if on_(agent) else "/plan", to=agent)

@click("plan")
def _(_): turns()
@tip("plan")
def _(_): return [("It only thinks and answers: no file changes and no command runs. A press or ctrl+t takes it back", "faint")]

@wrap("deeds")
def _(below):
  for one in below or []:
    if one.slash == "/plan": one.name, one.about, one.does, one.key, one.now = "Only think and answer", "No file changes and no command runs until you take it back", turns, "ctrl+t", "on" * on_(state("view").agent)
  return below
