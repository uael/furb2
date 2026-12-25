"""side: who works in this session, one row for each agent, and a press on a card opens its work in the room."""

aside = state("agents", show=None)  # False once a person shut the side of a wide window
over = types.SimpleNamespace(first=0, rest=False, names=0, kept=set(), files=False, file=0, deep="", about="Sessions", home="Sessions", under=0, at=None, cards=[])  # the first card of the list, whether each agent has a row, which ones had one last, whether the files that changed do, the first of these, how far its rows are set in below the session, which part stands over a narrow window and the name of its first one, how many agents stand below the last row, and the order with what it was worked out from

def since(s): return "now" if s < 60 else f"{s // 60:.0f}m" if s < 3600 else f"{s // 3600:.0f}h" if s < 86400 else f"{s // 86400:.0f}d"

@once
def spoken_to():
  """The agents that this person spoke to a moment ago, as {name: since when}: such a one takes it up at once, so it counts as working from the very key on. One that says nothing for longer does not."""
  said = [(p["line"].get("to"), p["at"]) for p in state("sent").values() if me.linked and "say" in p["line"]]
  if items and getattr(i := items[-1], "mine", False) and i.sort == "talk" and i.text[:1] != "/" and i.agent in agents: said.append((i.agent, i.at))
  return {name: at for name, at in said if me.now - at < 6}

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
    if any(a.kind == "reply" for a in works): return 1, ("  ", ""), doing(agent)[1], [*still[:4], ("  ", ""), *doing(agent)[0]]
    if states(agent)[0][0]["state"] == "stuck": return 0, icon("stuck"), states(agent)[0][1], still
    return 3, icon("paused"), states(agent)[0][1], still
  if not (works or on) and agent in (n := spoken_to()): again(6 - me.now + n[agent]); return 1, ("  ", ""), n[agent], [("working", "dim")]
  if works:
    says, at = doing(agent) if any(a.agent == agent for a in going()) else ([("working", "dim")], min(a.at for a in works))
    if says[0][0] == "limit ": return 2, ("  ", ""), at, says  # it does no work until then
    did_last[agent] = me.now, at, says
  if not works and "setup" in waits.get(agent, {}): return 1, ("  ", ""), agents[agent].get("at"), [("starting", "dim")]  # its kits begin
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
  if over.at == (at_ := (me.news, int(me.now), view.agent)): return over.cards  # with 90 agents it took half of a frame, for each letter
  those = [(name, stands(name)) for name in living()]
  for n, (name, how) in enumerate(those):  # what a kit notes of one at rest moves no row, or a press meets another one
    if how[0] != 3 or not me.whole: rested.pop(name, None)
    else: those[n] = name, (*how[:2], rested.setdefault(name, how[2]), *how[3:])
  kept_ = show("kept") or {}  # what a kit knows of the places that he chose: those at the top begin with 0, those of a group with 2
  over.at, over.cards = at_, sorted(those, key=lambda c: (c[0] != me.first, kept_.get(c[0], (1,)), c[1][0], -(c[1][2] or 0) if c[1][0] == 3 else 0))
  return over.cards

@widget("gave")
def gave(agent):
  """When an agent last came to a result that others can see, such as a change, a landing or an answer, 0 for never, and None while nobody knows. The past of the others is not here, so a kit that reads their logs says it."""

@widget("card")
def card(agent, how):
  rank, sign, at, says = how
  on, gone_ = agent == view.agent, me.now - (at or me.now)
  if rank < 3: again(1 - me.now % 1 if gone_ < 60 else 60 - gone_ % 60)  # an hour needs no seconds, and each draws the page
  if sign == ("  ", "") and agent in (show("unread") or ()): sign = icon("unread")
  time_ = since(gone_) if gone_ >= 60 else "now" * bool(at) if rank == 3 else f"{int(gone_)}s" if gone_ >= 1 else ""
  owed_ = min((asked[agent, id].at for id in waits.get(agent, {}) if (agent, id) in asked), default=at)  # a step is short, the work long
  if rank == 1 and owed_ and me.now - owed_ >= no_result.after and (last := show("gave", agent)) is not None and (dry := me.now - max(owed_, last)) >= no_result.after:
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
  if says[:1] == [("limit ", "warn")] and long_() > left_: says = says[1:]  # and so does until when
  if long_() > left_ < 12 and len(ran_) > 12 and len(tool(ran_)) <= left_: says = [(tool(ran_), "")]  # its program alone
  if long_() > left_ < 12: says, time_ = [("working", "dim")] * (rank == 1 and left_ > 6), ago_  # a scrap says nothing: the tip has all of it, and the time still tells since when
  if says: called = called.ljust(column_)
  return box(text((called, "bold" if on else "" if rank < 2 else "dim"), ("  " if says else "", ""), *[(s, look_ or "dim", *on_) for s, look_, *on_ in pieces(says)], lead=(over.deep + sign[0], sign[1], *[f"how {agent}"] * bool(sign[0].strip())), right=(time_, "faint"), cut=True), edge="none", pad=2, fill="fill" * on, on=f"agent {agent}")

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

