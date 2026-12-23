"""ceiling: what an agent may spend, and a hold that a person ends."""

def ceiling(usd: float = 0, tokens: int = 0):
  """What you may spend from now on, in dollars or in tokens that came from no cache. Once it is spent a person is asked, and no model before he answers. 0 is no bound."""
  me.may, me.spent, me.began = [usd, tokens], [0, 0], loop().row

def pause(why="a person asked for it"):
  """Hold this agent: no model is asked before a person says how it goes on. What runs goes on."""
  def told(said): asks["room"].unread = True; to_inbox("pause", f"You were held: {why}. Now: {said}")
  _hold(f"{me.name} is held: {why}. How does it go on?", "str", told)

# What follows is in no text that you read at your start. await read("furb:kits/ceiling/agent.py", span()) shows it.

def _hold(text, answer_type, made):
  """A call that comes first: while it is open no model is asked, and each window shows who can act."""
  if not any(a.before_reply and a.what[1][0] == "@people" for a in calls.values()): call("ask", "@people", answer_type, text, [], made=made, before_reply=True)

@on("created")
def _begun(*_): ceiling(*getattr(me, "may", (settings["usd"], settings["tokens"])))  # a copy may spend what its source may, from zero

@on("done")
def _spent(id, value=None, error=None):
  if not id.startswith("reply") or not isinstance(value, list): return
  if not hasattr(me, "may"): _begun()
  if me.began == loop().row: return  # the reply that set the ceiling was asked before it
  told, (usd, tokens) = (value[2:] or [{}])[0], me.may
  me.spent = [me.spent[0] + (told.get("usd") or 0), me.spent[1] + sum(told.get(k) or 0 for k in ("new", "written", "out"))]
  if usd and told.get("usd") is None: _hold(f"{me.name} may spend ${usd}, but its provider told no price. How many tokens may it spend instead?", "int", lambda n: ceiling(0, n))
  elif usd and me.spent[0] >= usd: _hold(f"{me.name} spent ${me.spent[0]:.2f} of the ${usd} that it may. How many dollars more?", "float", ceiling)
  elif tokens and me.spent[1] >= tokens: _hold(f"{me.name} spent {me.spent[1]:,} of the {tokens:,} tokens that it may. How many more?", "int", lambda n: ceiling(0, n))
