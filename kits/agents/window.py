"""agents in the window: a pointer on a row of the list tells the model of that agent, and who began it when that is not main. ctrl+z holds the agent that he looks at, and lets it go on.
/graph draws the whole session. Each agent is a card at the right of the one that began it, a lit line leads from who asks to who is asked, and a near card holds what runs in it, to open and to stop there."""
known_as("recap", "status")
known_as("rename", "name")

def short_model(name):
  """A model as a person says it: opus-4-5/high of anthropic/claude-opus-4-5-20251101/high."""
  return re.sub(r"-20\d{6}\b", "", re.sub(r"^(?:.*/)?claude-", "", name or ""))

def who_began(name):
  """The session says it once for each, since it does not change."""
  one = agents.get(name, {})
  if "by" not in one:
    for other in look(agents=True):
      if other["name"] in agents: agents[other["name"]]["by"] = other.get("by") or ""
  return one.get("by") or ""

begun = {}  # what each agent was begun for, and when that was seen
@once
def unknown(): return [name for name in living() if not begun.get(name, ("",))[0] and me.now - begun.get(name, ("", -99))[1] > 60]
@widget("purpose")
def purpose(agent):
  """What an agent is for, in the words of its first task, which its log knows."""
  names = [] if agent in begun else unknown()
  got = look(kit="agents", said={"for": living()}) if names else None
  if got and "why" not in got: begun.update({name: (got.get(name, ""), me.now) for name in living()})
  return begun.get(agent, ("",))[0]

@widget("served")
def served(acts, before):
  """What a stretch of work was for: the question that it went back to. Below the question itself, or below more work for it, that says nothing new."""
  id = lambda of: max(by := [a.by for a in of], key=by.count) if of else ""
  one = asked.get((acts[0].agent, id(acts))) if acts else None
  if not one or id(before) == id(acts) or acts[0].at - one["at"] < 60: return None
  return [short(re.split(r"(?<=[.?!:])\s", one["text"].strip())[0].strip("#* :"), 120)]

@tip("agent")
def _(name):
  one, by, (rank, _, at, says) = agents.get(name, {}), who_began(name), show("stands", name)
  still = [p[:2] for p in pieces(says)] * (rank == 2)  # what it waits for is cut in its row
  if rank == 1 and (dry := dries(name, at)): still = [(f"it works, with no change, answer or landing since {clock(dry)}   ", "")]
  return [(f"{name}  ", "bold"), *still, *[("   ", "")] * (rank == 2), (f"{short(show('purpose', name) or '', 90)}   ".lstrip(), ""), (short_model(one.get("model")) or "no model", ""), (f"  started by {by}" if by not in ("", "main") else "", "dim"), *[(f"  {show('context of', name) or ''}", "dim"), ("   click to open it", "faint")] * (name != view.agent)]  # of the one in sight the side says it

@widget("dries")
def dries(agent, at):
  """Since when an agent works with nothing that others can see, such as a change, a landing or an answer, once that is long, or 0. The logs know it, and they are asked once in a minute, while an agent works for long: a look alone is made again after ten seconds."""
  owed_ = min((asked[agent, id].at for id in waits.get(agent, {}) if (agent, id) in asked), default=at)  # a step is short, the work long
  if not owed_ or me.now - owed_ < no_result.after: return 0
  said = {"gave": True}
  got = look(kit="agents", said=said) or {}
  if (one := seen.get(json.dumps({"kit": "agents", "said": said}))) and one["at"] == me.now: one["at"] += no_result.every - 10
  dry = max(owed_, got.get(agent, me.now))
  return dry if me.now - dry >= no_result.after else 0

pressed_ = {}  # by agent, whether his key held it last and when, which counts until the session has said so
def paused(agent):
  how, at = pressed_.get(agent, (None, 0))
  return how if me.now - at < 3 else any(how["state"] == "paused" for how, _ in states(agent))

def pauses(agent):
  pressed_[agent] = (now_ := not paused(agent), me.now)
  send(command="/pause" if now_ else "/resume", to=agent)

@key("ctrl+z")
def holds():
  """Pause this agent. The same key lets it go on"""
  agent = state("view").agent
  if me.may == "read": return notice("you can only read here", "warn", 4)
  if agent not in living(): return notice(f"{agent} has finished", stay=4)
  pauses(agent)

