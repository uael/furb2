"""side: who works in this session, one row for each agent, and a press on a card opens its work in the room."""

aside = state("agents", show=None)  # False once a person shut the side of a wide window
over = types.SimpleNamespace(first=0, rest=False, names=0, kept=set(), files=False, file=0, deep="")  # the first card of the list, whether each agent has a row, which ones had one last, whether the files that changed do, the first of these, and how far its rows are set in below the session

def since(s): return "now" if s < 60 else f"{s // 60:.0f}m" if s < 3600 else f"{s // 3600:.0f}h" if s < 86400 else f"{s // 86400:.0f}d"

did_last = {}  # what each agent did when something last ran for it: between two replies nothing does for a moment, and its row stays

@widget("stands")
def stands(agent):
  """How an agent stands: its place in the list, its sign, since when, and what it does in words. It works while its model answers or something runs for it, and with an open request alone it says what it waits for."""
  asks, why = [a for a in questions() if a.agent == agent], dict(halted).get(agent)
  if why: return 0, icon("stuck", "bad"), agents[agent].get("at"), [(failed_at(why)[0], "bad")]
  if asks: return 0, icon("asks"), asks[0].at, [("asks you", "warn")]
  open_ = [asked[agent, id].at for id in waits.get(agent, {}) if (agent, id) in asked]
  works = [a for a in going() if a.agent == agent] or [a for a in running(agent) if a.kind == "reply"] or [a for those in waits.get(agent, {}).values() for n in those if (a := calls.get((agent, n))) and a.kind == "reply"]  # who waits for his own reply works
  on = [a for a in running(agent) if a.kind == "ask" and a.by and not posture(a.words)]
  if still := told_state(agent):  # what it began before runs on, and one step of it may think now
    if any(a.kind == "reply" for a in works): return 1, ("  ", ""), min(a.at for a in works), [*still[:4], ("  ", ""), *doing(agent)[0]]
    if states(agent)[0][0]["state"] == "stuck": return 0, icon("stuck"), states(agent)[0][1], still
    return 3, icon("paused"), states(agent)[0][1], still
  if works: did_last[agent] = me.now, min(open_ or [getattr(calls.get((agent, getattr(a, "under", ""))), "end", None) or a.at for a in works]), doing(agent)[0] if any(a.agent == agent for a in going()) else [("working", "dim")]
  if not (open_ or works or on or any(n[:6] == "clock " for n in waits.get(agent, {}).get("room", ()))):  # it can sleep for you
    coming = min((a.at for a in running() if a.kind == "ask" and a.agent != agent and a.words[0] == agent and me.now - a.at < 600 and f"{a.agent}.{a.name}" not in waits.get(agent, {})), default=me.now)  # it was asked and has not begun, as on a full machine. Later it sleeps: the session has not read its past since it began
    return (2, ("  ", ""), coming, [("starting", "dim")]) if me.now - coming >= 1 else (3, ("  ", ""), agents.get(agent, {}).get("at"), [("idle", "faint")])
  if works or open_ and me.now - did_last.get(agent, (0,))[0] < 1: return 1, ("  ", ""), *did_last[agent][1:]
  began = max(min([a.at for a in on] or open_ or [0]), getattr(calls.get((agent, agents.get(agent, {}).get("last"))), "at", 0))
  each_ = {name: since(me.now - at) for name, at in waited(agent).items()}
  names_ = [p for name, ago in each_.items() for p in ((", ", "dim"), (name, "dim", *[f"agent {name}"] * (name in agents)), (f" {ago}" * (len(each_) > 1 and ago != since(me.now - began)), "faint"))][1:]  # who has no time of his own has that at the right
  return 2, ("  ", ""), began, [("waiting for ", "dim"), *names_] if names_ else [("waiting", "dim")]

