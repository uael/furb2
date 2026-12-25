"""claude in the window: how much of each limit of each account is used, when a full one ends, and why another account answers."""
KEPT = [f"~/.local/state/furb/claude/accounts/*/{one}.json" for one in ("limits", "payer", "loose")]
SPANS = {"five_hour": "5h", "seven_day": "week"}  # the limits that shut an account for each model
own = state("accounts", on="", first=0)  # the chosen row, by the name of its account
loads = functools.lru_cache(64)(json.loads)

def given(key, default=None): return next((one["value"] for one in me.config["keys"] if one["key"] == f"kits.claude.{key}"), None) or default
def called(name): return "Claude" if name == "login" else name  # the one login of a machine has no name of its own
def hour(at):
  """When something comes, on his clock: the hour alone today, then with its day."""
  then, now = (time.localtime(each + me.offset) for each in (at, me.now))
  return time.strftime("%H:%M" if then[:3] == now[:3] else "%a %H:%M" if at - me.now < 6 * 86400 else "%d %b %H:%M", then)

def freed(one):
  """Until when an account has a free reset, as he said it, or 0."""
  try: return time.mktime(time.strptime(one.get("free") or "", "%Y-%m-%d")) + 86400 - me.offset
  except ValueError: return 0

signing = types.SimpleNamespace(key=None, those={})
def signs():
  """The last sign-in of each account, by its name: the call that runs it, or that ended not long ago."""
  key = len(calls), len(running())
  if key != signing.key:
    signing.key, signing.those = key, {}
    for a in sorted((a for a in calls.values() if a.kind == "bash" and "/claude.py sign_in " in a.words[0]), key=lambda a: a.at): signing.those[re.search(r"/claude\.py sign_in ('[^']*'|\S+)", a.words[0])[1].strip("'")] = a
  return {name: a for name, a in signing.those.items() if a.end is None or a.end > me.now - 1800}

def failed(a):
  """Why a sign-in that ended brought nobody in."""
  if a.end is None: return ""
  if a.error or not a.value: return a.error or "it was cancelled"
  return a.value[1].strip().split("\n")[-1] if a.value[0] else ""

