"""rests: what furb says and offers once nothing runs."""

rested = types.SimpleNamespace(had=False, at=0.0, called=False)  # whether something worked, since when nothing does, and whether the terminal called him for it since he looked here
def over():
  """That all work here ended while he looks elsewhere, or that none can go on, with what was said last: once, until he looks again."""
  if me.focused: rested.called = False
  still = lambda s: cannot(s) or held_back(s) and s["until"] - me.now > 600  # that it stops for an hour he wants to hear, and for half a minute not
  if any(not still(s) for s in works_here()): rested.had, rested.at = True, 0.0; return []
  if not rested.had or rested.called: return []
  rested.at = rested.at or me.now
  if me.now - rested.at < 2: again(2 + rested.at - me.now); return []  # between two replies nothing runs either
  key_, stuck_ = f"over {rested.at}", next((s for s, _ in near() if still(s)), None)
  rested.called = not me.focused and me.asked != key_
  last = max((s["said"] for s, _ in near() if s.get("said")), key=lambda said: said["at"], default={"text": ""})
  return [key_, f"{called(stuck_)} {'cannot go on' if cannot(stuck_) else f"goes on at {clock(stuck_['until'])}"}: {short(bared(stuck_.get('why') or ''), 120)}" if stuck_ else f"furb is done: {short(unmarked(last['text']), 120)}"]

draws("esc twice")(lambda below: None)  # what a kit does at a second esc while nothing runs, as (what it does, f)
def comes_twice():
  """Esc with nothing to take back and nothing that runs: a second one does what a kit offers there."""
  if draft.text or not (offered := show("esc twice")): return
  if hand.twice > me.now: hand.twice = 0.0; return offered[1]()
  hand.twice = me.now + 2
