"""compact: when your past grows too long, you choose what stays of it."""
LIMIT = 250_000

async def shrink():
  """Ask yourself what must stay, then let go of the rest. It starts by itself past LIMIT tokens."""
  asked = prompt(tuple[list[str], str], "Your past grows past the limit. Which parts of it, by name such as 'reply12', must stay word for word, and what must you still know of the rest?")
  me.shrink = asked.id
  forget(*await asked)

@on("born", "done", "stop")
def grown(id, value=None, error=None):
  if error and error.startswith("too long"): forget([t[0] for t in turns[-6:]], "The request was too long for the model, so your past before this is gone.")
  elif me.used > LIMIT and getattr(me, "shrink", "") not in acts: return shrink()