def waited(agent):
  """Whom or what an agent waits for, as {name: since when}, the longest wait first."""
  on, got = sorted((a for a in running(agent) if a.kind == "ask" and a.by and not posture(a.words)), key=lambda a: a.at), {}
  for a in on:
    for name in holds_up(a.words[0].lstrip("@")): got.setdefault(name, a.at)
  return got or {named(agent, n): getattr(calls.get((agent, n)), "at", me.now) for those in waits.get(agent, {}).values() for n in those}

def does_(how): return "".join(s for s, *_ in pieces(how[3]))  # what an agent does, for each list that names it

rested = {}  # since when each agent that rests does so
@once
def ordered():
  """The agents with how each stands: main, those that he keeps at the top, who needs him, who works, waits and rests."""
  those = [(name, stands(name)) for name in living()]
  for n, (name, how) in enumerate(those):  # what a kit notes of one at rest is no work of his: his row and his time stay until he works again, or a press meets another one
    if how[0] != 3 or not me.whole: rested.pop(name, None)
    else: those[n] = name, (*how[:2], rested.setdefault(name, how[2]), *how[3:])
  kept_ = show("kept") or {}  # what a kit knows of the places that he chose: those at the top begin with 0, those of a group with 2
  return sorted(those, key=lambda c: (c[0] != me.first, kept_.get(c[0], (1,)), c[1][0], -(c[1][2] or 0) if c[1][0] == 3 else 0))

@widget("gave")
def gave(agent):
  """When an agent last came to a result that others can see, such as a change, a landing or an answer, 0 for never, and None while nobody knows. The past of the others is not here, so a kit that reads their logs says it."""

@widget("card")
def card(agent, how):
  rank, sign, at, says = how
  on, gone_ = agent == view.agent, me.now - (at or me.now)
  if rank < 3: again(1 - me.now % 1 if gone_ < 60 else 60 - gone_ % 60)  # an hour needs no seconds, and each draws the page
  if sign == ("  ", "") and agent in (show("unread") or ()): sign = icon("unread")
  time_ = since(gone_) + " ago" * (rank == 3) if gone_ >= 60 else "now" * bool(at) if rank == 3 else f"{int(gone_)}s" if gone_ >= 1 else ""
  if rank == 1 and at and me.now - at >= no_result.after and (last := show("gave", agent)) is not None and (dry := me.now - max(at, last)) >= no_result.after:
    if breadth() < 40: says, time_ = [("no result", "")], since(dry)  # beside both nothing is left of what it does
    else: time_ = f"no result {since(dry)}"
  if len(says) > 1 and says[0] == ("running ", "dim"): says = says[1:]  # its sign says that it runs
  ran_ = "".join(p[0] for p in pieces(says))
  if rank == 1 and on: first_, *more_ = pieces(says); says = [*shine(first_[0], "dim", True), *more_]  # light on what he looks at alone
  ago_, time_ = time_, "" if (for_ := over.rest and rank == 3 and agent != me.first and show("purpose", agent)) else time_  # who opens the whole list seeks what one that rests is for, and what each other one does now
  if for_: says = [(for_, "faint")]
  room_ = breadth() - 6 - len(over.deep)
  most_, column_ = min(24, room_ - len(time_) - 1), over.names * (room_ - over.names >= 16)  # what each one does begins in one column
  called = agent if len(agent) <= most_ else "…" + agent[1 - most_:]  # agents of one family differ at the end
  left_, long_ = room_ - max(len(called), column_) - len(time_) - 3, lambda: sum(len(p[0]) for p in pieces(says))
  if says[:1] == [("waiting for ", "dim")] and long_() > left_: says = [("for ", "dim"), *says[1:]]  # the names matter more
  if long_() > left_ < 12 and len(ran_) > 12 and len(tool(ran_)) <= left_: says = [(tool(ran_), "")]  # its program alone
  if long_() > left_ < 12: says, time_ = [("working", "dim")] * (rank == 1 and left_ > 6), ago_  # a scrap says nothing: the tip has all of it, and the time still tells since when
  if says: called = called.ljust(column_)
  return box(text((called, "bold" if on else "" if rank < 2 else "dim"), ("  " if says else "", ""), *[(s, look_ or "dim", *on_) for s, look_, *on_ in pieces(says)], lead=(over.deep + sign[0], sign[1], *[f"how {agent}"] * bool(sign[0].strip())), right=(time_, "faint"), cut=True), edge="none", pad=2, fill=lit() if on else "", on=f"agent {agent}")

