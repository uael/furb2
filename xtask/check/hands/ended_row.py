from hands import Hand, W

def ended_row(change):
  """A row of an open list whose thing ended keeps its place and says so. It said `running` of an agent at rest for as long as the list stood."""
  h = Hand(change); reply = h.entry("reply", "room", "opus/high", 0, [], [])
  one, _ = [h.entry("bash", f"reply{reply}", said, "", 600, ".") for said in ("make the lamp", "make the door")]
  h.types("/stop "); h.step(far=1); h.step(far=1); was = [g[0] for g in h.own["found"]()]
  h.entry("done", f"bash{one}", [0, ""], None, cause=""); h.step(far=1); now = {g[0]: g[1] for g in h.own["found"]()}
  assert f"bash{one}" in was and [*now] == was, (was, now)
  assert now[f"bash{one}"] == "no longer" and "make the door" in str(now), now

LAWS = [(ended_row, None, {W: [('[g[0], "no longer", *g[2:]]', "g")]})]
