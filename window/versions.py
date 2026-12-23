"""versions: a line in the room where a name of a model stands for another version than before. It runs after inner.py, which draws each program anew and would hide it."""
newer_ = types.SimpleNamespace(key=None, of={})
def newly():
  """The replies that another version gave than the one before, under the same name: (agent, reply) to both versions."""
  key = len(calls), len(running())
  if key == newer_.key: return newer_.of
  last, of = {}, {}
  for a in sorted((a for a in calls.values() if version(a)), key=lambda a: int(a.name.removeprefix("reply") or 0)):
    name, was = last.get(a.agent, ("", ""))
    if name == a.words[0] and was != version(a): of[a.agent, a.name] = was, version(a)
    last[a.agent] = a.words[0], version(a)
  newer_.key, newer_.of = key, of
  return of

@wrap("program")
def versioned(below, i):
  """A quiet line where a name stands for another version than before, so nobody wonders why its answers differ."""
  if not (two := newly().get((i.call.agent, i.call.name))): return below
  return column("", text((f"{leveled(i.call.words[0])[0]} is {two[1]} from here on, and was {two[0]}", "dim"), lead=("⇄ ", "faint"), cut=True), below)