@widget("accounts")
def paid_by(wide):
  """What is used up where the models are paid: (name, a note such as when it opens again, the span of its limit, the share of it, or None before its first use, the name of a press) for each account, which each kit adds for its own."""
  return []

def used(wide, name, note, share, on, names, tail):
  """An account in one row: the one that answers now has the ink. tail stands behind each bar, so all have one full length."""
  look_, room = spent_ink(share), wide - names - 2 - tail
  room = room if room >= 4 else 0  # in a narrow side the words take the place of all bars
  part = min(room, max(round(room * share), 1)) if share is not None else 0
  return text((name.ljust(names) + "  ", "bold" if name == payer(agents.get(view.agent, {})) else "dim"), ("━" * part, look_ or "dim"), ("━" * (room - part), "line"), right=[(note + " ", "faint"), (f"{share:>5.0%}", look_)] if share is not None else ("  not used yet", "faint"), cut=True, on=on)

def paid_rows(wide):
  """The accounts one under the other, or None. When a limit opens again matters once it is near."""
  if not (own := show("accounts", wide)): return None
  names, week = min(max(len(x[0]) for x in own), 14), {x[2] for x in own} == {"week"}
  notes = [note if (share or 0) >= 0.75 and note else span * (not week and share is not None) for _, note, span, share, _ in own]
  if max(map(len, notes)) + names + 22 > wide: notes = [note.removeprefix("resets ") for note in notes]
  tail = max(6 + max(len(note) + 2 * bool(note) for note in notes), 14 * any(x[3] is None for x in own))
  head = text(("Accounts", "dim"), right=("used" + " this week" * week, "faint"), cut=True, on=own[0][-1].partition(" ")[0])
  return box(column(head, *(used(wide, short(name, 14), note, share, on, names, tail) for (name, _, _, share, on), note in zip(own, notes))), edge="none")

@widget("commanded")
def commanded():
  """The files that commands changed, as {path: (lines that came, lines that went)}, the last one last. A kit gives them."""
  return {}

