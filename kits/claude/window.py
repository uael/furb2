"""claude in the window: how much of each limit of each account is used, and when a full one ends."""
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
