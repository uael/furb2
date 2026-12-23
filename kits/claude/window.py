"""claude in the window: how much of each limit of each account is used, or when it serves again."""
LIMITS, SPANS = "~/.local/state/furb/claude/accounts/*/limits.json", {"five_hour": "5h", "seven_day": "week"}

@wrap("foot")
def limits(foot):
  told = []
  for path, said in look(files=[LIMITS], most=4000):
    try: known = json.loads(said)
    except ValueError: continue
    if not path.endswith("/limits.json") or not known.get("windows"): continue
    used = {kind: 0 if resets < me.now else used for kind, (used, resets) in known["windows"].items()}
    told += [("  " + path.split("/")[-2], "dim"), (" " + " ".join(f"{SPANS[kind]} {share:.0%}" for kind, share in used.items() if kind in SPANS), "bad" if max(used.values()) >= 0.95 else "warn" if max(used.values()) >= 0.8 else "faint")]
  if told and foot[0] == "t": foot[1]["right"] = [*foot[1].get("right", []), *pieces(told), *pieces(" ")]
  return foot
