"""codex in the window: how much of each limit of ChatGPT is used, and when a full one ends."""
CODEX, RESETS = [f"~/.local/state/furb/codex/{one}.json" for one in ("limits", "resets")]

def kept_():
  """What codex.py wrote of the limits and of the free resets."""
  kept = {}
  for path, said in look(files=[CODEX, RESETS], most=4000):
    if "/furb/codex/" not in path: continue  # another kit has a limits.json too, and only this one is of ChatGPT
    try: kept.update(json.loads(said))
    except ValueError: continue
  return kept

def windows_(kept):
  """How much of each limit is used, as (share, span, when it ends)."""
  return [(0 if resets < me.now else used, {"300": "5h", "10080": "week"}.get(minutes, f"{int(minutes) // 60}h"), resets) for minutes, (used, resets) in kept.get("windows", {}).items() if minutes.isdigit()]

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

@wrap("counts")
def codex_limits(below):
  """The limit of ChatGPT that is used most, once most of it is used and its model reads what he types. The side tells the rest."""
  if dialogs or me.beside or (agents.get(view.agent, {}).get("model") or "").split("/")[0] != "codex": return below
  used, span, resets = max(windows_(kept_()), default=(0, "", 0))
  if used < 0.8: return below
  return [*(below or []), *[("   ", "")] * bool(below), (f"ChatGPT {used:.0%} {ends_(used, resets)}".rstrip(), "bad" if used >= 0.95 else "warn")]
