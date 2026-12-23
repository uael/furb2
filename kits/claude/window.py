"""claude in the window: how much of each limit of each account is used, when a full one ends, and why another account answers."""
KEPT = [f"~/.local/state/furb/claude/accounts/*/{one}.json" for one in ("limits", "payer")]
SPANS = {"five_hour": "5h", "seven_day": "week"}  # the limits that shut an account for each model
own = state("accounts", on="", first=0)  # the chosen row, by the name of its account
loads = functools.lru_cache(64)(json.loads)

def given(key, default=None): return next((one["value"] for one in me.config["keys"] if one["key"] == f"kits.claude.{key}"), None) or default
def called(name): return "Claude" if name == "login" else name  # the one login of a machine has no name of its own
def hour(at): return time.strftime("%a %H:%M" if at - me.now < 6 * 86400 else "%d %b %H:%M", time.localtime(at + me.offset))
def ink(share): return "bad" if share >= 0.95 else "warn" if share >= 0.8 else "dim"

def accounts():
  """Each account in the order in which they are asked, with what is known of it: its limits, why it does not answer now, and when it does again."""
  kept = {}
  for path, said in look(files=KEPT, most=4000):
    try: known = loads(said)
    except ValueError: continue
    if isinstance(known, dict): kept[tuple(path.split("/")[-2:])] = known
  model = (agents.get(view.agent, {}).get("model") or "").split("/")[0]
  def one(name):
    known, who = (kept.get((re.sub(r"\W", "_", name), f"{part}.json"), {}) for part in ("limits", "payer"))
    windows = {kind: (0 if ends < me.now else share, ends) for kind, (share, ends) in (known.get("windows") or {}).items()}
    shut = {of: at for of, at in (known.get("until") or {}).items() if at > me.now}
    full = [ends for kind, (share, ends) in windows.items() if kind in SPANS and share >= 0.995 and not given("credits")]
    mine, why = [at for of, at in shut.items() if of in ("all", model)], known.get("why") or ""
    a = types.SimpleNamespace(name=name, windows=windows, resets=known.get("resets") or 0, org=who.get("org") or "", state="", why="", free=not (full or mine or who.get("out")), opens=max(full or mine or [0]))
    if who.get("out"): a.state, a.why = "signed out", who["out"]
    elif full: a.state = f"full until {hour(a.opens)}"  # it is tried before that, but this is when it opens
    elif shut: a.state = "full" + (" for " + " and ".join(shut)) * ("all" not in shut) + (f" until {told[1]}" if (told := re.match("at its limit until (.*)", why)) else f", tried again {hour(max(shut.values()))}"); a.why = "" if told else why.partition(": ")[2]
    return a
  those = [one(each.get("name") or f"account {n}") for n, each in enumerate(given("accounts", [{"name": "login"}]), 1)]
  return those if given("order") == "list" else sorted(those, key=lambda a: a.resets)

@wrap("foot")
def limits(foot):
  """What is nearly used up stands at the right of the keys, and the rest of it where the row has room."""
  if panel in dialogs: return foot
  long, told = lambda x: sum(len(one[0]) for one in x), []
  for a in accounts():
    shares = {kind: known for kind, known in a.windows.items() if kind in SPANS}
    if not shares: continue
    most = max(share for share, _ in shares.values())
    said = " " + " ".join(f"{SPANS[kind]} {share:.0%}" + f" until {hour(ends)}" * (share >= 0.95) for kind, (share, ends) in shares.items() if most < 0.8 or share >= 0.8)
    # The keys need 78 columns. An account that has enough left shows only beside them.
    if most < 0.8 and 78 + long(told) + len(f"  {called(a.name)}{said}") > me.width: continue
    told += [(f"  {called(a.name)}", "dim", "accounts"), (said, "faint" if most < 0.8 else ink(most), "accounts")]
  if not told or foot[0] != "r": return foot  # what the pointer tells has the whole row
  keys = foot[2][:-1]
  while len(keys) > 3 and sum(long(one[2]) for one in keys) + long(told) + 6 > me.width: keys.pop()
  return row(*keys, text("", grow=True), text(*told, w=long(told), cut=True), text("  "))

def serves(those):
  """Who gave the last answer to the agent on the page, and who gives the next: with an order of his own the first that is free, else the same one as long as it can."""
  last = re.sub(r" \(.*\)$", "", agents.get(view.agent, {}).get("who") or "")
  last, free = next((a for a in those if called(a.name) == called(last)), None), [a for a in those if a.free]
  return last, last if last in free and given("order") != "list" else next(iter(free), None)

