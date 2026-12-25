"""bookmark in the window: where he stopped reading. When he comes back after a while, a quiet row stands above the first thing that came since he left. The side marks
each agent that said something to him that he has not looked at yet, and the tab of his terminal says how many questions wait."""
comes = state("since", least=60, view="", last="", gone=0.0, mark="", at=0.0)

@on("focused")
def _(here):
  if not here:
    if not view.read and items: comes.view, comes.last, comes.gone = view.agent, items[-1].key, me.now
  elif comes.last and me.now - comes.gone >= comes.least: comes.mark, comes.at, comes.last = f"{comes.view} {comes.last}", comes.gone, ""

@wrap("says")
def _(below, said):
  if said.keys() & {"say", "answer"}: comes.mark = ""
  return below

@widget("since")
def came_since(drawn):
  """The rows of the room with that mark in front of the first one that is new. It stays until he leaves so long again, or writes."""
  agent, _, last = comes.mark.partition(" ")
  if agent != view.agent or view.read or last not in me.at: return drawn
  new = next((one for one in drawn if me.at.get(one[0], -1) > me.at[last]), None)
  if not new: return drawn
  said = f"New since {clock(comes.at)}  "
  mark = text((said, "accent"), ("─" * max(me.width - 2 * edge() - len(said) - 2, 0), "line"), lead="  ")
  return [[key, column(mark, node) if key == new[0] else node] for key, node in drawn]

spoke = state("spoke", seen={}, since=0.0)
heard = types.SimpleNamespace(key=None, last={}, tab="")

def to_him(i): return i.sort == "talk" and i.who in agents and i.to in ("", "@people", "@" + me.who)

@widget("unread")
@once
def not_looked():
  """The agents whose last words to him he has not seen. He sees what the page shows at its end while he looks at this window."""
  if not spoke.since: spoke.since = me.now
  if heard.key != (key := (len(every), len(items), view.agent, looks_ := me.focused and where.at is None and not view.read)):
    heard.key, heard.last = key, {i.who: i.at for i in every if to_him(i)}
    if looks_ and (new := {i.who: i.at for i in items if to_him(i)}).items() - spoke.seen.items(): spoke.seen = {**spoke.seen, **new}
  return {name for name, at in heard.last.items() if at > spoke.seen.get(name, spoke.since)}

@widget("tab")
def tab_says():
  """The name of this session, with the count of the questions that wait for him before it, as a browser counts what is new."""
  own = show("session name") or me.folder.rstrip("/").rsplit("/", 1)[-1] or "furb"
  asks = sum(me.opened in ("", a.agent) for a in questions())
  return f"({asks}) " * bool(asks) + short(own, 40)

@on("drawn")
def _(*_):
  not_looked()  # also where no list of the agents shows, or what he read there would count as new later
  if (said := show("tab") or "") != heard.tab and me.title in ("", heard.tab): title(said); heard.tab = said