altered = types.SimpleNamespace(key=None, got={}, own={})  # own says of each path whether it is a file that a kit keeps for itself
@widget("changed")
def files_changed(wide, most):
  """The files that the agents changed here, the last one first, with the lines that came and went. A press opens one."""
  those = [a for a in calls.values() if a.kind == "write" and a.end is not None and not a.error and "/.furb/" not in "/".join(["", *a.words[2:3] * (a.words[0][:1] not in "/~"), a.words[0]])] if altered.key != (key := (len(calls), len(running()), *(by := show("commanded") or {}))) else ()
  spent = 0
  for a in those:  # a page that opens brings a hundred changes at once, and one step has a bound
    if (a.agent, a.name) in seen_diffs: continue
    if spent > 20000: key = altered.key; again(0.02); break
    spent += str(a.words[1]).count("\n") + 200; changes(a)
  if altered.key != key:
    altered.key, net = key, {}
    for a in sorted(those, key=lambda a: a.end):
      if a.words[0] not in altered.own: altered.own[a.words[0]] = bool(show("hides", a))
      if altered.own[a.words[0]]: continue
      of = net[path] = net.pop(path := inside(a.words[0]), {})  # what a later change takes back counts no more
      for sign, _, row in changes(a):
        if sign in "+-": of[row] = of.get(row, 0) + (1 if sign == "+" else -1)
    altered.got = {path: (sum(n for n in of.values() if n > 0), -sum(n for n in of.values() if n < 0)) for path, of in net.items()}
    altered.got = {**{path: how for path, how in ((inside(path), how) for path, how in by.items()) if not any(f"/{own}".endswith(f"/{path}") for own in altered.got)}, **altered.got}  # what an agent wrote itself stands first
  if not altered.got or most < 3: return None
  each = [*reversed(altered.got.items())]
  more, less = (sum(n[i] for n in altered.got.values()) for i in (0, 1))
  head = text(("Changed", "dim"), (f"  {many(len(each), 'file') if wide > 34 else len(each)}", "faint"), *[icon(" open" if over.files else " folded")] * (len(each) > 3), right=[(f"  +{more}" if more else "", "good"), (f" −{less}" if less else "", "bad")], cut=True, **({"on": "altered all"} if len(each) > 3 else {}))
  if len(each) > 3 and not over.files: return column(head)
  fit = len(each) if len(each) <= most - 1 else most - 2
  over.file = max(0, min(over.file, len(each) - fit))
  rows = [text(*by_name(clip_front(path, wide - 12)), right=[(f"  +{more}" if more else "", "good"), (f" −{less}" if less else "", "bad")], cut=True, on=f"altered {path}") for path, (more, less) in each[over.file:over.file + fit]]
  return column(head, *rows, text(*([icon("more"), (f"{under} more", "faint")] if (under := len(each) - fit - over.file) else [""]), on="tell altered") if len(each) > fit else None)

def inside(path):
  """A path as it stands from the folder of the session."""
  return homed(str(path)).removeprefix(homed(me.folder).rstrip("/") + "/").removeprefix("./")

def by_name(path):
  """A path as pieces, with the name of the file in ink."""
  folder, line, name = path.rpartition("/")
  return (folder + line, "dim"), (name, "")

def clip_front(path, room):
  """A path whose end stays, since that names the file."""
  if len(path) <= room: return path
  end = path[-max(1, room - 1):]
  return "…" + end[max(0, end.find("/", 0, -1)):]

def holds_up(agent, seen=()):
  """Whom an agent waits for at the end of the chain: one that itself only waits for others leads on to these."""
  on = [str(a.words[0]) for a in running(agent) if a.kind == "ask" and a.by and not posture(a.words)]
  if agent in seen or not on or any(to[:1] == "@" for to in on) or any(a.agent == agent for a in going()): return [agent]
  return [*dict.fromkeys(name for to in on for name in holds_up(to, (*seen, agent)))]

@widget("needs_you")
def needs_you(those):
  """How many of the agents wait for him, and for what: his answer, or that he helps one which cannot go on."""
  asks_, stuck_ = (sum(how[0] == 0 and how[1][0] == sign_ for how in those) for sign_ in (icon("asks")[0], icon("stuck")[0]))
  if asks_ and stuck_: return [(f"  {asks_ + stuck_} need you", "warn")]
  return [(f"  {asks_} ask{'s' * (asks_ == 1)} you" if asks_ else f"  {stuck_} cannot go on", "warn")] * bool(asks_ or stuck_)

def few_of(cards, most):
  """The agents that have a row at rest: main, who needs him, and up to so many more, the one of this page among them. With many these are the ones that work, and one that ends keeps its row for ten seconds. One keeps its place when he opens it, so nothing jumps under the pointer."""
  must = [c for c in cards if c[0] in (me.first, *(show("kept") or ())) or c[1][0] == 0]
  more = sorted((c for c in cards if c not in must), key=lambda c: (c[0] != view.agent, c[1][0] != 1, c[0] not in over.kept))
  if len(more) > most + 1: more = [c for c in more if c[0] == view.agent or c[1][0] == 1 or me.now - (c[1][2] or 0) < 10][:most]  # a row that says that one more is there takes the place of that one
  for c in more:
    if c[1][0] > 1 and (left := 10 - me.now + (c[1][2] or 0)) > 0: again(left)
  over.kept, those, names_ = {c[0] for c in more}, [*living()], [c[0] for c in cards]
  return must + sorted(more, key=lambda c: (c[1][0] == 3, (those if c[1][0] < 3 else names_).index(c[0])))

