from hands import Hand, W

def stops_early(change):
  """A reply that was stopped before it had written anything, with the next one right after it, leaves the page whole: it was no program, and the page looked for what it had printed."""
  h = Hand(change)
  def ran(value, error=None):
    reply = h.entry("reply", "room", "opus/high", 0, [], []); h.row += 1
    if value: h.line(entry={"agent": "main", "row": h.row, "cause": f"reply{reply}", "at": h.now[0], "line": f"reply{reply}:1", "said": ["bash", "room", value, "", 600, "."]}); ran_ = h.row; h.entry("done", f"bash{ran_}", [0, ""], None, cause="")
    h.entry("done", f"reply{reply}", [f"await bash({value!r})", 1000, {}] if value else None, error, cause="")
  ran("make"); ran(None, "stopped"); ran("make test")
  h.entry("say", "room", "", "", "It is made."); h.step(); h.rests()
  assert not [n for n in h.furb.notices if "failed" in str(n)] and len(h.own["gathers"]()[0]) == 1, (h.furb.notices, h.own["gathers"]())

LAWS = [(stops_early, None, {W: [("bool(i.call.value and (fell(i.call)", "bool((fell(i.call)")]})]
