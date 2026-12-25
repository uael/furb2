"""claude: the models of Claude. claude_accounts() says, for a person who asks, what each has left, or puts the named one first. No work waits for that."""

# What follows is in no text that you read at your start. await read("furb://kits/claude/agent.py", span()) shows it.
COMMANDS = {"claude_accounts": "See or switch the Claude accounts. What each has left and when it opens again. A name puts that one first", "claude_login": "Sign in to Claude. On a page of your browser. A new name adds an account", "account": "/claude_accounts", "sign_in": "/claude_login"}
WORDS = {"claude_accounts": {"name": "account", "token": "", "free": "", "key": ""}, "claude_login": {"name": "account", "code": ""}}

import json as _json, shlex as _shlex
from datetime import date as _date

_BY = {"token", "key"}  # by which an account is paid with no sign-in
_CLAUDE, _KEEP = "claude-|haiku|sonnet|opus|fable", [["keep", ""]]

def _own(): return [{**one, "name": one.get("name") or f"account {n}"} for n, one in enumerate(settings.get("accounts") or [{"name": "login"}], 1)]
def _runs(*words): return _shlex.join(["python3", "-B", settings["folder"] + "/claude.py", *words])

async def claude_accounts(name="", token="", free="", key=""):
  """For a person who asks: say what each account of Claude has left and when it opens, or put one first: it is tried now, and the others come after it. With the file of a token it is added.
  free="2026-12-31" is the last day of a free reset that he still has there: the order stays, and with `reset` that account is used up before that day. free="none" once it is used.
  key="ANTHROPIC_API_KEY" adds a key of the API, by the variable or the file that holds it. It is billed by use."""
  own = _own()
  if token and any(one["name"] == f"{name} {token}" for one in own): name, token = f"{name} {token}", ""  # a name of two words
  if key.startswith("sk-"): raise Refused("a key stands in no message, since each of them is kept. Put it into a file, and say /claude_accounts NAME key=FILE")
  if key and (not name or token): raise Refused("what do you call the account of this key? /claude_accounts NAME key=ANTHROPIC_API_KEY, or key=FILE")
  first = [{"name": name, "key": {"file" if re.search(r"[/~.]", key) else "env": key}}] if key else [{"name": name, "token": {"file": token}}] if token else [one for one in own if one["name"] == name]
  if name and not first: raise Refused(f"no account of Claude has the name {name}. Here are {', '.join(one['name'] for one in own)}. /claude_login {name} adds it, and so does /claude_accounts {name} FILE with a token of `claude setup-token`, and /claude_accounts {name} key=ANTHROPIC_API_KEY with a key of the API")
  if free:
    if not name or token or key: raise Refused("which account has the free reset? /claude_accounts NAME free=2026-12-31")
    try: day = free != "none" and _date.fromisoformat(free)
    except ValueError: raise Refused(f"{free} is no day such as 2026-12-31, and no `none`") from None
    await config("kits.claude.accounts", [{**{k: v for k, v in one.items() if k != "free"}, **({"free": free} if day else {})} if one is first[0] else one for one in own])
    return f"{name} has a free reset until {day:%a %d %b}." if day else f"{name} has no free reset any more."
  now = {"order": settings.get("order"), "accounts": own}
  new = {"order": "list", "accounts": first + [one for one in own if one["name"] != name]} if name else now
  said = await bash(_runs("accounts", *filter(None, [name])), _json.dumps({**settings, **new}))
  if name and not token and not key: first = [one for one in _own() if one["name"] == name] or first
  if name: now["accounts"], new["accounts"] = _own(), first + [one for one in _own() if one["name"] != name]  # as they are now, since another session can have changed them meanwhile
  if changed := [k for k in new if new[k] != now[k]]:
    for k in changed: await config(f"kits.claude.{k}", new[k])  # _other hears of it
  elif name: _returns()  # what waits for a limit looks each second whether it is gone
  return f"{name} is used first now.\n" * bool(name) + (said.strip().split("\n")[0] if name else said.strip())