def accounts():
  """Each account in the order in which they are asked, with what is known of it: its limits, why it does not answer now, and when it does again."""
  kept = {}
  for path, held in look(files=KEPT, most=4000):
    try: known = loads(held)
    except ValueError: continue
    if isinstance(known, dict) or path.endswith("/loose.json"): kept[tuple(path.split("/")[-2:])] = known
  model = (agents.get(view.agent, {}).get("model") or "").split("/")[0]
  def one(name):
    known, who = (kept.get((re.sub(r"\W", "_", name), f"{part}.json"), {}) for part in ("limits", "payer"))
    windows = {kind: (0 if ends < me.now else share, ends) for kind, (share, ends) in (known.get("windows") or {}).items()}
    shut = {of: at for of, at in (known.get("until") or {}).items() if at > me.now}
    full = [ends for kind, (share, ends) in windows.items() if kind in SPANS and share >= 0.995 and not given("credits")]
    mine, why = [at for of, at in shut.items() if of in ("all", model)], known.get("why") or ""
    a = types.SimpleNamespace(name=name, windows=windows, resets=known.get("resets") or 0, org=re.sub(r"^(\S+), \1's Organization$", r"\1", who.get("org") or ""), state="", why="", free=not (full or mine or who.get("out")), opens=max(full or mine or [0]))
    if who.get("out"): a.state, a.why = "signed out", "enter to sign in, in your browser" if "say /claude_login" in who["out"] else who["out"]
    elif "all" in shut and why.startswith("shut by Claude"): a.state, a.why, a.opens = "shut by Claude", why.partition(": ")[2], 0  # no time opens it
    elif full: a.state = f"limit reached, resets {hour(a.opens)}"  # it is tried before that, but this is when it opens
    elif shut: a.state = "full" + (" for " + " and ".join(shut)) * ("all" not in shut) + (f" until {told[1]}" if (told := re.match("at its limit until (.*)", why)) else f", next try {hour(max(shut.values()))}"); a.why = "" if told else why.partition(": ")[2]
    a.key = "key" in said.get(name, {})
    if a.key: a.org, a.state = "billed by use", "refused" if who.get("out") else a.state
    if name == "API key" and loose == "offered": a.free, a.state, a.why = False, "not used", "ANTHROPIC_API_KEY holds it. You pay each reply, so it answers only once you put it first"
    a.spare = freed(said.get(name, {}))
    a.lost = float("inf") if a.key else min(a.resets, a.spare) if a.spare > me.now else a.resets  # when what it still holds is lost, as lost_at() of accounts.py has it
    a.sign = signed.get(name)
    if a.sign and a.sign.end is None: a.state, a.why = "signing in", ""
    elif a.sign and (no := failed(a.sign)) and not a.free: a.why = f"Sign-in failed: {no}"
    return a
  signed = signs()
  said = {each.get("name") or f"account {n}": each for n, each in enumerate(given("accounts", [{"name": "login"}]), 1)}
  loose = kept.get(("API_key", "loose.json"))  # a key in the environment that no account names
  if loose: said |= {"API key": {"key": {}}}
  those = [*map(one, said)]
  if loose == "serves": those[0].free, those[0].state, those[0].why = False, "signed out", "enter to sign in, in your browser. Your subscription answers then"
  known = {a.name for a in those}
  added = [one(name) for name, a in signed.items() if name not in known and (a.end is None or failed(a))]  # it stands among the others once he is signed in
  for a in added: a.free, a.why, a.state = False, f"Sign-in failed: {failed(a.sign)}" if a.sign.end else "", "signing in" if a.sign.end is None else "not signed in"
  return (those if given("order") == "list" else sorted(those, key=lambda a: a.lost)) + added

@wrap("counts")
def limits(below):
  """The accounts of which most is used, the fullest first and whole ones left out where the room ends, and when the first one opens again while all are full. The list and the side tell the rest."""
  if dialogs or me.beside or not (those := accounts()): return below
  after, opens = serves(those)[1], [a.opens for a in those if a.opens]
  told = [(f"full until {hour(min(opens))}", "warn", "accounts")] if not after and opens else []
  for (share, ends), name in sorted(((max((known for kind, known in a.windows.items() if kind in SPANS), default=(0, 0)), called(a.name)) for a in those), reverse=True):
    one = [("   " * bool(told), ""), (f"{name} {share:.0%}", spent_ink(share), "accounts"), (f"  resets {hour(ends)}", "dim", "accounts")]
    if spent_ink(share) and (after or not opens) and (not told or sum(len(p[0]) for p in told + one) < me.width - 60): told += one
  return [*(below or []), *[("   ", "")] * bool(below and told), *told]

@wrap("accounts")
def shares(below, wide):
  """The limit of each account that is used most, one row each in the side, with when it resets, which the side shows once that matters. A free reset goes before it, since he can use it now."""
  made, those = [], accounts()
  first = serves(those)[1]
  those.sort(key=lambda a: (a is not first, not a.free))  # who answers now, then who steps in after it
  names = max([5, *(len(row[0]) for row in below or []), *(len(called(a.name)) for a in those)])  # the row of another kit can still follow
  for a in those:
    if not a.windows and not a.state and not a.key and (a.name != "login" or a.org): made.append((called(a.name), "", "", None, "accounts"))  # it answered nobody yet
    if not (known := [(share, ends, kind) for kind, (share, ends) in a.windows.items() if kind in SPANS]): continue
    share, ends, kind = max(known)
    day = lambda at: time.strftime("%d %b", time.localtime(at + me.offset))
    free = f"reset by {day(a.spare - 1)}" if a.spare < me.now + 3 * 86400 else "free reset"  # 15 columns are left beside a name, and the list tells the day of each
    at = hour(ends) if ends - me.now < 6 * 86400 else day(ends)
    note = free if a.spare > me.now else f"resets {at}" if names + 26 <= wide else at  # room for the longest time with its share, so that all rows say it alike
    made.append((called(a.name), note, SPANS[kind], share, "accounts"))
  return [*(below or []), *made]

