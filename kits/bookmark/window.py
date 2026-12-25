"""bookmark in the window: where he stopped reading. When he comes back after a while, a quiet row stands above the first thing that came since he left."""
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
