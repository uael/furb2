"""spending in the window: /spending, or a press on a price, shows what today and the last seven days cost, by agent, session, account, model and hour, and who uses up each limit."""
own = state("spending", by="agent", week=False, only=[], on=None, first=0)  # only: what he went into, each as [by, name]
cache = types.SimpleNamespace(key=None, rows=[])
BY = {"agent": "Agents", "session": "Sessions", "account": "Accounts", "model": "Models", "hour": "Hours", "limit": "Limits", "wish": "Features"}
AT = {"hour": 0, "session": 1, "account": 3, "model": 4}  # where it stands in a row of look.py
PRICE = re.compile(r"(?:all agents )?\$[\d,]+\.\d\d")

def midnight(): return int((me.now + me.offset) // 86400 * 86400 - me.offset)
def told():
  """What look.py says. It reads the log of each agent, so it is asked once in a minute, and sooner while its time did not reach all."""
  said = {"since": midnight()}
  got = look(kit="spending", said=said)
  if (one := seen.get(json.dumps({"kit": "spending", "said": said}))) and one["at"] == me.now and "why" not in (got or {}) and not (got or {}).get("late"): one["at"] += 50
  return got

def limit(got):
  """The limit that he went into, or None."""
  return next((one for one in got["limits"] if own.only and own.only[0] == ["limit", named(got, "limit", one)]), None)

def named(got, by, row):
  """What a row is counted under. An agent goes with its session, since each session has a main."""
  names = got["names"]
  if by == "agent": return f"{names[row[1]]}\t{names[row[2]]}"
  if by == "limit": return f"{names[row[0]]}\t{row[1]}"
  if by == "hour": return str(row[0] if not own.week else midnight() + (row[0] - midnight()) // 86400 * 86400)
  return names[row[AT[by]]]

def sums(got):
  """Each name with [replies, covered by a subscription, to pay, replies that told no price], the largest first and hours by the clock."""
  key = id(got), midnight(), own.by, own.week, json.dumps(own.only)
  if key == cache.key: return cache.rows
  made = {}
  if one := limit(got):
    for session, agent, usd in one[5]: made[f"{got['names'][session]}\t{got['names'][agent]}"] = [0, usd, 0, 0]
  elif own.by != "limit":
    for row in got["rows"]:
      if row[0] < midnight() and not own.week or any(named(got, by, row) != name for by, name in own.only): continue
      sum_ = made.setdefault(named(got, own.by, row), [0, 0, 0, 0])
      for n in range(4): sum_[n] += row[5 + n]
  cache.key, cache.rows = key, sorted(made.items(), key=(lambda one: -int(one[0])) if own.by == "hour" else lambda one: (-one[1][1] - one[1][2], -one[1][0]))
  return cache.rows

def ways():
  """By what the list can be told now: not by what he went into already."""
  gone = {by for by, _ in own.only}
  return [] if "limit" in gone else [by for by in BY if by not in gone and not (gone and by in ("limit", "wish")) and not ("agent" in gone and by == "session")]
def deeper():
  """What a press on a row shows next, or None."""
  return "" if own.by == "limit" else None if own.by == "wish" else next((by for by in ("agent", "model", "account", "hour", "session") if by in ways() and by != own.by and not (by == "session" and own.by == "agent")), None)

def came(got):
  """What people asked for here and got in the days that he looks at."""
  return [one for one in got["wishes"] if one[3] >= midnight() - 6 * 86400 * own.week]
def lasted(seconds):
  minutes = round(seconds / 60)
  return f"{minutes} min" if minutes < 60 else f"{minutes // 60} h {minutes % 60} min" if minutes < 1440 else f"{minutes // 1440} d {minutes // 60 % 24} h"
def tokens(n): return f"{n / 1e6:.0f}M" if n >= 1e7 else f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k"

def part(share): return "< 1%" if share < 0.005 else f"{share:.0%}"
def money(usd): return "" if not usd else f"${usd:,.2f}" if usd >= 0.005 else "< $0.01"
def clock(at, how="%a %H:%M"): return time.strftime(how, time.localtime(at + me.offset))
def spans(kind): return kind.replace("five_hour", "5 h").replace("seven_day", "week").replace("_", " ")
def called(by, name, here):
  """How a name stands in a list, and what goes with it."""
  one, _, two = name.partition("\t")
  tail = lambda path: path.rstrip("/").rpartition("/")[2] or path
  if by == "agent": return two, "in this session" if one == here else f"in {tail(one)}"
  if by == "limit": return one or "no name", spans(two)
  if by == "session": return tail(name), "this one" if name == here else ""
  if by == "hour": return (clock(int(name), "%H:00") if not own.week else "today" if int(name) == midnight() else clock(int(name), "%a %d %b")), ""
  return name or "unknown account", ""

def listed(got):
  """The rows as (name, its label, what goes with it, pieces of the bar as (style, share of the longest), [numbers at the right])."""
  if own.by == "limit" and not own.only:
    those = sorted(got["limits"], key=lambda one: (got["names"][one[0]], one[3]))
    ink = lambda share: "warn" if share >= 0.8 else "dim"  # as the side says it
    return ["used", "resets"], [(named(got, "limit", one), *called("limit", named(got, "limit", one), ""), [(ink(one[2]), one[2]), ("line", 1)], [(f"{one[2]:.0%}", ink(one[2])), (clock(one[3]), "dim")]) for one in those]
  if own.by == "wish":
    most = max((one[3] - one[2] for one in came(got)), default=0) or 1
    return ["took"], [(one[0], " ".join(one[1].split()), "", [("dim", (one[3] - one[2]) / most)], [(lasted(one[3] - one[2]), "")]) for one in came(got)]
  rows = sums(got)
  whole, most = sum(s[1] + s[2] for _, s in rows), max((s[1] + s[2] for _, s in rows), default=0) or 1
  heads = [head for head, there in (("covered", any(s[1] for _, s in rows)), ("to pay", any(s[2] for _, s in rows)), ("no price", any(s[3] for _, s in rows)), ("share", whole)) if there]
  for less in "share", "no price":  # the numbers get half of a row at most, and what tells least goes first
    if less in heads and sum(WIDTH[head] for head in heads) > inside() // 2: heads.remove(less)
  def numbers(s):
    of = {"covered": (money(s[1]), "dim"), "to pay": (money(s[2]), ""), "no price": (many(s[3], "reply").replace("replys", "replies") if s[3] else "", "faint"), "share": (part((s[1] + s[2]) / (whole or 1)) if s[1] + s[2] else "", "faint")}
    return [of[head] for head in heads]
  return heads, [(name, *called(own.by, name, got["here"]), [("dim", s[1] / most), ("", s[2] / most)], numbers(s)) for name, s in rows]

def inside(): return me.width - 2 * edge() - 4  # the words stand two columns within the ground of a row, on both sides
def told_(*pieces, right=None, **o): return text(*pieces, lead="  ", right=[*(right or []), "  "], **o)
def widest(rows, heads):
  """The columns of the names: what the longest needs, while the numbers have theirs. In a narrow window the bar goes first, since names cut alike tell no row from another."""
  return min(inside() - sum(WIDTH[head] for head in heads) - 2, inside() - 26 if own.by == "wish" else 44, max(len(label) + len(note) + 4 for _, label, note, _, _ in rows))
def line(one, heads, size, on):
  """One row: its name, a bar when there is room, and its numbers in columns. A name that is too long is cut, and where it belongs stays."""
  name, label, note, bar, numbers = one
  note = f"  {short(note, 16)}" if note and size >= len(note) + min(len(label) + 4, 14) else ""
  label = short(label, size - 2 - len(note))
  room, drawn = inside() - size - sum(WIDTH[head] for head in heads) - 2, []
  for style, share in bar if room >= 8 else []:
    left = room - sum(len(said) for said, _ in drawn)
    drawn.append(("━" * min(left, max(round(room * share), share > 0)), style))
  return told_((label, "bold" if on else ""), (note, "faint"), " " * (size - len(label) - len(note)), *drawn, right=[(f"{said:>{WIDTH[head]}}", style) for head, (said, style) in zip(heads, numbers)], cut=True, rest=" ", fill="mark" if on else "", on=f"cost {name}")
WIDTH = {"covered": 11, "to pay": 10, "no price": 13, "share": 7, "used": 7, "resets": 12, "took": 13}

def headed(got):
  """The title and what it comes to. What he has to pay stands first and alone in bold, so that nobody takes a list price for a bill."""
  into = [piece for by, name in own.only for piece in ((" › ", "faint"), (" ".join(filter(None, called(by, name, got["here"]))), ""))]
  chosen = lambda on: "bold accent" if on else "dim"
  one, listed_ = limit(got), own.by in ("limit", "wish") and not own.only
  span = [] if own.by == "limit" or one else [("today", chosen(not own.week), "costing today"), "   ", ("7 days", chosen(own.week), "costing week")]
  _, covered, pays, unknown = [sum(s[n] for _, s in ([] if listed_ else sums(got))) for n in range(4)]
  title, below = [("Spending", "bold"), *into], []
  if own.by == "wish":
    if done := came(got):
      took, (used, _, usd) = sorted(one[3] - one[2] for one in done), [sum(day[n] for day in got["spent"][:7 if own.week else 1]) for n in range(3)]
      title.append((f"  {lasted((took[(len(took) - 1) // 2] + took[len(took) // 2]) / 2)} from wish to done", "bold"))
      below = [(f"{many(len(done), 'thing')} asked for here {'is' if len(done) == 1 else 'are'} finished{', half of them sooner' * (len(done) > 1)}. All work of this folder took {tokens(used / len(done))} tokens for each{f', {money(usd / len(done))} at list price' * bool(usd)}.", "dim")]
  elif listed_: below = [("How much of each limit is used. Click to see by whom.", "dim")]
  elif one: below = [(f"{one[2]:.0%} used, resets {clock(one[3])}. furb spent {money(covered) or 'nothing'} there since {clock(one[4])}, at list price.", "dim")]
  else:
    if covered or pays: title.append((f"  {money(pays)} to pay" if pays else "  nothing to pay", "bold"))
    said = f"{money(covered)} covered by subscriptions, at list price" if covered else ""
    if said and sum(len(p[0]) for p in title) + len(said) + 21 <= inside(): title.append((f"   {said}", "dim"))
    elif said: below.append((f"{said}. ", "dim"))
    if unknown: below.append((f"No price is known for {many(unknown, 'reply').replace('replys', 'replies')}.", "dim"))
  return [told_(*title, right=["  ", *span] if span else None, cut=True)] + [told_(*below)] * bool(below) + missing(got)

def missing(got):
  """Whose past is in no sum, and why."""
  left, late = got["left"], got["late"]
  whole = all(re.search("not a database|malformed", why) for _, _, why in left)
  who = ", ".join(" ".join(called("agent", f"{session}\t{agent}", got["here"])) for session, agent, _ in left[:3]) + f" and {len(left) - 3} more" * (len(left) > 3)
  few = lambda n: f"{many(n, 'agent')} {'is' if n == 1 else 'are'} left out"
  return [told_((f"{few(len(left))}, {'its record' if len(left) == 1 else 'their records'} {'is' if len(left) == 1 else 'are'} {'damaged' if whole else 'not readable'}: {who}", "warn"))] * bool(left) + [told_((f"{few(late)}, since there was no time to read more.", "warn"))] * bool(late)

@wrap("room")
def view_(room):
  if panel not in dialogs: return room
  got = told()
  if got is None: return middle(text(*shine("reading what each agent spent")))
  if "why" in got:
    again(10)
    why = got["why"].rpartition("failed: ")[2]
    return column(paged(column(told_(("Spending", "bold")), "", told_((f"The costs could not be read: {why}", "")), told_(("furb tries again every 10 seconds.", "dim")))), middle(""))
  again(10 if got["late"] else 60)
  if own.by not in ways() and ways(): own.by = ways()[0]
  heads, rows = listed(got)
  names = [one[0] for one in rows]
  here, chosen = names.index(own.on) if own.on in names else 0, lambda on: "bold accent" if on else "dim"
  gap = " " * max(1, min(3, (inside() - sum(len(BY[by]) for by in ways())) // max(1, len(ways()) - 1)))
  tabs = [piece for by in ways() for piece in (("Days" if by == "hour" and own.week else BY[by], chosen(by == own.by), f"costing {by}"), gap)][:-1]
  head = [*headed(got), "", *[told_(*tabs, cut=True)] * bool(tabs)]
  if not rows: return column(paged(column(*head, "", told_((empty(), "dim")))), middle(""))
  head.append(told_("", right=[(f"{head_:>{WIDTH[head_]}}", "faint") for head_ in heads], cut=True))
  high, size = max(3, me.height - 9 - len(head)), widest(rows, heads)  # what the top, the head, the foot and the least of middle("") leave
  own.first = max(0, min(max(own.first, here - high + 1), here, len(rows) - high))
  shown = [line(one, heads, size, n == here) for n, one in enumerate(rows[own.first:own.first + high], own.first)]
  if hidden := len(rows) - own.first - len(shown): shown.append(told_((f"…+{hidden} below", "faint")))
  return column(paged(column(*head, *shown)), middle(""))


def empty():
  if own.by == "wish": return f"No wish was finished {'in the last 7 days' if own.week else 'today yet. Press t for the last 7 days'}. /wishes shows what is open."
  if own.by == "limit" or own.only and own.only[0][0] == "limit": return "No limit is known yet. Limits show after the first reply of a subscription."
  return "No model replied in the last 7 days." if own.week else "No model has replied yet today. Press t for the last 7 days."

@wrap("input")
def waits_(box):
  """What he began to write stays, and the view says so."""
  if panel not in dialogs: return box
  said = state("draft").text
  return text(("your draft  ", "faint"), (short(said), "dim"), lead="  ", cut=True) if said else None

@wrap("foot")
def keys(foot):
  if panel not in dialogs or me.tip: return foot
  got, into = told(), deeper()
  if got is None or "why" in got: return hints(last=[("esc", "close", "esc")])
  there = bool(listed(got)[1])
  return hints(*[("↑ ↓", "move", "")] * there, *[("enter", "show who" if own.by == "limit" else f"show its {BY.get(into, '').lower()}", "enter")] * (there and into is not None), *[("← →", "by what", "right")] * (len(ways()) > 1), *[("t", "today" if own.week else "7 days", "type t")] * (own.by != "limit" and "limit" not in {by for by, _ in own.only}), last=[("esc", "back" if own.only else "close", "esc")])

def goes(by): own.by, own.on, own.first = by, None, 0
def panel(key, *x):
  """The keys while the view is open. esc goes back one step at each press."""
  got = told()
  names = [one[0] for one in listed(got)[1]] if got and "why" not in got else []
  here = names.index(own.on) if own.on in names else 0
  if key == "type": key = x[0][:1]
  if (step := {"up": -1, "wheelup": -3, "pageup": -(me.height // 2), "down": 1, "wheeldown": 3, "pagedown": me.height // 2, "home": -len(names), "end": len(names)}.get(key)) and names: own.on = names[max(0, min(here + step, len(names) - 1))]
  match key:
    case "left" | "right" | "tab" | "shift+tab" if own.by in ways(): goes(ways()[(ways().index(own.by) + (1 if key in ("right", "tab") else -1)) % len(ways())])
    case "enter" if names: enters(names[here])
    case "t" if own.by != "limit" and "limit" not in {by for by, _ in own.only}: spanned(not own.week)
    case "esc" | "ctrl+c" if own.only: (by, name), own.only = own.only[-1], own.only[:-1]; goes(by); own.on = name
    case "esc" | "ctrl+c": dialogs.remove(panel)

def spanned(week):
  own.week, own.first = week, 0
  own.only = [one for one in own.only if one[0] != "hour"]  # an hour of today is no day of the week

@click("cost")
def enters(name):
  """What a row is made of."""
  if (into := deeper()) is None: own.on = name; return
  own.only = [*own.only, [own.by, name]]; goes(into or "agent")
@click("costing")
def _(what): spanned(what == "week") if what in ("today", "week") else goes(what)
@wheel("cost")
def turns(rows): panel("wheelup" if rows < 0 else "wheeldown")
@tip("cost")
def tells(name):
  if own.by == "wish": return [(next((" ".join(one[1].split()) for one in (told() or {}).get("wishes", []) if one[0] == name), name), "dim")]
  into = deeper()
  return [(" ".join(name.split("\t")[::-1]) if own.by == "agent" else name.replace("\t", " ") if own.by in ("session", "model", "account") else "", "dim"), *[("   click to see " + ("who used it" if own.by == "limit" else f"its {BY.get(into, '').lower()}"), "faint")] * (into is not None)]
@tip("costing")
def _(what): return [({"today": "since midnight", "week": "today and the 6 days before"}.get(what, f"by {what}"), "faint")]

@command
def spending(by="agent", days=1):
  """See what today and the last seven days cost, by agent, session, account, model and hour, who uses up each limit, and with /spending wish how long a feature takes."""
  if by not in BY: return notice(f"/spending takes {', '.join(BY)}, and not {by}", "warn")
  own.only, own.week = [], str(days) != "1"; goes(by)
  if panel not in dialogs: dialogs.append(panel)

@click("spending")
def _(_): dialogs.remove(panel) if panel in dialogs else spending()
@tip("spending")
def _(_): return [("at list price", "dim"), ("   click to close" if panel in dialogs else "   click for today and the last 7 days, by agent and account", "faint")]

def door(node):
  """The same node, where a press on a price opens this."""
  if not isinstance(node, list): return node
  if node[:1] == ["t"] and len(node) == 3: return ["t", node[1], [[*piece[:2], "spending"] if PRICE.fullmatch(str(piece[0]).strip()) else piece for piece in node[2]]]
  return [door(one) for one in node]
@wrap("context")
def _(below, *x): return door(below)
@wrap("top")
def _(top):
  if not top or top[0] != "t" or not top[1].get("right"): return top
  return ["t", {**top[1], "right": door(["t", {}, top[1]["right"]])[2]}, *top[2:]]

known_as("spending", "usage", "cost", "stats")