def serves(those):
  """Who gave the last answer to the agent on the page, and who gives the next: with an order of his own the first that is free, else the same one as long as it can."""
  last = re.sub(r" \(.*\)$", "", agents.get(view.agent, {}).get("who") or "")
  last, free = next((a for a in those if called(a.name) == called(last)), None), [a for a in those if a.free]
  return last, last if last in free and given("order") != "list" else next(iter(free), None)

def rows_of(a, n, on, wide, last, after):
  """An account: its name and what it does now, a bar for each limit, and why it does not answer."""
  now = [("in use" if a is last else "next", "accent")] if a is after else [("last used", "dim")] if a is last else []
  runs = a.sign and a.sign.end is None
  state = [(a.state, "accent" if runs else "bad" if not a.free else "warn")] if a.state else []
  names = {kind: kind.replace("five_hour", "5 h").replace("seven_day", "week").replace("_", " ") for kind in a.windows}
  most = max([4, *map(len, names.values())])
  bar = max(6, min(60, wide - most - 42))
  o, soft = dict(on=f"account {a.name}", fill="mark" if on else "", rest=" "), "dim" if on else "faint"  # the lit ground takes from each ink
  def limit(kind, share, ends):
    full = min(bar, max(share > 0, round(bar * share)))
    return text((f"{names[kind]:<{most}}  ", "dim"), ("━" * full, spent_ink(share) or "dim"), ("━" * (bar - full), "line"), (f" {share:>4.0%} used", spent_ink(share) or "dim"), (f"  resets {hour(ends)}" if ends > me.now else "  has reset", soft), lead="     ", cut=True, **o)
  return [text((called(a.name), "bold"), *[(f"  {a.org}", soft)] * bool(a.org), lead=(f"{n:>3}  ", soft), right=["  ", *state, "   " * bool(state and now), *now, "  "], cut=True, **o),
    *(asks_him(a, o) if runs else []),
    *[limit(kind, *known) for kind, known in a.windows.items()],
    *[text((f"One free reset, to use before {time.strftime('%a %d %b', time.localtime(a.spare - 1 + me.offset))}", "warn" if a.spare < me.now + 3 * 86400 else "dim"), lead="     ", cut=True, **o)] * (a.spare > me.now),
    *[text((a.why, "dim"), lead="     ", most=3, **o)] * bool(a.why),
    *[text(("Each reply is paid, and no subscription limits it." if a.key else "Its limits show after its first reply.", soft), lead="     ", cut=True, **o)] * (not a.windows and not a.why and not runs)]

def asks_him(a, o):
  """What a sign-in waits for, with the page once more and a place for its code."""
  wrote = live[a.sign.agent, a.sign.name].text if (a.sign.agent, a.sign.name) in live else ""
  page = next((row for row in wrote.split("\n") if row.startswith("https://")), "")
  if not page: return [text(("Claude Code opens your browser", "dim"), lead="     ", cut=True, **o)]
  return [text(("Sign in on the page that opens in your browser.", ""), lead="     ", cut=True, **o),
    text(("open the page again", "accent", f"link {page}"), "   ", ("enter the code from the page", "accent", f"code {a.name}"), lead="     ", cut=True, **o)]

