"""spending: `await spending()` says what all cost."""

# What follows is in no text that you read at your start. await read("furb://kits/spending/agent.py", span()) shows it.
COMMANDS = {"spending": "See what all sessions cost. Today or in the last days, at list price", "budget": "Set a budget. How much may be spent from now on, in dollars or in tokens", "ceiling": "/budget"}
import json, shlex as _shlex

_BY = "agent", "session", "account", "model", "hour", "limit", "wish", "kit"
WORDS = {"spending": {"by": [*_BY]}, "budget": {"name": "agent"}}

async def spending(by="agent", days=1) -> str:
  """What the replies of all sessions of this furb cost today, or in the last days=7, at list price: in all, then by "agent", "session", "account", "model" or "hour". by="limit" says who used up each limit of an account, and by="wish" how many minutes and tokens a feature takes here, from the words of a person until it works. by="kit" says what each kit cost since it began, in the agents that it began and the services that it paid. What a subscription covers is no bill."""
  if by not in _BY: raise Refused(f"by is {', '.join(_BY)}, and not {by!r}")
  if not 1 <= days <= 7: raise Refused(f"days is 1 to 7, and not {days}")
  return (await bash(f"python3 -B {_shlex.quote(settings['folder'] + '/look.py')}", json.dumps({"by": by, "days": days}), timeout=300)).strip()

MARKS = 0.5, 0.9  # a line at each reply would cost tokens in each later request

def budget(usd: float = None, tokens: int = None, name=""):
  """What you may spend from now on, or the agent of that name, in dollars or in tokens that came from no cache. It is told at half and at nine tenths. Once all is spent a person is asked, and no model before he answers. 0 is no bound, and the one that you leave out stays. With neither it says what is used."""
  if name not in ("", me.name): return talk(name, command=f"/run if 'spending' not in kits: await kit('spending')\nkits['spending'].budget({usd!r}, {tokens!r})")
  if usd is None and tokens is None: return _stands()  # a look, as by /budget alone: it took the bound away, and only a 0 that somebody wrote may
  old, spent, p = getattr(me, "may", [0, 0]), getattr(me, "spent", [0, 0]), asking.get()
  own = p is not None and (p.who or me.name) == me.name
  wider = any(was and now is not None and not 0 < now <= was - took for was, now, took in zip(old, (usd, tokens), spent))
  if own and wider and getattr(me, "bound_by_other", False): raise Refused("another one gave you this bound, so you can only make it smaller. Who gave it can change it, or a person with /budget")
  if not own or not any(old): me.bound_by_other = not own
  me.may = [was if now is None else now for was, now in zip(old, (usd, tokens))]
  me.spent, me.began = [took if now is None else 0 for took, now in zip(spent, (usd, tokens))], loop().row
  if (held := getattr(me, "holds", None)) in calls.values(): held.cancel()
  _tell()
  _over()

def _stands():
  """The bound, what is used of it, and how to change or end it."""
  (usd, tokens), (paid, took) = getattr(me, "may", [0, 0]), getattr(me, "spent", [0, 0])
  used = [f"${paid:.2f} of ${usd:.2f}"] * bool(usd) + [f"{took:,} of {tokens:,} tokens"] * bool(tokens)
  if not used: return f"{me.name} may spend without a bound. /budget 5 stops it at $5, and /budget tokens=100000 at so many tokens."
  return f"{me.name} spent {' and '.join(used)}. /budget {'10' if usd else 'tokens=100000'} sets another bound and counts from zero, and /budget {'0 0' if usd and tokens else '0' if usd else 'tokens=0'} ends it."

def _tell():
  """What is used of the bound, as one open call that each window reads as it reads a pause. It is no question, and it belongs to no ask, so none waits for it."""
  if (old := getattr(me, "bound", None)) in calls.values(): old.cancel()
  me.bound = None
  if not any(me.may): return
  me.bound = call("ask", "@people", "None", f"{me.name} has a bound on what it may spend", [{"state": "budget", "goes": True, "may": me.may, "spent": me.spent}])
  me.bound.by = None

def _hold(text, answer_type, gives, still=""):
  """A call that comes first: while it is open no model is asked, and each window shows who can act. Who gives 0 lets the agent stand still, so the question stays."""
  made = lambda more: gives(more) if more > 0 else _hold(text, answer_type, gives, "It stands still, since 0 gives it nothing more. ")
  if not any(a.before_reply and a.what[1][0] == "@people" for a in calls.values()): me.holds = call("ask", "@people", answer_type, still + text, [], made=made, before_reply=True)

def _over():
  """Whether one of its bounds is used up. Then a person is asked for more of that one."""
  (usd, tokens), (paid, took) = me.may, me.spent
  if usd and paid >= usd: _hold(f"{me.name} spent ${paid:.2f} of the ${usd} that it may. How many dollars more?", "float", lambda more: budget(usd=more))
  elif tokens and took >= tokens: _hold(f"{me.name} spent {took:,} of the {tokens:,} tokens that it may. How many more?", "int", lambda more: budget(tokens=more))
  else: return False
  return True

@on("leaves")
def _stays(was=None):
  """What is spent comes back by no going back, and the bound holds."""
  if was is None: return [me.may, me.spent, getattr(me, "bound_by_other", False)] if hasattr(me, "may") else None
  me.may, me.spent, me.bound_by_other = was
  me.began = loop().row
  _tell(), _over()

@on("created")
def _begun(*_): budget(*getattr(me, "may", (settings["budget_usd"], settings["budget_tokens"])))  # a copy may spend what its source may, from zero

@on("done")
def _spent(id, value=None, error=None):
  if not id.startswith("reply") or not isinstance(value, list): return
  if not hasattr(me, "may"): _begun()
  if me.began == loop().row: return  # the reply that set the ceiling was asked before it
  told, (usd, tokens) = (value[2:] or [{}])[0], me.may
  before, me.spent = me.spent, [me.spent[0] + (told.get("usd") or 0), me.spent[1] + sum(told.get(k) or 0 for k in ("new", "written", "out"))]
  _tell()
  if usd and told.get("usd") is None and value[0].strip(): _hold(f"{me.name} may spend ${usd}, but its provider told no price. How many tokens may it spend instead?", "int", lambda n: budget(0, n))
  elif not _over() and any(was < mark * may <= now for was, now, may in zip(before, me.spent, me.may) if may for mark in MARKS):
    used = [f"${me.spent[0]:.2f} of the ${usd:.2f}"] * bool(usd) + [f"{me.spent[1]:,} of the {tokens:,} tokens"] * bool(tokens)
    to_inbox("spending", f"You spent {' and '.join(used)} that you may. At its end you stand still until a person answers, so do first what matters most, and begin nothing that the rest does not pay for.")

if any(getattr(me, "may", [])): _tell()  # the kit was off, or this is a newer text of it