@widget("changed")
def files_changed(wide, most):
  """The files that changed here, the last one first, with the lines that came and went: against the last commit where one is, which is one count for each page. A press opens one."""
  each, files, more, less = (held_ := show("uncommitted")) or show("altered") or ((), 0, 0, 0)  # each door gives ({path: (lines that came, lines that went)}, how many files, all that came, all that went), the last file first
  if not files or most < 3: return None
  each = [(inside(path), how) for path, how in each.items()]
  head = text(("Uncommitted" if held_ else "Changed", "dim"), (f"  {many(files, 'file') if wide > 34 else files}", "faint"), *[icon(" open" if over.files else " folded")] * (len(each) > 3), right=[(f"  +{more}" if more else "", "good"), (f" −{less}" if less else "", "bad")], cut=True, **({"on": "altered all"} if len(each) > 3 else {}))
  if len(each) > 3 and not over.files: return column(head)
  fit = len(each) if len(each) <= most - 1 else most - 2
  over.file = max(0, min(over.file, len(each) - fit))
  rows = [text(*by_name(clip_front(path, wide - 12)), right=[(f"  +{more}" if more else "", "good"), (f" −{less}" if less else "", "bad")], cut=True, on=f"altered {path}") for path, (more, less) in each[over.file:over.file + fit]]
  return column(head, *rows, text(*([icon("more"), (f"{under} more", "faint")] if (under := files - fit - over.file) else [""]), on="tell altered") if len(each) > fit else None)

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
  busy, full = sum(c[1][0] == 1 for c in those), sum(c[1][3][0][0] == "limit " for c in those if c[1][3])
  return box(text((f"{len(those)} more", "faint"), (", " * bool(full), "faint"), (f"{full} at a limit" if full else "", "warn"), ((f", {busy} working" if busy else " idle" * all(c[1][0] == 3 for c in those)), "faint"), icon(" folded"), lead=over.deep + "  ", cut=True), edge="none", pad=2, on="idle all")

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
  """The parts as a sheet, flush with its title, for a window with no room beside the page: who works, or what is used up, one key apart."""
  lasts, at, edge, those = False, "", 0, []  # at: the press of the lit row. edge: the end at which he goes on once they scrolled
  def sheet(self):
    if me.wide >= 110: return self.end()
    title, *rows = parts(me.height - 9, over.about)
    if title != "Usage": over.home = title
    rows = [[kind, {k: v for k, v in o.items() if k not in ("before", "after")}, *x] for kind, o, *x in rows]
    self.those = [o["on"] for _, o, *_ in rows if re.match(r"(agent|switch|idle|siblings)\b", o.get("on", ""))] * (title != "Usage")
    if self.those and self.at not in self.those: self.at = next((on for on in self.those[::-self.edge or 1] if on[:6] == "agent " and (self.edge or on[6:] == view.agent)), self.those[0])
    for one in rows * bool(self.those): one[1]["fill"] = "mark" * (one[1].get("on") == self.at)
    ways = [(name, "bold") if name == title else (name, "dim", f"beside {name}") for name in (over.home, *["Usage"] * any(key_ == "tab" for key_, *_ in self.keys()))]
    return sheet([ways[0], ("   ", ""), *ways[1:]], *(brighter(one) if one[1].get("fill") == "mark" else one for one in rows), under=None)
  def move(self, by):
    ends_ = [on for on in self.those if on[:6] == "agent "]
    if by > 0 and over.under > 0 and self.at in ends_[-1:] or by < 0 and over.first and self.at in ends_[:1]: over.first += by; self.at, self.edge = "", 1 if by > 0 else -1
    elif self.those: self.at = self.those[max(0, min(self.those.index(self.at) + by, len(self.those) - 1))]
  def keys(self):
    to = ("tab", "usage", lambda: turns_to("Usage")) if over.about != "Usage" else ("tab", "sessions", lambda: turns_to("Sessions"))
    return [MOVES, ("enter", "open", lambda: pressed(self.at))] * any(self.those) + [to] * bool(show("accounts", 40) or show("context", 40))
  def __call__(self, name, *x): return (turns_to("Sessions") if over.about == "Usage" else self.end()) if name == "ctrl+b" else super().__call__(name, *x)
def brighter(x):
  """A row with the ink of the text for all that is dim in it."""
  if type(x) is dict: return {k: v if type(v) is str else brighter(v) for k, v in x.items()}
  return [y if n == 0 and type(y) is str else brighter(y) for n, y in enumerate(x)] if type(x) in (list, tuple) else "" if x in ("dim", "faint") else x
def turns_to(about): over.about = about; Side.open()
click("beside")(turns_to)