@wrap("room")
def listed(room):
  """/claude_accounts: who is used now and next, and how much of each limit is used."""
  if panel not in dialogs: return room
  again(10)  # what other sessions use moves the limits too
  those = accounts()
  (last, after), names = serves(those), [*(a.name for a in those), "+"]
  here = names.index(own.on) if own.on in names else 0
  every = [rows_of(a, n + 1, n == here, me.width, last, after) for n, a in enumerate(those)]
  every += [[text(("Add an account", "dim"), ("  opens a page in your browser" if me.width >= 70 else "  in your browser", "faint"), lead="  +  ", cut=True, rest=" ", on="account +", fill="mark" if own.on == "+" else "")]]
  shut = after is None and min((a for a in those if a.opens), key=lambda a: a.opens, default=None)
  how = "furb uses the first one that is free" if given("order") == "list" else "furb uses the one that resets first"
  head = [text(("Accounts  ", "bold"), (str(len(those)), "dim"), right=(how, "faint") if me.width >= 70 else (), cut=True)]
  if after is None: head += [text((f"{called(shut.name)} resets first, {hour(shut.opens)}. " + (f"{given('fallback')} is used until then." if given("fallback") else "Then the work continues by itself.") if shut else "Sign in to use them.", "warn"))]
  high = max(4, me.height - 8 - len(head))  # what the top, the head, the foot and the least of middle("") leave
  gap = sum(map(len, every)) + len(every) <= high
  size = [len(rows) + gap for rows in every]
  own.first = 0 if sum(size) <= high else min(own.first, here)
  while own.first < here and sum(size[own.first:here + 1]) > high: own.first += 1
  shown, room_ = [], high
  for rows, much in [*zip(every, size)][own.first:]:
    if (room_ := room_ - much) < 0: break
    shown += [*rows, *[""] * gap]
  if hidden := len(every) - own.first - sum(1 for n in range(own.first, len(every)) if sum(size[own.first:n + 1]) <= high): shown.append(text((f"…+{hidden} below", "faint"), lead="     "))
  return column(paged(column(*head, "", *shown)), middle(""))

@wrap("input")
def waits(box):
  """What he began to write stays, and the list says so."""
  if panel not in dialogs: return box
  said = state("draft").text
  return text(("your draft  ", "faint"), (short(said), "dim"), lead="  ", cut=True) if said else None

@wrap("foot")
def keys(foot):
  if panel not in dialogs or me.tip: return foot
  return hints(("↑ ↓", "move", ""), ("enter", does_to(own.on), "enter"), ("esc", "close", "esc"))

def does_to(name):
  """What enter does to a row, in the words of the foot."""
  those = {a.name: a for a in accounts()}
  a = None if name == "+" else those.get(name) or next(iter(those.values()), None)  # with none chosen the first one is lit
  return "add an account" if not a else "enter the code" if a.sign and a.sign.end is None else "sign in" if a.state in ("signed out", "not signed in") else "use it first"

def panel(key, *x):
  """The keys while the list is open."""
  names = [*(a.name for a in accounts()), "+"]
  here = names.index(own.on) if own.on in names else 0
  if step := {"up": -1, "wheelup": -1, "pageup": -3, "down": 1, "wheeldown": 1, "pagedown": 3}.get(key): own.on = names[max(0, min(here + step, len(names) - 1))]
  if key in ("esc", "ctrl+c"): dialogs.remove(panel)
  if key == "enter": return puts(names[here])

@click("account")
def puts(name):
  """The account goes first, and what is known of its limits is forgotten, so the next answer tries it."""
  own.on = name
  if name == "+": return adds()
  does = does_to(name)
  if does == "enter the code": return codes(name)
  if does == "sign in": return send(command=f"/claude_login {name}", to=view.agent)
  send(command="/claude_accounts api key=ANTHROPIC_API_KEY" if name == "API key" else f"/claude_accounts {name}", to=view.agent)
  notice(f"{called(name)} is used first from the next reply on")

async def adds():
  name = await ask("Name this account")
  if not (name := "-".join((name or "").split())): return
  own.on = name
  if any(a.name == name for a in accounts()): return notice(f"{name} is already in the list")
  send(command=f"/claude_login {name}", to=view.agent)

@click("code")
async def codes(name):
  """The page shows a code when it cannot reach the machine where furb runs."""
  code = await ask("Enter the code that the page shows", hint="only if the page shows one. Otherwise it continues by itself")
  if code and (a := signs().get(name)): send(command=f"/claude_login code={code.strip()}", to=a.agent)
