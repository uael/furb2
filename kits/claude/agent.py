"""claude: the models of Claude. For a person who asks, account() says what each account has left and account(name) puts one first. No work waits for that."""

# What follows is in no text that you read at your start. await read("furb:kits/claude/agent.py", span()) shows it.

import json as _json, shlex as _shlex

_CLAUDE, _KEEP = "claude-|haiku|sonnet|opus|fable", [["keep", ""]]

async def account(name="", token=""):
  """For a person who asks: say what each account of Claude has left and when it opens, or put one first: it is tried now, and the others come after it. With the file of a token it is added."""
  own = [{**one, "name": one.get("name") or f"account {n}"} for n, one in enumerate(settings.get("accounts") or [{"name": "login"}], 1)]
  if token and any(one["name"] == f"{name} {token}" for one in own): name, token = f"{name} {token}", ""  # a name of two words
  first = [{"name": name, "token": {"file": token}}] if token else [one for one in own if one["name"] == name]
  if name and not first: raise Refused(f"no account of Claude has the name {name}. Here are {', '.join(one['name'] for one in own)}. To add one, make its token with `claude setup-token`, put it in a file and say /account {name} FILE")
  now = {"order": settings.get("order"), "accounts": own}
  new = {"order": "list", "accounts": first + [one for one in own if one["name"] != name]} if name else now
  said = await bash(_shlex.join(["python3", "-B", settings["folder"] + "/claude.py", "accounts", *filter(None, [name])]), _json.dumps({**settings, **new}))
  if changed := [k for k in new if new[k] != now[k]]:
    for k in changed: await config(f"kits.claude.{k}", new[k])  # _other hears of it
  elif name: _returns(settings.get("fallback"))  # what waits for a limit looks each second whether it is gone
  return f"{name} goes first now.\n" * bool(name) + (said.strip().split("\n")[0] if name else said.strip())

@on("done")
def _full(id, value=None, error=None):
  """At the limit of every account the model of the setting `fallback` goes on, and the one before comes back with the first event after the reset."""
  now, back = loop().time(), getattr(me, "back", None)
  if back and me.model != settings.get("fallback"): me.back = None  # somebody took another model since
  elif back and now > back[1]:
    me.back = None
    _take(back[0])
  elif not back and settings.get("fallback") and error and (end := re.search(r"^limit: .*\[(\d+)\]\s*$", error, re.S)):
    me.back = me.model, float(end[1])
    to_inbox("claude", f"{error} {settings['fallback']} goes on in its place until then.")
    _take(settings["fallback"])

@on("kit")
def _other(name, *_):
  """Who may answer changed, so what waits for those before is asked again at once, and the model that gave way comes back."""
  if name != __name__: return
  who, me.claude = getattr(me, "claude", None), [settings.get(k) for k in ("fallback", "accounts", "credits", "order")]
  if who in (None, me.claude): return
  if not _returns(who[0]) and re.match(_CLAUDE, me.model): _again()

def _returns(fallback):
  """The model that gave way to this one comes back."""
  back = getattr(me, "back", None)
  if not back or me.model != fallback: return False
  me.back = None
  return _take(back[0])

@on("call")
def _asks(kind, model="", same=0, new=(), *_):
  if kind != "reply": return
  me.asks = loop().time()
  if new != _KEEP and (one := calls.get(getattr(me, "keeping", ""))): one.cancel()  # the true ask reads the past itself

@on("done")
async def _keeps(id, value=None, error=None):
  """An agent at rest reads its past once more just before Claude lets go of it, as often as the setting `keep` says. claude.py knows such an ask by its last part, and stops it at its first word."""
  keeps = value[2].get("keeps") if id.startswith("reply") and isinstance(value, list) and value[2:] else None
  me.kept = getattr(me, "kept", 0) + 1 if id == getattr(me, "keeping", "") else 0
  if not keeps or me.kept >= settings.get("keep", 0): return
  asks, rest = getattr(me, "asks", 0), getattr(me, "asks", 0) + keeps - 45 - loop().time()  # before the compaction of an agent at rest, which waits for 15 s more
  if rest < 0: return
  await asyncio.sleep(rest)
  busy = me.asks != asks or any(a.what[0] == "reply" for a in calls.values())
  if re.match(_CLAUDE, me.model) and not busy and _same() == len(sent) > 0: me.keeping = call("reply", me.model, len(sent), _KEEP).id
