"""heard: what became of an answer that he gave. Its question says that it is queued until its agent has it, and for a moment that the agent read it and goes on."""

def heard(b):
  """Some words behind his answer, or none once it is no news. A program that waited for it shows that by the next thing that it does, and else the next reply of its agent reads it."""
  if b.kind != "ask" or b.end is None or b.error or str(b.words[0])[:1] != "@": return []
  if "heard" not in b.known:
    made = next((those for (agent, _), those in programs.items() if agent == b.agent and b in those), [])
    later = [a.at for a in calls.values() if a.agent == b.agent and a.at >= b.end and (a.kind == "reply" or a in made)]
    if not later:  # nothing tells that a program came to its end, so only what stands in the way of the next reply is known
      if (soon := b.end + SOON - me.now) > 0: again(soon); return []  # what is read at once was never queued
      return [("  queued", "dim")] if states(b.agent) or any(a.kind == "reply" and a.agent == b.agent for a in running()) else []
    b.known["heard"] = min(later)
  left = b.known["heard"] + NEWS - me.now
  if left <= 0 or not any(a.agent == b.agent for a in going()): return []
  again(left)
  return [(f"  {b.agent} read it and goes on" if me.width >= 90 else "  read", "dim")]
NEWS = 20  # seconds
