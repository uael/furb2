"""provenance: a line in the room where a name of a model stands for another version than before, and one where a model made up what it wrote."""
def version(a):
  """The whole name of the model that gave a reply, as its provider told it, or none."""
  return ((a.value[2] or {}).get("version") or "") if a.kind == "reply" and a.value and len(a.value) > 2 else ""
def plainly(model):
  """The name of a model without its effort, which is the end of it."""
  name, _, last = model.rpartition("/")
  return name if last in ready(model).get("efforts", []) else model

newer_ = types.SimpleNamespace(key=None, of={})
def newly():
  """The replies that another version gave than the last one of that name, also across other models: (agent, reply) to both versions."""
  key = len(calls), len(running()), len(look(models=True))
  if key == newer_.key: return newer_.of
  last, of = {}, {}
  for a in sorted((a for a in calls.values() if version(a)), key=lambda a: int(a.name.removeprefix("reply") or 0)):
    one = a.agent, plainly(a.words[0])
    was, last[one] = last.get(one), version(a)
    if was and was != last[one]: of[a.agent, a.name] = was, last[one]
  newer_.key, newer_.of = key, of
  return of

@wrap("program")
def versioned(below, i):
  """A quiet line where a name stands for another version than before, so nobody wonders why its answers differ."""
  if not (two := newly().get((i.call.agent, i.call.name))): return below
  return column("", text((f"{plainly(i.call.words[0])} is now {two[1]}. It was {two[0]}", "dim"), lead=("↔ ", "faint"), cut=True), below)

MADE_UP = {"result": "The model made up a result here. furb cut it, and the agent goes on", "tool": "The model called a tool it does not have. furb cut it, and the agent goes on"}

@wrap("program")
def cut_off(below, i):
  """A quiet line right below a program at whose end the model wrote what never happened, so nobody takes it for a result."""
  a = i.call
  what = (a.value[2] or {}).get("made_up") if a.end is not None and a.value and len(a.value) > 2 else None
  return column(below, text((MADE_UP[what], "dim"), lead="  ", most=3)) if what in MADE_UP else below