async def claude_login(name="", code=""):
  """For a person who asks: sign in to an account of Claude on a page of his browser, or add one by a new name. code is what that page shows when the browser stands on another machine than furb."""
  own = _own()
  if code and any(one["name"] == f"{name} {code}" for one in own): name, code = f"{name} {code}", ""  # a name of two words
  waits = calls.get(getattr(me, "signs", ""))
  if code:
    if not waits: raise Refused("no sign-in is waiting for a code: /claude_login begins one")
    await bash('umask 077; cat > "$TMPDIR/claude.part" && mv "$TMPDIR/claude.part" "$TMPDIR/claude.code"', code.strip())
    return "Claude looks at the code."
  open_ = [one["name"] for one in own if not _BY & {*one}]
  if not name and len(open_) != 1: raise Refused(f"which account? /claude_login NAME takes one of {', '.join(one['name'] for one in own)}, or adds a new one")
  name = name or open_[0]
  known = next((one for one in own if one["name"] == name), None)
  mine = known if known and not _BY & {*known} else {"name": name, "folder": "~/.claude-" + re.sub(r"\W+", "-", name).strip("-").lower()}
  if waits: waits.cancel("since another sign-in began")
  signs = bash(_runs("sign_in", name) + ' "$TMPDIR/claude.code"', _json.dumps({"command": settings.get("command") or ["claude"], "account": mine}), timeout=1000, ok=(0, 1))
  me.signs = signs.id
  said = await signs
  last = (said.strip().split("\n") or [""])[-1]
  if said.code: raise Refused(f"{'Claude' if name == 'login' else name} is not signed in: {last}")
  own = _own()  # as they are now, since he had minutes to change them
  now = next((one for one in own if one["name"] == name), None)
  mine = {**{k: v for k, v in (now or {}).items() if k not in _BY}, **({"folder": mine["folder"]} if "folder" in mine else {}), "name": name}
  new = [mine if one is now else one for one in own] if now else [mine, *own]
  if new != own:
    if not now: await config("kits.claude.order", "list")
    await config("kits.claude.accounts", new)  # _other hears of it
  elif re.match(_CLAUDE, me.model): _again()
  _back()
  return f"{last}."

def _back():
  """Somebody may answer now, so each question that waited for that goes away."""
  for words in ("signed out", "shut by Claude"): _goes_on(words)

@on("done")
async def _signed(id, value=None, error=None):
  """A person signs in once, or has an account tried again that Claude shut, and each agent that could not go on without it does."""
  if not re.match("needs a person: .*(signed out|shut by Claude)", error or "", re.S) or getattr(me, "awaits_login", "") in calls: return
  looks = bash(_runs("signed"), _json.dumps(settings), timeout=7 * 86400)
  me.awaits_login = looks.id
  await looks
  _back()

@on("kit")
def _other(name, *_):
  """Who may answer changed, so what waits for those before is asked again at once, and the model that gave way comes back."""
  if name != __name__: return
  who, me.claude = getattr(me, "claude", None), [settings.get(k) for k in ("fallback", "accounts", "credits", "order")]
  if who in (None, me.claude): return
  _back()
  if not _returns() and re.match(_CLAUDE, me.model): _again()

def _returns():
  """The model of Claude that gave way at its limit comes back, as `gave_way` of the kit patience holds it."""
  gone = getattr(me, "gave_way", [])
  n = next((n for n, one in enumerate(gone) if re.match(_CLAUDE, one[0])), None)
  if n is None or me.model != gone[-1][2]: return False
  model = gone[n][0]
  del gone[n:]
  return _take(model)

@on("call")
def _asks(kind, model="", same=0, new=(), *_):
  if kind != "reply": return
  me.asks = loop().time()
  if new != _KEEP and (one := calls.get(getattr(me, "keeping", ""))): one.cancel()  # the true ask reads the past itself

@on("done")
async def _keeps(id, value=None, error=None):
  """An agent at rest reads its past once more just before Claude lets go of it, as often as the setting `keep` says. claude.py knows such an ask by its last part, and stops it at its first word."""
  keeps = value[2].get("keeps") if id.startswith("reply") and isinstance(value, list) and value[2:] else None
  me.renewed = getattr(me, "renewed", 0) + 1 if id == getattr(me, "keeping", "") else 0
  if not keeps or me.renewed >= settings.get("keep", 0): return
  asks, rest = getattr(me, "asks", 0), getattr(me, "asks", 0) + keeps - 45 - loop().time()  # before the compaction of an agent at rest, which waits for 15 s more
  if rest < -40: return  # the past is gone, or about to go before an ask could read it
  await asyncio.sleep(max(0, rest))
  busy = me.asks != asks or any(a.what[0] == "reply" for a in calls.values())
  if re.match(_CLAUDE, me.model) and not busy and _same() == len(sent) > 0: me.keeping = call("reply", me.model, len(sent), _KEEP).id

@on("created")
def _alone(*_): me.awaited, me.stands = False, ""  # a copy of an agent that a person talks with is not talked with

def _awaited(): return getattr(me, "awaited", False) and re.match(_CLAUDE, me.model)

@on("awaited")
def _talks(on):
  """A kit says for each provider alike that a person waits for each answer from now on: `for f in hooks["awaited"]: start(f, True)`, and at the end the same with False."""
  me.awaited = on
  start(_stands)

@on("done")
async def _stands(id="", *_):
  """While a person waits for each answer of this agent, as in a talk by voice, a Claude Code stands ready for his next words, which saves its start of 1 to 5 s. It holds 100 MB, and ends by itself after ten minutes with no word."""
  if id and not id.startswith("reply"): return
  if one := calls.get(getattr(me, "stands", "")): one.cancel()  # it was taken, or stood for a past that is over
  if not _awaited(): return
  if id in running: await asyncio.wait([running[id]])
  await asyncio.sleep(0.2)  # what that program printed can ask for the next reply at once
  name, text = history[-1] if history else ("", "")
  if name.startswith("reply") and _awaited() and me.stands not in calls: me.stands = bash(_runs("ready") + f' "$TMPDIR/../jobs/{name}"', text, timeout=700, ok=None).id