def rest_row(those):
  """One row for all others: a press shows each."""
  busy = sum(c[1][0] == 1 for c in those)
  return box(text((f"{len(those)} more" + (f", {busy} working" if busy else " idle" * all(c[1][0] == 3 for c in those)), "faint"), icon(" folded"), lead=over.deep + "  ", cut=True), edge="none", pad=2, on="idle all")

def end_row(under, indent):
  """The row below the list: how many stand below, and the way back to the short list, which stands here at any height of the window."""
  more_ = [icon("more"), (f"{under} more", "faint")] if under else [""]
  return box(text(("show fewer", "dim"), lead=over.deep + "  ", right=more_, cut=True), edge="none", pad=2, on="idle all") if over.rest else text(*more_, lead=over.deep + indent)

def tall(node): return len(node[2][2])  # of a box around a column alone, or what stands below in the side is cut

@widget("side")
def side():
  """The column at the right: who works once there are two, then the accounts, and the context on the rows of the input."""
  if me.wide < 110 or aside.show is False or fresh(): return None  # there is no room, or nothing to tell yet
  return column(*parts(me.height), on="tell side", w=breadth())

class Side(View):
  """The very same parts as a sheet, for a window that has no room beside the page."""
  lasts = False
  def sheet(self):
    if me.wide >= 110: return self.end()
    (title, told), *rows = parts(me.height - 9, True); return sheet(title, *rows, told=told)
  def move(self, by): over.first += by
  def __call__(self, name, *x): return self.end() if name == "ctrl+b" else super().__call__(name, *x)
def lit(): return "mark" if Side.shown() else "fill"

