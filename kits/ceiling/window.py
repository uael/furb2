"""ceiling in the window: beside the model of the agent that he talks to stands what it used of its bound. A press gives it another one."""

def stands(agent):
  """The bound of an agent as (share, unit, words), that of which more is used when it has two, or None."""
  how = next((how for a in asked_here() if a.agent == agent and (how := posture(a.words)) and how["state"] == "ceiling"), None)
  if not how: return None
  (usd, tokens), (paid, took) = how["may"], how["spent"]
  return max([(paid / usd, "dollars", f"${paid:,.2f} of ${usd:,.2f}") for _ in [0] if usd] + [(took / tokens, "tokens", f"{took:,} of {tokens:,} tokens") for _ in [0] if tokens])

@wrap("steers")
def _(below, agent, person):
  one = None if person or me.width < 60 else stands(agent)
  return [*below, ("   ", ""), (one[2], "warn" if one[0] >= 0.8 else "dim", "ceiling")] if one else below

@click("ceiling")
async def _(_):
  agent = state("view").agent
  if me.may == "read": return notice("you read along here", "warn", 4)
  one = stands(agent)
  got = one and await ask(f"How many {one[1]} may {agent} spend from now on?", hint="0 takes the bound away")
  if not got: return
  said = got.strip().lstrip("$").replace(",", "")
  if not re.fullmatch(r"\d+(\.\d+)?" if one[1] == "dollars" else r"\d+", said): return notice(f"{got} is no number of {one[1]}", "warn")
  send(command=f"/budget usd={said}" if one[1] == "dollars" else f"/budget tokens={said}", to=agent)
@tip("ceiling")
def _(_): return [("Once it is spent you are asked before any model. Press for another bound", "faint")]

@wrap("deeds")
def _(below):
  for one in below or []:
    if one.slash == "/budget": one.name, one.about = "Bound what an agent may spend", "Once it is spent you are asked, and no model before you answer"
  return below
