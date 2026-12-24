"""versions: a line in the room where a name of a model stands for another version than before. It runs after inner.py, which draws each program anew and would hide it."""
newer_ = types.SimpleNamespace(key=None, of={})
def newly():
  """The replies that another version gave than the last one of that name, also with another model between them: (agent, reply) to both versions."""
  key = len(calls), len(running()), len(look(models=True))
  if key == newer_.key: return newer_.of
  last, of = {}, {}
  for a in sorted((a for a in calls.values() if version(a)), key=lambda a: int(a.name.removeprefix("reply") or 0)):
    one = a.agent, leveled(a.words[0])[0]
    was, last[one] = last.get(one), version(a)
    if was and was != last[one]: of[a.agent, a.name] = was, last[one]
  newer_.key, newer_.of = key, of
  return of

@wrap("program")
def versioned(below, i):
  """A quiet line where a name stands for another version than before, so nobody wonders why its answers differ."""
  if not (two := newly().get((i.call.agent, i.call.name))): return below
  return column("", text((f"{leveled(i.call.words[0])[0]} is {two[1]} from here on, and was {two[0]}", "dim"), lead=("⇄ ", "faint"), cut=True), below)
