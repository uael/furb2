"""musings in the window: while a model thinks, one row says how many tokens that took by now and its last words, and a click opens all of it. A program that he opens keeps what was thought before it."""
folds, own = state("folds"), state("musings", those=[])  # those are the last ones that ended, each as [agent and program, words, seconds, tokens]
LAST, MOST = 12, 2000  # so many of them outlive this window, each with so many characters
now_ = {}  # by agent and program, what one that is still written has thought

def told(many_): return f"{many_:,} token{'s' * (many_ != 1)}" if many_ else ""
def whole(words): return box(markdown(words), edge="none", pad=2)

def thinking(a, flow, which):
  """The row of a model that thinks. Its last words pass at the end, and the first ones stand in what a click opens."""
  who = [] if a.agent == view.agent else [(a.agent + " ", "bold")]
  count, words = told(flow.thought), " ".join(re.sub(r"[*`#]+", "", flow.thinks).split())
  room = me.width - sum(len(s) for s, *_ in who) - len(count) - 34
  open_ = folds.get(f"thinks {which}")
  last = "" if open_ or room < 12 else words if len(words) <= room else "…" + words[-room:].partition(" ")[2]
  on = {"on": f"thinks {which}"} if words else {}
  right = [(seconds(int(a.lasted)), "dim"), ("  ■ stop", "faint", f"halt {a.agent}")] if a.lasted >= 1 else None
  head = text(*who, *shine("Thinking" if not who else "thinking"), (f"   {count}" * bool(count), "dim"), (f"   {last}" * bool(last), "faint"), lead="  ", right=right, left=2, inset=2, cut=True, **on)
  return column("", head, *([whole(flow.thinks)] if open_ and words else []))

def thought(which, below):
  """What was thought before a program, above it once he opened that."""
  one = next((one for one in own.those if one[0] == which), None)
  if not one: return below
  _, words, took, count = one
  first = short(" ".join(re.sub(r"[*`#]+", "", words).split()), 200)
  said = " ".join(["Thought", *[seconds(took)] * (took >= 1)])
  open_ = folds.get(f"thinks {which}")
  on = {"on": f"thinks {which}"} if words else {}
  head = text((said, "faint"), (f"  {first if first and not open_ else told(count)}", "faint"), lead="  ", left=2, inset=2, cut=True, **on)
  return column("", head, *([whole(words)] if open_ and words else []), below)

@wrap("program")
def _(below, i):
  a = i.call
  which, flow = f"{a.agent} {a.name}", live.get((a.agent, a.name))
  if a.end is None:
    if not flow or not (flow.thinks or flow.thought): return below
    writes = flow.text.strip()
    if not writes or which not in now_: now_[which] = [flow.thinks[:MOST], int(me.now - a.at), flow.thought]  # its program can come whole, in the step that ends it
    if writes: return below
    return below if flow.waits and "think" not in flow.waits.lower() else thinking(a, flow, which)
  if which in now_: own.those = [*own.those, [which, *now_.pop(which)]][-LAST:]
  return thought(which, below) if below and getattr(i, "how", "shut") != "shut" else below

@click("thinks")
def _(which): folds[f"thinks {which}"] = not folds.get(f"thinks {which}"); me.dirty = True
@tip("thinks")
def _(which): return [("what the model thought before it wrote", ""), ("   click to fold" if folds.get(f"thinks {which}") else "   click to read all of it", "faint")]
