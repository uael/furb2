"""claude in the window: how much of each limit of each account is used, when a full one ends, and why another account answers."""
LIMITS, SPANS = "~/.local/state/furb/claude/accounts/*/limits.json", {"five_hour": "5h", "seven_day": "week"}

@wrap("foot")
def limits(foot):
  told = []
  for path, said in look(files=[LIMITS], most=4000):
    try: known = json.loads(said)
    except ValueError: continue
    if not path.endswith("/limits.json") or not known.get("windows"): continue
    used = {kind: 0 if resets < me.now else used for kind, (used, resets) in known["windows"].items()}
    name, most = "  " + path.split("/")[-2], max(used.values())
    ends = lambda kind: time.strftime(" until %a %H:%M", time.localtime(known["windows"][kind][1] + me.offset)) if used[kind] >= 0.95 else ""
    shares = " " + " ".join(f"{SPANS[kind]} {share:.0%}{ends(kind)}" for kind, share in used.items() if kind in SPANS)
    # The keys need 78 columns. An account that has enough left shows only beside them.
    if most < 0.8 and 78 + sum(len(said) for said, _ in told) + len(name + shares) > me.width: continue
    told += [(name, "dim"), (shares, "bad" if most >= 0.95 else "warn" if most >= 0.8 else "faint")]
  if told and foot[0] == "t": foot[1]["right"] = [*foot[1].get("right", []), *pieces(told), *pieces(" ")]
  return foot

def paid(a):
  """The account of Claude that gave a reply, and why those before it did not. Another provider names none that it passed."""
  told = a.value[2] if a.kind == "reply" and a.value and len(a.value) > 2 else {}
  return (re.sub(r" \(.*\)$", "", told.get("who") or ""), told["passed"]) if "passed" in told else ("", "")

payers = {}  # who gave the reply before each one
@wrap("program")
def moved(below, i):
  """A quiet line where another account answers than before, so nobody has to ask why."""
  a, (name, why) = i.call, paid(i.call)
  if name and i.key not in payers:
    row = lambda c: int(c.name.removeprefix("reply"))
    before = max((c for c in calls.values() if c.agent == a.agent and paid(c)[0] and row(c) < row(a)), key=row, default=None)
    if before: payers[i.key] = paid(before)[0]  # with none it can still come, once more of the past is read
  if not name or name == payers.get(i.key) or not why and i.key not in payers: return below
  return column("", text((f"{name} answers from here on: {why or 'it comes first of the accounts that are free'}", "dim"), lead=("⇄ ", "faint"), most=3), below)