def parts(height, alone=""):
  """The rows of the side within a height. alone: the one part that stands there, its title first."""
  wide, blank = breadth() + 2 * bool(alone), text(rest=(" ", ""))
  cards = ordered()
  under_ = [n for n in (paid_rows(wide - 4), show("context", wide - 4)) if n and alone != "Sessions"]
  foot_ = [x for n in under_ for x in (blank, box(n, edge="none", pad=2))]  # the context ends on the last row of the window
  if alone == "Usage": return [alone, *foot_[1:]]
  work_ = None if alone else show("work", wide - 4, (height - 20) // 4)
  work_ = work_ and box(work_, edge="none", pad=2)
  most = height - sum(tall(n) + 1 for n in under_) - 1 - (tall(work_) + 1 if work_ else 0)
  if work_ and most < min(len(cards), 7) + 5: most, work_ = most + tall(work_) + 1, None  # an opened context needs the height
  near_ = show("near", wide - 4, max(2, most - min(len(cards), 7) - 4))
  before_, own_, others = near_ or ([], [], [])  # its own row begins with what stands before the name
  over.deep = "  " * bool(own_ and own_[0][0])  # a logo is as wide as the square
  picks_ = show("picks") or []  # what a kit offers for several of them at once
  most -= (len(before_) + len(others) + 1) * bool(near_) + len(picks_)
  shown_ = few_of(cards, max(4, height // 3) if alone else 4)
  rest_ = [c for c in cards if c not in shown_]
  over.rest = over.rest and bool(rest_)
  rows = cards if over.rest else [*shown_, *[None] * bool(rest_)]  # the last row stands for all others
  rows = show("ranks", rows) or rows  # a kit parts them, by rows of its own
  high = max(1, min(len(rows), most - over.rest))
  over.names = min(max((len(c[0]) + 2 * (c[0] in (show("kept") or {})) for c in cards), default=0), 24)  # of all
  over.first = max(0, min(over.first, len(rows) - high))
  over.under = under = len(rows) - over.first - high
  heads = [*(own_ or [("Agents", "dim")]), *(show("needs_you", [how for _, how in cards]) or [])]
  busy = (n := sum(how[0] == 1 for _, how in cards)) and len(cards) > 1 and f"  {n} working" or ""
  hides_ = (keyed("ctrl+b"), "faint")
  if near_: head = [*[box(text(("Sessions", "dim"), right=hides_, cut=True, on="key ctrl+b"), edge="none", pad=2)] * (not alone), *before_, box(text(*heads, right=(busy, "dim"), cut=True), edge="none", pad=2, fill="fill" * (len(cards) == 1), on=f"own {me.session}")]
  elif alone: head = []
  else: head = [box(text(*heads, (busy, "faint"), right=hides_ if sum(len(said) for said, *_ in heads) + len(busy) < wide - 7 else None, cut=True, on="key ctrl+b"), edge="none", pad=2)]
  team_ = len(cards) > 1 or not under_
  list_ = [*head * bool(near_ or team_), *[show("card", *c) if type(c) is tuple else c or rest_row(rest_) for c in rows[over.first:over.first + high] if team_], *[end_row(under, "  ") for _ in [0] if team_ and (len(rows) > high or over.rest)], *picks_, *others]
  if work_: list_ = [*list_, *[blank] * bool(list_), work_]
  high_ = lambda: sum(tall(n) if n[0] == "b" and n[2] and n[2][0] == "c" else 1 for n in list_) + sum(tall(n) + 1 for n in under_)
  if not alone and (it := show("changed", wide - 4, height - high_() - 1)): list_ += [*[blank]*bool(list_), box(it, edge="none", pad=2)]
  return ["Sessions" if near_ else "Agents"] * bool(alone) + [*list_, *[blank] * (0 if alone else max(0, height - high_())), *foot_]

@wheel("side", "agent", "idle")
def _(rows): over.first += 1 if rows > 0 else -1

@key("ctrl+b")
def _():
  if me.wide < 110: turns_to("Sessions")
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
def _(n): return sorts("tip")["file"](n) if n != "all" else [("click to fold them" if over.files else "click to show each file", "faint")]
@click("agent", "how")
def _(name): go(name); shuts()
@on("pressed")
def _(name):
  if name.split(" ")[0] not in "agent how key tell idle altered do goes heading joins several archive names context by pasts beside".split(): shuts()
def shuts(): (it := Side.shown()) and it.end()
@tip("agent")
def _(name):
  one = agents.get(name, {})
  still = [p[:2] for p in pieces(stands(name)[3])] * bool(waited(name))  # whom it waits for is cut in its row
  return [(f"{name}  ", "bold"), *still, (left_on(step_of(name)[1]) + "   ", "dim"), (one.get("model") or "no model", ""), ("   click to open it" if name != view.agent else "", "faint")]

@tip("how")
def _(name):
  """The word for the sign of a row and since when. The rest of the row tells what a click there does."""
  _, sign, at, says = stands(name)
  if not sign[0].strip(): return [("said something that you have not read", "")]
  return [*([p for p in told_state(name) if len(p) < 3] or [p[:2] for p in pieces(says)]), (f"  since {clock(at)}" if at else "", "faint")]

@widget("list open")
def _(): return Side.shown() and over.about  # which part stands over a narrow window, for a kit