@wrap("offers")
def _(those):
  agent = state("view").agent
  says = f"let {short(agent, 16)} go on" if paused(agent) else "hold" if any(a.agent == agent and a.by and me.now - a.at >= 1 for a in running()) else ""
  return [*[("ctrl+z", says, "ctrl+z")] * bool(says), *(those or [])]  # first, since a narrow foot leaves out the last ones

@wrap("deeds")
def _(below):
  for one in below or []:
    if one.slash == ("/resume" if paused(state("view").agent) else "/pause"): one.does, one.key = holds, "ctrl+z"
  return below

@wrap("talk")
def _(below, i):
  """A pause is a state, which the top and the foot tell for as long as it holds: neither the command nor its bare end is a message. One that failed says why."""
  if getattr(i, "plain", False) and re.match(r"/(pause|resume|wake)\b", i.text): return None
  if getattr(i, "answers", False) and not getattr(i, "failed", False) and re.match(r"/(pause|resume|wake)\b", i.about or ""): return None
  if getattr(i, "plain", False) and i.text[:12] == "/run pass  #": return column("", text((i.text[12:].strip().partition(" What you asked")[0], "dim"), left=2, cut=True))
  return below

own = state("graph", on="", run="", near=-1, x=-1, y=-1, open=False)  # x and y: where the chosen card stands on the screen, so nothing jumps under him when another agent comes. near below 0: as near as all of it fits
drawn = types.SimpleNamespace(view=(0, 0), wide=80, high=20, turned=0, key=None, laid={})  # what the last frame measured
SIZES = (0, 1, 1, 5), (36, 2, 3, 7), (50, 3, 5, 9)  # by how near he is: how wide a card is at least, its rows, the rows to the next one, and what is free beside it
LINKS = {1: "│", 2: "─", 3: "╰", 4: "│", 5: "│", 6: "╭", 7: "├", 8: "─", 9: "╯", 10: "─", 11: "┴", 12: "╮", 13: "┤", 14: "┬", 15: "┼", "to": "▸", "back": "◂"}  # by the sides that a line leaves: 1 up, 2 right, 4 down, 8 left. laid_out() has the cards and the links as places, for a face that draws them in another way
ICONS["works"] = "●", "accent"
ICONS["waits"] = "○", "dim"
ICONS["rests"] = "·", "faint"
RANKS = "line", "faint", "you", "accent"  # of two lines on one cell the later one shows
SAID = 90  # so many seconds a word from one agent to another stands as a line

def runs(name): return [a for a in running(name) if a.by and a.kind != "reply" and not show("hides", a) and not (a.kind == "ask" and (a.words[0][:1] == "@" or a.words[0] in agents))]

@once
def goes_on():
  """What goes between the agents now, as {(who, whom): (since when, its words, whether it is a request)}: each open request, and what one said to another in the last moments."""
  got, those = {}, living()
  for a in calls.values():
    if a.kind == "say" and me.now - a.at < SAID and a.words[0] in those and a.words[0] != a.agent: got[a.agent, a.words[0]] = a.at, str(a.words[2]), False
  for (agent, id), one in asked.items():
    if one.get("end") is None and id in waits.get(agent, {}) and one.who in those and agent in those and one.who != agent: got[one.who, agent] = one.at, str(one.text), True
  for a in running():
    if a.kind == "ask" and a.words[0] in those and a.agent in those and a.words[0] != a.agent: got[a.agent, a.words[0]] = a.at, str(a.words[2]), True
  return got

def how_(name):
  """How an agent stands. What a kit runs for itself is no work of it: then it waits for those whom it asked."""
  got, whom = show("stands", name), [b for a, b in goes_on() if a == name and goes_on()[a, b][2]]
  if got[0] != 1 or not whom or runs(name) or any(a.kind == "reply" for a in running(name)): return got
  return 2, got[1], got[2], [("waiting for " + ", ".join(whom), "dim")]

def rows_of(name, near):
  """What stands in a card below its first row, each as (its words, their style, what a press on it does)."""
  if not near: return []
  says = how_(name)[3]
  does = ("".join(p[0] for p in pieces(says)).strip(), "dim", "")
  if near == 1: return [does]
  for_, on = short(show("purpose", name) or "", 200), runs(name)
  got = [(for_, "faint", "")] * bool(for_)
  if not on: got.append(does)
  for a in on[-5:]:
    key = f"{a.agent} {a.name}"
    got.append(("› " + "".join(p[0] for p in pieces(show("label", a))), "bold" if key == own.run and name == own.on else "", f"runs {key}"))
    if key == own.run and own.open:
      flow = live.get((a.agent, a.name))
      last = [r for r in plain(flow.text if flow else "").rstrip().split("\n") if r.strip()][-6:]
      got += [("  " + r, "dim", f"runs {key}") for r in last or ["It wrote nothing yet."]]
  if len(on) > 5: got.append((f"  {len(on) - 5} more", "faint", ""))
  return got