def rows_of(a, n, on, wide, last, after):
  """An account: its name and what it does now, a bar for each limit, and why it does not answer."""
  now = [("answers now" if a is last else "answers next", "accent")] if a is after else [("gave the last answer", "dim")] if a is last else []
  state = [(a.state, "bad" if not a.free else "warn")] if a.state else []
  names = {kind: kind.replace("five_hour", "5 h").replace("seven_day", "week").replace("_", " ") for kind in a.windows}
  most = max([4, *map(len, names.values())])
  bar = max(6, min(60, wide - most - 42))
  o, soft = dict(on=f"account {a.name}", fill="mark" if on else ""), "dim" if on else "faint"  # the lit ground takes from each ink
  def limit(kind, share, ends):
    full = min(bar, max(share > 0, round(bar * share)))
    return text((f"{names[kind]:<{most}}  ", "dim"), ("━" * full, ink(share)), ("━" * (bar - full), "line"), (f" {share:>4.0%} used", ink(share)), (f"  resets {hour(ends)}" if ends > me.now else "  is whole again", soft), lead="     ", cut=True, **o)
  return [text((called(a.name), "bold"), *[(f"  {a.org}", soft)] * bool(a.org), lead=(f"{n:>3}  ", soft), right=["  ", *state, "   " * bool(state and now), *now], cut=True, **o),
    *[limit(kind, *known) for kind, known in a.windows.items()],
    *[text((a.why, "dim"), lead="     ", most=3, **o)] * bool(a.why),
    *[text(("Its limits come with its first answer.", soft), lead="     ", cut=True, **o)] * (not a.windows and not a.why)]

@wrap("room")
def listed(room):
  """/account: who answers now and next, and how much of each limit is used."""
  if panel not in dialogs: return room
  again(10)  # what other sessions use moves the limits too
  those = accounts()
  (last, after), names = serves(those), [*(a.name for a in those), "+"]
  here = names.index(own.on) if own.on in names else 0
  every = [rows_of(a, n + 1, n == here, me.width, last, after) for n, a in enumerate(those)]
  every += [[text(("Add an account", "dim"), ("  with a token of `claude setup-token`", "faint"), lead="  +  ", cut=True, on="account +", fill="mark" if own.on == "+" else "")]]
  shut = after is None and min((a for a in those if a.opens), key=lambda a: a.opens, default=None)
  how = "the first free one answers" if given("order") == "list" else "the one that resets first answers"
  head = [text(("Accounts  ", "bold accent"), (str(len(those)), "dim"), right=(how, "faint"), cut=True)]
  if after is None: head += [text((f"{called(shut.name)} opens first, {hour(shut.opens)}. " + (f"{given('fallback')} answers until then." if given("fallback") else "The work goes on by itself then.") if shut else "None can answer before you sign in.", "warn"))]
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
  return text(("your message waits  ", "faint"), (short(said), "dim"), lead="  ", cut=True) if said else None

@wrap("foot")
def keys(foot):
  if panel not in dialogs or me.tip: return foot
  does = ("↑ ↓", "choose", ""), ("enter", "adds one" if own.on == "+" else "puts it first", "enter"), ("esc", "closes", "esc")
  return row(text("  "), *[text((k, "dim"), (f" {what}   ", "faint"), on=f"key {press_}" if press_ else "") for k, what, press_ in does])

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
  send(command=f"/account {name}", to=view.agent)
  notice(f"{called(name)} goes first, and the next answer tries it")

async def adds():
  name = await ask("What do you call the account?")
  file = name and await ask(f"Which file holds the token of {name}?", hint="`claude setup-token` in a terminal makes one, such as for ~/work.token")
  if file: own.on = "-".join(name.split()); send(command=f"/account {own.on} {file.strip()}", to=view.agent)

@wheel("account")
def turns(rows): panel("wheelup" if rows < 0 else "wheeldown")
@tip("account")
def tells(name): return [("a press adds an account" if name == "+" else f"a press puts {called(name)} first, and the next answer tries it", "faint")]
@tip("accounts")
def door(_): return [("how much of each limit is used", "dim"), ("   a press shows each account", "faint")]
@click("accounts")
def _(_): account()

@on("told")
def fails(line, said):
  """The list shows what a command changed, so only what went wrong is said beside it."""
  if panel in dialogs and line.startswith("/account ") and " goes first now." not in said: notice(said, "bad", 20)

@command
def account(name="", token=""):
  """Look at each account of Claude and its limits, or put one first by its name. With the file of a token it is added."""
  if name: return send(command=f"/account {name} {token}".strip(), to=view.agent)
  if panel not in dialogs: dialogs.append(panel); own.on, own.first = "", 0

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
  return column("", text((f"{name} answers from here on: {why or 'it comes first of the accounts that are free'}", "dim"), lead=("⇄ ", "faint"), most=3), below)
