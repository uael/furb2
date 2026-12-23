"""codex in the window: how much of each limit of ChatGPT is used, and when a full one ends."""
CODEX, RESETS = [f"~/.local/state/furb/codex/{one}.json" for one in ("limits", "resets")]

def kept_():
  """What codex.py wrote of the limits and of the free resets."""
  kept = {}
  for path, said in look(files=[CODEX, RESETS], most=4000):
    try: kept.update(json.loads(said))
    except ValueError: continue
  return kept

def windows_(kept):
  """How much of each limit is used, as (share, span, when it ends)."""
  return [(0 if resets < me.now else used, {"300": "5h", "10080": "week"}.get(minutes, f"{int(minutes) // 60}h"), resets) for minutes, (used, resets) in kept.get("windows", {}).items()]

def ends_(used, resets): return time.strftime("until %a %H:%M", time.localtime(resets + me.offset)) if used >= 0.95 else ""

def free_(kept):
  """The free resets, by which he can lift a limit himself, in words, in 15 columns, and whether the first one is lost soon."""
  free = [at for at in kept.get("ends", ()) if at is None or at > me.now]
  if not free: return "", "", False
  day, soon = time.strftime("%d %b", time.localtime((free[0] or 0) + me.offset)), bool(free[0] and free[0] < me.now + 3 * 86400)
  many = f"{len(free)} free reset{'s' * (len(free) > 1)}"
  return many + f" until {day}" * bool(free[0]), f"reset by {day}" if soon else many, soon

@wrap("accounts")
def codex_row(below, wide):
  """The limit that is used most, as a row of the side. A free reset goes before the time when a full one opens, since he can use it now."""
  kept = kept_()
  most = sorted(windows_(kept), reverse=True)[:1]
  return [*(below or []), *[("Codex", free_(kept)[1] or ends_(used, resets), span, used, "") for used, span, resets in most]]

@wrap("foot")
def codex_limits(foot):
  if dialogs or me.beside: return foot  # a question or a view needs the row for its keys, and the side tells them
  kept = kept_()
  if windows := windows_(kept):
    told = [("  codex", "dim")]
    for used, span, resets in windows: told.append((f" {span} {used:.0%} {ends_(used, resets)}".rstrip(), "bad" if used >= 0.95 else "warn" if used >= 0.8 else "faint"))
    free, _, soon = free_(kept)
    if free: told.append((f" {free}", "warn" if soon else "faint"))
    long = lambda x: sum(len(one[0]) for one in x)
    calm = all(look in ("dim", "faint") for _, look in told)  # the keys need 78 columns, and what is calm shows only beside them
    if foot[0] != "r" or calm and 78 + long(told) > me.width: return foot
    at = next((n for n, one in enumerate(foot[2]) if one[1].get("grow")), len(foot[2]) - 1)
    keys, beside = foot[2][:at], foot[2][at + 1:-1]  # and what another kit put there stays
    if sum(long(one[2]) for one in keys[:3] + beside) + long(told) + 6 > me.width: told = told[:1] + [one for one in told[1:] if one[1] != "faint"]  # what he must see goes before what is calm
    while len(keys) > 3 and sum(long(one[2]) for one in keys + beside) + long(told) + 6 > me.width: keys.pop(-2)  # the last one is esc, which he has to find
    return row(*keys, text("", grow=True), *beside, text(*told, w=long(told), cut=True), text("  "))
  return foot
