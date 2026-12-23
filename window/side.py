"""side: who works in this session, one card for each agent, and a press on a card opens its work in the room."""

aside = state("agents", show=None)  # whether a person wants the list. While he said nothing it stands once a second agent works
over = types.SimpleNamespace(open=False, first=0)  # whether the list stands over a narrow window, and the first card of it

def since(s): return "now" if s < 60 else f"{s // 60:.0f}m" if s < 3600 else f"{s // 3600:.0f}h" if s < 86400 else f"{s // 86400:.0f}d"

def stands(agent):
  """How an agent stands: its place in the list, its sign, since when, and what it does in words."""
  asks, why = [a for a in questions() if a.agent == agent], dict(halted).get(agent)
  if why: return 0, ("■ ", "bad"), agents[agent].get("at"), [(why, "bad")]
  if asks: return 0, ("? ", "warn"), asks[0].at, [(short(asks[0].words[2]), "warn")]
  open_ = [asked[agent, id].at for id in waits.get(agent, {}) if (agent, id) in asked]
  works = [a for a in going() if a.agent == agent]
  on = [a for a in running(agent) if a.kind == "ask" and not posture(a.words)]
  if still := told_state(agent):  # what it began before runs on, and one step of it may think now
    if works: return 1, (spin() + " ", "accent"), min(a.at for a in works), [*still[:3], ("  ", ""), *doing(agent)[0]]
    return 2, ("‖ ", "warn"), states(agent)[0][1], still
  if not (open_ or works or on): return 2, ("  ", ""), agents.get(agent, {}).get("at"), []
  says = doing(agent)[0] if works else [("waits for ", "dim"), ", ".join(dict.fromkeys(a.words[0].lstrip("@") for a in on))] if on else [("works", "dim")]
  return 1, (spin() + " ", "accent"), min(open_ or [a.at for a in works + on]), says

def ordered():
  """The agents with how each stands: main, then who needs a person, then who works, then who rests, the last one to end first."""
  those = [(name, stands(name)) for name in living()]
  return sorted(those, key=lambda c: (c[0] != "main", c[1][0], -(c[1][2] or 0) if c[1][0] == 2 else 0))

@widget("card")
def card(agent, how):
  rank, sign, at, says = how
  on = agent == view.agent
  if rank < 2: again(1 - me.now % 1)
  time_ = "" if not at else since(me.now - at) if rank == 2 else seconds(int(me.now - at))
  head = text((agent, "bold" if on or rank < 2 else ""), lead=sign, right=(time_, "faint" if rank == 2 else "dim"), cut=True)
  return box(column(head, text(*says, lead="  ", cut=True) if says else None), edge="none", pad=1, fill="fill" if on else "", on=f"agent {agent}")

@widget("side")
def side():
  """The list at the right of the room. It scrolls, and says what stands below. In a narrow window it stands over the room when a person asks for it."""
  narrow = me.wide < 110
  if not (over.open if narrow else len(living()) > 1 if aside.show is None else aside.show): return None
  wide, blank = breadth(), text(rest=(" ", ""))
  cards, under_ = ordered(), None if narrow else show("context", wide - 2)
  tall_, high = [2 + bool(how[3]) for _, how in cards], me.height - 3 - (tall(under_) + 1 if under_ else 0)
  most = len(cards)
  while most and sum(tall_[most - 1:]) <= high: most -= 1
  over.first = max(0, min(over.first, most))
  end = over.first
  while end < len(cards) and sum(tall_[over.first:end + 1]) <= high: end += 1
  shown, under = [x for c in cards[over.first:end] for x in (show("card", *c), blank)], len(cards) - end
  busy = sum(how[0] < 2 for _, how in cards)
  list_ = column(text(("Agents", "dim"), (f"  {busy} work" + "s" * (busy == 1) if len(cards) > 1 and busy else "", "faint"), lead=" ", right=("ctrl+b ", "faint"), cut=True, on="key ctrl+b"), blank, *shown,
    *[blank] * (high - sum(tall_[over.first:end])), text((f"↓ {under} more", "faint") if under else "", lead="   "), *[under_, blank] * bool(under_), on="tell side", w=wide, left=0 if narrow else 1, inset=0 if narrow else 1, **({"fill": "float"} if narrow else {}))
  return above(me.wide - wide, 0, list_, wide) if narrow else list_

@wheel("side", "agent")
def _(rows): over.first += 1 if rows > 0 else -1

@key("ctrl+b")
def _():
  if me.wide < 110: over.open = not over.open
  else: aside.show = not me.beside
@key("esc")
def _():
  if not over.open: return False
  over.open = False
@key("shift+tab")
def _():
  those = [name for name, _ in ordered()]
  go(those[(those.index(view.agent) + 1) % len(those)] if view.agent in those else "main")

@click("agent")
def _(name): go(name); over.open = False
@on("pressed")
def _(name):
  if name.split(" ")[0] not in ("agent", "key", "tell"): over.open = False
@tip("agent")
def _(name):
  one = agents.get(name, {})
  return [(one.get("model") or "no model", ""), (f"  read {one['used']:,} tokens for its last answer" if one.get("used") else "", "dim"), ("   press shows its work" if name != view.agent else "", "faint")]
@menu("agent")
def _(name): return [["show its work", lambda: go(name)], ["write to it", lambda: (go(name), fill(""))], ["copy its name", lambda: copy(name)]] + [["stop what it does", lambda: halt([a for a in going() if a.agent == name])]] * any(a.agent == name for a in going())
