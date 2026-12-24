"""ceiling: what an agent may spend."""

def budget(usd: float = 0, tokens: int = 0, name=""):
  """What you may spend from now on, or the agent of that name, in dollars or in tokens that came from no cache. It is told at half and at nine tenths. Once all is spent a person is asked, and no model before he answers. 0 is no bound."""
  return _bound(usd, tokens, name)

# What follows is in no text that you read at your start. await read("furb://kits/ceiling/agent.py", span()) shows it.
COMMANDS = {"budget": "Set a budget. How much may be spent from now on, in dollars or in tokens", "ceiling": "/budget"}
WORDS = {"budget": {"name": "agent"}}

MARKS = 0.5, 0.9  # a line at each reply would cost tokens in each later request

def _bound(usd, tokens, name=""):
  if name not in ("", me.name): return talk(name, command=f"/run if 'ceiling' not in kits: await kit('ceiling')\nkits['ceiling'].budget({usd!r}, {tokens!r})")
  old, p = getattr(me, "may", [0, 0]), asking.get()
  own = p is not None and (p.who or me.name) == me.name
  wider = any(was and not 0 < now <= was - took for was, now, took in zip(old, (usd, tokens), getattr(me, "spent", [0, 0])))
  if own and wider and getattr(me, "bound_by_other", False): raise Refused("another one gave you this bound, so you can only make it smaller. Who gave it can change it, or a person with /budget")
  if not own or not any(old): me.bound_by_other = not own
  me.may, me.spent, me.began = [usd, tokens], [0, 0], loop().row
  _tell()

def _tell():
  """What is used of the bound, as one open call that each window reads as it reads a pause. It is no question, and it belongs to no ask, so none waits for it."""
  if (old := getattr(me, "bound", None)) in calls.values(): old.cancel()
  me.bound = None
  if not any(me.may): return
  me.bound = call("ask", "@people", "None", f"{me.name} has a bound on what it may spend", [{"state": "ceiling", "goes": True, "may": me.may, "spent": me.spent}])
  me.bound.by = None

def _hold(text, answer_type, made):
  """A call that comes first: while it is open no model is asked, and each window shows who can act."""
  if not any(a.before_reply and a.what[1][0] == "@people" for a in calls.values()): call("ask", "@people", answer_type, text, [], made=made, before_reply=True)

@on("created")
def _begun(*_): budget(*getattr(me, "may", (settings["usd"], settings["tokens"])))  # a copy may spend what its source may, from zero

@on("done")
def _spent(id, value=None, error=None):
  if not id.startswith("reply") or not isinstance(value, list): return
  if not hasattr(me, "may"): _begun()
  if me.began == loop().row: return  # the reply that set the ceiling was asked before it
  told, (usd, tokens) = (value[2:] or [{}])[0], me.may
  before, me.spent = me.spent, [me.spent[0] + (told.get("usd") or 0), me.spent[1] + sum(told.get(k) or 0 for k in ("new", "written", "out"))]
  _tell()
  if usd and told.get("usd") is None: _hold(f"{me.name} may spend ${usd}, but its provider told no price. How many tokens may it spend instead?", "int", lambda n: budget(0, n))
  elif usd and me.spent[0] >= usd: _hold(f"{me.name} spent ${me.spent[0]:.2f} of the ${usd} that it may. How many dollars more?", "float", budget)
  elif tokens and me.spent[1] >= tokens: _hold(f"{me.name} spent {me.spent[1]:,} of the {tokens:,} tokens that it may. How many more?", "int", lambda n: budget(0, n))
  elif any(was < mark * may <= now for was, now, may in zip(before, me.spent, me.may) if may for mark in MARKS):
    used = [f"${me.spent[0]:.2f} of the ${usd:.2f}"] * bool(usd) + [f"{me.spent[1]:,} of the {tokens:,} tokens"] * bool(tokens)
    to_inbox("ceiling", f"You spent {' and '.join(used)} that you may. At its end you stand still until a person answers, so do first what matters most, and begin nothing that the rest does not pay for.")

if any(getattr(me, "may", [])): _tell()  # the kit was off, or this is a newer text of it