def near():
  """How near he is, by his own choice, else as near as all of it fits."""
  if own.near >= 0: return own.near
  return int(laid_out(1)[2][0] <= drawn.wide and laid_out(1)[2][1] <= drawn.high)

def laid_out(how=None):
  key = me.seq, own.on, own.run, own.open, drawn.wide
  if key != drawn.key: drawn.key, drawn.laid = key, {}
  how = near() if how is None else how
  if how not in drawn.laid: drawn.laid[how] = lays(how)
  return drawn.laid[how]

def lays(near):
  """The place of each agent and the lines between them: cards as {name: (x, y, rows, width)}, lines as [(points, rank, who, whom)]. Who was begun stands right of who began it, the first one in its row. From far, where they have no room side by side, each has one row, a little more to the right than who began it."""
  those = living()
  wide, least, step, free = SIZES[near]
  by = {name: made if (made := who_began(name)) in those and made != name else "" for name in those}
  for name in those:  # a circle would hold no agent at all
    seen_, at = {name}, by[name]
    while at and at not in seen_: seen_.add(at); at = by[at]
    if at: by[name] = ""
  below, deep, y, cards = {}, {}, 0, {}
  for name in those: below.setdefault(by[name], []).append(name)
  def places(name, depth):
    nonlocal y
    said, top = rows_of(name, near), y
    deep[name], cards[name] = depth, [0, top, said, max(wide, len(name) + 9)]
    for one in sorted(below.get(name, []), key=lambda n: n not in below): places(one, depth + 1)  # who began others first, so the lines of the many stay below
    y = max(y, top + max(step, len(said) + 1 + bool(near)))
  for name in below.get("", []): places(name, 0)
  gone, lanes, side = goes_on(), {}, {}
  for who, whom in sorted(gone, key=lambda e: abs(cards[e[0]][1] - cards[e[1]][1])):  # the short ones next to the cards
    if by[whom] == who or by[who] == whom: continue
    at, (lo, hi) = max(deep[who], deep[whom]), sorted((cards[who][1], cards[whom][1]))
    n = next(n for n in range(99) if all(hi < a or b < lo for a, b in lanes.get((at, n), [])))
    lanes.setdefault((at, n), []).append((lo, hi)); side[who, whom] = at, n
  x, left = 0, []
  most = [max(one[3] for name, one in cards.items() if deep[name] == d) for d in range(max(deep.values(), default=-1) + 1)]
  for d, wide in enumerate(most): left.append(x); x += wide + free + 2 * sum(1 for at, _ in lanes if at == d)
  for name, one in cards.items(): one[0], one[3] = left[deep[name]], most[deep[name]]
  if not near and x - free > drawn.wide: return tree(cards, deep, by, gone)
  lines = []
  for name, up in by.items():
    if not up: continue
    (ax, ay, _, wide), (bx, by_, _, _) = cards[up], cards[name]
    for (who, whom), back in (((up, name), False), ((name, up), True)):
      if one := gone.get((who, whom)): lines.append(([(ax + wide, ay), (bx - 3, ay), (bx - 3, by_), (bx - 1, by_)][::-1 if back else 1], 3 if one[2] else 2, who, whom))
    lines.append(([(ax + wide, ay), (bx - 3, ay), (bx - 3, by_), (bx - 1, by_)], 0, "", ""))
  for (who, whom), (d, n) in side.items():
    (ax, ay, _, a_), (bx, by_, _, b_), lane = cards[who], cards[whom], left[d] + most[d] + 2 + 2 * n
    lines.append(([(ax + a_, ay), (lane, ay), (lane, by_), (bx + b_, by_)], 3 if gone[who, whom][2] else 2, who, whom))
  return cards, lines, (x - free, y - bool(near)), False

def tree(cards, deep, by, gone):
  """All of them below each other, as wide as the screen, with a line from the sign of who began to each that he began."""
  order, lines = {name: y for y, name in enumerate(cards)}, []
  for name, one in cards.items(): one[:] = 3 * deep[name], order[name], [], drawn.wide - 3 * deep[name]
  for name, up in by.items():
    if not up: continue
    x = 3 * deep[up] + 1
    there = [(x, order[up]), (x, order[name]), (x + 1, order[name])]
    lines.append((there, 0, "", ""))
    for pair, back in (((up, name), False), ((name, up), True)):
      if one := gone.get(pair): lines.append((there[::-1 if back else 1], 3 if one[2] else 2, *pair))
  return cards, lines, (drawn.wide, len(cards)), True

