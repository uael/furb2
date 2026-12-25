"""The widgets of furb in its window. Each has a name that a kit can wrap, replace or hide, as window.py says."""


def mix(one, two, share):
  """A color between two others, so each shade follows the paper of the terminal."""
  a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (one, two))
  return "#" + "".join(f"{round(x + (y - x) * share):02x}" for x, y in zip(a, b))

def luma(color):
  one = [v / 12.92 if (v := int(color[i:i + 2], 16) / 255) <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5)]
  return 0.2126 * one[0] + 0.7152 * one[1] + 0.0722 * one[2]

@functools.lru_cache(64)
def seen_on(color, paper, least):
  """A color as near to this one as can be read on a paper: its contrast is that high at least."""
  toward = "#ffffff" if luma(paper) < 0.18 else "#000000"
  for step in range(21):
    made = mix(color, toward, step / 20)
    a, b = luma(made), luma(paper)
    if (max(a, b) + 0.05) / (min(a, b) + 0.05) >= least: return made
  return made

@widget("inks")
def inks(dark):
  """What each look is mixed from: the color of a text, and the hues. A kit can give others, and all are made to be read on the paper."""
  return dict(ink="#e8e6e3", accent="#e0935a", you="#86a8e0", good="#74b3b0", bad="#e8757c", warn="#ddb35f", keyword="#b7a0cf", string="#8db9b1", number="#cfb088", call="#9fb6d0", rose="#d09aa4", link="#8fb4c6") if dark else \
    dict(ink="#1f1d1b", accent="#b5551d", you="#2c5fb3", good="#1d6d70", bad="#bf2f3a", warn="#8a5d00", keyword="#70508f", string="#27655f", number="#7d5620", call="#3a5878", rose="#96404f", link="#2a5f78")

@widget("theme")
def theme(): return looks_on(me.paper, tuple(show("inks", luma(me.paper) < 0.18).items()))

@functools.lru_cache(4)
def looks_on(paper, inks_):
  """The words that name a look. Each color is made for the paper of this terminal, so a text reads on the paper and on each panel."""
  dark = luma(paper) < 0.18
  hues = dict(inks_)
  ink = hues.pop("ink")
  panel, quiet, mark = (mix(paper, ink, a if dark else b) for a, b in ((0.09, 0.07), (0.045, 0.035), (0.24, 0.18)))
  hues = {k: seen_on(v, panel, 4.5) for k, v in hues.items()}
  tint = lambda k, share: "on:" + mix(paper, hues[k], share)
  return hues | {"dim": seen_on(mix(paper, ink, 0.62), panel, 4.5), "faint": seen_on(mix(paper, ink, 0.45), panel, 3.1), "line": mix(paper, ink, 0.2), "ember": seen_on(mix(paper, hues["accent"], 0.8), panel, 4.5), "lit": "#fff1e2" if dark else "#2b1204",
    "fill": "on:" + panel, "quiet": "on:" + quiet, "mark": "on:" + mark, "pick": "on:" + mix(paper, hues["accent"], 0.3), "over": "#ffffff" if dark else "#000000",
    "plus": tint("good", 0.13), "minus": tint("bad", 0.13), "plusword": tint("good", 0.32), "minusword": tint("bad", 0.32), "live": tint("accent", 0.13),
    "float": "on:" + mix(paper, ink, 0.15 if dark else 0.11), "found": f"{paper} on:{hues['warn']}", "code": mix(paper, ink, 0.82) + " on:" + mix(paper, ink, 0.08), "link": hues["link"] + " under"}

@widget("screen")
def screen():
  works_, said, opens, room = held("runs"), show("notices"), fresh(), held("room")
  if room and room[0] == "f" and room is me.held.get("room") and not places.get(view.agent):  # so his message stays in sight
    had = {key_ for key_, _ in room[2]}
    last = max((n for n, i in enumerate(items) if i.key in had), default=len(items))
    room = [*room[:2], room[2] + [[i.key, node] for i in [*items[last + 1:], *unsent()] if (node := kept_node(i))]]
  if opens: return opening(works_, said)
  over, menu_, sheet_ = over_page(), bool(now.menu), held("sheet")  # one that has the keys covers his draft. What is lifted lies over a menu, so it stands in the flow then
  asks_ = held("questions")
  if sheet_ and asks_: sheet_, asks_ = column(asks_, sheet_), None  # what waits for him stands on the head of a sheet, as bright as that
  sheet_ = paged(sheet_, lift=not menu_)
  far, told_ = lambda x: behind_it(x, over), paged(said, lift=True)
  put, page = show("input"), room[2] if room and room[0] == "c" and room[2] else [room]  # its middle("") takes what is free, so the foot stays down
  # what is told ends on the empty row under the room or under a sheet, and more of it lies over them, so nothing moves
  return column(far(paged(show("top") if late() else held("top"))), "", *map(far, page), *([None if over else told_, far(paged(works_))] if works_ else ["", None if over else told_]), far(paged(asks_)), None if over else sheet_ or paged(show("list"), lift=True), paged(show("dialog")), None if over and menu_ else far(paged(put)), sheet_ if over else None, *[""] * bool(put and len(page) == 1 and me.height >= 24), told_ if over else None, paged(show("foot")), show("menu"))

THINKS = {"none": "Answers at once with no thought", "minimal": "Hardly thinks, answers soonest", "low": "Thinks little, answers soon", "medium": "Thinks a while, takes longer", "high": "Thinks hard, takes long", "xhigh": "Thinks harder, takes much longer", "max": "Thinks all it can, slowest of all"}
def leveled(model):
  """A model without its effort, and that effort, which is the end of its name."""
  name, _, last = model.rpartition("/")
  return (name, last) if name and last in (ready(model).get("efforts") or THINKS) else (model, "")  # also before its kit came

def payer(agent):
  """Who answers an agent: the account of its last reply, or the one that the first will take."""
  return re.sub(r" \(.*\)$", "", agent.get("who") or (ready(agent.get("model") or "").get("who") or "").split(", then ")[0])

def folder_of(agent):
  """Where an agent works: the folder of its last command, and that of the session at first."""
  at = agents.get(agent, {}).get("folder") or "."
  return homed(me.folder if at == "." else at if at[0] in "/~" else f"{me.folder.rstrip('/')}/{at}")

