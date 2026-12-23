"""codex in the window: how much of each limit of ChatGPT is used, and when a full one ends."""
CODEX = "~/.local/state/furb/codex/limits.json"

@wrap("foot")
def codex_limits(foot):
  for _, said in look(files=[CODEX], most=4000):
    try: windows = json.loads(said)["windows"]
    except (ValueError, KeyError): continue
    told = [("  codex", "dim")]
    for minutes, (used, resets) in windows.items():
      used = 0 if resets < me.now else used
      span = {"300": "5h", "10080": "week"}.get(minutes, f"{int(minutes) // 60}h")
      ends = time.strftime(" until %a %H:%M", time.localtime(resets + me.offset)) if used >= 0.95 else ""
      told.append((f" {span} {used:.0%}{ends}", "bad" if used >= 0.95 else "warn" if used >= 0.8 else "faint"))
    # The keys need 78 columns, and what other kits put here stays.
    if foot[0] == "t" and (any(look != "faint" for _, look in told[1:]) or 78 + sum(len(said) for said, _ in told) + sum(len(p[0]) for p in foot[1].get("right", [])) <= me.width):
      foot[1]["right"] = [*foot[1].get("right", []), *pieces(told), *pieces(" ")]
  return foot