def cells(view, wide, high):
  """What stands on each cell of the screen, as {(x, y): (sign, style, what a press does)}."""
  cards, lines, _, flat = laid_out()
  (vx, vy), sides, ranks, marks = view, {}, {}, {}
  for points, rank, who, whom in lines:
    path = []
    for (ax, ay), (bx, by) in zip(points, points[1:]):
      sx, sy = (bx > ax) - (bx < ax), (by > ay) - (by < ay)
      while (ax, ay) != (bx, by): path.append((ax, ay)); ax, ay = ax + sx, ay + sy
    path.append(points[-1])
    for a, b in zip(path, path[1:]):
      out, into = {(0, -1): (1, 4), (1, 0): (2, 8), (0, 1): (4, 1), (-1, 0): (8, 2)}[b[0] - a[0], b[1] - a[1]]
      sides[a], sides[b] = sides.get(a, 0) | out, sides.get(b, 0) | into
    name = f"between {who} {whom}" if who else ""
    for p in path:
      if rank >= ranks.get(p, (-1,))[0]: ranks[p] = rank, name
    if who:
      if not flat: marks[path[-1]] = LINKS["to" if path[-1][0] > path[-2][0] else "back"]
      if rank > 1 and own.on in (who, whom) and len(path) > 5 - 2 * flat: marks.setdefault(path[int(me.now * 8) % (len(path) - 3) + 1], "•")  # the way that a request went
  got = {}
  for (x, y), way in sides.items():
    if not (0 <= x - vx < wide and 0 <= y - vy < high): continue
    rank, name = ranks[x, y]
    got[x - vx, y - vy] = marks.get((x, y)) or LINKS[way], RANKS[rank], name
  for name, (x, y, said, card) in cards.items():
    if not (x - vx < wide and x + card > vx and y - vy < high and y + len(said) + 1 > vy): continue
    rank, sign, at, _ = how_(name)
    ground, gone = "pick" if name == own.on else "" if flat else "fill", me.now - (at or me.now)
    time_ = since_(gone) if at and gone >= 1 else ""
    lead = [(s.strip()[:1], look_) for s, look_ in [sign if sign[0].strip() else icon({1: "works", 2: "waits"}.get(rank, "rests"))]][0]
    room_ = card - 4 - len(time_) - 1
    called = name if len(name) <= room_ else "…" + name[1 - room_:]
    does = "  " + rows_of(name, 1)[0][0] if flat else ""
    does = (does if len(does) <= room_ - len(called) else does[:max(0, room_ - len(called) - 1)] + "…") if room_ - len(called) > 6 else ""
    first = [(" ", ""), lead, (" ", ""), (called, "bold" if name == own.on else "" if rank < 3 else "dim"), (does, "dim")]
    for n, (row_, on) in enumerate([(first, f"card {name}"), *[([("   " + (s if len(s) <= card - 4 else s[:card - 5] + "…"), look_)], on or f"card {name}") for s, look_, on in said]]):
      if not 0 <= y + n - vy < high: continue
      signs = {at_: (c, look_) for at_, (c, look_) in enumerate((c, look_) for part, look_ in row_ for c in part)}
      if not n: signs |= {card - 1 - len(time_) + at_: (c, "faint") for at_, c in enumerate(time_)}  # its time ends each first row
      for cx in range(max(0, vx - x), min(card, wide + vx - x)): c, look_ = signs.get(cx, (" ", "")); got[x - vx + cx, y + n - vy] = c, f"{look_} {ground}".strip(), on
  return got

def since_(s): return f"{int(s)}s" if s < 60 else f"{int(s // 60)}m" if s < 3600 else f"{int(s // 3600)}h" if s < 86400 else f"{int(s // 86400)}d"

