"""codex in the window: how much of each limit of ChatGPT is used, and when a full one ends."""
CODEX, RESETS = [f"~/.local/state/furb/codex/{one}.json" for one in ("limits", "resets")]

@wrap("foot")
def codex_limits(foot):
  kept = {}
  for path, said in look(files=[CODEX, RESETS], most=4000):
    try: kept.update(json.loads(said))
    except ValueError: continue
  if windows := kept.get("windows"):
    told = [("  codex", "dim")]
    for minutes, (used, resets) in windows.items():
      used = 0 if resets < me.now else used
      span = {"300": "5h", "10080": "week"}.get(minutes, f"{int(minutes) // 60}h")
      ends = time.strftime(" until %a %H:%M", time.localtime(resets + me.offset)) if used >= 0.95 else ""
      told.append((f" {span} {used:.0%}{ends}", "bad" if used >= 0.95 else "warn" if used >= 0.8 else "faint"))
    free = [at for at in kept.get("ends", ()) if at is None or at > me.now]  # a limit that he can lift himself
    if free: told.append((f" {len(free)} free reset{'s' * (len(free) > 1)}" + (time.strftime(" until %d %b", time.localtime(free[0] + me.offset)) if free[0] else ""), "warn" if free[0] and free[0] < me.now + 3 * 86400 else "faint"))
    long = lambda x: sum(len(one[0]) for one in x)
    calm = all(look in ("dim", "faint") for _, look in told)  # the keys need 78 columns, and what is calm shows only beside them
    if foot[0] != "r" or calm and 78 + long(told) > me.width: return foot
    at = next((n for n, one in enumerate(foot[2]) if one[1].get("grow")), len(foot[2]) - 1)
    keys, beside = foot[2][:at], foot[2][at + 1:-1]  # and what another kit put there stays
    if sum(long(one[2]) for one in keys[:3] + beside) + long(told) + 6 > me.width: told = told[:1] + [one for one in told[1:] if one[1] != "faint"]  # what he must see goes before what is calm
    while len(keys) > 3 and sum(long(one[2]) for one in keys + beside) + long(told) + 6 > me.width: keys.pop()
    return row(*keys, text("", grow=True), *beside, text(*told, w=long(told), cut=True), text("  "))
  return foot
