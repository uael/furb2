"""why in the window: what made the model be asked for a reply, and what was open then: one row below the head of a program that he opened, and in the tip of a folded one."""
def news_of(a):
  """What was new for that reply, as [name, text]: what stands behind the program before it. After a compaction the model is given all of its past again."""
  parts = [*(a.words[2:] or [[]])[0]][:-1]  # the last one says whose turn it is
  return parts[max((n for n, (name, _) in enumerate(parts, 1) if re.fullmatch(r"turn|reply\d+", name)), default=0):]
@lasting
def asked_by(a):
  """Who and what made the model be asked, people first. What furb and its kits add by themselves asked for nothing."""
  got = {}
  for name, said in news_of(a):
    who, first, one = name.split(" ")[0], f' "{short(said, 40)}"', asked.get((a.agent, name))
    if one or who[:1] == "@" or who in agents: got[name] = who[:1] != "@", (one.who if one else who).lstrip("@") + first
    elif (b := calls.get((a.agent, who))) and b.kind in ("bash", "ask"): got[who] = 2, f'the end of "{short(b.words[0], 40)}"' if b.kind == "bash" else f"the answer of {b.words[0]}"
    elif name[:10] == "from reply": got["from"] = 3, "what its program printed"
  who = [said.strip() for _, said in sorted(got.values(), key=lambda one: one[0])]
  return "Asked by " + ", ".join(who[:2]) + f", {len(who) - 2} more" * (len(who) > 2) if who else ""
def still_open(a):
  """The requests and the messages that were open then, beside what had just come. An older page alone changes that."""
  if a.known.get("open", ("",))[0] != (key := every and every[0].key):
    new, over_ = {part for one in news_of(a) for part in one}, {b.words[0] for b in calls.values() if b.agent == a.agent and b.kind in ("answer", "stop") and b.at < a.at}
    those = {one.at: one.text for (agent, id), one in asked.items() if agent == a.agent and one.at < a.at and id not in new | over_ and (one.get("end") or a.at) >= a.at}
    talk = [i for i in every if i.sort == "talk" and i.agent == a.agent and i.at < a.at]
    since = max((i.at for i in talk if i.who == a.agent and i.to[:1] in ("", "@")), default=0)
    a.known["open"] = key, (those.values(), [i.text for i in talk if i.at > since and getattr(i, "plain", False) and i.text not in new])
  return a.known["open"][1]
@widget("whence")
def whence(a):
  """The row of an open program, or none when nothing new came and nothing was open."""
  who, left = asked_by(a), " and ".join(many(len(those), what) for those, what in zip(still_open(a), ("request", "message")) if those)
  return text((who, "faint"), lead="  ", right=(f"  {left} open" * bool(left), "faint"), cut=True, on=f"whence {a.name}") if who or left else None
@widget("whence tip")
def whence_tip(a): return asked_by(a)
@widget("whence parts")
def whence_parts(agent, name): return news_of(calls[agent, name]) if (agent, name) in calls else []
@tip("whence")
def _(name): return [("press shows what was new for it", ""), *[(f"   open: {short(said, 60)}", "dim") for those in still_open(calls[view.agent, name]) for said in those]]