def parts(height, alone=False):
  """The rows of the side within a height. alone: its title goes first, and no empty row fills it up."""
  wide, blank = breadth(), text(rest=(" ", ""))
  cards = ordered()
  under_ = [n for n in (paid_rows(wide - 4), show("context", wide - 4)) if n]
  foot_ = [x for n in under_ for x in (blank, box(n, edge="none", pad=2))]  # the context ends on the last row of the window
  work_ = show("work", wide - 4, (height - 20) // 4)
  work_ = work_ and box(work_, edge="none", pad=2)
  most = height - sum(tall(n) + 1 for n in under_) - 1 - (tall(work_) + 1 if work_ else 0)
  if work_ and most < min(len(cards), 7) + 5: most, work_ = most + tall(work_) + 1, None  # an opened context needs the height
  near_ = show("near", wide - 4, max(2, most - min(len(cards), 7) - 4))
  before_, own_, others = near_ or ([], [], [])  # its own row begins with what stands before the name
  over.deep = " " * len(own_[0][0]) if own_ else ""
  picks_ = show("picks") or []  # what a kit offers for several of them at once
  most -= (len(before_) + len(others) + 1) * bool(near_) + len(picks_)
  shown_ = few_of(cards, 4)
  rest_ = [c for c in cards if c not in shown_]
  over.rest = over.rest and bool(rest_)
  rows = cards if over.rest else [*shown_, *[None] * bool(rest_)]  # the last row stands for all others
  rows = show("ranks", rows) or rows  # a kit parts them, by rows of its own
  high = max(1, min(len(rows), most - over.rest))
  over.names = min(max((len(c[0]) + 2 * (c[0] in (show("kept") or {})) for c in cards), default=0), 24)  # of all
  over.first = max(0, min(over.first, len(rows) - high))
  under = len(rows) - over.first - high
  busy = sum(how[0] == 1 for _, how in cards)
  heads = [*(own_ or [("Agents", "dim")]), *(show("needs_you", [how for _, how in cards]) or []), (f"  {busy} working" if busy and len(cards) > 1 else "", "faint")]
  hides_ = (keyed("ctrl+b"), "faint")
  if near_: head = [*[box(text(("Sessions", "dim"), right=hides_, cut=True, on="key ctrl+b"), edge="none", pad=2)] * (not alone), *before_, box(text(*heads, cut=True), edge="none", pad=2, fill=lit() if len(cards) == 1 else "", on=f"own {me.session}")]
  elif alone: head = []
  else: head = [box(text(*heads, right=hides_ if sum(len(said) for said, *_ in heads) < wide - 7 else None, cut=True, on="key ctrl+b"), edge="none", pad=2)]
  team_ = len(cards) > 1 or not under_
  list_ = [*head * bool(near_ or team_), *[show("card", *c) if type(c) is tuple else c or rest_row(rest_) for c in rows[over.first:over.first + high] if team_], *[end_row(under, "  ") for _ in [0] if team_ and (len(rows) > high or over.rest)], *picks_, *others]
  if work_: list_ = [*list_, *[blank] * bool(list_), work_]
  high_ = lambda: sum(tall(n) if n[0] == "b" and n[2] and n[2][0] == "c" else 1 for n in list_) + sum(tall(n) + 1 for n in under_)
  if (files_ := show("changed", wide - 4, height - high_() - 1)): list_ += [*[blank]*bool(list_), box(files_, edge="none", pad=2)]
  return [("Sessions", "") if near_ else ("Agents", "".join(p[0] for p in heads[1:]).strip())] * alone + [*list_, *[blank] * (0 if alone else max(0, height - high_())), *foot_]

@wheel("side", "agent", "idle")
def _(rows): over.first += 1 if rows > 0 else -1

@key("ctrl+b")
def _():
  if me.wide < 110: Side.open()
  else: aside.show = not me.beside
@key("shift+tab")
def _():
  those = [name for name, _ in ordered() if (show("kept") or {}).get(name, (1,))[0] != 3]  # 3: he archived it
  go(those[(those.index(view.agent) + 1) % len(those)] if view.agent in those else me.first)

@click("idle")
def _(what): over.rest = not over.rest
@tip("idle")
def _(what): return [("click to show fewer" if over.rest else "click to show each agent", "faint")]
@wheel("altered")
def _(rows): over.file += rows
@click("altered")
def _(what):
  if what != "all": return pressed(f"file {what}")
  over.files = not over.files
@menu("altered")
def _(what): return [] if what == "all" else sorts("menu")["file"](what)
@tip("altered")
def _(what): return sorts("tip")["file"](what) if what != "all" else [("click to fold them" if over.files else "click to show each file", "faint")]
@click("agent", "how")
def _(name): go(name); shuts()
@on("pressed")
def _(name):
  if name.split(" ")[0] not in "agent how key tell idle altered do goes heading joins several archive names context by pasts".split(): shuts()
def shuts(): (it := Side.shown()) and it.end()
@tip("agent")
def _(name):
  one = agents.get(name, {})
  still = [p[:2] for p in pieces(stands(name)[3])] * bool(waited(name))  # whom it waits for is cut in its row
  return [(f"{name}  ", "bold"), *still, ("   " * bool(still), ""), (one.get("model") or "no model", ""), (f"  {one['used']:,} tokens in its context" if one.get("used") else "", "dim"), ("   click to open it" if name != view.agent else "", "faint")]

@tip("how")
def _(name):
  """The word for the sign of a row and since when. The rest of the row tells what a click there does."""
  _, sign, at, says = stands(name)
  if not sign[0].strip(): return [("said something that you have not read", "")]
  return [*([p for p in told_state(name) if len(p) < 3] or [p[:2] for p in pieces(says)]), (f"  since {clock(at)}" if at else "", "faint")]

@widget("list open")
def _(): return bool(Side.shown())  # whether the list stands over a narrow window, for a kit
