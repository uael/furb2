"""claude: the models of Claude. account() says what each account has left, account(name) puts one first."""

# What follows is in no text that you read at your start. await read("furb:kits/claude/agent.py", span()) shows it.

import json as _json, shlex as _shlex

async def account(name="", token=""):
  """Say what each account of Claude has left and when it opens, or put one first: it is tried now, and the others come after it. With the file of a token it is added."""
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
  if not _returns(who[0]) and re.match("claude-|haiku|sonnet|opus|fable", me.model): _again()

def _returns(fallback):
  """The model that gave way to this one comes back."""
  back = getattr(me, "back", None)
  if not back or me.model != fallback: return False
  me.back = None
  return _take(back[0])