def looks_at(wide, high):
  """The corner of the graph that the screen shows. All of it stands in the middle where it fits, and else the chosen card keeps its place."""
  cards, _, (all_x, all_y), _ = laid_out()
  x, y, said, card = cards[own.on]
  if own.x < 0: own.x, own.y = min(2 + x, max(0, wide - card)), min(y, high // 2)
  fits = lambda at, whole, room_: -((room_ - whole) // 2) if whole <= room_ else max(-1, min(at, whole - room_ + 1))
  return fits(x - own.x, all_x, wide), fits(y - own.y, all_y, high) if all_y > high else 0

def told_between(wide):
  """In words what goes between the chosen agent and the others, else between all: the newest of it."""
  those = sorted(goes_on().items(), key=lambda one: (own.on not in one[0], -one[1][0]))[:3]
  return [text((who, "bold" if who == own.on else ""), (" asks " if ask_ else " to ", "accent" if ask_ else "you"), (whom, "bold" if whom == own.on else ""), ("  " + short(said, 300), "dim"), right=(f"  {since_(me.now - at)}", "faint"), cut=True, on=f"between {who} {whom}") for (who, whom), (at, said, ask_) in those]

class Graph(View):
  """The graph and its keys. esc goes back one step at each press."""
  def room(self):
    if own.on not in living(): own.on, own.x = view.agent, -1
    if own.run and own.run not in [f"{a.agent} {a.name}" for a in runs(own.on)]: own.run, own.open = "", False  # it ended
    wide, said = me.width - 4, told_between(me.width)
    foot = self.foot()
    high = max(4, me.height - 8 - (len(foot[2]) if foot[0] == "c" else 1) - (2 * bool(state("draft").text) if self.on else 5) - (len(said) + 1) * bool(said))  # below stand the keys, in more than one row on a narrow screen, and his draft, as one row while the keys are the graph's own
    drawn.wide, drawn.high = wide, high
    drawn.view = vx, vy = looks_at(wide, high)
    got, works = cells((vx, vy), wide, high), sum(how_(name)[0] == 1 for name in living())
    again(0.12 if any(own.on in one for one in goes_on()) else 1)
    rows = []
    for y in range(high):
      row_, was = [], None
      for x in range(wide):
        sign, look_, on = got.get((x, y)) or (" ", "", f"tell lay {x // 12 * 12 + 6} {y // 4 * 4 + 2}")
        if (look_, on) == was: row_[-1][0] += sign
        else: row_.append([sign, look_, on]); was = look_, on
      rows.append(text(*[tuple(p) for p in row_], cut=True, role="code"))
    head = text(("Graph  ", "bold accent"), (many(len(living()), "agent"), "dim"), (f"  {works} working" if works else "", "faint"), right=[("  −  ", "dim" if near() else "faint", "nearer -1"), (("far", "middle", "near")[near()], "faint"), ("  +  ", "dim" if near() < 2 else "faint", "nearer 1")], cut=True)
    return column(paged(column(head, "", *rows, *([""] + said) * bool(said))), middle(""))
  def keys(self):
    """In the order of what matters: what finds no room in the foot is left out there, and works all the same."""
    has, run = runs(own.on), own.run
    tab = [("tab", "its programs", nexts)] * bool(has)
    if run: one = [("enter", "folds it" if own.open else "shows what it writes", folds), ("s", "stops it", lambda: stops_(own.run)), *tab]
    else: one = [("enter", "opens the agent", lambda: opens_(own.on)), *tab, ("p", "goes on" if paused(own.on) else "pauses it", lambda: pauses(own.on))]
    return [*[("arrows", "choose", "")] * (len(living()) > 1), *one, ("+", "nearer", lambda: nearer(1)), ("-", "farther", lambda: nearer(-1))]
  @property
  def back(self): return "back" if own.run else "close"
  def end(self):
    if own.run: own.run, own.open = "", False
    else: super().end()
  def __call__(self, name, *x):
    flat = laid_out()[3]
    if name in ("up", "down", "left", "right"): beside_(name)
    elif name in ("wheelup", "wheeldown") and flat: beside_(name[5:])
    elif name in ("wheelup", "wheeldown"):
      if me.now - drawn.turned > 0.3: drawn.turned = me.now; nearer(1 if name == "wheelup" else -1)  # one turn of a wheel sends many
    elif name == "type" and x[0][0] in "+=-_":
      for sign in x[0]: nearer(1 if sign in "+=" else -1)
    else: super().__call__(name, *x)

def nexts():
  """The next program of the chosen agent, the newest first."""
  those = [f"{a.agent} {a.name}" for a in runs(own.on)[-5:]]
  own.near, own.run, own.open = 2, those[(those.index(own.run) if own.run in those else 0) - 1], False
def folds(): own.open = not own.open

def chooses(name, run=""):
  """Another card: the screen moves only as far as that card needs."""
  cards = laid_out()[0]
  if name not in cards: return
  (x, y, said, card), (vx, vy) = cards[name], drawn.view
  own.on, own.run, own.open = name, run, False
  own.x, own.y = max(1, min(x - vx, drawn.wide - card - 1)), max(0, min(y - vy, drawn.high - len(said) - 1))
  drawn.view = x - own.x, y - own.y  # one step can hold many keys

def nearer(by):
  own.near = max(0, min(near() + by, 2))
  if own.near < 2: own.run = ""
@click("nearer")
def _(by): nearer(int(by))

def beside_(key):
  """The next card in that direction: the nearest one, where a way aside counts double."""
  cards, _, _, flat = laid_out()
  x, y = cards[own.on][:2]
  if flat and key in ("up", "down"): return chooses([*cards][max(0, min(y + (1 if key == "down" else -1), len(cards) - 1))])
  way = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[key]
  far = lambda n: ((cards[n][0] - x) * way[0] + (cards[n][1] - y) * way[1], abs((cards[n][0] - x) * way[1]) + abs((cards[n][1] - y) * way[0]))
  those = [n for n in cards if far(n)[0] > 0]
  if those: chooses(min(those, key=lambda n: far(n)[0] * (1 if way[1] else 0.1) + 2 * far(n)[1]))

def opens_(name):
  if one := Graph.shown(): dialogs.remove(one)
  go(name)
def stops_(which):
  agent, name = which.split(" ")
  send(stop=name, to=agent); own.run, own.open = "", False

@click("card")
def _(name): opens_(name) if name == own.on and not own.run else chooses(name)
@tip("card")
def _(name): return sorts("tip")["agent"](name)[:-1] + [("   click again to open it" if name == own.on else "   click to choose it", "faint")]
@menu("card")
def _(name): return [["open it", lambda: opens_(name)], ["go on" if paused(name) else "pause it", lambda: pauses(name)]] + [["stop what runs in it", lambda: [stops_(f"{name} {a.name}") for a in runs(name)]]] * bool(runs(name))

@click("runs")
def _(which):
  if which == own.run: own.open = not own.open
  else: chooses(which.split(" ")[0], which); own.open = True
@tip("runs")
def _(which):
  a = calls[tuple(which.split(" "))]
  return [(f"{a.agent}  ", "bold"), (f"for {since_(a.lasted)}  ", "dim"), (short(a.words[0], 300), ""), ("   click to see what it writes, right-click to stop it", "faint")]
@menu("runs")
def _(which):
  a = calls[tuple(which.split(" "))]
  return [["stop it", lambda: stops_(which)], ["copy it", lambda: copy(str(a.words[0]))]]

@click("between")
def _(which):
  who, whom = which.split(" ")
  chooses(who if own.on == whom else whom)
@tip("between")
def _(which):
  who, whom = which.split(" ")
  if not (one := goes_on().get((who, whom))): return []
  return [(who, "bold"), (" asks " if one[2] else " said to ", "dim"), (whom, "bold"), (f"  {since_(me.now - one[0])}  ", "faint"), (short(one[1], 300), "")]

@click("lay")
def _(at):
  """A press beside the cards moves that place into the middle."""
  x, y = map(int, at.split(" "))
  own.x, own.y = own.x - x + drawn.wide // 2, own.y - y + drawn.high // 2

@command
def graph():
  """See all agents as one graph: who began whom, who asks whom, and what runs in each."""
  if not Graph.shown(): own.on, own.run, own.open, own.x = view.agent, "", False, -1; Graph.open()
known_as("graph", "map", "tree")

@on("kept")
def went(one, more):
  """Words that a name in front took elsewhere than to this view: main shows them all."""
  goes = more.get("for") or more.get("agent")
  if fronted(one["text"])[0] == str(goes).lstrip("@") and view.agent not in (me.first, more.get("agent")): notice(f"went to {goes}", stay=4)

@widget("needs_you")
def needs_you(those):
  """How many of the agents wait for him, and for what: his answer, or that he helps one which cannot go on."""
  asks_, stuck_ = (sum(how[0] == 0 and how[1][0] == sign_ for how in those) for sign_ in (icon("asks")[0], icon("stuck")[0]))
  if asks_ and stuck_: return [(f"  {asks_ + stuck_} need you", "warn")]
  return [(f"  {asks_} ask{'s' * (asks_ == 1)} you" if asks_ else f"  {stuck_} cannot go on", "warn")] * bool(asks_ or stuck_)
