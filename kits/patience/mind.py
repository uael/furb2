"""patience: when what runs keeps a prompt waiting for long, you are asked whether that is right."""

# What follows is in no text that you read at your start. await read("furb:kits/patience/mind.py", span()) shows it.

def _next():
  """The time at which a wait is asked about, and its prompt. A wait on a person or on another mind is theirs, and one that nothing can end is not armed, since furb ends it."""
  found = []
  for p in prompts.values():
    on = [a for a in acts.values() if a.by is p]
    if p.id == "room" or p.state not in ("works", "waits") or any(a.first or a.id in prompts or a.id.startswith("prompt") for a in on): continue
    if on or any(not one[2].cancelled() for one in loop().timers): found.append((getattr(p, "asked", loop().time()) + 60 * settings["minutes"] * 2 ** min(max(p.idle - 1, 0), 3), p.id))
  return min(found, default=None)

@on("born", "kit", "act", "done", "stop")
async def _watch(*_):
  """One timer, for the wait that comes first. Each reply that brings nothing new doubles the time to the next question."""
  for a in acts.values():
    if a.id.startswith("reply") and a.by: a.by.asked = a.since
  old, me.watch = getattr(me, "watch", None), asyncio.current_task()  # before it waits, so of two that begin at once one stays
  if old: old.cancel(); await asyncio.sleep(0)
  while due := _next():
    if due[0] > loop().time(): await asyncio.sleep(due[0] - loop().time()); continue
    p, now = prompts[due[1]], loop().time()
    runs = [f"{x.id} ({(now - x.since) / 60:.0f} min{': ' + str(x.what[1][0])[:100] if hasattr(x, 'what') and x.what[1] else ''})" for x in (acts | running).values() if x.by is p]
    say("patience", f"{p.id} has waited {(now - p.asked) / 60:.0f} minutes on {', '.join(runs)}. Is that right? Do now what needs none of it, stop what will not come, or write pass to wait on.")
    p.news, p.asked = True, now
    return