@widget("top")
def top():
  some, at = living(), folder_of(view.agent)
  before, _, last = at.rstrip("/").rpartition("/") if (away := at != homed(me.folder) or not homeless(me.folder, getattr(me, "session", ""))) else ("", "", "no folder")
  here = [p["name"][1:] for p in others() if p["here"]] if me.linked else []
  alone_ = not me.whole and not me.why and not items and not unsent() and not plays.get(view.agent) and view.agent not in dict(halted)  # the middle of the empty page says that it loads
  right = [] if alone_ or me.linked and not (far := plays.get(view.agent)) and (me.whole or view.agent in dict(halted)) else [*shine(f"bringing back its past, {far}%" if me.linked and far else "loading the session" if me.linked else me.why or "starting", "warn"), (f" {int(me.now - since)}s" if me.now - (since := me.since or me.began) >= 1 else "", "dim")]
  if me.linked and (still := told_state(view.agent, 40)): right = [icon("paused"), *(still if me.width > 99 else still[:4]), ("   ", "")]
  if here: right = [(short(", ".join(here), 40) + " here", "dim"), *right]
  if (fits_ := not right or me.width >= 80) and not me.beside and len(some) > 1: right += [("   ", ""), (f"{len(some)} agents", "ember glow-soft", "key ctrl+b")] if any(a.agent != view.agent for a in going()) else [(f"   {len(some)} agents", "dim", "key ctrl+b")]
  if me.linked and fits_ and not me.beside and not fresh(): right += show("brief", view.agent) or []
  room = me.width - 2 * edge() - 10 - (len(view.agent) + 4) * (view.agent != me.first) - 26 * bool(trail.next) - sum(len(str(one[0])) for one in right)
  name = short(own, max(20, room)) if (own := show("session name")) and not fresh() else ""  # which of his windows this is
  if name == last or name and view.agent != me.first and name != own: name = ""  # beside an agent it stands whole or not at all
  if name and len(name) + 2 + len(last) > room: last = before = ""  # the folder goes first, and the session with its agent last
  most = min(me.width // 2, room - len(name) - len(last) - 8)  # the end of the path in the room that is there, or none of it
  if len(before) > most: before = clipped if most >= 10 and (clipped := clip_front(before, most)).strip("…/") else ""
  return text(*[(name + "  ", "bold")] * bool(name), (before + "/" * bool(before), "faint", "folder"), (last or "/" * (not name), "faint" if not away else "" if name or view.agent != me.first else "bold", "folder"), *[x for to, read, *_ in trail.next[-1:] for x in (("   ", ""), (*icon("next", "faint"), "key alt+right"), (short(read["name"] or read["kind"] or "context", 24) if read else to if to != view.agent else "forward", "faint", "key alt+right"))], lead=[("furb  ", "bold accent")] * (not fresh()) + [(*icon("back"), f"agent {home()}")] * (view.agent != home()) + [(view.agent + "  ", "bold", f"agent {home()}")] * (view.agent != me.first), right=right, cut=True)

# The room.


def ends_at():
  """Where the view stands as the last frame shows it. The top of the room stops a scroll, and at its end it follows what comes."""
  (key, last), me.drew = me.drew or ("", False), None
  if not key or where.at is None and not now.hold: return
  at = where.at if where.at is not None else next((n for n in reversed(range(len(items))) if items[n].key == key), len(items) - 1)
  skip, now.hold, now.to = me.skip, "", 0
  if now.hit: now.hit = now.hit[0], min(now.hit[1], max(me.hits - 1, 0))
  where.at, where.skip = (None, 0) if last and not skip else (at, skip)

@widget("stand")
def stand(at, skip):
  """Show the room up to an item, without so many rows at its end. What is shown fills the screen as long as the room has as much."""
  last, most = len(items) - 1, usual()
  rows = lambda i: me.laid.get(items[i].key, most)
  while at > 0 and items[at].key in me.laid and skip >= rows(at): skip -= rows(at); at -= 1  # after a kill no height is known
  full, i = 0, at
  while i >= 0 and full - skip < me.height: full += rows(i); i -= 1
  while at < last and (skip < 0 or full < me.height): at += 1; skip += rows(at); full += rows(at)
  if i < 0 and not behind(): skip = min(skip, max(full - me.room, 0))  # its first row is the end of the way up
  where.at, where.skip, me.drew = (None, 0, None) if at == last and skip <= 0 else (at, skip, None)

def unsent():
  """What this person sent and the log does not hold yet."""
  sent = [Item("talk", p["at"], k, who="@" + me.who, text=p["text"], to="", about="", mine=True, got=p["got"], agent=p["line"].get("to") or me.first) for k, p in state("sent").items() if p["text"] and not p.get("back")]
  return [i for i in sent if shows(i)]

sending = []  # what this person sent and no log holds yet, as the last frame showed it
@widget("room")
def room():
  if view.read and not has("reads"): go(view.agent)  # the kit that showed it is off
  ends_at()
  if now.aim: again(1); now.aim, now.hit = (now.aim, now.hit) if me.now < now.aim[1] else (None, None)
  asks_, now.asks = getattr(now, "asks", 0), len(questions())
  full, now.full = now.full or now.asks < asks_, bool(me.back) and not me.held and me.now - me.began < 1  # what is opened, led to its end or answered has no empty rows under it, also when draw() held this frame back
  sending[:] = sent = unsent()
  if not me.whole and not items and not sent: return middle(text(*shine("Loading the session", "dim"), (f" {int(me.now - (me.since or me.began))}s", "faint")) if late() and view.agent not in dict(halted) else "")
  if not begun() and not behind(): return middle(show("welcome") if me.known and not dialogs else "")  # a list covers it
  above = len(items)  # what he sent stands above what runs, as it will once the log has it
  while sent and above and items[above - 1].place[0] == ENDLESS: above -= 1
  if where.at is None: seen, skip = [*items[:above], *sent, *items[above:]], 0
  else: seen, skip = items[:where.at + 1], where.skip
  if len(seen) < 2 * me.height and me.empty < 3: more()  # a view that has little does not read the whole log for it, until a person scrolls
  if items: me.frame["drew"] = items[-1 if where.at is None else where.at].key, where.at in (None, len(items) - 1)
  # the items that the screen shows with half a screen above, so the next scroll knows their height. No more: each costs time
  drawn, at, room_, most = [], len(seen), me.height + me.height // 2 + skip, max(usual() // 2, 1)
  me.at.clear()
  while at and room_ > 0:
    at -= 1; i = seen[at]
    n = at if where.at is not None or at < above else at - len(sent) if at >= above + len(sent) else None
    if n is not None: me.at[i.key] = n
    if node := kept_node(i): drawn.append([i.key, node]); room_ -= me.laid.get(i.key) or most
    elif n is not None and heights[n]: laid([[i.key, 0]])
  if room_ > me.height // 2 and me.empty < 3: more()  # many things show nothing here, so their number says not whether the screen is full
  old = [["old", text(*shine("loading more", "dim") if me.asking else [("… more above", "faint")], lead="  ")]] * bool(not at and behind())
  (total, below), high = spanned(), max(me.room, 1)
  bar = {"bar": [max(total - below - high, 0), high, max(total, high + 1)]}  # it is drawn once there is more than the screen holds
  return feed(old + (show("since", drawn[::-1]) or drawn[::-1]), skip, seek=now.seek or (now.aim or [""])[0], hit=now.hit, to=bool(now.to), hold="" if now.to else now.hold, full=full, stay=where.at is not None, left=edge(), inset=edge(), **bar)

@on("drawn")
def _(a): view.read or setattr(places, a, [items[where.at].key, where.skip] if where.at is not None and where.at < len(items) else None)
@on("shows")
def _(agent):
  key, skip = places.get(agent) or ("", 0)
  now.full = not me.held  # the page of the window before stands on with the empty rows that it had
  where.at, where.skip = next((n for n, i in enumerate(items) if i.key == key), None), skip
  if where.at is not None and not me.held: stand(where.at, skip)  # a held page is as large as it was, and no height is known yet

@on("grown")
def grown(many, place):
  """So many things came at this place. None says that all of a past that was asked for is here."""
  if where.at is not None and place <= where.at: where.at += many
  if not many and where.at is None and sum(me.laid.get(key, 0) for key in me.at) < me.room: now.full = True  # a page that was not full
  if not many and now.seek and now.looks: find(1)

@widget("hold")
def hold(which):
  """Keep the first row of an item where it stands while it grows or shrinks."""
  if not any(i.key == which for i in items): return
  ends_at()
  now.hold, me.dirty = which, True
  below()

def below():
  """Give the room a screen of what follows too, since what it shows moves now and only the next frame says where to."""
  room = 0
  while where.at is not None and where.at < len(items) - 1 and room < me.height: where.at += 1; room += me.laid.get(items[where.at].key, 4); where.skip += me.laid.get(items[where.at].key, 4)

def usual(): return max(1, round(sum(me.laid.values()) / len(me.laid))) if me.laid else 4  # how tall one is that was never drawn

def scroll(rows):
  """Move by rows, up when it is above zero."""
  ends_at()
  me.empty = 0
  if items: stand(*(where.at, where.skip + rows) if where.at is not None else (len(items) - 1, rows))

@on("laid")
def _(*_):
  step = now.to
  ends_at()
  if step and now.seek and not me.hits: find(step)  # the words stand in the item, and not in what is drawn of it

@key("pageup")
def _(): scroll(me.height // 2)
@key("pagedown")
def _(): scroll(-(me.height // 2))
@key("wheelup")
def _(): scroll(3)
@key("wheeldown")
def _(): scroll(-3)
@key("ctrl+end")
def _(): where.at, where.skip, now.full = None, 0, True
@on("size")
def _(*_): now.full = True

def signed():
  """The signs that kits complete, each with what it names: the name of its function."""
  return [(sign, f.__name__) for sign, f in sorts("complete").items() if len(sign) == 1 and sign not in "/@" and not getattr(f, "whole", False)]  # what is only a way to type a sign is told nowhere

def begun(): return any(not show("sets up", i) for those in (items, unsent()) for i in those)
def fresh():
  """Whether nothing was said here yet, so that the first words stand in the middle of the screen, where he looks."""
  if not me.whole: return bool(me.held.get("fresh") and not begun())
  me.shown["fresh"] = not (not me.known or view.read or begun() or behind() or dialogs or now.seek is not None or view.agent != home())
  return me.shown["fresh"]
def opening(works_, said):
  """The first screen: what to do here, the place to say it and its keys, as one thing. It goes to the foot with the first message."""
  wide, me.width = me.width, min(me.width, 84)
  try:
    list_ = show("list")
    low, long_ = 15 if me.height >= (30 if list_ else 24) else 9, 14 * bool(list_)  # a list that he opens leaves its keys on the screen
    shown = [held("welcome"), "", show("input"), list_, *[""] * (low == 15), show("foot")]
    page = column(*[text((r, "accent"), lead="  ") for r in marked_()] * (low == 15), "" if low == 15 else None, *shown, works_ or said or "", text(("Work continues after you close this window.", "faint"), lead="  "))
    side = (wide - me.width) // 2 + edge()
  finally: me.width = wide
  return column(paged(show("top") if late() else held("top")), *[""] * max(1, min((me.height - low) * 2 // 5, me.height - low - long_)), box(page, edge="none", left=side, inset=side), middle(""), show("menu"))
def marked_():
  """The name of furb in half blocks, from its points."""
  letters = (".##", "#..", "###", "#..", "#..", "#.."), ("....", "....", "#..#", "#..#", "#..#", "####"), ("...", "...", "###", "#..", "#..", "#.."), ("#...", "#...", "####", "#..#", "#..#", "####")
  points = [".".join(of) for of in zip(*letters)]
  return ["".join(" ▀▄█"[(a == "#") + 2 * (b == "#")] for a, b in zip(*points[n:n + 2])) for n in (0, 2, 4)]

@widget("mends")
def mends(model):
  """The command that makes a model ready which is not, as /openrouter_login: the kit of that model gives it."""
def mending(name):
  if name[:1] == "/": return name  # a sign-in, which stands below the models
  one = ready(name)
  return show("mends", one) if one and not one["ready"] else None
@click("mend")
def _(name):
  if way := mending(name): order(way)

@widget("welcome")
def welcome():
  model = agents.get(view.agent, {}).get("model") or ""
  one = ready(model)
  shut = f"{model} is not ready. {one['why']}" if one and not one["ready"] else ""
  way = mending(model)
  return column(text(("What shall we do", ""), *[(" in ", ""), (me.folder.rstrip("/").rpartition("/")[2] or "/", "bold")] * (not homeless(me.folder, getattr(me, "session", ""))), "?", lead="  "), text((shut, "bad"), measure=60, lead="  ") if shut else text((f"{model} answers as {one['who']}", "dim"), lead="  ") if one.get("who") else None, text((way, "accent", f"mend {model}"), ("  click to set it up", "dim"), lead="  ") if way else None)

@still
def crowd():
  """Whether several people speak here."""
  return len({i.who for i in items if i.sort == "talk" and i.who[:1] == "@"}) > 1

@still
def several():
  """Whether the name of an agent tells something here: more than the first one speaks, or this is the page of another."""
  return view.agent != me.first or {i.who for i in items if i.sort == "talk" and i.who[:1] not in "@" and not between_(i)} - {me.first}
def speaks(head, said): return column("", box(column(head, markdown(said)), edge="none", left=2, inset=2))
def writes_on(who, said): return speaks(text((who, "bold"), cut=True) if several() else None, show("by name", said) or said)

SOON = 0.3  # a word on what is under way that would stand for less than this is a flash
def ended(x, right):
  """A column with something at the end of its first row, also of one in a quote, where that row has room for it."""
  first, *more = x[2] or [None]
  if not right: return x
  if first and first[0] == "t" and "right" not in first[1]: first = [first[0], {**first[1], "right": pieces(right)}, *first[2:]]  # a copy, since a text that was drawn before is kept
  elif first and first[0] == "c": first = ended(first, right)
  elif first and first[0] == "b" and "fill" not in first[1] and first[2][0] == "c": first = [*first[:2], ended(first[2], right)]
  else: return column(text("", right=right), x)
  return [*x[:2], [first, *more]]
def worded(said):
  """An answer with several parts as words, and a text that furb cut with no word for a model on it."""
  first, *rest = re.split(r"\s*\[more characters hidden[^\]]*\]\s*", re.sub(r"^\[A PART: [^\]]*\]\n", "", said))
  odd = lambda s: "`" * (s.replace("```", "").count("`") % 2)  # code that the cut parted ends and begins there, so the rest keeps its color
  said = " … ".join([first + odd(first), *(odd(s) + s for s in rest)]) if rest else first
  try: parts = json.loads(said) if said[:1] in ("{", "[") else None
  except ValueError: return said
  if isinstance(parts, list): return ", ".join(map(str, parts))
  return ", ".join(f"{k}: {'yes' if v is True else 'no' if v is False else v}" for k, v in parts.items()) if parts else said

@still
def shared():
  """The same words of one agent to several others at once: each later row with the key of the first, and how many agents each went to."""
  under, many_, first = {}, {}, None
  for i in items[-600:]:
    if not between_(i): first = None
    elif first and i.who == first.who and i.to != first.to and i.at - first.at < 60 and i.text[:16] == first.text[:16]: under[i.key] = first.key; many_[first.key] = many_.get(first.key, 1) + 1
    else: first = i
  return under, many_

def between_(i): return i.sort == "talk" and i.who[:1] not in ("@", "") and bool(i.to) and i.to[:1] != "@"  # what agents say to each other
@still
def stacked():
  """The rows that stand right under another one of their kind: what agents did and said to each other is one group with no empty row."""
  made, was = set(), False
  for i in items[-600:]:
    if own := inner_of(i):  # of a question that a kit asks its agent only its own row shows, unless it is open
      if i.sort == "talk" and i.text == own.words[2]: made.update([i.key] * was); was = was if nothing_(own) else own.end is not None and not opened(own)
      if not opened(own): continue
    if i.sort == "program" and i.call.end is not None and not folds.get(i.key) and (acts_of(i.call) == [] and not said_last(i.call, [], None, False) if i.call.value else not i.call.error or i.call.error == "stopped" and not stopper(i.call)): continue  # it shows nothing, so the next row stands below what came before it
    is_ = i.sort == "program" and i.call.end is not None or between_(i)
    if i.key in gathers()[0]: was = True  # the row of its group stands above it
    if is_ and was: made.add(i.key)
    if i.sort != "program" or i.call.end is not None: was = is_ and folds.get(i.key) not in ("whole", "short")  # what is open has air below
  return made

far_ = types.SimpleNamespace(key=None, got=None, open=())
@still
def gathers():
  """The groups of the page. What stands far above is worked out once for each 500 rows, so a page that shows few rows is whole too."""
  cut = max(0, len(items) - 600) // 500 * 500
  far = items[max(0, cut - 6000):cut]
  since = next((i.at for i in reversed(items) if i.sort in ("talk", "ask") and not between_(i) and not inner_of(i)), 0)  # until he is told something, each stretch up to a compaction is a row, so hours of work are no single one
  key = far and (view.agent, far[0].key, far[-1].key, since if since > far[0].at else 0)
  if far and (far_.key != key or any(a.end is not None for a in far_.open)): far_.key, far_.open, far_.got = key, [i.call for i in far if i.sort == "program" and i.call.end is None], strung(far, {}, {}, None, since)
  first, under, run = far_.got if far else ({}, {}, None)
  first, under = {**first}, {**under}
  if run is not None: first[next(reversed(first))] = run = [[*x] if isinstance(x, list) else x for x in run]
  first, under, _ = strung(items[cut:], first, under, run, since)
  first = {key: one for key, one in first.items() if one[3] > 1 and (one[0] or one[1] or one[3] > len(one[5]) or len(one[5]) > 2)}
  return first, {key: lead for key, lead in under.items() if lead in first}

def strung(rows, first, under, run, since):
  """What agents did between two messages to people is one row: the first of each such run with (its calls, the messages in it, when it ended, what failed, what kits asked), and each later one with the key of the first."""
  for i in rows:
    own = i if getattr(i, "step", False) else inner_of(i)  # what a kit asked by itself and has its answer, or did, is a step as any other
    if own and (own.end is None or own.by or own.error): run = None; continue
    if own and own is not i and nothing_(own): continue
    acts, words = ([], []) if own else (acts_of(i.call), []) if i.sort == "program" else ([], [i]) if between_(i) else (None, [])
    if not own and (between_(i) and view.agent not in (i.who, i.to) or i.sort == "program" and i.call.end is not None and not i.call.value and not (i.call.error == "stopped" and not stopper(i.call))): continue  # it shows nothing here
    if acts is None or run and run[0] and run[5] and i.place[0] > since and (acts or words): run = None
    if acts is None: continue
    printed = not own and not acts and not words and bool(i.call.value and (fell(i.call) or said_last(i.call, [], None, False)))  # what it only wrote for itself is a step of the work beside it
    if run is None:
      if not acts and not words and not own and not printed: continue
      run = first[i.key] = [[], [], 0, 0, [], []]
    else: under[i.key] = next(reversed(first))
    if own: run[2] = max(run[2], own.end); run[3] += own not in run[5]; run[5] += [own] * (own not in run[5]); continue
    run[0] += acts; run[1] += words if i.key not in shared()[0] else []; run[2] = max(run[2], i.at if words else i.call.end, *(b.end for b in acts)); run[3] += bool(acts or printed or words and i.key not in shared()[0]); run[4] += [i.call] if not words and i.call.end is not None and fell(i.call) else []
  return first, under, run

@once
def last_wrote():
  """The last program that wrote a file, while no message of a person stands below it."""
  for i in items[:-600:-1]:
    if i.sort == "talk" and i.who[:1] == "@" and not getattr(i, "plain", False): return None
    if i.sort == "program" and i.call.end is not None and wrote_by(i.call): return i.key

def wrote_by(a): return [b for b in programs.get((a.agent, a.name), []) if b.kind == "write" and b.end is not None and not b.error]

@widget("undoes")
def undoes(agent, names):
  """What a kit puts at the end of the last folded row that wrote a file, as pieces: names are the programs of that row, oldest first."""
  return None

def acts_of(a):
  """The calls of a finished program that a person can see, or None when it still runs or failed with nothing after it: it stands alone."""
  if a.end is None: return None
  if not a.value: return []
  if "acts" not in a.known:
    made = sorted(programs.get((a.agent, a.name), []), key=lambda b: b.row)
    if any(b.end is None for b in made): return None
    a.known["acts"] = len(made), [b for b in made if not hidden_(b)]
  if fell(a) and not healed(a): return None
  return a.known["acts"][1]

def kept_node(i):
  """That row as the last frame had it, while nothing came and it asks for no next frame, as all does that time changes."""
  key = me.seq, me.width, me.height
  if getattr(i, "drew", (None,))[0] == key: return i.drew[1]
  due, me.due, had = me.due, None, len(painted)
  node = in_group(i)
  if me.due is None and len(painted) == had: i.drew = key, node
  me.due = min((t for t in (due, me.due) if t), default=None)
  return node

def in_group(i):
  """An item as it stands in the talk: alone, or in the one row of its group, which a press opens."""
  first, under = gathers()
  sought = (now.hit or [""])[0] if now.seek else ""  # what he seeks opens its group
  shows_ = lambda lead: folds.get("gather " + lead) or bool(sought) and under.get(sought, sought) == lead
  if i.key in under: return show(i.sort, i) if shows_(under[i.key]) else None
  acts, words, end, many_, failed, own = first.get(i.key) or [()] * 6
  if i.key not in first: return show(i.sort, i)
  open_ = shows_(i.key)
  files, rest = [b for b in acts if b.kind in ("write", "edit")], [b for b in acts if b.kind not in ("write", "edit")]
  told = summed(files, (), len({b.words[0] for b in files}) < 3) if files else []
  more = summed(rest, (), False) if rest else []
  if told and more: more = [(", ", "dim"), (more[0][0][:1].lower() + more[0][0][1:], *more[0][1:]), *more[1:]]
  names_ = [*dict.fromkeys(m.to if m.who == view.agent else m.who for m in words)]
  if len(words) > 1: more += [(", " if told or more else "", "dim"), (f"{many(len(words), 'message')} with ", ""), *whom(names_[:3]), (f" and {many(len(names_) - 3, 'other')}" * (len(names_) > 3), "")]
  if not acts and not words and not own: more = [(f"Computed {many_} times", "dim")]
  failed = [a for a in failed if not mended(a, acts)]
  at_ = len(failed) == 1 and culprit(acts, fell(failed[0]))  # one that failed is named
  if failed: more += [(f", {tool(str(at_.words[0])) if at_ and at_.kind == 'bash' else len(failed)} failed", "")]
  if len(words) == 1: more += [(", " * bool(told or more) + f"{words[0].who} to {words[0].to}  {gist(words[0].text)}", "dim")]
  asked_ = [a.text if hasattr(a, "sort") else one if isinstance(one := show("inner", a)[0], str) else one[0] for a in own]
  for one in dict.fromkeys(map(str.strip, asked_)):
    n = sum(one == other.strip() for other in asked_)
    more += [((f", {one[:1].lower()}{one[1:]}" if told or more else one) + f" {n} times" * (n > 1), "dim")]
  at_ = [*first].index(i.key)
  aims, counts = show("served", acts, first[[*first][at_ - 1]][0] if at_ else []) or [], told + more
  if aims: counts = [(aims[-1], "ink"), (f" and {len(aims) - 1} more" * (len(aims) > 1), ""), ("  " + counts[0][0][:1].lower() + counts[0][0][1:], *counts[0][1:]), *counts[1:]]  # what the work was for tells one row from the next, and no count does
  last = last_wrote() if files and not open_ else None
  ways = show("undoes", view.agent, [*dict.fromkeys(b.by for b in files if b.agent == view.agent and not b.error)]) if last and under.get(last, last) == i.key else None
  head = text(*[(s, "dim" if look_ in ("", "bold") else look_, *on_) for s, look_, *on_ in counts], lead=icon("folded") if not open_ else "  ", right=[*[("  ", ""), *(ways or [])] * bool(ways), (f"  {clock(end)}" if not acts else f"  {seconds(took)}" if (took := end - min(b.at for b in acts)) >= 1 else "", "faint"), *[icon(" open")] * bool(open_)], cut=True, on=f"gather {i.key}")
  return column("", box(head, edge="none", pad=2), show(i.sort, i) if open_ else None)
@click("gather")
def _(key): folds["gather " + key] = not folds.get("gather " + key)
@tip("gather")
def _(key): return [("click to fold them" if folds.get("gather " + key) else "click to show each step", "faint")]

def gist(said):
  """What one agent said to another, for one row: its first sentences with no signs of Markdown."""
  said, end = short(unmarked(show("by name", said) or said), 400), 0
  while end < 40 and (at := re.compile(r"[.?!:]\s").search(said, end)): end = at.end()
  return said[:end].rstrip(" :") if end >= 40 else said

@still
def told_stop():
  """His messages whose work he stopped, by key, and what else would tell of that stop."""
  made, last, lines = set(), None, {}
  for i in items[-600:]:
    if i.sort == "talk" and i.who == "@" + me.who: last = lines[i.text] = i.key
    elif i.sort == "talk" and getattr(i, "failed", False) and i.text.startswith("it was stopped") and i.about in lines: made |= {i.key, lines[i.about]}
    elif i.sort == "program" and last and any(a.error == "stopped" and stopper(a) == "you" for a in [i.call, *programs.get((i.call.agent, i.call.name), [])]): made |= {i.key, last}
  return made

@widget("talk")
def talked(i):
  mine = i.who == "@" + me.who or not i.who
  got = getattr(i, "got", True)
  soon = hasattr(i, "got") and i.at + SOON - me.now  # what is confirmed at once says nothing of the way
  if soon and soon > 0: again(soon)
  mark = [] if soon and soon > 0 else shine("sending", "dim" if me.now - i.at < 5 else "warn") if not got else [icon("done"), ("received", "dim")] if hasattr(i, "got") else [(clock(i.at), "faint", f"tell when {i.at}")]
  if (mine or i.who[:1] == "@") and not getattr(i, "plain", False) and queued(i): mark = [*(show("unqueues", i) or [("queued  ", "dim")]), *mark]  # nobody read it yet, and a kit can take it back
  mark = [*[("stopped  ", "dim")] * (i.key in told_stop()), *(show("his line", i) or []), *mark]
  if getattr(i, "answers", False) and getattr(i, "failed", False) and i.text.startswith("it was stopped"): return None if i.key in told_stop() else column("", text(("Stopped ", "dim"), (i.about, "dim"), lead=icon("stopped"), left=2, cut=True))  # that somebody stops his command is no fault of it
  if getattr(i, "answers", False) and getattr(i, "failed", False): return column("", text((short(i.about, 40) + "  ", "dim"), plain(i.text), lead=icon("failed"), left=2))
  if getattr(i, "answers", False): return column("", box(markdown(i.text), edge="none", left=2, inset=2))
  to = [(" to everyone" if i.to == "@people" else f" to {i.to}", "dim")] if i.to and i.to not in ("@" + me.who, view.agent) else []
  about = [(f" about {what_}", "dim")] if i.about and (what_ := about_what(i.about)) else []
  person = i.who[:1] == "@" or mine
  # a name stands where it tells something: when several people or several agents speak
  named = to or about or (crowd() if person else several())
  head = text(("you" if mine else i.who, "bold you" if mine else "bold"), *to, *about, right=mark, cut=True) if named else None
  if not person and i.to and i.to != "@" + me.who and i.to[:1] != "@":  # what agents say to each other is a row alone, and a click opens it
    under, many_ = shared()
    if view.agent not in (i.who, i.to) or i.key in under and not folds.get(under[i.key]): return None
    said, open_ = worded(i.text), folds.get(i.key)
    names_ = [(i.who, "")] + [(" to ", "faint"), (i.to if open_ or i.key not in many_ else f"{many_[i.key]} agents", "")] * bool(i.to)
    if open_: return speaks(text(*names_, *about, right=[*mark, icon(" open")], cut=True, on=f"more {i.key}"), said)
    asked_ = i.to == view.agent and i is next((one for one in reversed(items) if one.sort == "talk" and one.to == view.agent), None)  # what it was told last says what it does
    return column(None if i.key in stacked() else "", box(text(*names_, ("  " + gist(said), "dim"), lead=icon("folded"), right=[("  ", ""), *mark], most=3 if asked_ else 1, cut=not asked_, on=f"more {i.key}"), edge="none", left=2, inset=2))
  if not person: return speaks(head, worded(i.text) if i.text[:7] == "[A PART" else i.text)
  said, wide = with_chips(i.text), folds.get(i.key)
  rest = said.count("\n") - 11
  more = text(("show less" if wide else f"… {rest:,} more lines", "dim"), on=f"more {i.key}", cut=True) if rest >= 30 else None
  if more and not wide: said = "\n".join(said.split("\n", 12)[:12])
  if (getattr(i, "plain", False) or hasattr(i, "got")) and said[:5] == "/run ": body = column(*[text(*(one or [""]), role="code", right=mark if not n and not head else None) for n, one in enumerate(inked(said[5:]))])
  else: body = text(*([(said, "bold")] if getattr(i, "plain", False) else inline(said)), right=None if head else mark, measure=READS) if getattr(i, "plain", False) or "\n" not in said and said[:2] != "![" else ended(markdown(said), [] if head else mark)
  return dressed(column("" if i is not (items or sending or [i])[0] else None, plate(column(head, body, more), "fill", edge="bar", style="you" if mine else "dim")), i)

folds = state("folds")

@widget("hides")
def hides(a):
  """Whether a call is housekeeping that nobody needs to see, such as a file that a kit keeps for itself."""
  if a.error == "stopped" and a.end == a.at: return True  # it was refused in the step that made it, so it never began
  return a.kind == "ask" and bool(posture(a.words)) or a.kind == "talk" and "look" in a.words[1]
def hidden_(a):
  """What `hides` says of a call. Many kits have a say on each, so it is asked anew only when a call came or this one ended."""
  key = len(calls), a.end, len(brought["widget", "hides"])
  if a.known.get("hides", ("",))[0] != key: a.known["hides"] = key, show("hides", a)
  return a.known["hides"][1]

def told_state(agent, words=60):
  """How an agent stands by its own word, as pieces with one to press that ends it, or none."""
  for how, at in states(agent)[:1]:
    if how["state"] == "stuck": return [("cannot go on", "warn", f"goes {agent}")]  # why stands once at the input, for all of that cause
    who, why, n = how.get("who", "").lstrip("@"), short(how.get("why") or "", words), sum(a.agent == agent for a in going())
    return [(how["state"] + (f" until {clock(how['until'])}" if how.get("until") else ""), "bold"), (f", {n} still run{'s' * (n == 1)}" if n else "", "dim"), ("  ", ""), (how.get("does") or "go on", "accent", f"goes {agent}"), (f"  by {who}" if who and who != agent else "", "dim"), (f": {why}" if why else "", "dim")]
  return []
@click("goes")
def _(agent):
  for how, _ in states(agent)[:1]: send(command=how.get("wake") or "/resume", to=how.get("to") or agent)
@tip("goes")
def _(agent):
  for how, at in states(agent)[:1]:
    return [(f"{agent} is {how['state']} since {clock(at)}" + (f" until {clock(how['until'])}" if how.get("until") else ""), ""), (f": {how['why']}" if how.get("why") else "", "dim"), (f"   press or {how.get('wake')} ends it", "faint")]

NEEDS = "needs a person"  # how the error of a reply begins that no other try can bring
@once
def causes():
  """What stops agents until a person acts: each cause with the agents that it stops and how each one says it."""
  got = {}
  for a in asked_here():
    if (how := posture(a.words)) and how["state"] == "stuck": got.setdefault(how.get("why") or "", {})[a.agent] = how
  return got
@once
def replied():
  """When the last reply of each agent that is stopped began that did not end by that cause."""
  held_, got = {agent for those in causes().values() for agent in those}, {}
  for a in calls.values() if held_ else ():
    if a.agent in held_ and a.kind == "reply" and not str(a.error or "").startswith(NEEDS): got[a.agent] = max(got.get(a.agent, 0), a.at)
  return {agent: got.get(agent, 0) for agent in held_}
def heard_until(agent):
  """What was said to an agent after this time has no reply, since a cause stops it. With no cause it is without end."""
  return replied().get(agent, float("inf"))

@widget("stuck")
def stuck():
  """Each cause that stops agents, once: whom it stops, why, and one press that lets all of them try again."""
  if not (those := causes()): return None
  rows = []
  for why, on in [*those.items()][:3]:
    (said, *steps), one = re.split(r" (?=\d\. )", why), next(iter(on))
    rows += [text((one if len(on) == 1 else many(len(on), "agent"), "bold"), (" cannot go on", "bold"), ("   ", ""), (on[one].get("does") or "try again", "accent", f"tries {one}"), *[("   ", ""), ("change the model", "accent", "key f2")] * (view.agent in on), lead=icon("stuck"), cut=True),
      text((said, "dim"), lead="  ", most=30 if folds.get("stuck") else 3, on="causes"), *[text(*inline(does, "dim"), *[(way, "accent", f"puts {way}")] * bool(way), lead="  ") for does, way in [re.fullmatch(r"(.*?)((?<= )/\w+ .*)?", step).groups() for step in steps]]]
  return column(*rows, text((f"and {many(len(those) - 3, 'other cause')}", "dim"), lead="  ") if len(those) > 3 else None)
@click("causes")
def _(_): folds["stuck"] = not folds.get("stuck")
@tip("causes")
def _(_): return [("why they cannot go on", ""), ("   press " + ("folds it" if folds.get("stuck") else "shows all of it"), "faint")]
@click("puts")
def _(said):
  if draft.text: keeps(whole(draft.text))
  emit("fill", said)
@tip("puts")
def _(_): return [("click to put it into the message", "faint")]
@click("tries")
def _(agent):
  for on in causes().values():
    if agent in on:
      for name, how in on.items(): send(command=how.get("wake") or "/resume", to=how.get("to") or name)
@tip("tries")
def _(agent): return next(([(", ".join(on), ""), (" tries" if len(on) == 1 else " try", "dim"), (" again", "dim")] for on in causes().values() if agent in on), None)

# The program block: what an agent did, as the program that it wrote, with what came of each line under that line.

@still
def well():
  """The programs of each agent that ran with no fault, each as its number and its key."""
  got = {}
  for i in items:
    if i.sort == "program" and (i.call.end is not None and i.call.value or inner_of(i)) and i.call.name[5:].isdecimal() and not i.call.error and not fell(i.call): got.setdefault(i.call.agent, []).append((int(i.call.name[5:]), i.key))
  for those in got.values(): those.sort()
  return got

def healed(a):
  """The program that went on after this failed one, as its key with a word for it, or None. After a command that failed only one that ran another command does: words to a person repair nothing."""
  those = well().get(a.agent, [])
  if a.known.get("healed", ("",))[0] != len(those):
    ran = lambda name: {" ".join(bare(b.words[0]).split()[:2]) for b in programs.get((a.agent, name), []) if b.kind == "bash" and (name != a.name or fault_of(b))}
    broke, at = ran(a.name), bisect.bisect(those, (int(a.name.removeprefix("reply") or 0), "~"))
    later = [(key, ran(f"reply{n}")) for n, key in those[at:at + 30]]
    same, next_ = next((key for key, runs in later if runs & broke), ""), next((key for key, runs in later if runs or not broke), "")
    a.known["healed"] = len(those), (same or next_, "went on" if broke and not same else "retried") if next_ else None
  return a.known["healed"][1]

@functools.lru_cache(500)
def said_of(code):
  return {n: r.strip()[1:].strip() for n, r in enumerate(code.split("\n"), 1) if r.strip()[:1] == "#"}
def noted_(code, hot):
  """The words that an agent wrote over the lines that did something, in their order, which say best what its program is for."""
  notes, said = said_of(code), {}
  for n in sorted(hot):
    of = [notes[m] for m in range(n - 1, 0, -1) if all(k in notes for k in range(m, n))][::-1]
    if of: said[" ".join(of).rstrip(". ")] = 1
  return ", then ".join(one if not n or one[1:2].isupper() else one[:1].lower() + one[1:] for n, one in enumerate(said))

def version(a):
  """The whole name of the model that gave a reply, as its provider told it, or none."""
  return ((a.value[2] or {}).get("version") or "") if a.kind == "reply" and a.value and len(a.value) > 2 else ""

@still
def newest():
  """The program of each agent that stands open while its calls run: the last one, until the agent tells something after it."""
  got = {}
  for i in reversed(items):
    if i.place[0] == ENDLESS and i.sort == "program" and i.call.end is not None and i.call.agent not in got and (runs_ := [b.at for b in programs.get((i.call.agent, i.call.name), []) if b.end is None and not hidden_(b)]): got[i.call.agent] = i.key, max(runs_)
    elif i.place[0] != ENDLESS and (i.sort == "talk" and i.who[:1] != "@" and not between_(i) and not inner_of(i)): return {agent: key for agent, (key, at) in got.items() if at >= i.at}
  return {agent: key for agent, (key, _) in got.items()}

@widget("program")
def program(i):
  """A program of an agent. One that only says something shows what it says, and no block."""
  a = i.call
  if not a.value and str(a.error or "").startswith(NEEDS) and (states(a.agent) or agents.get(a.agent, {}).get("last") != a.name): return None  # the row at the input says it, or it is over
  if a.error == "stopped" and not a.value and (not stopper(a) or i.key in told_stop()): return None  # its agent cut it for newer words
  if a.error and not a.value: return column("", text((stopped_by(a) if a.error == "stopped" else f"{a.words[0]} did not answer: {plain(str(a.error))}", "bad" if a.error != "stopped" else "dim"), lead=icon("failed" if a.error != "stopped" else "stopped"), most=6, left=2))
  if a.end is None: return writes(a)
  if not a.value: return None  # a past came before the word whether it still runs, and that word comes next
  code, made = str(a.value[0]), sorted(programs.get((a.agent, a.name), []), key=lambda b: b.row)
  those = [b for b in made if not hidden_(b)]
  bad = fell(a)
  if not those and not bad and (made or only_waits(code)): return None
  plan = planned(a, code, those, bad)
  if not plan["of"] and not bad: return None
  if not those and not plan["rows"] and not bad and folds.get(i.key) != "whole" and not said_last(a, those, bad, False): return  # empty
  live_ = [b for b in those if b.end is None]
  mute = not (plan["rows"] or bad or said_last(a, those, bad, False))  # none of its lines did anything that a person can see
  mended = bad and healed(a)  # a later program went on, so nobody has to look at it
  rests = "short" if live_ and newest().get(a.agent) == i.key or bad and not mended else "shut"  # beside newer work it is one row
  how = folds.get(i.key) or rests
  if mute and how == "short": how = "whole"
  i.how = how
  ends = max([b.end or me.now for b in those] + [a.end])
  if live_: again(1 - me.now % 1)
  odd = [*dict.fromkeys(wrong for b in those if (wrong := fault_of(b)) and not re.search(rf"\bok ?= ?[(\[{{][^)\]}}]*\b{b.value[0]}\b", code))]  # it stands at the right, where no width cuts it. A code that the program names in ok= is none
  sign = icon("failed", "dim" if mended or not bad else "bad") if (bad or odd and not live_) and how == "shut" else icon("folded") if how == "shut" else icon("stopped") if those and those[-1].error == "stopped" else ("  ", "")
  who = [] if a.agent == view.agent else [(a.agent + "  ", "bold")]
  lasted = ends - min([b.at for b in those] + [a.end])  # a step runs while the reply is written, and no part is longer than the whole
  took = seconds(int(lasted) if live_ else lasted) if lasted >= 1 and not (how != "shut" and live_ and max(b.lasted for b in live_) >= lasted - 1) else ""  # the line that runs says the same
  told = [(one[0], "dim" if one[1] == "bad" and mended else one[1], *one[2:]) for one in summed(live_ if live_ and how == "shut" else those, bad, how == "shut")]
  if how == "shut" and told == [("Computed", "")] and (r_ := unsaid(a, those)): told = [("Printed ", ""), (short(next((r for r in reversed(r_) if re.search(r"\w", r)), r_[-1]).strip(), 90), "")]
  why = plain(str(bad[1])).strip() if bad and not mended and how == "shut" and not re.match(r"exit \d+: ", str(bad[1])) else ""
  if bad and how == "shut" and (b := culprit(those, bad)) and b.kind == "bash": told = [("Ran ", ""), (short(ran_as(b.words[0], True), 90), "")]
  if odd and how == "shut" and not bad and (at_ := next((b for b in those[::-1] if b.kind == "bash" and fault_of(b)), None)):
    rest_ = summed([b for b in those if b is not at_], None, True) if those[1:] else []
    told = [("Ran ", ""), (short(ran_as(at_.words[0], True), 60), ""), *([(", ", "dim"), (rest_[0][0][:1].lower() + rest_[0][0][1:], *rest_[0][1:]), *rest_[1:]] if rest_ else [])]
  if note := noted_(code, plan["hot"]): told = [(note, ""), *[("   ", "")] * bool(told), *[(told[0][0][:1].lower() + told[0][0][1:], "dim"), *told[1:]]]
  if live_: first_, gap_, more_ = told[0][0].partition(" "); told = [*shine(first_), (gap_ + more_, told[0][1]), *told[1:]]
  if how == "shut": told = [(s, "dim" if look_ == "" else look_, *on_) for s, look_, *on_ in told]
  gave = outcome(those) if how == "shut" and not bad and not live_ and not odd else ""
  ways = show("undoes", a.agent, [a.name]) if how == "shut" and i.key == last_wrote() else None
  right = [*[("  ", ""), *(ways or [])] * bool(ways), (f"  {gave}" if gave else f"  {', '.join(odd)}" if odd and how == "shut" else "", "warn" if odd or FAILS.search(gave) else "dim", *(f"came {i.key} {b.line}" for b in those[::-1] if odd and how == "shut" and fault_of(b))), *([(f"  {mended[1]}", "dim", f"leads {mended[0]} ")] if mended and how == "shut" else []), (f"  {took}" if took else "", "dim"), *stopping(f"halt {a.agent} {a.name}", "program" * asks_itself(a.agent)) * bool(live_), *[icon(" open")] * (how != "shut")]
  head = text(*who, *(trimmed(told, me.width - 2 * edge() - 6 - sum(len(one[0]) for one in [*who, *right])) if how == "shut" else told), lead=sign, right=right, cut=True, on=f"fold {i.key}")
  # its head keeps its row at each press, so a second one at the same place takes the first back
  if how == "shut": return column(None if i.key in stacked() else "", box(column(head, text((why, "bad"), lead="  ", cut=True, on=f"fold {i.key}")) if why else head, edge="none", pad=2))
  block = plate(column(head, show("whence", a) if folds.get(i.key) and not live_ else None, *coded(a, code, those, bad, plan["whole"] if how == "whole" else rolled(code.split("\n"), plan["hot"], plan["says"], {b.line for b in live_}), how == "whole", i.key), *said_last(a, those, bad, how == "whole")), soft=rests != "shut")
  return block if rests != "shut" or i.key in stacked() else column("", block)

BEFORE = re.compile(r"""\A(?:\s*(?:#[^\n]*(?=\n)|set -- *(?:#[^\n]*)?(?=\n)|set -\w+(?: \w+)?|cd [^\s;&|]+|(?:export\s+)?\w+=(?:"[^"]*"|'[^']*'|(?:\$(?!\()|[^\s;&|"'$(])*(?=[\s;&|]))(?:\s+\w+=(?:\$(?!\()|[^\s;&|"'$(])*(?=[\s;&|]))*)(?:\s*(?:&&|;|\n)|[ \t]+(?=[\w./~$])))+\s*""")
KEPT_IN = re.compile(r"""^\s*(?:export\s+)?\w+=["']?\$\(([^()]*)\)["']?\s*(?:;|&&|\n|$)\s*""")  # its words go into a name
@functools.lru_cache(2000)
def bare(run):
  """A command without what only prepares it: its folder, its options and the names that it sets."""
  left = re.sub(BEFORE, "", KEPT_IN.sub(lambda m: m[1] + "; " * (m.end() < len(m.string)), str(run)[:2000], count=1), count=1)
  return untemp(left if left.strip() else str(run))

def called(b):
  """An act as the shortest Python that says it."""
  quoted = lambda s: f'"{s}"' if '"' not in s else repr(s)
  match b.kind, b.words:
    case "bash", [run, *_]: return python(f"bash({quoted(short(bare(run), 300))})")
    case ("read" | "write" | "edit"), [path, *_]: return python(f"{b.kind}({quoted(homed(str(path)))})")
    case "ask", [to, _, said, *_]: return python(f"ask({quoted(short(said, 300))}, to={quoted(str(to))})")
  return label(b)

@lasting
def wrote(b):
  """What a command wrote: how many lines hold something, the last of them, how many there are, and the last ROWS as they stand."""
  flow = live.get((b.agent, b.name))
  rows = plain(b.value[1] if b.value else cut_off(b) or "stopped" if b.error == "stopped" and b.end else str(b.error) if b.error and b.error != "stopped" else flow.text if flow else "").rstrip().split("\n")
  full = [r for r in rows if r.strip()]
  return len(full), full[-1].strip() if full else "", len(rows), rows[-ROWS:]
ROWS = 400  # of one output, the most that the page shows

def waits_for(b):
  """What a command that has no place yet waits for, as a kit says it behind a colon."""
  return (show("queued", b) or "").partition(": ")[2] if b.kind == "bash" and b.end is None else ""

def came_of(b):
  """What came of an act, in a few words for the end of its row."""
  few = lambda s, look="faint": [("  " + short(s, max(8, min(me.width // 2 - 16 if b.kind == "ask" else me.width // 3, me.width // 2 - edge() - 12))), look)] if s else []  # the end of a row has half of it at most, and the time beside these words needs its place
  if b.error: return few(stopped_by(b), "dim") if b.error == "stopped" else few(plain(str(b.error)), "dim" if b.kind == "ask" and str(b.words[0])[:1] == "@" else "bad")  # a question that nobody answered in time is no failure
  if b.kind == "ask" and b.end is None:
    to = str(b.words[0]).lstrip("@")
    if to not in agents: return few("waiting for you" if to in ("people", me.who) else "waiting for an answer", "warn")
    if still := told_state(to): return few(still[0][0], "warn")  # what it began runs on, and nobody reads what comes of it
    return few("".join(s for s, _ in pieces(doing(to)[0])).removeprefix("running ")) if any(a.agent == to for a in going()) else few("starting") if stands(to)[3] == [("starting", "dim")] else []
  if b.kind == "bash":
    count, last, *_ = wrote(b)
    if why := waits_for(b): return few(f"waits: {why}", "dim")
    if wrong := fault_of(b): return few(wrong, "warn")
    if b.value and b.value[0] == 1 and not count and re.search(r"grep|\brg\b", str(b.words[0])): return few("found nothing")
    says = "" if re.fullmatch(r"[\d.]+ ?m?s|True|False|None" + r"|[\d.,]+" * (b.end is None), last) else last  # it says nothing alone
    return [[*one] for one in few(says if says and len(says) <= 48 else many(count, "line") if says or count > 1 else "")]  # as printed
  if b.end is None or b.kind == "talk": return []
  if b.kind == "write":
    signs = [r[0] for r in changes(b)]
    return [(f"  +{signs.count('+')}" if "+" in signs else "", "good"), (f" −{signs.count('-')}" if "-" in signs else "", "bad")]
  if b.kind == "read": return few(many(str(b.value).count("\n"), "line"))
  return few(told_value(b.value, 160)) + (show("heard", b) or []) if b.value is not None else []

WAITS = re.compile(r"\s*(\w+ = )?await (\w*|asyncio\.\w*(\([^()]*)?)")
@functools.lru_cache(500)
def only_waits(code):
  """Whether a program does nothing but wait for what runs already, and look at what came of it."""
  waits_ = lambda e: isinstance(e, ast.Await) and (isinstance(e.value, ast.Name) or isinstance(e.value, ast.Call) and isinstance(e.value.func, ast.Attribute) and isinstance(e.value.func.value, ast.Name) and e.value.func.value.id == "asyncio" and not any(isinstance(s, ast.Call) for x in e.value.args for s in ast.walk(x)))
  looks_ = lambda e: isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id == "print" and not any(isinstance(s, ast.Await) and not waits_(s) or isinstance(s, ast.Call) and isinstance(s.func, ast.Name) for x in e.args for s in ast.walk(x))
  try: body = [s.value if isinstance(s, (ast.Expr, ast.Assign)) else s for s in ast.parse(code).body]
  except SyntaxError: return False
  return any(isinstance(s, ast.Await) for e in body for s in ast.walk(e)) and all(waits_(e) or looks_(e) for e in body)

def may_wait(code):
  """Whether a program that is still written has only waited so far."""
  done, _, last = code.rpartition("\n")
  return only_waits(code) or (not done.strip() or only_waits(done)) and bool(WAITS.fullmatch(last)) or only_waits(done) and "print(".startswith(last[:6])

@functools.lru_cache(4)
def written(code):
  """The lines of a program that is still written, each in its colors, also inside of a text that is still open."""
  return by_line(python.__wrapped__(code)) if len(code) < 20_000 else [python(r) for r in code.split("\n")]

def writes(a):
  """A program while its agent writes it: that the agent thinks, then its lines as they come, or the answer itself when it says one."""
  again(1 - me.now % 1)
  flow = live.get((a.agent, a.name))
  who = [] if a.agent == view.agent else [(a.agent + " ", "bold")]
  code, told = flow.text if flow else "", getattr(a, "told", [])
  for _ in told:  # what it said stands in the talk by now
    if m := SAID.match(code): code = code[m.end():]
  if told and not code.strip() and me.now - told[-1] < 2 * SOON: again(2 * SOON); return None  # its last words often end it
  said = saying(code) if flow else None
  if not flow or said == "" or re.fullmatch(r"\s*(await )?\w*\(?\s*", code) or may_wait(code):  # one word says nothing yet
    why = ("Waiting for an answer" if not who else "waits for an answer") if flow and flow.waits and out_of(a) else flow.waits if flow and flow.waits else ""
    quiet = not why or "think" in why.lower()
    return column("", text(*who, *(shine("Thinking" if not who else "thinking") if quiet else [(short(why), "warn")]), lead="  ", right=[(seconds(int(a.lasted)), "dim"), *stopping(f"halt {a.agent}")] if a.lasted >= 1 else None, left=2, inset=2, most=3))
  if said: return writes_on(a.agent, said)
  before, (first_, says_) = flow.text[:len(flow.text) - len(code)].count("\n"), says_now(code)
  rows = [(n, r) for n, r in enumerate(first_.rstrip().split("\n"), before + 1) if n - before not in spoken_rows(first_)]
  lo = len(rows) - ROLLS + 1 if len(rows) > ROLLS else 0
  made = plate(column(text(*who, *shine("Writing code" if not who else "writing code"), lead="  ", right=[(seconds(int(a.lasted)), "dim"), *stopping(f"halt {a.agent}")], cut=True), *[text((f"… {many(rows[lo][0] - 1, 'line')}", "faint"), lead=("     ", "aside"))] * bool(lo), *[text(*written(first_)[n - before - 1], lead=(f"{n:>3}  ", "faint aside"), cut=True, role="code") for n, _ in rows[lo:]]))
  return column(made, writes_on(a.agent, says_)) if says_ else made

SAYS = re.compile(r"(?:(?:await )?(?:say|answer)\((?:text=|value=)?|(?:text|said|reply|words|message|answer_text) = (?=[rf]?(?:\"\"\"|\'\'\')))[rf]?(\"\"\"|\'\'\'|\"|\')")
SAID = re.compile(r"\s*(?:await )?(?:say|answer)\((?:text=|value=)?[rf]?(\"\"\"|\'\'\'|\"(?!\"\")|\'(?!\'\'))(?:\\.|(?!\1)[^\\])*\1[^\n]*(?:\n|\Z)", re.S)  # a whole statement that speaks
SPEAKS = re.compile(r"(?m)^(?:await )?(?:say|answer)\((?:text=|value=)?[rf]?[\"\']")
@functools.lru_cache(20)
def whole_code(code):
  """Whether these lines are a program by themselves, so what follows them is no part of a text in them."""
  try: ast.parse(code)
  except (SyntaxError, ValueError): return False
  return True

def says_now(code):
  """A program that is still written as (its lines before the words that it says at its end, these words): he reads them as a message."""
  at = [m.start() for m in SPEAKS.finditer(code)]
  if not at or SAID.match(code, at[-1]) or not whole_code(code[:at[-1]]): return code, ""
  return code[:at[-1]], saying(code[at[-1]:]) or ""

@functools.lru_cache(20)
def spoken_rows(code):
  """The lines of words that a program has said, but for the first line of each: the talk has them."""
  got = set()
  for m in SPEAKS.finditer(code):
    if (all_ := SAID.match(code, m.start())) and whole_code(code[:m.start()]):
      top = code.count("\n", 0, m.start()) + 1
      got |= {*range(top + 1, top + all_[0].rstrip("\n").count("\n") + 1)}
  return got

def saying(code):
  """The answer that a program gives while it is still written, or None when it does something else first."""
  if not (m := SAYS.match(code.lstrip())): return None
  rest = code.lstrip()[m.end():]
  end = re.search(r"(?<!\\)" + re.escape(m[1]), rest)
  said = re.sub(r"\\(.)", lambda e: {"n": "\n", "t": "  "}.get(e[1], e[1]), rest[:end.start()] if end else rest.removesuffix("\\"))
  return said if end else re.sub(r"\S+$", "", said)  # a word shows once it is whole, since the whole may not fit where a part does

@lasting
def fell(a):
  """The fault that ended a program as (line, what it said), or None."""
  if not (m := re.search(r'^(Traceback \(most recent call last\):\n)?  File "[\w.-]+", line \d+', a.printed, re.M)): return None
  at = re.findall(rf'File "{a.name}", line (\d+)', a.printed[m.start():])
  line = int(at[-1]) if at else next((b.line for b in sorted(programs.get((a.agent, a.name), []), key=lambda b: -(b.end or 0)) if b.line and (b.error or b.kind == "bash" and b.value and b.value[0])), 0)  # what a call raised names no line of its own
  said = [r for r in a.printed.strip().split("\n") if r.strip() and not re.fullmatch(r"\[it waited .*\]|.{1,400} is bound all the same(: \d+ of|, to what it wrote).*", r.strip())]  # that a command waited for its turn is no reason, and what the model may do next is no fault
  why = re.sub(r"[.:] It wrote:$", "", said[-1] if said else "").removeprefix("furb.Refused: ")
  return None if why.startswith("the same statements came five times") else (line, why)  # the empty end of a reply was cut: all is done

plans = {}
def planned(a, code, those, bad):
  """Which lines of a program say what it did: those that made a call or failed, each with the words that its agent wrote over it."""
  key, hot = (a.agent, a.name), {b.line for b in those if b.line} | ({bad[0]} if bad and bad[0] else set())
  if key in plans and plans[key]["hot"] == hot: return plans[key]
  rows, says = code.split("\n"), set()
  try: tree = ast.parse(code)
  except SyntaxError: tree = None
  for s in tree.body if tree else ():
    call = s.value.value if isinstance(s, ast.Expr) and isinstance(s.value, ast.Await) else getattr(s, "value", None)
    if isinstance(call, ast.Call) and getattr(call.func, "id", "") in ("say", "answer"): says |= {*range(s.lineno, s.end_lineno + 1)} - hot
  whole = [n for n in range(1, len(rows) + 1)]
  notes = set()
  for n in hot:
    while 1 < n <= len(rows) + 1 and rows[n - 2].lstrip()[:1] == "#": n -= 1; notes.add(n)
  code_ = [n for n in whole if n not in says and rows[n - 1].strip()]
  plans[key] = dict(hot=hot, says=says, rows=[n for n in whole if n in hot | notes and n <= len(rows)], whole=whole, of=len(code_))
  plans[key]["shown"] = len(plans[key]["rows"])
  return plans[key]

ROLLS = 7  # the rows of a longer program while it works, with the signs that more stands above and below

@functools.lru_cache(200)
@widget("inked")
def inked(code): return by_line(python(code))

@functools.lru_cache(200)
def strings(code):
  """The lines that only go on with a string, each with the line that it began on."""
  try: tree = ast.parse(code)
  except SyntaxError: return {}
  return {n: s.lineno for s in ast.walk(tree) if isinstance(s, (ast.Constant, ast.JoinedStr)) and getattr(s, "end_lineno", 0) > s.lineno for n in range(s.lineno + 1, s.end_lineno + 1)}

@functools.lru_cache(200)
def verbs(code):
  """Each verb that a program calls, with its line. What a string holds is no call: `log.write(` in one took the change of a later line."""
  try: tree = ast.parse(code)
  except SyntaxError: return [(m[1], code.count("\n", 0, m.start()) + 1) for m in re.finditer(r"\b(\w+)\(", code)]
  return sorted(((s.func.id, s.lineno) for s in ast.walk(tree) if type(s) is ast.Call and type(s.func) is ast.Name), key=lambda one: one[1])

def rolled(rows, hot, says, runs_):
  """The lines of a program that show while it works: all of a short one, else those around what runs or last did something."""
  inside = strings("\n".join(rows))
  seen_ = [n for n in range(1, len(rows) + 1) if n not in says and n not in inside and rows[n - 1].strip()]
  if len(seen_) <= ROLLS: return seen_
  at = [n for n in seen_ if n in (runs_ or hot)][-4:] or seen_[-1:]
  last = next(k for k, n in enumerate(seen_) if n == at[-1])
  # the signs for what is above and below take a row each, and the line that runs is the last but one
  near = seen_[:ROLLS - 1] if last < ROLLS - 2 else seen_[1 - ROLLS:] if last >= len(seen_) - 2 else seen_[last + 3 - ROLLS:last + 1]
  near = {*near, *(at if runs_ else [])}
  alone = {n for k, n in enumerate(seen_) if (not k or seen_[k - 1] in near) and (k == len(seen_) - 1 or seen_[k + 1] in near)}  # a sign for one line takes the row that this line needs
  return sorted(near | alone)

def coded(a, code, those, bad, shown, whole, key):
  """The lines of a program, each with what came of its call at its right, and below it what that writes while it runs."""
  rows, made, tail, before_, never = code.split("\n"), [], [], 0, never_ran(a, code)
  wide = max(3, len(str(len(rows))))
  last_ = shown[0] if shown else 1
  for b in sorted(those, key=lambda b: b.row):  # what names no line stands where its words do, or its verb with no call, or at the program
    if not b.line:
      word_, has_ = str(b.words[0] if b.words else "").split("\n")[0][:60], [n for name, n in verbs(code) if name == b.kind]
      long_ = len(word_) > 3
      b.line = next((n for n in has_ if long_ and word_ in rows[n - 1]), 0) or next((n for n in has_ if not any(c.line == n and c is not b for c in those)), 0) or next((n for n in range(1, len(rows) + 1) if long_ and word_ in rows[n - 1]), 0) or last_
    last_ = b.line
  inside, colored, longs = strings(code), inked(plain(code)), {}
  for n, began in inside.items(): longs[began] = longs.get(began, 0) + 1
  busy_ = [b for b in those if b.end is None]
  if a.end is not None and any(b.lasted >= 10 for b in busy_): never = min(never, last_of(code, max(b.line for b in those)))
  gap = lambda n, then="": text((f"… {many(n, 'line')}", "faint"), (f"   then  {then}" if then else "", "faint"), lead=(" " * (wide + 2), "aside"), cut=True, on=f"whole {key}")
  for n in shown:
    if (gone_ := sum(bool(rows[k - 1].strip()) and k not in inside for k in range(before_ + 1, n))) and not whole: (gone_ > 1 or len(shown) > ROLLS - 3) and made.append(gap(gone_))
    before_, at = n, f"{a.agent} {a.name} {n}"
    here = [b for b in those if b.line == n]
    open_ = stands_open(at, here, key)
    runs_, fails = [b for b in here if b.end is None], bad and bad[0] == n
    lasted = max([b.lasted for b in here], default=0)
    for b in runs_: lit_at.setdefault((b.agent, b.name), me.now)
    lit_ = bool(runs_) or any(me.now - lit_at.get((b.agent, b.name), 0) < 0.3 for b in here)  # what ends a moment after it showed keeps its ground that long, or the line flashes
    if lit_ and not runs_: again(0.3)
    sign_ = sign(max(runs_, key=on_him)) if runs_ else (icon("failed")[0], "bad aside") if fails else (str(n), "faint aside")  # one sign
    lead = [(f"{sign_[0].strip():>{wide}}  ", sign_[1], *[f"whole {key}"] * (bool(runs_) and not whole))]
    got = came_of(here[0]) if len(here) == 1 and not (runs_ and here[0].kind == "bash") else overdue(here[0]) if len(here) == 1 else (overdue(runs_[0]) if len(runs_) == 1 and runs_[0].kind == "bash" else [(f"  {len(runs_)} running", "dim")] * (len(runs_) > 1)) if runs_ and len(here) > 1 else came_of(here[-1]) if here and not runs_ else []
    took = (seconds(int(lasted) if runs_ else lasted)) if lasted >= 1 else ""
    beside_ = open_ and len(here) == 1 and here[0].kind == "write" and not here[0].error
    if beside_: got = []  # the change below it says how much
    beside_ = beside_ and not folds.get(at)  # and what: its text would stand there twice
    long_ = [(f"  … +{longs[n]}", "faint", f"whole {key}")] if n in longs and not whole else []
    made.append(text(*([[rows[n - 1], "faint"]] if n > never else (not runs_ and show("named", colored[n - 1], a, n) or colored[n - 1]) if n <= len(colored) else [[rows[n - 1], ""]]), *long_, lead=lead, right=[*got, (f" {took:>{8 if me.width >= 90 else 6}}", "accent aside" if runs_ else "faint aside")] if here else None, cut=not open_ or beside_, role="code", fill="live" if lit_ else "", on=f"line {at}" if here or len(rows[n - 1]) + sum(len(p[0]) for p in long_) > (me.width - 2 * edge() - 6 - wide) // (1 if rows[n - 1].isascii() else 2) else ""))  # a line that stands whole has nothing to open
    under = [box(x, edge="none", left=wide + 2) for x in (came(here, rows[n - 1], True, key) if open_ else [] if runs_ else below_(here, at) or (folds.get(key) or fails) and ends_with(here, at) or ())]
    if runs_ and not open_: tail += [["b", {"before": [[f"{'':>{wide}}└ " if not k else " " * (wide + 2), "faint aside"]]}, *nodes([x])] for k, x in enumerate(below_(here, at, f"  output of line {n}" if tail or any(map(str.strip, rows[n:])) else ""))]  # what comes and goes while it runs stands at the foot, so no line of the program moves, and says whose it is once other lines stand between
    else: made += under
    made += [box(x, edge="none", left=wide + 2) for x in show("under", a, n) or []]
    if fails and not any(b.error for b in here) and not (under and here[0].kind == "bash" and here[0].value and str(bad[1]).strip() in plain(str(here[0].value[1]))): made.append(text((bad[1], "bad"), lead=(" " * (wide + 2), "aside"), most=6))
  rest = sum(bool(r.strip()) and k not in inside for k, r in enumerate(rows[before_:], before_ + 1))
  if rest and not whole and (rest > 1 or len(shown) > ROLLS - 3): made.append(gap(rest, busy_ and next(r.strip() for k, r in enumerate(rows[before_:], before_ + 1) if r.strip() and k not in inside)))  # one line is not told of: its head opens all
  if bad and bad[0] not in shown: made.append(text((bad[1], "bad"), lead=icon("failed"), most=6))
  return made + tail

@functools.lru_cache(200)
def last_of(code, line):
  """The last line of the statement that works, since those below it come next. A call within a def says nothing of it."""
  try: s = next((s for s in ast.parse(code).body if line <= s.end_lineno), None)
  except SyntaxError: s = None
  return s.end_lineno if s and not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)) else len(code)
@lasting
def never_ran(a, code):
  """The last line that ran: of the statement at which a program failed, or waited as a stop came. A line in a def has none."""
  at, made = re.findall(rf'File "{a.name}", line (\d+), in <module>', a.printed), programs.get((a.agent, a.name), [])
  bad, last, defs = fell(a), max(made, key=lambda b: b.row).line if made else 0, (ast.FunctionDef, ast.AsyncFunctionDef)
  halted = not bad and re.search(r"^stopped|\A\Z", a.printed, re.M) and any(b.error == "stopped" and b.line == last for b in made)
  line = int(at[-1]) if at else bad[0] if bad else last if halted else 0
  try: body = ast.parse(code).body if line else []
  except SyntaxError: body = []
  if halted: body = [s for s in body if "Await(" in ast.dump(s) and not isinstance(s, defs)]
  s = next((s for s in body if line <= s.end_lineno), None)
  return s.end_lineno if s and (halted or s.lineno <= line) and not isinstance(s, defs) else len(code)

def stands_open(which, here, key):
  """Whether what came of a line stands under it: a change does once a person opens its program, and all else at a press."""
  return folds.get(which, bool(folds.get(key)) and any(b.kind == "write" and b.end is not None and not b.error for b in here))

@functools.lru_cache(8)
def around(said, sought):
  """The rows around the first place of what he seeks in what a command wrote."""
  rows = [r for r in plain(said).split("\n") if r.strip()] if sought in said.lower() else []
  return next((rows[max(0, n - 1):n + 2] for n, r in enumerate(rows) if sought in r.lower()), [])

def in_inks(a, rows):
  """Rows of what a command wrote, in the inks that a kit gives them."""
  return show("tinted", a, rows) or [["\n".join(rows), "dim"]]

def ends_with(here, at):
  """The last rows of a command that ended, under its line in a program that he opened. One row alone stands at the right of its line."""
  if len(here) != 1 or here[0].kind != "bash" or here[0].end is None: return []
  count, _, _, rows = wrote(here[0])
  if now.seek and here[0].value: rows = around(str(here[0].value[1]), now.seek.lower()) or rows
  return [text(*in_inks(here[0], [row_]), cut=True, role="code", on=f"line {at}") for row_ in [r for r in rows if r.strip()][-3:]] if count > 1 else []

def overdue(a):
  """What a command that runs long says: how long the same one took before, else half of its limit, and how long this one may take."""
  if a.lasted < 20: return []
  if "took" not in a.known: a.known["took"] = max(((b.end, b.lasted) for b in calls.values() if b.kind == "bash" and b.end is not None and not b.error and b.words[:1] == a.words[:1]), default=(0, 0))[1]
  took, most = a.known["took"], next((x for x in a.words[2:3] if isinstance(x, (int, float))), 600)
  if a.lasted < (1.5 * took or most / 2): return []
  before, limit = took and f"usually {seconds(took)}", f"may take {seconds(int(most)).removesuffix(' 00s')}"
  return [("  (" + (f"{before}, {limit}" if before and me.width >= 90 else before or limit) + ")", "dim")]  # apart from its own time

lit_at = {}  # a command to when its line first showed that it runs
began_out = {}  # a command to when its first output came
def waiting(b, on, **o):  # what he needs to know goes before what it is
  return (why := waits_for(b)) and text((f"waits: {why}", "dim"), right=[(f"  {tool(str(b.words[0]))}", "faint")], cut=True, on=on, **o)
def below_(here, at, whose=""):
  """What stands under a line that nobody opened: what a running command writes, several calls that run or failed, and what a kit draws."""
  if len(here) == 1:
    b, (count, _, _, rows) = here[0], wrote(here[0]) if here[0].kind == "bash" and here[0].end is None else (0, "", 0, [])
    if b.kind == "ask" and b.end is None and str(b.words[0])[:1] == "@": return []  # its card stands at the input
    if row_ := waiting(b, f"line {at}"): return [row_]
    if count and (wait := began_out.setdefault((b.agent, b.name), me.now) + 0.12 - me.now) > 0: again(wait); return []  # or the page jumps
    look = "call " + b.kind if has("call " + b.kind) else "call"
    if any(kit != "furb" and not wraps for kit, *_, wraps in brought["widget", look]): return [x for x in [show(look, b, True, False)] if x]
    return [text(*in_inks(b, [r_]), cut=True, role="code", on=f"line {at}", right=(whose, "faint aside") if whose and not k else None) for k, r_ in enumerate([r for r in rows if r.strip()][-3:])] if count else []
  those = [b for b in here if b.end is None] + [b for b in here if b.error and b.error != "stopped"]
  made = [waiting(b, f"line {at} {b.name}", lead=sign(b)) or text(*called(b), lead=sign(b) if len(those) > 1 or b.end is not None else "", right=came_of(b) + [(f"{(after(b) or [''])[0]:>9}", "faint")] * (len(those) > 1), cut=True, role="code", on=f"line {at} {b.name}") for b in those[-5:]]
  return [text((f"… {len(those) - 5} more", "faint"))] * (len(those) > 5) + made

def came(here, line, whole, key):
  """What came of the calls of one line. Those of a kind share a row or take one each, named where the line does not name it."""
  reads = [b for b in here if b.kind == "read" and not b.error]
  rest = [b for b in here if b not in reads]
  made = []
  if reads:
    each = [p for b in reads for p in (("  ", ""), (untemp(b.words[0]), "dim"), (f" {many(str(b.value).count(chr(10)), 'line')}" if b.end is not None else "", "faint"))][1:]
    made.append(text(*each, lead=icon("came"), cut=not whole))
  most = len(rest) if whole or len(rest) <= 8 else 6
  for b in rest[:most]:
    named = len(rest) == 1 or b.kind != "bash" and str(b.words[0] if b.words else "") in line
    made.append(show("call " + b.kind if has("call " + b.kind) else "call", b, named, whole))
    if b.kind == "bash" and not named and folds.get(f"{b.agent} {b.name}") and wrote(b)[0] > 1: made.append(box(ran(b, True, True), edge="none", left=2))
  if most < len(rest): made.append(text((f"… {len(rest) - most} more", "faint"), lead="  ", on=f"whole {key}"))
  return [m for m in made if m]

def told_value(v, most=200):
  """A value in words, as a person reads it."""
  if isinstance(v, str): return short(v, most)
  if isinstance(v, bool): return "yes" if v else "no"
  if isinstance(v, dict): return short("  ".join(f"{k}: {told_value(x, 80)}" for k, x in v.items()), most)
  if isinstance(v, list): return short(f"{many(len(v), 'item')}" + (f"   {told_value(v[0], most)}" if v else ""), most)
  return short(json.dumps(v, ensure_ascii=False), most)

@lasting
def unsaid(a, those):
  """The lines that a program printed and that no call of it shows."""
  said = plain(a.printed[-MUCH:].split("Traceback (most recent call last)")[0]).strip("\n")
  said = re.sub(r"(?m)^(\$ .*|[~\w./-]+), (?:\d+ of )?\d+ lines(\. .*|, since you printed none.*)?$\n?|^@\d+$\n?", "", said)  # its head
  shown = "\n".join(plain(str(b.value[1] if b.kind == "bash" else b.value)[:MUCH * 8]) + " " + " ".join(str(w)[:MUCH] for w in b.words) for b in those if b.value) if said else ""
  whole, part, words_ = {r.strip() for r in shown.split("\n")}, shown[:MUCH * 4], {*shown.split()}
  rows = [r for r in said.split("\n") if r.strip() and r.strip() not in whole]
  # Only the last ones show, so these are sought in the lines of the calls, first by their words: a long text in a long one takes 100 ms.
  last = [r for r in rows[-99:] if not words_.issuperset(r.split()[1:-1]) or r.strip() not in part]
  if last:
    said_, known = re.findall(r"\w+", " ".join(last)), {*re.findall(r"\w+", " ".join(words_))}
    if len(said_) > 5 and sum(w in known for w in said_) > 0.7 * len(said_): last = []  # it is what a call above gave, in another form
  return rows[:-99] + last if last else []
MUCH = 40000  # letters: what a model reads of one text at most

def said_last(a, those, bad, whole):
  """What a program printed, when no call of it shows the same."""
  if "print(" not in str(a.value[0]) and not whole: return []
  rows = unsaid(a, those)
  if not rows or bad and not whole and len(rows) < 2: return []
  if len(rows) > 4 and not whole: return [text((f"… {len(rows) - 3} lines above", "faint"), lead=["  ", icon("gave"), " "], cut=True), *(text([r, "dim"], lead=("     ", "aside"), role="code", cut=True) for r in rows[-3:])]
  return [text(["\n".join(rows), "dim"], lead=["  ", icon("gave"), " "], role="code", most=60 if whole else 4, tail=True)]

NAMES = {"bash": ("Ran", "command"), "read": ("read", "file"), "files": ("looked for", "file"), "ask": ("asked", "question"), "first_programs": ("shaped", "past")}
NOW = {"ran": "running", "read": "reading", "looked for": "looking for", "asked": "asking", "shaped": "preparing", "changed": "changing", "called": "calling", "talked to": "talking to", "started": "starting", "ended": "ending", "looked at": "looking at"}
@functools.lru_cache(2000)
def tool(run):
  """What a command is, in one or two words: its program, and the part of it that says what it does."""
  left, those = programs_in(run)
  all_ = [left[at:end] for one in those for at, end in one] or [left]
  run_ = next((part for part in all_ if WRITES.search(part)), all_[0]) if LOOKS.match(all_[0]) else all_[0]  # a file made counts more
  if SCRIPTED.match(run_): return "a script"
  words_ = [w for w in re.split(r"\d?[<>]+&?\s*[^\s;|&]+|\s+|[;|&]+", OPTIONS.sub("", run_)[:300]) if not re.match(r"-|\w+=|[(){}]*$", w)]
  while len(words_) > 1 and re.fullmatch(r"python[\d.]*|uv|run|sh|bash", words_[0].rpartition("/")[2]): words_.pop(0)
  first = (words_ or [""])[0].strip("\"'(),:").rpartition("/")[2]
  if first[:1] == "$" and (given_ := re.search(rf"(?:^|[\s;&]){re.escape(first.strip('${}'))}=[\"']?([^\s;\"'&]+)", str(run))): first = given_[1].rpartition("/")[2]  # a name of the command itself stands for its program
  if not first or first[:1] == "$" or re.fullmatch(r"python[\d.]*|uv|sh|bash|zsh|node|import|from", first): return "a script"
  return f"{first} {words_[1]}" if len(words_) > 1 and first in ("git", "gh", "cargo", "npm", "pnpm", "yarn", "bun", "make", "docker", "kubectl", "brew", "go", "furb") and re.fullmatch(r"[a-z][\w:-]*", words_[1]) else first
@functools.lru_cache(2000)
def programs_in(run):
  """A command, and where in it each program stands, by statement. Those that only prepare or tell count when nothing else is there."""
  left, made, end = re.sub(r"(?m)^\s*#.*$", "", GIVEN.sub("", bare(run))), [], 0
  for m in PARTS.finditer(left):
    if not made or not re.search(r"&&|\|\|", left[end:m.start()]): made.append([])
    end, at = m.end(), AROUND.match(left, m.start(), m.end()).end()
    if (name := re.match(r"[^\s;]*", left[at:end])[0].rpartition("/")[2]) and "=" not in name and name not in SHELL: made[-1].append((at, end, name in PREPARES))
  loud = any(not quiet for one in made for *_, quiet in one)
  return left, [those for one in made if (those := [(at, end) for at, end, quiet in one if not (loud and quiet)])]
PARTS = re.compile(r"""(?:\$\((?:[^()]|\([^()]*\))*\)|[^;&|\n"']|"(?:\\.|[^"\\])*"|'[^']*'|(?<!&)&(?!&)|(?<!\|)\|(?!\|))+""")
LOOKS = re.compile(r"\s*(?:wc|cat|ls|head|tail|stat|file|du)\b")
WRITES = re.compile(r"""(?<![\d&>=-])>>?\s*(?!/dev/)["']?[\w./~$]""")
AROUND = re.compile(r"""\s*(?:(?:do|then|else|if|elif|while|until|!|env|exec|command|nohup|bash -o pipefail|[^\s()'"$]+\)|(?:/usr/bin/)?time(?:\s+-\w+)*|nice(?:\s+-n)?(?:\s+-?\d+)?|timeout(?:\s+-\S+(?:\s+[A-Z]+)?)*\s+[\d.]+[smh]?|\w+=(?:"[^"]*"|'[^']*'|\$\((?:[^()]|\([^()]*\))*\)|\$|[^\s;|&"'$()])*)\s+|(?:\w+\(\))?\s*[({]\s*)*""")
SHELL = set("cd for in do done then else fi if until while case esac exit set export true : [ ) } break continue wait return read".split())
TELLS = re.compile(r"(?:wc|cat|ls|head|tail|grep|sed|awk|sort|echo|printf|date|uptime|rm)\b")
SCRIPTED = re.compile(r"\s*(?:(?:uv|run|exec|nice|env|time|-\S+|\d+)\s+)*(?:\S*/)?(?:python[\d.]*|node|ruby|perl|sh|bash|zsh)(?:\s+-\w+)*?\s+(?:-|-\w*[ce])(?=\s|$)")
GIVEN = re.compile(r"(?s)<<-?\s*(['\"]?)(\w+)\1.*?(?:\n\s*\2[ \t]*(?=\n|$)|\Z)")
OPTIONS = re.compile(r"\s(?:-p|--python|--with|--with-requirements|--from|--group|--extra|--env-file|--directory)[ =]\S+")
def ran_as(run, failed=False):
  """A command as a person names it, from its program on. Of one that failed, the last statement that is no look at what came."""
  if tool(run) == "a script": return "a script"
  left, those = programs_in(run)
  if not those: return bare(run)
  one = next((one for one in reversed(those) if not TELLS.match(left, one[0][0])), None) if failed else None
  said = re.split(r"[\s;]+(?:then|do|done|fi|else)\b", left[(one or those[0])[0][0]:(one or those[-1])[-1][1]])[0]
  return re.sub(r"^\s*(?:(?:uv run|python[\d.]*)(?:\s+-\S+)*\s+)+(?=[\w./~$])", "", OPTIONS.sub("", said) if re.match(r"uv|python", said) else said).strip() or bare(run)
SEEKS = re.compile(r"\s*(?:grep|egrep|fgrep|rg|pgrep|git grep|git diff|git merge-base|diff|cmp|test|\[|which|command -v)\b|\s*\[")
ENDS_AS = {124: "ran out of time", 126: "may not be run", 127: "no such command", 130: "interrupted", 137: "killed", 139: "crashed", 143: "ended from outside"}
def mended(a, acts):
  """Whether the command at which a program failed ran well later in that row: the same words, or the same script."""
  if not (bad := culprit(programs.get((a.agent, a.name), []), fell(a))) or bad.kind != "bash": return False
  run, name = str(bad.words[0]), tool(str(bad.words[0]))
  return any(b.kind == "bash" and b.at > bad.at and b.value and b.value[0] == 0 and (str(b.words[0]) == run or "." in name and tool(str(b.words[0])) == name) for b in acts)

def fault_of(b):
  """What was wrong with the end of a command, in words, or nothing: a search that found nothing and a pipe that closed early are none."""
  code = b.value[0] if b.kind == "bash" and b.value else 0
  run = re.sub(r"""\\(.|\n)|'[^']*'|"(\\.|[^"\\])*\"""", "x", str(b.words[0])).strip() if code == 1 else ""  # a quoted bar parts nothing
  if not code or code == 141 or run and any(map(SEEKS.match, re.split(r"\|\||&&|[;\n]", run)[-1].split("|"))): return ""
  return ENDS_AS.get(code, f"exit {code}")
def file_as(path):
  """A file as a piece of a row: one that an agent wrote for itself is told by its name alone, and only one of his has weight."""
  return (clip_front(untemp(str(path)), max(me.width // 2 - 6, 24)), "") if TEMPS.match(str(path)) else (near_end(path), "bold")
def near_end(path): return clip_front(homed(str(path)), max(me.width // 2 - 6, 24))
def about_what(name):
  """What a message is about, by the words of that command and not by its name in the log."""
  if (said := show("titled", name)) is None: said = next((said for (_, id), said in orders.items() if id == name), "") or next(("".join(s for s, *_ in pieces(label(a))) for (_, id), a in calls.items() if id == name), "") or name
  return short(said, 40)
PREPARES = set("mkdir echo cat ls touch sleep pwd printf rm cp test uptime date df sysctl basename dirname mktemp ln mv chmod".split())
def culprit(those, bad):
  """The act at which a program failed, if one of its line did."""
  here = [b for b in those if b.line == bad[0] and (b.error or b.kind == "bash" and b.value and b.value[0])]
  return here[-1] if here else None

OUTCOME = re.compile(r"(?i)(?=[a-z0-9])(?![\w.~-]*/)(?=[^{}<>=]*$).*(?:\b\d[\d,.]* [a-z]{3,}|\b(?:ok|done|pass(?:ed|es)?|holds?|failed|clean|up to date|nothing|none|success\w*|finished|landed|no [a-z]{3,})\b)")
def outcome(those):
  """What the last command of a program printed last, when that is short enough to say something at the end of its row."""
  last = next((b for b in reversed(those) if b.kind == "bash" and b.end is not None and not b.error and b.value and not b.value[0]), None)
  said = wrote(last)[1].strip() if last and those[-1].kind in ("bash", "read") else ""
  if (ran := re.search(r"\bRan ((\d+) tests?)\b", str(last.value[1]) if last else "")) and said[:6] in ("OK", "FAILED"): said = f"{ran[1]} OK" if said == "OK" else f"{sum(map(int, re.findall(r'=(\d+)', said)))} of {ran[1]} failed"
  said = re.sub(r"^[\w .-]+: (?=(ok|holds|pass\w*|failed|clean|done)( \(.*)?$)| \([\d.]+ ?\w+\)$", "", said)  # its time stands beside it
  return said if 0 < len(said) <= max(18, me.width // 3) and OUTCOME.match(said) and not re.search(r"\d:\d\d", said) else ""

FAILS = re.compile(r"(?i)(?<!\b0 )(?<!\bno )\b(?:failed|failures?|errors?)\b")
def trimmed(those, room):
  """The words of a row that has so much room: a part behind a comma that shows no eight of its signs goes, as one letter says nothing."""
  at, all_ = 0, sum(len(one[0]) for one in those)
  for n, one in enumerate(those):
    if n and one[0][:2] == ", " and all_ > room and at + 10 > room: return [*those[:n], (" …", "faint")]
    at += len(one[0])
  return those

def whom(names):
  """Agents by name, as pieces of a row: a press on one opens its page."""
  return [p for j, one in enumerate(dict.fromkeys(names)) for p in ([(", ", "dim")] * bool(j) + [(one, "bold", *[f"agent {one}"] * (one in agents and one != view.agent))])]
def helper(b): return str(b.value if "begin" in b.words[1] and isinstance(b.value, str) else b.words[0] or "the agents")

def summed(those, bad, alone):
  """What a program did in words: how many of each call, and each file that it changed."""
  asked_ = {str(b.words[0]) for b in those if b.kind == "ask"}  # who was asked is named once, and not as begun and ended too
  those = [b for b in those if b.kind != "talk" or b.end is None or b.error or helper(b) not in asked_]
  made, kinds, said_ = [], [], 0
  for b in those:
    if b.kind not in kinds: kinds.append(b.kind)
  if alone and not any(b.end is None for b in those): kinds.sort(key=lambda k: 0 if k in ("write", "edit") else 2 if k in ("read", "files") else 1)  # what changed comes first, since a narrow row ends early
  if (runs_ := {b.kind for b in those if b.end is None}): kinds.sort(key=lambda k: k not in runs_)  # and what goes on now before that
  for k in kinds:
    of = [b for b in those if b.kind == k]
    if made: made.append((", ", "dim"))
    first = len(made)
    if k in ("write", "edit"):
      files = {}
      for b in of:
        got, had = amount(b) if k == "write" and not b.error else (0, 0), files.get(b.words[0], (0, 0))
        files[b.words[0]] = had[0] + got[0], had[1] + got[1]
      if not alone: made.append((f"changed {many(len(files), 'file')}", "")); continue
      made.append(("changed ", ""))
      for j, (path, (more, less)) in enumerate(files.items()):
        if j == 3 and len(files) > 4: made.append((f", {len(files) - 3} more files", "")); break
        made += [*[(", ", "dim")] * bool(j), file_as(path), (f" +{more}" if more else "", "good"), (f" −{less}" if less else "", "bad")]
    elif len(of) == 1 and alone and k == "bash": made += [("ran ", ""), (short(ran_as(of[0].words[0]), max(90, me.width)), "dim")]
    elif alone and k == "bash":
      tools = [*dict.fromkeys(tool(str(b.words[0])) for b in of)]
      files_ = {tool(str(b.words[0])) for b in of if WRITES.search(bare(b.words[0]))}  # what made a file is named, however small
      tools = [t for t in tools if t in files_ or t not in PREPARES and t != "a script"] or tools; same = sum(tool(str(b.words[0])) == tools[0] for b in of)
      made += [("ran ", ""), (", ".join(tools[:3]), ""), (f" and {many(len(tools) - 3, 'other')}" if len(tools) > 3 else f"  {same} times" if len(tools) == 1 and same > 1 else "", "dim")]
    elif len(of) == 1 and k == "read": made += [("read ", ""), file_as(of[0].words[0])]
    elif k == "talk":
      did = {}
      for b in of: did.setdefault(next((said for word, said in (("begin", "started"), ("end", "ended"), ("look", "looked at")) if word in b.words[1]), "talked to"), []).append(helper(b))
      for j, (said, names_) in enumerate(did.items()): made += [((", " if j else "") + said + " ", ""), *whom(names_)]
    elif len(of) == 1 and alone and k == "ask" and str(of[0].words[0]) in ("people", "@people"): made += [("asked ", ""), (short(unmarked(str(of[0].words[2])).strip().split("\n")[0], 48), "dim"), *([("  ", ""), *inline(stopped_by(of[0]) if of[0].error == "stopped" else plain(str(of[0].error or told_value(of[0].value)))), *(show("heard", of[0]) or [])] if of[0].end is not None else came_of(of[0]))]
    elif k == "ask" and all(str(b.words[0]) in ("people", "@people") for b in of): made.append(("waiting for you" if any(b.end is None for b in of) else "asked a question" if len(of) == 1 else f"asked {len(of)} questions", ""))
    elif k == "ask":  # up to three say at rest what they answered
      made.append(("asked ", "")); each = {str(b.words[0]).lstrip("@"): b for b in of}
      share = max(8, (me.width - 2 * edge() - 16 - 16 * (len(kinds) > 1) - len("".join(each))) // len(each) - 4)  # the last is seen too
      for j, (one, b) in enumerate(each.items()):
        got = stopped_by(b) if b.error == "stopped" else plain(str(b.error or "")) or told_value(b.value)
        made += [*[(", ", "dim")] * bool(j), *whom([one]), *[("  " + short(got, share), "bad" if b.error and b.error != "stopped" else "dim")] * ((alone or len(of) == len(those)) and len(each) < 4 and b.end is not None)]
    elif k in NAMES: made.append((f"{NAMES[k][0].lower()} {many(sum(b.end is None for b in of) or len(of), NAMES[k][1])}", ""))
    else: made.append((f"called {k}" + (f" {len(of)} times" if len(of) > 1 else ""), ""))
    if runs := sum(b.end is None for b in of):  # what still runs is told as it is now, with how many of its kind are done
      at = next((n for n in range(first, len(made)) if made[n][0].strip(", ")), None)
      word = at is not None and next((w for w in NOW if made[at][0].startswith(w)), "")
      waits = {(show("queued", b) or "").partition(":")[0] for b in of if b.end is None} if k == "bash" else {}  # a kit says why it waits
      if word: made[at] = (f"{waits.pop()}," if len(waits) == 1 and all(waits) else NOW[word]) + made[at][0][len(word):], *made[at][1:]
      lost = sum(bool(b.error) and b.error != "stopped" for b in of if b.end is not None)
      if word: made += [(f", {n} {how}", "dim") for n, how in ((len(of) - runs - lost, "done"), (lost, "failed")) if n]
      if word or k == "ask": said_ += runs
  if not made and bad: return [(f"Failed at line {bad[0]}" if bad[0] else "Failed", "bad")]
  if not made: made = [("computed", "")]
  if made[0][0][:1].islower(): made[0] = made[0][0][0].upper() + made[0][0][1:], made[0][1]
  left = sum(b.end is None for b in those) - said_
  if left and len(those) > 1: made.append((f", {left} still run" + "s" * (left == 1), "accent"))
  if bad: made.append((f"  failed at line {bad[0]}" if bad[0] else "  failed", "bad"))
  halted = [b for b in those if b.error == "stopped"]
  if halted and not any(one[0].strip() in ("stopped", stopped_by(halted[-1])) for one in made): made.append((f"{f', {len(halted)} ' if len(those) > 1 else '  '}{stopped_by(halted[-1])}", "dim"))
  return made

def says_itself(a):
  """What a command of a kit does, in the words of the comment that it begins with: its shell would tell him nothing."""
  return found[1].strip() if a.kind == "bash" and not a.by and (found := re.match(r"(?:set -- .*\n)?# ([^,\n]+)", a.words[0])) else ""

@widget("label")
def label(a):
  """A call in one line of words."""
  if said := says_itself(a): return [(said, "")]
  match a.kind, a.words:
    case "bash", [run, *_]: return [(short(bare(run)), "")]
    case ("read" | "write" | "edit"), [path, *_]: return [(a.kind + " ", "dim"), untemp(path)]
    case "files", [paths, *_]: return [("look at ", "dim"), short(", ".join(paths))]
    case "reply", [model, *_]: return [f"{a.agent} writes", (f" with {model}", "dim")]
    case "ask", [to, _, asked, *_]: return [(f"ask {'itself' if to == a.agent else to.lstrip('@')} ", "dim"), short(unmarked(asked))]
    case "talk", [to, {"begin": how}]: return [(f"copy {how['source']} as " if how.get("source") else "start ", "dim"), a.value if isinstance(a.value, str) else to]
    case "talk", [to, {"end": _}]: return [("end ", "dim"), to]
    case "talk", [to, {"look": _}]: return [("look at ", "dim"), to or "the agents"]
    case "talk", [to, *_]: return [("talk to ", "dim"), to]
  return [(a.kind + " ", "dim"), short(" ".join(map(str, a.words)))]

def on_him(a): return a.kind == "ask" and (str(a.words[0])[:1] == "@" or any(q.agent == a.words[0] for q in questions()))  # it waits on him
def sign(a):
  if a.end is None: return icon("asks") if on_him(a) else (spin() + " ", "accent aside turns")
  return icon("failed" if a.error and a.error != "stopped" else "came")

def after(a, named=False):
  """The seconds of a call that shares its line with others."""
  return None if named or a.lasted < 1 else (seconds(a.lasted) if a.end is not None else seconds(int(a.lasted)), "faint aside")

@widget("call")
def acted(a, named=False, whole=False):
  why = plain(str(a.error)) if a.error else ""
  got = "" if a.value is None or a.error else told_value(a.value, 160)
  if a.kind == "talk" and "look" not in a.words[1]: got = ""
  if named and not why and not got: return None
  return text(*([] if named else label(a)), (("  " if not named else "") + (why or got), "bad" if why and why != "stopped" else "dim"), lead=sign(a), right=after(a, named), cut=not whole, most=8)

@widget("call ask")
def asked_(a, named=False, whole=False):
  to, answer_type, said, *_ = a.words
  if to[:1] == "@": got = f"{(a.answered or '').strip('@')}: {chosen(a, a.value)}" if a.end is not None and not a.error else stopped_by(a) if a.error == "stopped" else str(a.error or "waiting for an answer")
  else: got = "" if a.end is None else str(a.error or told_value(a.value, 2000 if whole else 200))
  if to[:1] == "@" and a.end is None: return text(("waiting for an answer", "warn"), lead=icon("asks"))
  if to[:1] == "@": return column(text(*inline(short(said, 2000 if whole else 200)), lead=icon("asks", "dim"), right=after(a, named), cut=not whole), text((got, "bold" if not a.error else "dim"), lead=("  ", "aside")))
  return text(*whom([to]), ("  ", ""), (short(got if a.end is not None else said, 2000 if whole else 200), "dim"), lead=sign(a), right=after(a, named), cut=not whole, most=30)

@widget("call bash")
def ran(a, named=False, whole=False):
  """What a command wrote: its end, and its exit code when that is not zero. The agent said which codes it takes."""
  count, last, all_, rows = wrote(a)
  code = [(f"exit {a.value[0]}  ", "warn")] if a.value and a.value[0] else []
  if named:
    if not count and not code: return None
    open_ = folds.get(f"{a.agent} {a.name}")
    most = ROWS if whole or open_ else 3
    head = f"… {all_ - most} lines above" if all_ > most else "show less" if open_ and all_ > 3 else ""
    return column(text(*code, *([[head, "faint"]] if head else in_inks(a, rows[:1])), lead=sign(a) if a.end is not None else icon("came"), cut=True, role="code", on=f"open {a.agent} {a.name}" if head and (open_ or not whole) else ""),
      text(*in_inks(a, rows[-most:] if head else rows[1:]), lead=("  ", "aside"), role="code", cut=False, most=most + 1, tail=True) if len(rows) > 1 else None)
  return text(*label(a), ("   " if last or code else "", ""), *code, [short(last, max(100, me.width)), "dim"], lead=sign(a), right=after(a, named), cut=not whole, on=f"open {a.agent} {a.name}" if count > 1 or not whole else "")

seen_diffs, seen_amounts = {}, {}

def before(a):
  """The text of a file as its agent last held it before a write, or None when nobody read it here."""
  old = None
  for b in calls.values():
    if b is a: break
    if b.agent == a.agent and b.words[:1] == a.words[:1] and b.end is not None and not b.error: old = b.value if b.kind == "read" else b.words[1] if b.kind == "write" else old
  return old if isinstance(old, str) else None

def amount(a):
  """How many rows a change brought and took, counted once: at each frame it took a whole core where long files were written."""
  rows, held = changes(a), seen_amounts.get((a.agent, a.name))
  if not held or held[0] is not rows: held = seen_amounts[a.agent, a.name] = rows, *(sum(r[0] == s for r in rows) for s in "+-")
  return held[1:]

@widget("difference")
def changes(a):
  """The rows of a change as [sign, number, text], with two rows around each."""
  if (a.agent, a.name) in seen_diffs: return seen_diffs[a.agent, a.name]
  old, new, rows = before(a), str(a.words[1]).splitlines(), []
  if old is None: rows = [["+", n, row] for n, row in enumerate(new, 1)]
  else:
    old = old.splitlines()
    for group in aligned(old, new).get_grouped_opcodes(1):
      if rows: rows.append(["…", 0, ""])
      for op, i, j, k, l in group:
        if op == "equal": rows += [[" ", n + 1, new[n]] for n in range(k, l)]
        else: rows += [["-", n + 1, old[n]] for n in range(i, j)] + [["+", n + 1, new[n]] for n in range(k, l)]
  seen_diffs[a.agent, a.name] = rows
  return rows

def differs(rows, path):
  """The rows of a change with their colors: a ground that says which came and which went, and the words that changed on a stronger one."""
  made, i = [], 0
  while i < len(rows):
    s, n, row = rows[i]
    if s == "-":
      old = [r for r in rows[i:] if r[0] == "-"][:next((k for k, r in enumerate(rows[i:]) if r[0] != "-"), len(rows) - i)]
      new = rows[i + len(old):]; new = new[:next((k for k, r in enumerate(new) if r[0] != "+"), len(new))]
      pairs = [words_changed(o[2], w[2]) for o, w in zip(old, new)]
      made += [["-", o[1], pairs[k][0] if k < len(pairs) else [(o[2], "")]] for k, o in enumerate(old)] + [["+", w[1], pairs[k][1] if k < len(pairs) else [(w[2], "")]] for k, w in enumerate(new)]
      i += len(old) + len(new)
    else: made.append([s, n, [(row, "")]]); i += 1
  return made

@widget("call write")
def wrote_file(a, named=False, whole=False):
  """A change of a file: how many lines came and went, and the first of them."""
  if a.error: return show("call", a, named, whole)
  rows = changes(a)
  more, less = amount(a)
  head = text((untemp(a.words[0]), "bold"), (f"  +{more}" if more else "", "good"), (f" −{less}" if less else "", "bad"), lead=sign(a), right=after(a, named), cut=True, on=f"file {a.words[0]}")
  whole = whole or folds.get(f"{a.agent} {a.name}")
  most = 400 if whole else 10
  looks, fills = {"+": "good", "-": "bad"}, {"+": "plus", "-": "minus"}
  def painted(s, those):
    if s == " ": return [[those[0][0], "dim"]]
    return [[p, f"{look} {word}".strip()] for part_, word in those for p, look in code(part_, a.words[0].rsplit(".", 1)[-1])]
  high_ = len(str(max((r[1] for r in rows[:most]), default=0)))
  drawn = [text(*painted(s, those), lead=[(f"{n or '':>{high_}} ", "faint aside"), ({"-": "−", "…": "┆"}.get(s, s) + " ", looks.get(s, "faint") + " aside")], cut=not whole, role="code", fill=fills.get(s, "")) for s, n, those in differs(rows[:most], a.words[0])]
  return column(head, *drawn, text((f"… {many(len(rows) - most, 'more line')}", "faint"), lead=" " * (high_ + 3), on=f"open {a.agent} {a.name}") if len(rows) > most else None)

def raised(a): return bool(fell(a))

@widget("ask")
def asking(i):
  """A question that was answered. An open one stands above the input."""
  if i.call.end is None: return None
  to, answer_type, asked, *_ = i.call.words
  who = (i.call.answered or "").strip("@") or "answered"
  return column("", box(column(text(*inline(short(asked, 400)), lead=icon("asks", "bold dim"), right=(clock(i.at), "faint", f"tell when {i.at}")), text((f"{who}  " if not i.call.error else "", "bold"), chosen(i.call, i.call.value) if not i.call.error else (str(i.call.error), "dim"), *(show("heard", i.call) or []), lead="  ")), edge="none", left=2, inset=2))

@widget("note")
def noted(i): return text((i.text, i.style), "  ", lead="  ", rest=("─", "line"), right=(f"  {clock(i.at)}", "faint")) if getattr(i, "parts", False) else column("", text((i.text, i.style), lead="  "))

# What goes on now.

def going(asks=False):
  """The calls that run, with those that wait for an answer when asks is set."""
  return seen_running() if asks else at_work()
@once
def at_work(): return [a for a in seen_running() if a.kind != "ask"]
@once
def seen_running(): return [a for a in running() if not hidden_(a)]  # each agent asks for it, and each kit has a say on each call

def works(): return going() or requests()  # between two replies nothing is running for a moment, and the request is still open

def named(agent, name):
  if name[:5] == "clock": return f"a timer until {clock(float(name[6:]))}" if name[6:] else "a timer"
  return short("".join(s for s, _ in pieces(label(calls[agent, name]))), 40) if (agent, name) in calls else name

def left_on(those):
  """What older programs left running, for a row that tells of the step in sight."""
  return f"   {many(len(those), 'older command')} since {clock(those[0].at)}" if those else ""

def step_of(agent):
  """What runs for an agent: the calls of its reply or its newest program, and those that older programs left running, such as a server."""
  those = sorted((a for a in going() if a.agent == agent), key=lambda a: a.at)
  name = next((a.name for a in those if a.kind == "reply"), next((a.under for a in reversed(those) if getattr(a, "under", "")), ""))
  return [a for a in those if name in (a.name, getattr(a, "under", ""))], [a for a in those if getattr(a, "under", name) not in ("", name)]

def doing(agent):
  """What an agent does now, in words, with the time at which that very step began."""
  those = step_of(agent)[0]
  reply = next((a for a in those if a.kind == "reply"), None)
  rest = [a for a in those if a is not reply]
  if reply:
    flow = live.get((agent, reply.name))
    if flow and flow.waits[:5] == "limit": return [("limit ", "warn"), (f"until {clock(flow.until)}" if flow.until else "reached", "warn")], reply.at
    if flow and flow.waits and "hink" not in flow.waits: return [("no answer yet" if out_of(reply) else flow.waits, "warn")], reply.at
    return [("writing code" if flow and flow.text.strip() else "thinking", "dim")], reply.at
  if (one := rest[0]) and len(rest) == 1 and (said := says_itself(one)): return [(said, "dim")], one.at
  if all(re.match("waiting|standing", show("queued", a) or "") for a in rest): return [("waits for room", "dim"), ("  " + tool(str(one.words[0])), "faint")], one.at
  if (his := orders.get((agent, one.by), ""))[:1] == "/" and his[:5] != "/run ": return [(short(his, 60), "dim")], one.at
  if len(rest) == 1:
    said = "".join(s for s, _ in pieces(label(one)))
    return [("running ", "dim"), (short(said if one.kind != "bash" or len(said) <= 24 else tool(str(one.words[0])), 60), "")], one.at
  kind = "bash" if any(a.kind == "bash" for a in rest) else rest[0].kind  # of several kinds the one that a person knows best
  rest = [a for a in rest if a.kind == kind]
  if kind in ("read", "files"): return [("reading files", "dim")], min(a.at for a in rest)
  return [("starting " if kind == "agent" else "running ", "dim"), many(len(rest), {"bash": "command", "call": "task"}.get(kind, kind))], min(a.at for a in rest)

@widget("requests")
def open_():
  """Whether the agent of this view ended. What cannot go on stands above it, by trouble.py."""
  return text((f"{view.agent} has finished. Its work stays here.", "dim"), lead="  ") if gone(view.agent) else None

def hidden(agent):
  """Whether what an agent runs stands above the screen, such as a command that goes on below a long answer."""
  if where.at is not None: return True
  runs_ = {(a.agent, a.name) for a in going() if a.agent == agent}
  at = next((n for n in reversed(range(len(items))) if items[n].sort == "program" and (runs_ & {(agent, items[n].call.name), *((b.agent, b.name) for b in programs.get((agent, items[n].call.name), []))})), None)
  return at is not None and spanned(at)[1] > me.room - 2

@widget("runs")
def runs():
  """What stands still and needs a person. Who works stands in the foot and the side, so nothing else comes above the input."""
  those = [one for one in (show("stuck"), show("requests")) if one]
  return column(*those, *[""] * (me.height >= 20)) if those else None

# A question to people, answered there. The one of the page has the keys while the input is empty, and tab or a click turns it to any.

def picks(a):
  """What a question lets choose from, as [text, value]."""
  answer_type = a.words[1]
  if answer_type == "bool": return [["yes", True], ["no", False]]
  if m := re.fullmatch(r"(?:typing\.)?Literal\[(.*)\](?: \| str)?", answer_type): return [[str(v), v] for v in ast.literal_eval(m[1] + ",")]
  return []

def chosen(a, value): return next((t for t, v in picks(a) if v == value), short(value))

def meant(a, said):
  """The value that an answer means, in the type that was asked for."""
  answer_type, said, those = a.words[1], said.strip(), picks(a)
  if those:
    near = [v for i, (t, v) in enumerate(those) if said == str(i + 1) or t.lower() == said.lower()] or [v for t, v in those if said and t.lower().startswith(said.lower())]
    if not near and answer_type.endswith("| str"): return said
    if len(near) != 1: raise ValueError("choose " + ", ".join(t for t, _ in those))
    return near[0]
  if answer_type == "str": return said
  if answer_type == "None": return None
  try: return {"int": int, "float": float}.get(answer_type, ast.literal_eval)(said)
  except Exception: raise ValueError(f"it asks for {answer_type}")

def answer(a, value):
  send(answer=a.name, to=a.agent, value=value)
  now.answers, now.offers = None, (a.agent, a.name)  # his choice stays lit until the session took it
  if not me.linked: notice(f"your answer goes out once the session is back: {chosen(a, value)}", "warn")

@widget("turned")
def turned():
  """The question that the input answers now, or None."""
  return next((a for a in questions() if (a.agent, a.name) == now.answers), None)

@widget("lends")
def lends(but=None):
  """Whether the input is empty and nothing else has the keys, so that a question may take them."""
  return not (draft.text or draft.python or turned() or [d for d in dialogs if d is not but] or now.seek is not None or view.read or me.may == "read")

def unlit(a): return -any(isinstance(x, dict) and "final" in x for x in (a and a.words[3:] or [[]])[0])  # nobody can undo it
def faced():
  """The question of this page that an empty input answers by itself: enter takes the lit choice, and a first letter makes a message as always, so no key of a draft ever answers. It waits a second from when it came to have them, for who was about to press enter, and esc puts it aside."""
  if not lends(): now.offers = None; return None  # it gets the keys anew, and so it waits anew
  a = next((a for a in questions() if a.agent == view.agent and picks(a) and (a.agent, a.name) != now.aside), None)
  if not a: return None
  if now.offers != (a.agent, a.name): now.offers, now.pick, now.since = (a.agent, a.name), unlit(a), me.now
  if me.now - now.since < 1: again(1.02 - me.now + now.since); return None
  return a

@widget("questions")
def asks():
  """The open questions. That of this page has the keys while the input is empty. Tab or a click turns the input to any, for his words."""
  rows = []
  for a in questions():
    on = a is (turned() or faced())
    those = [text(t, lead=(f"{'›' if on and i == now.pick else ' '} {i + 1}  ", "bold warn" if on and i == now.pick else "dim"), on=f"pick {i} {a.agent} {a.name}", fill="mark" if on and i == now.pick else "") for i, (t, _) in enumerate(picks(a))]
    rows.append(plate(column(text((a.agent, "bold warn"), (" asks", "dim"), right=[("" if on else "tab to choose, or click an option  " if those and me.width > 80 else "tab to choose  " if those else "tab or click to answer  ", "faint"), (f"{seconds(int(a.lasted))}", "faint")], cut=True), markdown(a.words[2]), *those), "fill", edge="bar", style="warn", on=f"answer {a.agent} {a.name}"))
  if rows: again(1 - me.now % 1)
  return column(*rows) if rows else None

@widget("notices")
def told():
  """What the window says to him. A press folds a long one to a row, its sign as red as before, and the next one opens it."""
  long_ = lambda said: "\n" in said or len(said) > me.width - 2 * edge() - 3
  return column(*[text((short(said) if said in folded_ else said, style), lead=icon("notice", style), cut=said in folded_, most=6, on=f"notice {end}" if long_(said) else "") for said, style, end in notices]) if notices else None
folded_ = set()  # the notices that he folded
@click("notice")
def _(end): folded_.symmetric_difference_update(n[0] for n in notices if str(n[2]) == end)
@tip("notice")
def _(_): return [("click to fold or open it", "faint")]

@widget("dialog")
def dialog():
  """The questions of this window that wait for him, the newest last. The one that has the keys is a sheet."""
  shown = []
  for d in dialogs:
    if not isinstance(d, Dialog) or d.on: continue
    shown.append(text((d.title, "warn"), ("  click to answer" if taker() else "  tab to choose, or click an option" if d.options else "  tab or click to answer", "faint"), lead="  ", on="dialog"))
  return column(*shown) if shown else None

@widget("status")
def status():
  """What the tab of this terminal shows: whether this person is needed, else whether something runs. The name of a question at its end lets him be called once for it, and so does the name of the last word when all work ended, with what to tell him.
  A window that was opened on one agent speaks of the questions of that one."""
  if those := [a for a in questions() if me.opened in ("", a.agent)]: return ["blocked", short(those[0].words[2], 80), f"{those[0].agent} {those[0].name}"]
  for agent, why in halted[:1]: return ["blocked", said := f"{agent} stands still: {failed_at(why)[0]}", f"halt {agent} {why}", said]
  if works(): now.rests = 0.0
  elif not now.rests: now.rests = me.now
  if going(): now.did = True; return ["working", short("".join(s for s, _ in pieces(label(going()[0]))), 80)]
  if not now.did or not now.rests: return ["idle", ""]
  if me.now - now.rests < 1: again(1 - (me.now - now.rests)); return ["idle", ""]  # the next reply can begin in a moment
  last = next((i for i in reversed(every) if i.sort == "talk" and (i.who in agents and i.to in ("", "@people", "@" + me.who) or i.who == "@" + me.who)), None)
  return ["idle", "", f"end {last.key}", f"{clock(now.rests)}  " + (short(unmarked(last.text).strip().split("\n")[0], 120) if last.who in agents else "the work ended")] if last else ["idle", ""]

# The input.

draft = state("draft", text="", caret=0, start=None, back=0, held="", python=False, other="")  # python: whether he writes Python, and other is what stands in the way that is not chosen. start: where a mark in it begins. back, held: how far back in his messages he is, and what he wrote before
past = state("past", said=[])

def change(lo, hi, new=""):
  """Put a text in the place of a part of the draft, with the caret after it."""
  draft.text, draft.caret = draft.text[:lo] + new + draft.text[hi:], lo + len(new)
  now.pick, now.shut = 0, ""
def fill(text): draft.text, draft.caret, now.pick, now.shut = text, len(text), 0, ""

def word():
  """The sign and the word that the caret stands after, with the place of the word. The words of a command have its name as their sign."""
  before = draft.text[:draft.caret]
  if (m := re.match(r"/(?:\w+:)?(\w+) (.*)$", before)) and f"/{m[1]}" in sorts("complete"): sign = f"/{m[1]}"
  elif one := argued(before): return None if before[:one[2]] + one[1] == now.shut or draft.python and not turned() else (before[:one[2]], *one[1:])
  else:
    near = len(before) - 1100  # a path has 1,024 letters at most, and a search through all of a long draft costs each key 100 ms
    m = re.compile(r'(?:^|(?<=\s))(@)"([^"\n]*)$').search(before, near)
    m = m or re.compile(rf"(?:^|(?<=\s))([{re.escape(''.join(s for s in sorts('complete') if len(s) == 1))}])(\S*)$").search(before, near)
    if not m or m[1] == "/" and m.start() or show("as typed"): return None  # a kit says so when the draft is for another program
    sign = m[1]
  return None if sign + m[2] == now.shut or draft.python and not turned() else (sign, m[2], m.end(1) if sign == "@" else m.start(2))

@widget("found")
def found():
  """What completes that word: names or last parts that start with it, before those that hold it. One with sorts=True sorted them itself."""
  at = word()
  f = at and (sorts("complete").get(at[0]) or (argued(draft.text[:draft.caret]) or [None])[0])
  got = f and call("complete", f, at[1]) or []
  rows = {g[0]: g for g in got}
  return stay(got if not at or getattr(f, "sorts", False) else [rows[one] for one in nearest(rows, at[1])][:200], at)  # sorts: by itself

def stay(got, at):
  """The rows of a word as he saw them, with what came since below those in sight, so none moves from under his finger."""
  if (here := (at, agents.get(view.agent, {}).get("folder"))) != on_row.of: on_row.of, on_row.first, on_row.stood = here, None, {}
  rows = {(g[0], *g[3:]): g for g in got}
  if on_row.stood and (now.pick or on_row.first and me.now - on_row.first >= 0.3): got = [*[rows.pop(one, 0) or (g if g[3:] or not got or not g[1] else [g[0], "no longer", *g[2:]]) for one, g in on_row.stood.items()], *rows.values()]
  elif got and on_row.first is None and (got[0][0][:1] != "/" or at[0] == "@"): on_row.first = me.now  # a sign-in gives way to a model
  on_row.stood = {(g[0], *g[3:]): g for g in got[:max(8, now.pick + 5)]}
  return got

FIRST = "model", "effort", "cd", "find", "copy", "stop", "config", "members", "allow", "help", "quit"  # in this order
LABELS = {"clear": "Begin anew. As in a new session, with nothing of what was before. /clear back brings it again", "find": "Find in this session", "copy": "Copy the last answer", "help": "See what you can do"}

known_as("quit", "exit", "q")
known_as("clear", "new", "reset")
known_as("config", "settings")
known_as("allow", "permissions")
known_as("help", "hotkeys", "keybindings")
known_as("kit", "kits", "plugin", "plugins")

def older_names():
  """The names that commands had before, each with that of today. They are found as those of other programs are, and stand in no list."""
  return {c["name"]: c["now"] for c in me.commands.get(view.agent, []) if c.get("now")}

@once
def usage():
  """Each command by its name, as its words, what it does, its kit and its label: the three used last, then those of furb and of this window, then those of each kit. A label is empty at what is for agents, and what stands behind its first point says to people what the command does. One whose kit does not say for whom it is has what it does as its label."""
  brief = lambda said: said.split("\n")[0].split(". ")[0].rstrip(".").replace("your next reply", "the next reply")
  of = {c["name"]: (c["words"], says or brief(c["about"]), c.get("kit") or "furb", label) for c in me.commands.get(view.agent, []) if not c.get("now") for label, _, says in [(LABELS.get(c["name"]) or c.get("label", brief(c["about"]))).partition(". ")]}
  for n, f in sorts("command").items():
    about, given = brief(inspect.getdoc(f) or ""), of.get(n)
    means = {w["name"]: w["of"] for w in (given or [[]])[0] if w.get("of")} | getattr(f, "words", {})
    of[n] = [{"name": p.name, "must": p.default is p.empty and p.kind is not p.VAR_POSITIONAL, "default": "" if p.default is p.empty else p.default, "of": means.get(p.name)} for p in inspect.signature(f).parameters.values()], about, brought["command", n][-1][0], LABELS.get(n) or given and given[3] != given[1] and given[3] or about
  used = [n for n in dict.fromkeys(p[1:].split(" ")[0] for p in reversed(past.said) if p[:1] == "/") if n in of and of[n][3]][:3]
  return dict(sorted(of.items(), key=lambda c: (used.index(c[0]) if c[0] in used else 3, c[1][2] != "furb", c[1][2], FIRST.index(c[0]) if c[0] in FIRST else len(FIRST), c[0])))

def signed_names(so):
  """What the signs of kits name, as a skill behind $, with the word for its kind. Each goes behind a slash too, as a message."""
  return [(g[0], g[1], what) for sign, what in signed() for g in call("complete", sorts("complete")[sign], so) or []]

def command_of(name):
  """The command that a name stands for, also with its kit in front as git:commit or by an older name, or none."""
  (kit, _, plain), every = name.rpartition(":"), usage()
  if plain not in every: plain = older_names().get(plain, plain)
  return every.get(name) or next((c for n, c in every.items() if n == plain and kit in ("", c[2])), None)

def wording(n, every):
  """A command in plain words."""
  _, about, _, label = every[n]
  return (re.split("[,:] ", label)[0] if label == about else label) or re.sub("[_:]", " ", n).capitalize()

@complete("/")
def commands(so):
  """What a person uses. Once letters stand there it is each command that fits, those for agents too, with its kit: a name that begins so, all of a kit that begins so, a name that holds it, then what it is for. git: gives those of that kit alone."""
  low, every = so.lower(), usage()
  if not low: signed_names(""); return [[n, label, keyed(HAS_KEY.get(n, ""))] for n, (_, _, _, label) in every.items() if label]
  kit, colon, name = low.rpartition(":")
  if colon: return sorted([[f"{of}:{n.rpartition(':')[2]}", label or about, ""] for n, (_, about, of, label) in every.items() if of.lower() == kit and name in n.rpartition(":")[2].lower()], key=lambda g: not g[0].lower().startswith(low))
  def rank(n, of, label): return 0 if n.lower().startswith(low) else 1 if of.lower().startswith(low) else 2 if low in n.lower() else 3 if low in label.lower() else None
  same = {}  # by the names of other programs and by older ones too: the one that he types stands at the right of the row
  for word, n in [*as_known(), *older_names().items()]:
    if word.startswith(low) and (n not in same or word == low): same[n] = word
  got = [(fit, not label, [n, label or about, keyed(HAS_KEY.get(n, "")) or of]) for n, (_, about, of, label) in every.items() if (fit := rank(n, of, label)) is not None and (fit < 1 or label and n not in same)]  # one that says nothing to people comes by its own name alone
  got += [(0.5 if same[n] == low else 2.5, not label, [n, label or about, f"/{same[n]}"]) for n, (_, about, _, label) in every.items() if n in same and not n.lower().startswith(low)]
  got += [(1.5 if n.startswith(low) else 2.2, False, [n, told, does]) for n, (told, does, _) in (show("asleep") or {}).items() if low in n]
  got += [(fit, False, [n, about, what.removesuffix("s")]) for n, about, what in signed_names(low) if n not in every and (fit := rank(n, "", about)) is not None and (fit < 3 or len(low) > 2)]
  if not got and low[1:]:  # letters that lie apart are a guess, so enter only puts it in
    seek = re.compile("(?:^|_)" + ".*?".join(map(re.escape, low)))
    close = [(len(m[0]), n, label) for n, (_, _, _, label) in every.items() if label and (m := seek.search(n))]
    return [[n, label, "similar"] for _, n, label in sorted(close)[:5]]
  if any(one[0].lower() == low for _, _, one in got): got = [g for g in got if g[0] < 1 or g[2][0].lower() == low]  # a whole name
  return [one for _, _, one in sorted(got, key=lambda g: g[:2])]
commands.sorts = True

def people(): return sorted({p["name"][1:] for p in others()})

# Each kind of a row behind `@` has a sign and an ink of its own, so he tells them apart before he reads a word, in grey too.
SORT_SIGNS = {kind: ICONS[kind] for kind in ("file", "folder", "agent", "person")}  # the input and the page take them from here too
def asked_paths(so):
  """What the window knows of the paths that fit a word behind `@`: when it asked, what came and why nothing did."""
  return seen.get(json.dumps({"paths": so, "to": view.agent}), {})

def nearest(paths, so):
  """Those of some paths that a word can still mean: what begins so, then what holds it, the nearest folder first."""
  low = so.lower()
  def fits(name): rest = iter(name.lower()); return all(sign in rest for sign in low)
  def far(p): name = p.lower().rstrip("/"); return not (name.startswith(low) or name.rsplit("/", 1)[-1].startswith(low)), low not in name, name.count("/")
  return sorted(filter(fits, paths), key=far)

@complete("@")
def names(so):
  """What he can name in a message: with no letter three changed files, the folder and who can answer. Else what the session finds, best
  first, with an agent or a person before it when that is the whole word, and behind three of them when it begins so."""
  who = [*([m, f"agent, {does_(how)}", "", "agent"] for m, how in sorted(ordered(), key=lambda one: one[0] == view.agent)), *([p["name"][1:], f"{'owner' if p['owner'] else 'guest'}, {'here' if p['here'] else 'away'}", "", "person"] for p in others())]
  if others(): who.append(["everyone", "all who are here, and no agent", "", "person"])
  low = so.lower()
  stands, one = (len(calls), len(running())), asked_paths(so)
  if one.get("stood", stands) != stands:  # a call came or ended since, so a file can be new
    if (wait := one["at"] + 2 - me.now) > 0: again(wait)
    else: one.update(at=0, stood=stands)
  # What came for the beginning of this word stands at once, as far as it fits. A folder begins a new list.
  before = {} if so[-1:] == "/" else next((o for n in range(len(so) - 1, -1, -1) if "came" in (o := asked_paths(so[:n]))), {})
  got = look(paths=so, to=view.agent)
  one = asked_paths(so)
  one.setdefault("stood", stands)
  if "came" not in one:
    if (wait := one.setdefault("since", me.now) + 0.3 - me.now) > 0: again(wait)
    got = before.get("got", [])
    if not so: return who[:4] * (wait <= 0)  # what comes later stands below these
  got = [p for p in (got if "came" in one else nearest(got, so)) if p != so or p[-1:] != "/"]
  if not so:
    inside = [p for p in got if "/" not in p[:-1]]
    changed = touched_last() if agents.get(view.agent, {}).get("folder", ".") == "." else []
    got = [*dict.fromkeys([*[*changed, *(p for p in got if p not in inside)][:3], *inside])]
  rows = [[p, "", "", "folder" if p[-1:] == "/" else "file"] for p in got]
  if not so:  # those in sight hold who asks him, then each kind in turn
    asks_ = {a.agent for a in asked_here() if not posture(a.words)}
    first = [one for one in who if one[0] in asks_ and one[3] == "agent"][:3]  # he answers them, or names them in what he answers
    rest = [one for one in [*rows, *who] if one not in first]
    top = [k[n] for n in range(8) for kind in SORT_SIGNS if (k := [one for one in rest if one[3] == kind])[n:]][:8 - len(first)]
    return first + sorted(rest, key=lambda one: one not in top)
  part = lambda one: 0 if one[0].lower() == low else 1 if one[0].lower().startswith(low) else 2 if low in one[0].lower() else 3
  return [*(w for w in who if part(w) == 0), *rows[:3], *(w for w in who if part(w) == 1), *rows[3:], *(w for w in who if part(w) == 2)]
names.sorts = True

def touched_last():
  """The files of this folder that the agents changed, the last one first."""
  got = sorted((a.end, str(a.words[0]).removeprefix(me.folder.rstrip("/") + "/")) for a in calls.values() if a.kind == "write" and a.end is not None and not a.error)
  return [p for _, p in reversed(got) if p[:1] not in "/~.$" or p[:2] == "./"][:200]

def reads(n): return f", {thousands(n)} context" if n else ""

HANDFUL = 12  # so many models of a pattern stand in the list by themselves, as those on his own machine: more come with his letters
listing = types.SimpleNamespace(of=None, has=None, rows=[], asked=None, got=[])
def every_model():
  """Each name that /model takes: (name, its versions in small letters, what is said of it, whether from a pattern), what answers first."""
  of, (has, _) = look(models=True), leveled(agents.get(view.agent, {}).get("model") or "")
  if of == listing.of and has == listing.has: return listing.rows
  holds = agents.get(view.agent, {}).get("window")  # what its program tells of the one that answers, when the list does not
  rows, seen = [], set()
  for m in sorted(of, key=lambda m: (m["name"] != has, not m["ready"], m["name"].endswith("*"))):
    name, whole, of_all = m["name"].rstrip("*"), m.get("has") or {}, m["name"].endswith("*")
    now_, what = "current" * (m["name"] == has), ", ".join((v + reads(n)) if v != name else reads(n or v == has and holds)[2:] for v, n in whole.items()) or reads(name == has and holds)[2:]
    if of_all and m["ready"] and 0 < len(whole) <= HANDFUL:
      rows += [(v, "", "   ".join(filter(None, [reads(n)[2:], m.get("who") or "", "current" * (v == has)])) or "ready", False) for v, n in whole.items() if v not in seen]
      seen.update(whole); continue
    if of_all: what = f"{len(whole):,} model{'s' * (len(whole) > 1)}: type to filter" if whole else "any name that begins so"
    if m.get("kit") == "furb":  # a list of his, by its purpose, and the model of it that answers now
      purpose = re.match(r"The models (for [\w ]+)", next((k.get("about") or "" for k in me.config["keys"] if k["key"] == name), ""))
      what = f"now {what}   {purpose[1]}" + f"   /config {name} sets it" * (me.width >= 90) if what and purpose else what
    told = "   ".join(filter(None, [now_, what])) or "ready"
    rows.append((name, "" if of_all else " ".join(whole).lower(), told if m["ready"] else f"not ready   enter to run {way}   {m['why']}" if (way := show("mends", m)) else f"not ready: {m['why']}", False))
    seen.add(name)
    if of_all and m["ready"]: rows += [(v, "", "   ".join(filter(None, [reads(n)[2:], "current" * (v == has)])) or "ready", True) for v, n in whole.items() if v not in seen]
  listing.of, listing.has, listing.rows, listing.asked = of, has, rows, None
  return rows

@complete("/model")
def models(so):
  """The models of the kits. With no word yet each name and each pattern, then all whose name has the parts of the word in their order."""
  rows = every_model()
  if listing.asked == so: return listing.got
  low = so.lower()
  parts = [p for p in re.split(r"[/\s]+", low) if p]
  seek = re.compile(".*?".join(re.escape(p) for p in parts))
  def fit(row):
    name = row[0].lower()
    if name == low and row[0][-1:] == "/": return None  # it is typed already, and its models follow
    m = seek.search(name)
    if not m: return (3, 0) if low and low in row[1] else None
    return (0 if name.startswith(low) else 1 if name.rsplit("/", 1)[-1].startswith(parts[-1]) else 2, row[3], len(name) * (low[-1:] != "/"))
  if not parts: got = [r for r in rows if not r[3]]
  else: got = [r for k, r in sorted(((fit(r), r) for r in rows), key=lambda one: one[0] or (9,)) if k is not None] or [r for r in rows if r[0].lower() == low]  # what is typed whole and has no model yet says why
  more = [[f"/{n}", one[1]] for n, one in usage().items() if n.endswith("_login") and low in f"{n} {one[1]}".lower()]  # for more of them
  listing.asked, listing.got = so, [*[[name, about] for name, _, about, _ in got], *more]
  return listing.got
models.sorts = True

@complete("/effort")
def efforts(_):
  """How much the model of this agent can think, from the least on."""
  model = agents.get(view.agent, {}).get("model") or ""
  name, has = leveled(model)
  levels = ready(model).get("efforts", [])
  return [[level, THINKS.get(level, ""), "current" * (level == has)] for level in levels] + [["default", f"Chosen by {name}", "current" * (not has)]] * bool(levels)

@complete("/config")
def keys(so):
  key, space, _ = so.partition(" ")
  one = next((k for k in me.config["keys"] if k["key"] == key), None)
  if space: return [[f"{key} {c}", ""] for c in choices(one)] if one else []
  return [[k["key"], f"{valued(k)}  {k.get('title') or k['about'].split(chr(10))[0]}"] for k in me.config["keys"]]

def aimed(said):
  """Whom the session will give a message by the name in front of it, as lint or @everyone, so that the input says it before. Else ""."""
  def means(name): return name if name in living() else "@" + name if name in ("everyone", "people", *people()) else ""
  first, rest = fronted(said)
  one, two = means(first), means(fronted(rest)[0])
  return "" if two and two != one else one

def places_of(so, name):
  """Where the letters of a word stand in a name that they found: side by side as far back as can be, else each as far back as it can."""
  so, name = so.lower(), name.lower()
  base = so.rfind("/") + 1
  if not name.startswith(so[:base]): base = 0  # a folder that he wrote whole needs no mark
  so = so[base:]
  if (at := base if name.startswith(so, base) else name.rfind(so, base)) >= 0: return range(at, at + len(so))
  at, places = len(name), []
  for sign in reversed(so):
    if (at := name.rfind(sign, base, at)) < 0: return []
    places.append(at)
  return places

def lettered(name, so, room, look, folder):
  """The pieces of a name in a list with his letters marked. A long one keeps its end. folder is the look before its last part."""
  shown = clip_front(name, room)
  end, found_ = shown[:-1].rfind("/") + 1, {n - len(name) + len(shown) for n in places_of(so, name)} - {0 if shown != name else -1}
  inks = ["bold accent" if n in found_ else folder if n < end else look for n in range(len(shown))]
  cuts = [0, *(n for n in range(1, len(shown)) if inks[n] != inks[n - 1]), len(shown)]
  return [(shown[a:b], inks[a]) for a, b in zip(cuts, cuts[1:])]

def named_row(i, name, about, kind, so):
  """A row of the list behind `@`: the sign of its kind, then its name, with its last part bright and the letters that he typed marked."""
  lit = i == now.pick
  return row(text("  ", icon(kind), w=4), text(*lettered(name, so, me.width - 10 - len(about), SORT_SIGNS[kind][1] + " bold" * lit, "dim"), grow=True, cut=True), text((about, "" if lit else "dim"), w=len(about)), text(" ", w=2), fill="pick" if lit else "", on=f"take {i}")

on_row = types.SimpleNamespace(drawn=None, takes=None, of=None, first=None, stood={}, tall=0, levels={})  # the list as the last frame drew it, the word of an enter that came before its list, then the word whose rows stay as they stood, since when it has some, how many the last frame drew, and what he chose for each model while its list is open
def lit_model():
  """The lit model of the list of /model, in the input or over the page, or ""."""
  if p := palette_(): return next((one.name for one in p.rows()[p.pick:p.pick + 1]), "") if p.of == "model" else ""
  got = found() if (word() or "?")[0] == "/model" else []
  return got[now.pick % len(got)][0] if got else ""
def worded_row(i, sign, name, about, kit, so, wide, model):
  """A row of any other list: a name of so many columns with his letters marked, what it is for, and its key, kit or levels."""
  look, ink = dict(SORT_SIGNS.values()).get(sign, "") + " bold" * (i == now.pick), "dim" * (i != now.pick)
  bar, wide, about = level_bar(i, name * model, i == now.pick, wide, 6, about)
  own = [text((sign, look), *lettered(name, so, wide - 2 - len(sign), look, look), w=wide - 2, cut=True), text(" ", w=2), text((about.replace("**", ""), ink), grow=True, cut=True)] if about or kit or bar else [text((sign, look), *lettered(name, so, me.width - 10, look, look), grow=True, cut=True)]
  return row(text(" ", w=2), *own, *[text((f"  {kit[0]}", ink and "faint"), w=len(kit[0]) + 2) for _ in kit[:1] if kit[0]], *bar, text(" ", w=2), fill="pick" if i == now.pick else "", on=f"take {i}")

def levels_of(name):
  """How much a model can think, "" for what it chooses itself, and its level: what he chose in this list, else what is in use."""
  if name[-1:] in ("", "/") or name[:1] == "/" or " " in name or not (one := ready(name)).get("ready") or not (all_ := one.get("efforts")): return [], ""
  model, has = leveled(agents.get(view.agent, {}).get("model") or "")
  return ["", *all_], on_row.levels.get(name, has * (name == model))
def with_level(name): return "/".join(filter(None, (name, levels_of(name)[1])))
def model_foot(name, out):
  """The keys beside a lit model. Enter names all that it takes along, and a narrow window leaves out who serves it."""
  says = "select" if " " in name else f"run {way}" if (way := mending(name)) else "select" if name[-1:] == "/" else f"use {short(with_level(name)[0 if me.width >= 80 else name.rfind('/') + 1:], 30)}"
  more_ = [("left right", "effort", "")] * bool(levels_of(name)[0]) + [MOVES]
  return hints(("enter", says, "enter"), *more_, last=[("esc", out, "esc")], left=None if me.width >= 80 else [])
def whole_parts(s, room): return s if len(s) <= room or (k := max(map(s.rfind, ("   ", ", ")))) < 1 else whole_parts(s[:k], room)
def level_bar(i, name, lit, wide, taken, about):
  """The levels of a model at the end of its row, how wide its name is then, and what is said of it. A press lights an unlit one."""
  all_, has = levels_of(name)
  words_, room = [one or "default" for one in all_], me.width - 2 * edge() - taken
  if lit:
    pad, chip = " " if me.width >= 80 else "", "bold pick" if palette_() else "bold mark"
    bar = whole_ = [(f"{pad}{one} ", chip * (one == (has or "default")), f"level {one}") for one in words_]
    while len(bar) > 3 and len(name) - name.rfind("/") + 1 + 4 * (bar != whole_) + measured(bar) > room:  # those near the lit one stay
      bar = bar[:-1] if 2 * next(k for k, one in enumerate(bar) if one[1]) < len(bar) else bar[1:]
    bar = [("… ", "faint", "level -1")] * (bar[:1] != whole_[:1]) + bar + [("… ", "faint", "level 1")] * (bar[-1:] != whole_[-1:])
    bar = [("  ", "")] * bool(bar and not pad) + bar or [("  no levels", "faint")] * (name in on_row.levels)
  else: bar = [("  " + (on_row.levels.get(name, has or "effort") or "default"), "dim", f"level {i}")] * bool(all_)
  left_ = room - wide - max(long_ := measured(bar), 9 * bool(bar))
  if name and len(about) > left_: about = whole_parts(re.sub(r"^not ready\W+", "", about), left_) * (left_ > 15)  # the way stays
  if len(name) > wide or bar and not about: wide, about = (room - long_, "") if bar else (min(len(name) + 2, room), about)  # ends differ
  return [text(*bar, w=long_)] * bool(bar), wide, about
def leveler(to):
  """More or less effort for the lit model, or the level of that name. Gives whether a model is lit: then no arrow moves the caret."""
  all_, has = levels_of(name := lit_model())
  if name and " " not in name: on_row.levels[name] = (all_[max(0, min(all_.index(has) + to, len(all_) - 1))] if isinstance(to, int) else to) if all_ else ""
  return bool(name)
@click("level")
def _(to): setattr(palette_() or now, "pick", int(to)) if to.isdigit() else leveler(to * (to != "default"))
def early(got, at):
  """Whether what he takes behind `@` is not here yet: then the best row is taken once it comes, and one that he had time to see at once."""
  if not at or at[0] != "@" or "came" in (one := asked_paths(at[1])): return False
  if got and on_row.takes == at: return False  # he goes on, so what he saw is what he took
  opens = at[1][-1:] == "/"
  if not opens and at[1] in [*living(), *[g[0] for g in got]] or me.now - one.get("since", me.now) >= (1 if opens and not got else 0.3): return False
  on_row.takes = at
  return True
@on("line")
def _(said):
  if "paths" in said and on_row.takes and on_row.takes == word() and "came" in asked_paths(on_row.takes[1]):
    on_row.takes = None
    if found(): tab()
@widget("list")
def listed():
  got, at = found(), word()
  if me.linked and me.whole and not asked_paths(""): look(paths="", to=view.agent)  # so the first page behind @ stands before he asks
  if (p.of if (p := palette_()) else (at or "?")[0]) not in ("model", "/model"): on_row.levels = {}
  one = (asked_paths if at[0] == "@" else getattr(sorts("complete").get(at[0]), "looks", lambda _: {}))(at[1]) if at else {}
  late = "came" not in one and me.now - one.get("since", me.now) >= 0.3 and text(*shine(f"looking for {one.get('of', 'files')}"), lead="  ")
  if on_row.takes != at: on_row.takes = None
  if not got and "since" in one and "came" not in one and not late: return on_row.drawn  # the one before stands
  on_row.drawn = None
  if not got and (late or one.get("fault")): return plate(late or text((one["fault"], "dim"), cut=True), "fill" if late else "float", edge="level", soft=False)
  if not got and at and (f := (argued(draft.text[:draft.caret]) or [None])[0]) and getattr(f, "none", "") and not call("complete", f, ""): return plate(text((f.none, "dim"), lead="  "), "float", edge="level", soft=False)
  if not got and at and len(at[0]) == 1 and at[0] != "/" and at[1][:1].isalpha() and call("complete", sorts("complete")[at[0]], ""): return plate(text((f"no match for “{short(at[1], 40)}”", "dim"), lead="  "), "float", edge="level", soft=False)
  if not got:
    name = draft.text[1:].split(" ")[0] if draft.text[:1] == "/" and " " in draft.text else ""
    if not name or now.shut or not (one := command_of(name)): return None
    takes, about = one[:2]
    return plate(text((f"/{name} ", "bold"), *((w["name"] + " " if w["must"] else f"{w['name']}={w.get('default') or ''} ", "accent" if w["must"] else "dim") for w in takes), (" " + about, "dim"), cut=True), "float", edge="level", soft=False)
  now.pick %= len(got)
  lo = max(0, min(now.pick - 3, len(got) - 8))
  of = at[0] if len(at[0]) == 1 and not getattr(sorts("complete").get(at[0]), "whole", False) else ""
  long_ = sorted(len(g[0]) for g in got)  # the few longest of many names are cut, so that the words of all others have their room
  wide = min(long_[-1 if len(got) <= 8 or long_[-1] <= 24 else len(got) * 3 // 4] + 4, me.width // 2)
  all_, room_ = got[now.pick][1].replace("**", ""), me.width - 2 * edge() - 4
  cut_ = lambda g: len(g[1].replace("**", "")) > room_ - wide
  whole_ = [] if got[now.pick][3:] or at[1] and got[now.pick][2:] or 2 * sum(map(cut_, got)) < len(got) or not any(map(cut_, got[lo:lo + 8])) else ["", text((short(all_, 2 * room_ - 16) * cut_(got[now.pick]), ""), lead="  "), *[""] * (len(all_) <= room_ - 2)]  # what the row of the chosen one cuts stands below, always as tall
  rows = [named_row(i, name, about, kit[1], at[1]) if kit[1:] else worded_row(i, of, name, about, kit, at[1], wide, at[0] == "/model") for i, (name, about, *kit) in enumerate(got[lo:lo + 8], lo)]
  more = len(usage()) - len(got) if at[:2] == ("/", "") else 0
  on_row.tall = max(len(rows), 8 * bool(late and not at[1]), on_row.tall if "since" in one and ("came" not in one or me.now - on_row.first >= 0.3) else 0)  # what comes later moves no row, since the list stands on the input
  on_row.drawn = plate(column(*rows, *[""] * (on_row.tall - len(rows)), text(("" if late else (f"{len(got)} names" if got[0][3:] else f"{len(got)} found" if at[1] else "") + "   type to find more" * bool(more or got[0][3:] and not at[1]), "faint"), *([("   ", ""), *shine("looking for more")] if late else []), lead="  ") if len(got) > 8 or more or "since" in one else None, *whole_), "fill", pad=0)
  return on_row.drawn

@widget("steers")
def steers(agent, person):
  """Who reads what he types, its model and the effort, as pieces. A press on each opens its choices, and a kit adds its own at the end."""
  one, here = agents.get(agent, {}), agent == view.agent and not person
  model, level = leveled(one.get("model") or "")
  said = [("to ", "dim", "key type @"), (person or agent, "dim" if here else "bold accent", "key type @")]
  level = level or ("default effort" if me.width >= 80 else "effort") * bool(ready(model).get("efforts"))  # also before he chose one
  if not person: said += [("   ", ""), (model or "no model" * me.known, "", *["model"] * here), ("  " if level else "", ""), (level, "dim", *["effort"] * here)]
  return said

def steered(agent, person, soon):
  """The row below what he types."""
  if me.height < 20: return [text(soon)] if soon else []
  here = agent == view.agent and not person
  if not me.whole and here and not soon and "steers" in me.held: return me.held["steers"]  # no model is known yet
  who = payer(agents.get(agent, {})) if me.width >= 70 else ""
  if me.beside and here and any(one[0] == who for one in show("accounts", breadth() - 4) or []): who = ""  # the side marks it there
  said = [one for one in show("steers", agent, person) or [] if isinstance(one, (tuple, list))]
  if draft.python: said, who = said[:2], ""  # no model reads it
  ways = [*toggle(f"mode {'python' if draft.python else 'prompt'}", ("Prompt", "mode prompt"), ("Python", "mode python"), keyed_="ctrl+y"), (" " * (6 if me.width >= 90 else 3), "")]
  if who: left_ = me.width - 2 * edge() - 16 - sum(len(str(one[0])) for one in [*ways, *said]); who = short(who, left_) if left_ >= 8 else ""  # who answers and how much it thinks stand whole, and the account has what is left
  rows = ["", text(*ways, *said, right=soon or (f"  account {who}" if who else "", "faint", "model"), cut=True)]
  if me.whole and here and not soon: me.shown["steers"] = rows
  return rows

@widget("input")
def typed():
  """What this person types. It looks as his message will: a plate with a bar beside it."""
  if a := turned() or faced(): return plate(column(edit(draft.text, draft.caret, hint=f"{'Press enter to answer' if now.pick >= 0 else 'Choose above'}, or write your own words" if not turned() else "Choose above, or type its number" if picks(a) else "Type your answer", most=max(3, me.height // 3), **({"from": draft.start} if picked() else {})), *([""] + [text(("answers ", "dim"), (a.agent, "warn"), right=quiet())]) * (me.height >= 20)), "fill", edge="bar", style="warn")
  goes = aimed(draft.text)
  if now.seek is not None and not asks_keys(): return plate(edit(now.seek, len(now.seek), hint="Find in this session"), "fill", edge="bar", style="warn")
  hint = "You can only read here" if me.may == "read" else f"{view.agent} has finished. A message to it opens it again" if gone(view.agent) else f"Python that runs in {view.agent}" if draft.python else f"Message {view.agent}" + (f" in {short(own_, 24)}" if (own_ := show("session name", "", True)) else "") if view.agent != me.first or begun() or me.back and not me.whole and not fresh() else "Describe a task, or ask anything"
  soon = (p := me.promised) and p[1] > me.now and (again(p[1] - me.now) or ("sent with your last words", "warn")) or quiet()
  return plate(column(edit(draft.text, draft.caret, hint=hint, rest=ghost(), most=max(3, me.height // 3), **({"from": draft.start} if picked() else {}), **({"code": [*([len(part), look_] for part, look_ in python(draft.text[:20000])), [0, ""]]} if draft.python else {})), *steered(goes if goes[:1] not in ("", "@") else view.agent, goes if goes[:1] == "@" else "", soon)), "fill", edge="bar", style="line" if not me.focused else "keyword" if draft.python else "accent")

@widget("offers")
def offered():
  """What else the keys do now, as (key, what, name of the key). A kit adds its own."""
  return []

over_ = types.SimpleNamespace(key=None, got=None, who="", since=0.0, last=0.0)
def ended_now():
  """How the work ended that he asked for last: whether it was stopped, and how long it took."""
  key = view.agent, len(items), len(calls), len(running())
  if key != over_.key:
    over_.key, over_.got, those = key, None, []
    for i in reversed(items):
      if i.sort == "program" and i.call.agent == view.agent: those.append(i.call)
      if i.sort == "talk" and i.who[:1] == "@" and i.agent == view.agent:
        if those and those[0].end is not None: over_.got = [those[0], *programs.get((those[0].agent, those[0].name), [])][-1].error == "stopped", i.at, max([a.end or 0 for a in those] + [b.end or 0 for a in those for b in programs.get((a.agent, a.name), [])])
        break
  return over_.got

@widget("standing")
@once
def standing():
  """What the agent of this view does now and since when, as pieces for the left of the foot, and after its end how long the work took."""
  if not me.known or not me.linked or view.agent not in agents: return []
  rank, _, at, says = stands(view.agent)
  if rank == 1:
    if not now.works or now.works > me.now: return []
    again(1 - me.now % 1)
    runs_, old_ = [a for a in going() if a.agent == view.agent], step_of(view.agent)[1]
    if runs_ and all(own_ := [says_itself(a) for a in runs_]): return [("  ", ""), (own_[0][:1].upper() + own_[0][1:], "dim"), (f" {seconds(int(max(a.lasted for a in runs_)))}", "faint")]  # a kit works for itself, and he asked for nothing
    at = min(at or now.works, over_.since if over_.who == view.agent and me.now - over_.last < 3 else me.now)  # it only grows
    over_.who, over_.since, over_.last = view.agent, at, me.now
    halts_ = runs_ and all(stopper(a) == "you" for a in runs_)  # his press has an answer before the session has done it
    return [("  ", ""), *shine("Stopping" if halts_ else "Working", *["warn"] * bool(halts_), soft=True), (f" {seconds(int(me.now - at))}" if me.now - at >= 1 else "", "faint"), (left_on(old_) if me.width >= 100 else "", "faint")]
  if rank == 2:
    again(1 - me.now % 1)
    those = [*waited(view.agent)]
    said = "waiting for " + "paused " * all(map(told_state, those)) + ", ".join(those) if those else "waiting"
    if says[0][0] == "limit ": said = f"waiting for its limit {says[1][0]}"
    elif says[0][0] == "waits for room": said = f"waiting for room,{says[1][0][1:]}"
    elif len(those) > 2:  # a row of names is longer than the foot, and the list of agents has them
      busy = sum(name in agents and stands(name)[0] == 1 for name in those)
      said = f"waiting, {busy} of {len(those)} agents work" if busy < len(those) else f"waiting, {busy} agents work"
    return [("  ", ""), (short(said, 40).capitalize(), "warn" if " paused " in said or " limit " in said else "dim"), (f" {seconds(int(me.now - at))}" if at and me.width >= 80 else "", "faint")]  # in a narrow window the signs of the input need the place more
  if says != [("idle", "faint")]: return [("  ", ""), ("Waiting for your answer" if any(q.agent == view.agent for q in questions()) else short(pieces(says)[0][0], 40).capitalize(), "warn")]
  if not (got := ended_now()): return []
  halted_, began, end = got
  if me.now - end < 1: again(1.05 - (me.now - end)); return []  # between two steps of one work nothing is running for a moment
  if halted_: return [("  ", ""), ("Stopped, waiting for you", "dim")]
  over, over_.who = me.now - end, ""
  again(60 - over % 60)
  return [("  ", ""), ("Done", "dim"), (f" {seconds(int(over)).split(' ')[0]} ago" if over >= 60 else f" in {seconds(end - began)}" if end - began >= 1 else "", "faint")]  # who comes back later asks since when nothing moves

@widget("counts")
def counts():
  """What else he may want to know, at the right of the foot, as pieces with three blanks between two. A kit adds its own."""
  return []

@widget("foot")
def foot():
  if now.quit > me.now: again(now.quit - me.now); return text(("Press ctrl+c again to close. Work continues in the background.", "warn"), lead="  ")
  if now.halt > me.now: again(now.halt - me.now); return text((f"Press esc again to stop {stops_what(view.agent)}", "warn"), lead="  ", cut=True)
  if me.tip:  # what has no room goes whole, and the way back stands beside it
    tip, does_, way = pieces(me.tip), standing()[1:] if works() else [], [("   esc", "", "key esc"), (f" back to {home()}", "dim", "key esc")] * (view.agent != home())
    long_ = lambda *way: sum(len(one[0]) for one in [*does_, *tip, *way]) > me.width - 2 * edge() - 5
    while len(tip) > 1 and long_(*pieces(way)): tip.pop()
    if does_: way = way[:1] if long_(*pieces(way)) else way; tip = [*does_, ("   ", ""), *tip]  # what it does now keeps its place
    return text(tip, lead="  ", right=way, cut=True)
  if asks_keys(): return hints(("tab", "use this view", "tab"), *[("enter", "send", "enter")] * bool(draft.text))
  if now.seek is not None: return hints(("enter", "older", "enter"), ("down", "newer", "down"), CLOSES, right=shine("searching further back", "warn")[0] if now.looks else (now.none, "warn"))
  if a := turned(): return hints(*[MOVES] * bool(picks(a)), ("enter", "answer", "enter"), ("esc", "write a message instead", "esc"))
  if faced(): return hints(("enter", "answer", "enter"), MOVES, ("ctrl+c", "refuse", "ctrl+c"), ("esc", "write your own words", "esc"))
  if got := found():
    at, (name, *more) = word(), got[now.pick % len(got)]
    if at[0] == "/model": return model_foot(name, "close")
    runs_ = at[0] == "/" and more[1:] != ["similar"] and bool(one := command_of(name)) and not any(w["must"] for w in one[0])
    return hints(("enter", "run" if runs_ else "select" if at[1] != name else "send", "enter"), *[("tab", "insert", "tab")] * runs_, *[MOVES] * (len(got) > 1), CLOSES, right=(f"for {view.agent} in this session", "faint") if at[0] == "/effort" and not runs_ else ("", ""))
  back = [("esc", f"back to {home()}", "esc")] * (view.agent != home())
  offered_ = [one for one in show("offers") or [] if isinstance(one, tuple)]
  sends_, twice = [[one for one in offered_ if one[0].endswith(end)] for end in ("+enter", "esc esc")]
  more_ = [one for one in offered_ if one not in [*sends_, *twice] and one[1] != "sessions"]
  if where.at is not None: return hints(*back, ("ctrl+end", "to the latest", "ctrl+end"), *sends_, *more_, ("pageup", "further back", "pageup"), ("ctrl+f", "find", "ctrl+f"))
  if view.agent in spoken_to(): now.works = now.works and min(now.works, me.now) or me.now  # he asked for it, so its very frame says so
  elif not works() or not begun(): now.works = 0.0  # until the first word the kits begin, and he asked for nothing
  elif not now.works: now.works = me.now + 1  # what ends in a moment is a flash
  if now.works > me.now: again(now.works - me.now)
  stop = [("esc esc", "stop", "")] * bool(0 < now.works <= me.now and not back and (view.agent in spoken_to() or any(stopper(a) != "you" for a in own_work(view.agent)) or any(agent == view.agent for agent, *_ in requests())))
  first_, right_ = [("enter", "run" if draft.python else "send", "enter")] if draft.text else [] if draft.python else [("/", "commands", "type /")], [one for one in show("counts") or [] if isinstance(one, (tuple, list))]
  signs, at = [] if draft.python else [("@", "files", "type @")], next((n for n, one in enumerate(offered_) if one[0] == "ctrl+p"), 99)
  moment_, keeps_ = [one for one in offered_[:at] if one in more_], [*first_, *signs, *offered_[at:at + 1]]  # his first letter moves no key
  typed_ = [*sends_, (own_ := "shift+enter" if me.releases else "ctrl+j", "new line", own_), *[one for one in more_ if one[0] == "ctrl+s"]] if draft.text else []
  if right_ and 2 * edge() + 2 + sum(len(p[0]) for p in [*pieces(right_), *standing()]) + sum(len(keyed(one[0])) + len(one[1]) + 4 for one in [*stop, *back, *keeps_]) > me.width: right_ = []  # what a person can do goes before what he may want to know
  if me.width < 100: keeps_, moment_, typed_ = ([*first_, *signs], [], [*typed_, *keeps_[-1:], *moment_]) if stop else ([*[*first_, *moment_, *signs][:2], *keeps_[-1:]], [], typed_)
  others_ = [*[one for one in more_ if one not in [*typed_, *moment_, *keeps_]], *([] if draft.python else [(sign, what, f"type {sign}") for sign, what in signed()]), ("ctrl+f", "find", "ctrl+f")] if stop else []  # at rest the palette has them
  return hints(*stop, *back, *keeps_, *moment_, *typed_, *others_, last=twice if draft.text and not stop else [], left=standing(), right=[*right_, ("  ", "")] if right_ else None)

def rows():
  """The row of the caret, and where each row of the input begins, as they were last drawn."""
  starts = [r for r in me.rows if r <= len(draft.text)] or [0]
  return max(i for i, r in enumerate(starts) if r <= draft.caret), starts

@key("type", "paste")
def types_(said):
  if on_row.takes and on_row.takes == word() and found(): tab()  # he types on before the list behind `@` came
  if p := picked(): change(*p); draft.start = None
  a = turned() or faced()
  if a and not draft.text:
    was, at = now.digits[1:] if now.digits and now.digits[0] == a.name else ("", me.now)
    if said.isdecimal() and 0 < int(said) <= len(picks(a)): now.pick, now.digits = int(said) - 1, (a.name, was + said, me.now); return
    if me.now - at < 2: said = was + said  # a digit that more follows at once chose nothing: it begins his message
    now.digits = None
  change(draft.caret, draft.caret, said)
  draft.back = 0

@key("enter")
def enter():
  now.digits = None  # a digit that answered begins no message
  if a := turned() or faced():
    if not draft.text and (now.pick < 0 or not picks(a) and a.words[1] != "None"): return notice("choose one first" if picks(a) else "type your answer first", "warn", 4)
    try: answer(a, picks(a)[now.pick][1] if picks(a) and not draft.text else meant(a, whole(draft.text)))
    except ValueError as why: return notice(str(why), "warn")
    return leaves_by()
  if draft.python: return runs_it()
  got, at = found(), word()
  name = (row_ := got[now.pick % len(got)] if got else [""])[0]
  if at and at[0] == "/model" and (way := mending(name or at[1])): fill(""); return order(way)
  if early(got, at): return
  if at and at[0] == "/" and (one := (show("asleep") or {}).get(name or at[1])): fill(""); return one[2]()
  if at and at[0] == "/" and (name or at[1]) in ("model", "effort"): fill(""); return opens_list(name or at[1])
  if got and at[1] != (with_level(name) if at[0] == "/model" else name):
    if at[0] == "@" and row_[3:] == ["agent"] and draft.text.strip() == "@" + at[1]: go(name); return fill("")  # no word for it
    tab()
    if name[-1:] == "/" or at[0] not in ("/model", "/effort") and (at[0] != "/" or row_[2:] == ["similar"] or not (one := command_of(name)) or any(w["must"] for w in one[0])): return  # words mostly follow a skill
  elif got and at[0] == "/" and any(w["must"] for w in (command_of(at[1]) or ([],))[0]): return change(draft.caret, draft.caret, " ")  # it needs a word more, so its choices open
  said = whole(draft.text).strip()
  if not said: return
  if said[0] == "@" and said[1:] in agents: go(said[1:]); return fill("")  # a name alone goes to its view
  if draft.text[:draft.caret].endswith("\\"): return change(draft.caret - 1, draft.caret, "\n")
  stood, sent_ = (draft.text, draft.caret), me.count
  fill("")  # before a command runs, since one can put something there, as /image does
  name = m[1] if (m := re.match(r"/([\w:-]*)(?:\s|$)", said)) else None
  if name is not None and (command_of(name) or not any(n == name for n, *_ in signed_names(name))):
    if not order(said): draft.text, draft.caret = stood; return
  else:
    if view.read: go(view.agent)  # his words stand in the talk
    send(say=said, to=view.agent)
  if me.count > sent_: where.at, where.skip = None, 0  # what he sent stands at the end, and so does its answer
  keeps(said)
  if draft.text: draft.back = 0
  else: leaves_by()
  save()

def runs_it():
  """Run the Python of the draft in the agent of this view. What is not whole yet gets a new line, as in any prompt of Python."""
  said = whole(draft.text)
  last = said[:draft.caret].rpartition("\n")[2]
  try: ast.parse(said); opens_ = last[:1] == " " and bool(last.strip())
  except SyntaxError as why: opens_ = any(word_ in str(why) for word_ in ("never closed", "expected an indented block", "unterminated triple", "unexpected EOF"))
  if opens_: return change(draft.caret, draft.caret, "\n" + " " * (len(last) - len(last.lstrip()) + 2 * (last.rstrip()[-1:] == ":")))
  if not said.strip(): return
  where.at, where.skip = None, 0
  send(command=f"/run {said.strip()}", to=view.agent)
  keeps(f"/run {said.strip()}")
  leaves_by()
  save()

@key("ctrl+y")
def switch():
  """The input takes words, or Python that runs in the agent of this view. Each keeps its own draft."""
  draft.other, text_ = whole(draft.text), draft.other
  draft.python, draft.back, draft.start = not draft.python, 0, None
  fill(text_)
@click("mode")
def _(which):
  if (which == "python") != bool(draft.python): switch()
@tip("mode")
def _(which): return [("Python that runs in this agent, with all its names" if which == "python" else "words for this agent", ""), (f"   press or {keyed('ctrl+y')} " + ("changes to it" if (which == "python") != bool(draft.python) else "changes to the other"), "faint")]

@key("tab")
def tab():
  got, at = found(), word()
  if early(got, at): return
  if got:
    name, end = got[now.pick % len(got)][0], draft.caret
    if at[0] == "/model": name = with_level(name)
    rest = at[0] in ("@", "$") and at[1] and re.match(r"[\w./~:-]*[\w/]|", draft.text[end:])[0]
    if rest and (re.search(r"[/.]\w", at[1] + rest) or any(g[0] == at[1] + rest for g in got)): end += len(rest)  # the caret stood in a name, and no part of it stays behind the new one. A word that he wrote does
    if at[0] == "@" and " " in name: name = f'"{name}' + '"' * (name[-1] != "/")  # so its end can be seen, and a folder stays open
    name += " " * (name[-1:] not in "-/=")
    end += name[-1] == " " == draft.text[end:end + 1]
    return change(at[2] - bool(getattr(sorts("complete").get(at[0]), "whole", False)), end, name)
  if quiet := asks_keys() or next((d for d in dialogs if not getattr(d, "on", True)), None): return dialogs.lift(quiet)
  those = [(a.agent, a.name) for a in questions()] + [None]
  now.answers = those[(those.index(now.answers) + 1) % len(those) if now.answers in those[:-1] else 0]; now.pick = unlit(turned())

@key("shift+enter", "alt+enter", "ctrl+j")
def newline(): change(draft.caret, draft.caret, "\n")
@key("ctrl+g")
def in_editor():
  """Write the draft in the editor of this person, and have it back in the input."""
  if not turned(): do("editor", draft.text)
@on("edited")
def _(said):
  if said != draft.text: change(0, len(draft.text), said); save()  # the file with it goes

@key("*")
def moves(name, *x):
  if name == "left" and leveler(-1): return
  if name == "end" and where.at is not None and not draft.text: return press("ctrl+end")
  if got := edits(draft.text, draft.caret, name):
    now.digits = None
    if name in TAKES: return change(*(picked() or got[:2]))
    draft.caret = got[0]; return
  if name not in ("up", "down"): return False
  step = -1 if name == "up" else 1
  if (a := turned() or faced()) and picks(a): now.pick = (now.pick + step) % len(picks(a)) if now.pick >= 0 else 0; return
  if found(): now.pick += step; return
  at, starts = rows()
  if not 0 <= at + step < len(starts): return older(-step)
  end = starts[at + step + 1] - 1 if at + step + 1 < len(starts) else len(draft.text)
  draft.caret = min(starts[at + step] + draft.caret - starts[at], end)

@key("esc")
def escape():
  at = word()
  if at and found(): now.shut = at[0] + at[1]; return
  if turned(): now.answers = None; return
  if a := faced(): now.aside = a.agent, a.name; return
  held = next((k for k, one in state("sent").items() if one["text"] and not one["got"] and not me.linked), None)
  if held and not draft.text:
    one = state("sent").pop(held)
    if "command" in one["line"] and one["line"].get("to") in agents: go(one["line"]["to"])  # a command goes to the agent in view
    back(one, "")
    return notice("not sent: your message is back in the input")
  if where.at is not None and not draft.text and now.halt <= me.now and not going(): where.at, where.skip = None, 0
  if view.agent != home(): return go(home())
  if not (mine := own_work(view.agent)): return
  if now.halt > me.now: now.halt = 0.0; return halt(mine)
  now.halt = me.now + 4  # long enough to read what it asks

@on("key", "type", "paste", "click")
def _(name="", *_): now.halt, now.quit = now.halt * (name[-3:] == "esc"), now.quit * (name[-6:] == "ctrl+c")  # until he does something else

stops = state("stops")  # what this person stopped, by its agent: the log says that something was stopped, and not by whom

@wrap("says")
def _(below, said):
  if one := said.get("stop"):  # with what runs for it now: by the name of the room alone all that it begins later would count as stopped
    to = said.get("to") or me.first
    stops[to], me.dirty = [*stops.get(to, []), one, *(a.name for a in going(True) if (a.agent, a.by) == (to, one))][-200:], True
  return below

def refuse(a):
  """End a question with no answer. Its program ends there, and its agent waits for his words."""
  send(stop=a.name, to=a.agent)
  notice(f"refused: {short(re.sub(r'[*`#]', '', str(a.words[2])).strip(), 60)}", "warn")

def halt(those):
  """Stop calls, with each request of which nothing else runs: its questions to people end too, and its agent waits for a person."""
  rest = {(a.agent, a.by) for a in going(True) if a not in those}
  for a in those: stops[a.agent], me.dirty = [*stops.get(a.agent, []), a.name][-200:], True
  for who, id in dict.fromkeys((a.agent, a.by if a.by and (a.agent, a.by) not in rest else a.name) for a in those): send(stop=id, to=who)
  tells_stop(those)

def stopper(a):
  """Who stopped a call: you, or the agent that took back the request for which it ran. Else nobody that is known."""
  if a.name in stops.get(a.agent, []): return "you"
  if who := getattr(a, "stopped", ""): return "you" if who == "@" + me.who else who.removeprefix("@")
  one = asked.get((a.agent, a.by)) or {}
  return one["who"] if one.get("why") == "stopped" and one.get("who") in agents else ""

def stopped_by(a):
  who = stopper(a)
  if a.kind == "ask" and str(a.words[0])[:1] == "@" and who == "you": return "refused"
  return f"stopped by {who}" if who else "stopped"

def left(agent):
  """What he stopped in an agent and has not spoken of to it since."""
  if not stops.get(agent) or any("say" in p["line"] and p["line"].get("to") == agent for p in state("sent").values()): return []
  spoke = next((i.at for i in reversed(every) if i.sort == "talk" and i.agent == agent and i.who[:1] == "@" and not getattr(i, "plain", False)), 0)
  return [a for name in stops[agent] if (a := calls.get((agent, name))) and (a.end is None or a.error == "stopped" and a.end > spoke)]  # one whose end the session has not told yet is stopped too

def goes_on(agent=""):
  """Let go on what he stopped, by a word to its agent, or to the one of them that had asked it. It gives the agents that go on."""
  those = {m: got for m in ([agent] if agent else list(stops)) if (got := left(m))}
  again_ = {a.words[0] for got in those.values() for a in got if a.kind == "ask"}
  first = [m for m in those if m not in again_] or [*those]
  for m in first:
    told = []
    for a in those[m]:
      what = f"the question to {a.words[0]}: {short(str(a.words[2]), 80)}" if a.kind == "ask" else f"`{short(' '.join(str(a.words[0]).split()), 80)}`" if a.kind == "bash" else short("".join(s for s, _ in pieces(label(a))), 80)
      told.append("what you were writing" if a.kind == "reply" else what)
    send(say=f"Go on with what I stopped: {', '.join(told)}. See first what of it is done already, then do only what is left.", to=m)
  halts.those = []
  return first

# Search.

def words_of(i):
  if i.sort == "program": return " ".join([str((i.call.value or [""])[0]), *(f"{' '.join(map(str, a.words))} {a.value}" for a in programs.get((i.call.agent, i.call.name), []))])
  return i.call.words[2] if i.sort == "ask" else i.text

def find(step):
  """Go to the next place that holds what is sought, back in time when step is 1. Where none is left, older entries are asked for."""
  sought, key, n = now.seek.lower(), *(now.hit or ("", 0))
  now.none, now.looks = "", False
  if not sought: return
  if key and not now.to and 0 <= n + step < me.hits: return meets(key, n + step, step)
  at = next((n for n, i in enumerate(items) if i.key == (now.past or key)), len(items))
  while 0 <= (at := at - step) < len(items):
    i = items[at]
    if sought not in words_of(i).lower(): continue
    was = folds.get(i.key)
    if i.sort == "program": folds[i.key] = "whole"
    if show(i.sort, i): return meets(i.key, 0 if step > 0 else 1 << 30, step, was)
    folds[i.key] = was
  now.looks = step > 0 and bool(behind())
  if now.looks: now.past = items[0].key if items else ""; more()
  else: now.none = f"nothing {'older' if step > 0 else 'newer'}" if now.hit else f"no match for “{short(now.seek, me.width // 4)}”"

def meets(key, n, step, was=None):
  """Bring what is sought into sight: the so many-th from the end of an item. A program opens for it, and folds again after."""
  if now.hit and now.hit[0] != key: folds[now.hit[0]] = now.fold
  if not now.hit or now.hit[0] != key: now.fold = was
  now.hit, now.hold, now.to, now.past, me.dirty = (key, n), key, step, "", True
  where.at, where.skip, me.drew = next(n for n, i in enumerate(items) if i.key == key), 0, None
  below()

@key("ctrl+f")
def search(said=""):
  def anew(said): now.seek, now.hit, now.past, now.none = said, None, "", ""; find(1)
  def dialog(name, *x):
    match name:
      case "enter" | "up" | "ctrl+f": find(1)
      case "down" | "shift+enter": find(-1)
      case "esc" | "ctrl+c": now.seek, now.hit, now.looks, now.full = None, None, False, True; dialogs.remove(dialog)
      case "wheelup" | "pageup": scroll(3)
      case "wheeldown" | "pagedown": scroll(-3)
      case _ if (said := edit_by(now.seek, len(now.seek), name, *x)[0]) != now.seek: anew(said)
  anew(said)
  dialogs.append(dialog)

@on("marked")
def marked(rows):
  """Copy what a drag went over as it was written: a line over several rows is one again, and all rows begin at one edge."""
  edge_, said, joined = min((lead for row_, _, lead, _ in rows if row_), default=0), "", None
  for n, (row_, joins, _, start) in enumerate(rows):
    said += "\n" * (n > 0) + row_[max(edge_ - start, 0):] if joined is None else joined + row_.lstrip()
    joined = joins
  signs = "".join(sign for sign, _ in SORT_SIGNS.values()).replace("$", "")
  copy(re.sub(rf"[{signs}](?=[\w.~/\"])", "@", said))  # a name stands on the page with the sign of its kind
@key("alt+c")
def again_():
  """Copy again what you copied last."""
  copy(now.marked) if now.marked else notice("nothing was copied yet", "warn")

@key("ctrl+c")
def interrupt():
  if p := picked(): return copy(draft.text[p[0]:p[1]])
  if draft.text: keeps("/run " * draft.python + whole(draft.text)); return leaves_by()
  if a := turned() or faced(): return refuse(a)
  if now.quit > me.now: return closes()  # the row at the foot said already that what runs goes on
  now.quit = me.now + 2

@key("ctrl+d")
def leave():
  if draft.text: return change(draft.caret, beside(draft.text, draft.caret, 1))
  return quit()

# What a press, a rest of the pointer and the second button do on each thing.

@click("dialog")
def _(_): tab()
@click("answer")
def _(which): now.answers = tuple(which.split(" ")); now.pick = unlit(turned())
@click("pick")
def _(which):
  i, agent, name = which.split(" ")
  answer(calls[agent, name], picks(calls[agent, name])[int(i)][1])
def item_of(which):
  """The item of a program by the names in a thing of it."""
  agent, name = which.split(" ")[:2]
  return next((i.key for i in items if i.sort == "program" and i.call.agent == agent and (i.call.name == name or any(b.name == name for b in programs.get((agent, i.call.name), [])))), "")
@click("open", "line")
def _(which):
  key, (agent, name, *line) = item_of(which), which.split(" ")
  if line[1:]: folds[f"{agent} {name} {line[0]}"] = folds[f"{agent} {line[1]}"] = True  # one of several calls of a line
  else: folds[which] = not (stands_open(which, calls_at(which), key) if line else folds.get(which))
  hold(key)
@click("more")
def _(key): folds[key] = not folds.get(key); hold(key)
@click("part")
def _(which):
  folds["part " + which] = not folds.get("part " + which, which[0] == "1")
  hold(next((i.key for i in reversed(items) if which[2:] in short(words_of(i), 1 << 20)), ""))
@click("whole")
def _(which): folds[which] = "whole"; hold(which)
@click("key")
def _(which):
  name, _, x = which.partition(" ")
  press(name, x) if x else press(name)
@click("halt")
def _(which):
  agent, _, name = which.partition(" ")
  halt([a for a in going(True) if a.agent == agent and (name in ("", a.name) or a in programs.get((agent, name), ()))])
@click("take")
def _(i):
  now.pick = int(i)
  enter() if (word() or "?")[0] in ("/", "/model", "/effort") else tab()
@click("model")
def _(_): opens_list("model")
@click("effort")
def _(_): opens_list("effort")
@tip("whole")
def _(_): return [("click to show each step", "faint")]
@click("clip")
def _(said): copy(said)
@tip("clip")
def _(said): return [(said, ""), ("   click to copy", "faint")]
@click("folder")
def _(_): copy(folder_of(view.agent))
@click("link", "file")
def follow_link(where): show("opens", where) or do("open", where if "://" in where else re.sub(r":\d+$", "", where))  # a kit can take it

def shown_as(which):
  item = next((i for i in items if i.key == which), None)
  return item, getattr(item, "how", "short")

@click("fold")
def folded(which):
  item, how = shown_as(which)
  folds[which] = {"short": "shut", "whole": "shut"}.get(how, "short")
  hold(which)

@widget("anew")
def set_by(i):  # what `/clear` set aside, with its hour. A press opens it, a second one brings it back to the agent
  own, what = f"{i.agent} {i.back}", f"{many(i.many, 'message')} set aside" if i.many else "what was said since is set aside"
  line = text((what, "dim"), ("   restore  ", "faint", f"unclear {own}"), rest=("─", "line"), right=(f"  {clock(i.at)}", "faint"), lead=icon("open" if state("anew").get(own) else "folded"), cut=True, on=f"anew {own}")
  return column("" if i is not items[0] else None, line)
@click("anew")
def _(own): agent, back_ = own.split(" "); unfold(agent, int(back_))
@click("unclear")
def _(own): agent, back_ = own.split(" "); send(command=f"/clear back {back_}", to=agent)
@tip("anew")
def _(own): return [("click to hide it" if state("anew").get(own) else "click to read it", ""), ("   the agent does not know it", "faint")]
@tip("unclear")
def _(own): return [(f"/clear back {own.split()[1]}", ""), ("   the agent knows it again, and what was said since is set aside", "faint")]

@click("came")
def _(which):
  """A press on what failed opens its program, and there what that command wrote."""
  key, _, line = which.rpartition(" ")
  a = shown_as(key)[0].call
  folds[key] = "short"; folds[f"{a.agent} {a.name} {line}"] = True
  hold(key)

@click("leads")
def _(which):
  """To words in an item, as KEY WORDS: it opens for them, and they are lit for a moment."""
  key, _, said = which.partition(" ")
  folds.update({key: "whole", "gather " + gathers()[1].get(key, key): True}); now.hit, now.aim = None, (said or str(shown_as(key)[0].call.value[0]).split("\n")[0][:24], me.now + 4)
  if any(i.key == key for i in items): meets(key, 0, 1)

def calls_at(which):
  agent, name, *line = which.split(" ")
  return [a for a in programs.get((agent, name), []) if a.line == int(line[0]) and a.name in (line[1:] or [a.name]) and not hidden_(a)] if line else [calls[agent, name]]

@tip("when")
def _(at): return when(float(at))

@tip("line", "open")
def _(which):
  if not (those := calls_at(which)): return [("click to fold the line" if folds.get(which) else "click to show all of the line", "faint")]
  one = those[0]
  came = (stopped_by(one) if one.error == "stopped" else plain(str(one.error))) if one.error else "" if one.end is None else f"exit {one.value[0]}  {wrote(one)[1]}".removeprefix("exit 0  ") if one.kind == "bash" and one.value else told_value(one.value, 160) if one.value is not None and one.kind not in ("read", "write", "files") else ""
  first = str(calls[one.agent, which.split()[1]].value[0]).split("\n")[one.line - 1].strip() if which.count(" ") > 1 else str(one.words[0])
  return [(f"{when(one.at)}  ", "dim"), (seconds(max(a.lasted for a in those)), "dim"), (f"  {short(' '.join(came.split()), 200)}" if came else "", "" if not one.error else "dim" if one.error == "stopped" else "bad"), (f"  {short(first, 400)}", "dim" if came else "")]
@tip("fold")
def _(which):
  if not (one := shown_as(which)[0]): return []  # he went to another view, and the pointer rests where the program stood
  a = one.call
  return [("click to open" if one.how == "shut" else "click to fold", ""), (", right-click for more", "dim"), ("   " + (show("whence tip", a) or "") * (one.how == "shut"), "dim"), (f"   {when(a.at)}  written in {seconds(a.end - a.at)} by {version(a) or a.words[0]}", "faint")]
@tip("came")
def _(_): return [("click to see what it wrote", "faint")]
@tip("file")
def _(where): return [(where if where[:1] in "/~" else f"{me.folder}/{where}", ""), ("   click to open", "faint")]
@tip("link")
def _(where): return [(where, "link"), ("   click to open", "faint")]
@tip("halt")
def _(_): return [("click to stop", "")]
@tip("folder")
def _(_): return [(at := folder_of(view.agent), ""), ("   click to copy", "faint"), *[(f"   the session began in {homed(me.folder)}", "faint")] * (at != homed(me.folder))]
@tip("model")
def _(_): return [(agents.get(view.agent, {}).get("model") or "no model", ""), ("   click to choose another", "faint")]
@tip("effort")
def _(_): return [("effort, how much it thinks", ""), ("   click to choose another", "faint")]
@tip("bar")
def _(_): return [("drag to scroll", "faint")]

def quote(said): change(draft.caret, draft.caret, said)

@menu("line", "open")
def _(which):
  a = calls_at(which)[0]
  wrote = plain(str(a.value[1] if a.kind == "bash" and a.value else a.value or a.error or ""))
  return [[" ".join(str(a.words[0]).split()), None], ["copy the input", lambda: copy(str(a.words[0]))], ["copy what it gave", lambda: copy(wrote)], ["add to my message", lambda: quote(f"`{a.words[0]}` ")]] + [["stop it", lambda: halt([a])]] * (a.end is None)
@menu("fold")
def _(which):
  a = shown_as(which)[0].call
  return [["This program", None], ["expand", lambda: (folds.update({which: "whole"}), hold(which))], ["collapse", lambda: (folds.update({which: "shut"}), hold(which))], ["copy the code", lambda: copy(str((a.value or [""])[0]))], ["copy what it printed", lambda: copy(plain(a.printed))]]
@menu("file")
def _(where): return [["open it", lambda: follow_link(where)], ["copy its path", lambda: copy(where)], ["add to my message", lambda: quote(f"@{where} ")]]
@menu("link")
def _(url): return [["open it", lambda: follow_link(url)], ["copy it", lambda: copy(url)], ["add to my message", lambda: quote(url + " ")]]
@menu("halt")
def _(which): return [["What runs", None], ["stop it", lambda: pressed(f"halt {which}")], *[[f"stop all {all_work()}", lambda: halt(his_work())]] * (len({a.agent for a in his_work()}) > 1)]

@on("menu")
def offers(name, x, y):
  """Open the actions of a thing where it stands, or of the one for which a row of ctrl+p stands."""
  shut_menu()
  if name[:6] == "choose" and palette_(): name = next((one.thing for one in fitting()[int(name[7:]):]), "")
  what, _, rest = name.partition(" ")
  those = [pair for one in brought.get(("menu", what), []) for pair in call(f"menu of {what}", one[3], rest) or []] + [["copy the last answer", copy_], ["find in this session", search]] * (what not in ("line", "open", "fold", "file", "link", "halt", "login"))
  called = next((label_ for label_, f in those if not f), near_end(rest) if what in ("file", "link", "agent") else "This session")
  now.menu = types.SimpleNamespace(x=x, y=y, called=short(called, 40), those=[(s[:1].upper() + s[1:], f) for s, f in those if f], pick=0)
  dialogs.append(menus)

def shut_menu():
  now.menu = None
  if menus in dialogs: dialogs.remove(menus)

def menus(name, *x):
  """The keys while a menu is open. A press beside it shuts it."""
  m = now.menu
  match name:
    case "up" | "wheelup": m.pick = (m.pick - 1) % len(m.those)
    case "down" | "wheeldown" | "tab": m.pick = (m.pick + 1) % len(m.those)
    case "enter": f = m.those[m.pick][1]; shut_menu(); f()
    case _: shut_menu()
menus.lasts, menus.shuts = False, lambda what: what != "do" and (shut_menu(), True)

@click("do")
def _(i): now.menu.pick = int(i); menus("enter")

@widget("menu")
def menu_():
  if not (m := now.menu): return None
  rows = [text((label_, "bad" * bool(re.match("(Stop|Remove|Retire|Drop|End)\\b", label_))), lead=" ", fill="pick" if i == m.pick else "", on=f"do {i}") for i, (label_, _) in enumerate(m.those)]
  return above(m.x, m.y + 1, column(plate(column(text((m.called, "dim"), lead=" ", right=("  esc", "faint")), *rows), "float", pad=1, soft=False), on="tell float"), w=max(len(said) for said in (m.called + "  esc", *(one for one, _ in m.those))) + 6)

# The text of the input under the mouse, and the bar beside the room.

@on("caret")
def pointed(at, how):
  if d := taker(): return isinstance(d, Dialog) and setattr(d, "caret", min(at, len(d.value)))
  at = min(at, len(draft.text))
  if how == "drag": draft.start = draft.caret if draft.start is None else draft.start; draft.caret = at; return
  draft.start = None
  if how == "word": draft.start = len(re.search(r"\w*$", draft.text[:at])[0]) * -1 + at; at += len(re.match(r"\w*", draft.text[at:])[0])
  if how == "line": draft.start = draft.text.rfind("\n", 0, at) + 1; at = (draft.text + "\n").find("\n", at)
  draft.caret = at

def picked():
  """The part of the draft that is selected, as where it begins and ends, or None."""
  return None if draft.start is None or draft.start == draft.caret else tuple(sorted((min(draft.start, len(draft.text)), draft.caret)))

@on("key", "type", "paste")
def unpick(name):
  if name[:6] != "shift+" and name not in ("ctrl+c", "ctrl+x"): draft.start = None

@key("shift+left", "shift+right", "shift+home", "shift+end", "shift+up", "shift+down", "shift+alt+left", "shift+alt+right", "alt+shift+left", "alt+shift+right")
def _(): pass
@on("key")
def selects(name):
  if name[:6] != "shift+" and "shift+" not in name or name in ("shift+enter", "shift+tab", "shift+backspace"): return
  if draft.start is None: draft.start = draft.caret
  moves(name.replace("shift+", ""))
@key("ctrl+x")
def _():
  if p := picked(): copy(draft.text[p[0]:p[1]]); change(*p); draft.start = None

@on("pull")
def pulled(rows_): scroll(rows_)

@widget("spanned")
def spanned(at=None):
  """How many rows all of the room has, and how many of them are below the screen, or below the item at a place."""
  many = lambda of: sum(of) + of.count(-1) * (1 + usual())
  return many(heights), many(heights[at + 1:]) if at is not None else 0 if where.at is None else many(heights[where.at + 1:]) + where.skip

@on("bar")
def dragged(row_, of):
  high, (total, _) = me.room, spanned()
  below = round((of - row_) / of * max(total - high, 0))
  stand(len(items) - 1, below)

@on("refused")
def back(one, why):
  to = (one or {}).get("line", {})
  if (own := to.get("command")) and own not in past.said and not SECRET.search(own): return  # he pressed for it and never typed it
  if one and (to.get("to") == view.agent or fronted(one["text"])[0]): to = {"say": ""}  # the words alone lead there again
  if one and one["text"] and not draft.text:
    fill((to.get("for") or "@" * bool(to.get("to")) + to.get("to", "")) + " " * bool(to.get("for") or to.get("to")) + one["text"] if "say" in to else one["text"])
    now.shut = "".join((word() or [draft.text])[:2])  # its list would lie over the line that says why
  line = (one or {}).get("line", {})
  a, own = calls.get((line.get("to"), line.get("answer"))), line.get("value")  # his words come back into the input: the answer was late
  if a and own is not None and type(own) is not bool and own not in [v for _, v in picks(a)]:
    keeps(str(own))  # the arrow up finds it too
    if not draft.text: fill(str(own))
    elif not by.text: by.text, by.python = str(own), False
    else: notice(f"Your answer is kept: {keyed('up')} in an empty input brings it back", "warn", 20)

@command
async def quit():
  """Close this window. The session goes on without it."""
  busy = [*dict.fromkeys(a.agent for a in his_work() if a.kind != "ask")]  # what a kit does for itself is no work to ask him about
  windows = next((p.get("windows") or 1 for p in me.people if p["name"] == "@" + me.who), 1)  # another window of his may stand open
  if busy and me.linked and me.may != "read" and windows < 2:
    one = len(busy) == 1
    ways = [f"Keep {'it' if one else 'them'} running", *[f"Pause {'it' if one else 'them'} until I type /resume"] * bool(command_of("pause")), f"Stop {'it' if one else 'them'} now"]
    got = await choose(f"{busy[0] if one else many(len(busy), 'agent')} {'is' if one else 'are'} still working", ways)
    if got is None: return
    if got[:5] == "Pause":
      for agent in busy: send(command="/pause", to=agent)
    if got[:4] == "Stop": halt([a for a in his_work() if a.agent in busy])
  closes()
def closes():
  save()
  do("quit")

@command
def stop(name="", agent=""):
  """End what runs: one call by its name, all that an agent does, or everything."""
  if name == "everything" and len({a.agent for a in his_work()}) > 1: return stop_all()
  which = his_work() if name == "everything" else [a for a in running() if a.name == name] if name else own_work(agent or view.agent)
  if not which: return notice(f"nothing named {name} is running" if name not in ("", "everything") else "nothing is running", "warn")
  halt(which)
stop.words = {"name": "what runs", "agent": "agent"}

@command
def resume(agent=""):
  """Go on with what you stopped, or with what is paused."""
  if agent and agent not in agents: return notice(f"no agent is named {agent}", "warn")
  if states(agent or view.agent): return pressed(f"goes {agent or view.agent}")
  if not goes_on(agent): notice(f"there is nothing to resume{f' in {agent}' * bool(agent)}", "warn")
resume.words = {"agent": "agent that stands still"}

@command
def find_(said=""):
  """Find a text in this session, back in time. ctrl+f does the same."""
  search(said)

@command
def copy_(what=""):
  """Copy the last thing that an agent said. A drag of the mouse copies any part, and /copy again takes what was copied last."""
  if what: return again_()
  last = next((i for i in reversed(items) if i.sort == "talk" and i.who in agents), None)
  if not last: return notice("no agent has replied yet", "warn")
  copy(last.text)

@command
def help():
  """See what you can do here, with its key, and find the rest by a few letters."""
  do_()

@click("kit")
def _(name): order(f"/config kits.{name}")