@tip("code")
def codes_tip(_): return [("click to enter the code, if the page shows one", "faint")]

@wheel("account")
def turns(rows): panel("wheelup" if rows < 0 else "wheeldown")
@tip("account")
def tells(name): return [({"add an account": "click to add an account", "use it first": f"click to use {called(name)} first from the next reply on"}.get(does := does_to(name), f"click to {does}"), "faint")]
@tip("accounts")
def door(_): return [("how much of each limit is used", "dim"), ("   click to see each account", "faint")]
@click("accounts")
def _(_): claude_accounts()

@on("told")
def fails(line, said):
  """The list shows what a command changed, so only what went wrong is said beside it."""
  if panel in dialogs and line.startswith("/claude_login") and " is not signed in: " not in said: notice(said, "dim" if " is signed in" in said or "looks at" in said else "bad", 3 if "looks at" in said else 20)
  if panel in dialogs and line.startswith("/claude_accounts ") and " is used first now." not in said: notice(said, "bad", 20)

@command
def claude_accounts(name="", token="", free="", key=""):
  """Look at each account of Claude and its limits, or put one first by its name. With the file of a token it is added, and free=2026-12-31 says until when it has a free reset. key=ANTHROPIC_API_KEY adds a key of the API by its variable or its file."""
  if name: return send(command=f"/claude_accounts {name} {token}".strip() + f" free={free}" * bool(free) + f" key={key}" * bool(key), to=view.agent)
  if panel not in dialogs: dialogs.append(panel); own.on, own.first = "", 0

@command
def claude_login(name="", code=""):
  """Sign in to an account of Claude in your browser, or add one by a new name."""
  if not code and panel not in dialogs: dialogs.append(panel); own.on, own.first = name or "login", 0
  send(command=f"/claude_login {name}".strip() + f" code={code}" * bool(code), to=view.agent)

def paid(a):
  """The account of Claude that gave a reply, and why those before it did not. Another provider names none that it passed."""
  told = a.value[2] if a.kind == "reply" and a.value and len(a.value) > 2 else {}
  return (called(re.sub(r" \(.*\)$", "", told.get("who") or "")), told["passed"]) if "passed" in told else ("", "")

payers, unmet = {}, {}  # who gave the reply before each one, and how many calls there were when none was found
@wrap("program")
def moved(below, i):
  """A quiet line where another account answers than before, so nobody has to ask why."""
  if i.call.words[2:] == [[["keep", ""]]]: return column()  # an agent at rest read its past again, and nobody said anything
  a, (name, why) = i.call, paid(i.call)
  if name and i.key not in payers and unmet.get(i.key) != len(calls):
    row = lambda c: int(c.name.removeprefix("reply"))
    before = max((c for c in calls.values() if c.agent == a.agent and paid(c)[0] and row(c) < row(a)), key=row, default=None)
    if before: payers[i.key] = paid(before)[0]
    else: unmet[i.key] = len(calls)  # it can still come, once more of the past is read
  if not name or name == payers.get(i.key) or not why and i.key not in payers: return below
  return column("", text((f"{name} is used from now on: {why or 'it is the first account that is free'}", "dim"), lead=("⇄ ", "faint"), most=3), below)

@complete("account")
def _(_): return [[a.name, a.state or "available"] for a in accounts()]

@wrap("logins")
def login_(below):
  """Claude in /login, as each other provider stands there."""
  a = next((a for a in signs().values() if a.end is None), None)
  page = re.search(r"https://\S+", live[a.agent, a.name].text) if a and (a.agent, a.name) in live else None
  who = [called(one.name) for one in accounts() if one.state not in ("signed out", "not signed in", "signing in", "not used", "refused") and (one.name != "login" or one.windows or one.org)]
  return [*(below or []), {"name": "Claude", "state": ", ".join(who), "run": "/claude_login", "about": "your Claude plan, no key", "page": page[0] if page else "", "code": "/claude_login code=" if a else "", "stop": a.name if a else ""}]
