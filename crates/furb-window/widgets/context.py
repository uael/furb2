"""context: how full the window of the model of an agent is, as a bar with a color for each kind of what it reads, beside the input."""

fills = state("context", open=False, by="Kind", past=False, turns=True)
rates = {}  # how many bytes of an agent made one token of its last answer

KINDS = {  # each kind of what an agent reads, with its color and what it is
  "Said": ("you", "what was said to it, by you, agents and furb"),
  "Programs": ("accent", "the programs that it wrote"),
  "Results": ("good", "what its programs read, ran and printed"),
  "Files": ("warn", "the files that stand in its past by their path"),
  "Kits": ("keyword", "the code of the kits, and what they told it"),
  "Engine": ("#c9849b", "the code that runs under it, which it reads as its own"),
  "Instructions": ("dim", "how to work in furb"),
  "Summary": ("faint", "what stands for the past that it let go"),
}

CACHE = {  # each way in which the last answer was paid, with its color and what it is
  "From the cache": ("good", "what the provider still held, at about a tenth of the price"),
  "Added to it": ("accent", "what the next answer finds there"),
  "Not cached": ("warn", "what was read at the full price"),
  "Written": ("dim", "the answer itself"),
}

told_kinds = types.SimpleNamespace(at=None, those={})
@widget("turn kinds")
def _():
  """What a kit says of the turns that it brings: {the first word of their name: (their kind, its color, what it is, their title with {} for the rest of the name)}."""
  return {}
def of_kits():
  if told_kinds.at != me.now: told_kinds.at, told_kinds.those = me.now, show("turn kinds")
  return told_kinds.those
def kinds(): return {**KINDS, **CACHE, **{kind: (color, about) for kind, color, about, _ in of_kits().values()}}

def ink(kind): of = kinds()[kind][0]; return (me.theme or {}).get(of, of).removesuffix(" under")  # the color of a link has a line below it, and a square has none

def breadth():
  """How wide the list of agents and the context are, which stand in one column."""
  return min(48 if me.wide >= 180 else 40 if me.wide >= 140 else 34, me.wide - 4)

def kit_names(): return {"kit", "names"} | {k["key"].split(".")[1] for k in me.config["keys"] if k["key"].startswith("kits.")}

def kind_of(name):
  """The kind of a turn, by its name."""
  own = name.removeprefix("from ")
  if own == "past": return "Summary"
  if of_kit := of_kits().get(own.split(" ")[0]): return of_kit[0]
  if own == "rules": return "Files"
  if "/" in own or own.endswith(".md"): return "Files"
  if name == "reply": return "Programs"
  if own.split(" ")[0] in kit_names(): return "Kits"
  if own[:1] == "@" or own.split(" ")[0] in ("turn", "told", "created", "back", "idle", "ask", "room", "setup", "message", "command", *agents): return "Said"
  return "Results"

TURNS = ("Said", "Programs", "Results", "Files")  # what its turns are made of, which it reads after all else
def as_read(holds):
  """The kinds in the order in which the agent reads them, the parts of its turns last."""
  return sorted(holds.items(), key=lambda k: TURNS.index(k[0]) if k[0] in TURNS else -1)

def filled(agent):
  """What an agent reads as (tokens, whether they are an estimate, how many its model can read, {kind: {name: tokens}}). A past that was cut and one that no model read yet are estimates."""
  one, got, holds = agents.get(agent, {}), look(context=True, to=agent) if agent in living() else {}, {}
  if not isinstance(got, dict) or got.get("agent") != agent: got = {"system": [], "turns": []}
  for name, size in got["system"]: holds.setdefault({"instructions": "Instructions", "furb": "Engine"}.get(name, "Kits"), {})[name] = size
  for name, size in got["turns"]:
    here = holds.setdefault(kind_of(name), {})
    here[name] = here.get(name, 0) + size
  whole = sum(sum(names.values()) for names in holds.values())
  about = bool(got.get("cut") or not one.get("used"))
  if whole and not about: rates[agent] = whole / one["used"]
  used = round(whole / rates.get(agent, 3.6)) if about else one["used"]
  model, has = one.get("model") or "", ready(one.get("model") or "").get("has") or {}
  whole_name = max((n for n in has if model == n or model.startswith(n + "/")), key=len, default="")  # an effort can stand behind it
  limit = has.get(whole_name) or next(reversed(has.values()), None)  # a short name has its versions there and not itself: the newest answers, and it stands last
  return used, about, limit or one.get("window"), {k: {name: used * size / whole for name, size in names.items()} for k, names in as_read(holds)}

@on("line")
def _(said):
  """An answer came or a past was cut: what was seen of it is old."""
  f = said.get("entry") or {}
  for name in [*(said.get("agents") or {}), *[f.get("agent")] * (f.get("said", " ")[0] == "forget")]:
    if (key := json.dumps({"context": True, "to": name})) in seen: seen[key]["at"] = 0

def filled_then(upto):
  """The same of a context that the agent compacted, by the parts that are open. What stood before its turns is no longer known, and is the rest of what was used."""
  used, holds = next((n for row, _, n in pasts() if row - 1 == upto), 0), {}
  for p in parts():
    here = holds.setdefault(p.kind, {})
    here[p.name] = here.get(p.name, 0) + p.tokens
  known = sum(sum(names.values()) for names in holds.values())
  if known and used > known: holds = {"Instructions": {"instructions": used - known}, **holds}
  return used or known, not used, agents.get(view.agent, {}).get("window"), dict(as_read(holds))

def answered(agent):
  """The last answer of an agent whose provider said what came from its cache, or none."""
  return max((a for a in calls.values() if a.agent == agent and a.kind == "reply" and a.end and a.value and len(a.value) > 2 and "read" in (a.value[2] or {})), key=lambda a: a.end, default=None)

def by_cache(agent):
  """The same tokens by what they cost: {way: {"": tokens}}, and until when the provider keeps them, or None."""
  if not (a := answered(agent)): return {}, None
  got = a.value[2]
  parts_ = zip(CACHE, (got.get(k) or 0 for k in ("read", "written", "new", "out")))
  return {way: {"": n} for way, n in parts_ if n}, a.end + got["keeps"] if got.get("keeps") else None

EARLIER = 5  # how many contexts of before stand in the panel
def earlier(wide, window):
  """The last contexts that the agent compacted, each as a row with a bar by its size."""
  those, upto = pasts(), (view.read or {}).get("upto", 0)
  if not those: return []
  most, rows = max(1, *(n for *_, n in those)), []  # they are compared with each other
  for n_, (row, at, n) in [*enumerate(those)][-EARLIER:]:
    on_, long = row - 1 == upto, max(wide - 24, 6)
    if me.beside: rows.append(text((f"{clock(those[n_ - 1][1])} to {clock(at)}" if n_ else f"until {clock(at)}", "bold" if on_ else "dim"), lead="  ", right=(thousands(n) if n else "", "" if on_ else "faint"), cut=True, fill="mark" if on_ else "", on=f"past {row - 1}")); continue
    rows.append(text((clock(at), "bold" if on_ else "dim"), ("  " + "━" * max(1, round(long * n / most)), "accent" if on_ else "faint"), lead="  ", right=(f"  {thousands(n)}" if n else "", "" if on_ else "dim"), cut=True, fill="mark" if on_ else "", on=f"past {row - 1}"))
  more = len(those) - EARLIER
  if me.beside:
    head = text(("Earlier contexts", "dim"), (" ▾" if fills.past or upto else " ▸", "faint"), right=(f"  {len(those)}", "faint"), cut=True, on="pasts")
    return [head, *(rows if fills.past or upto else []), text("")]
  return [text(("Earlier contexts", "dim"), right=(f"  {more} older" if more > 0 else "", "faint"), cut=True), *rows, text("")]

def thousands(n): return f"{n:.0f}" if n < 1000 else f"{n / 1000:.1f}k" if n < 10_000 else f"{n / 1000:.0f}k" if n < 1_000_000 else f"{n / 1_000_000:.1f}M".replace(".0M", "M")
def full(share): return "bad" if share >= 0.85 else "warn" if share >= 0.6 else ""

def bar(wide, used, window, holds):
  """A bar with a segment for each kind, in the order in which they are read. What is there takes one column at least, and the rest is free."""
  of, made, at, sum_ = window or used or 1, [], 0, 0
  for kind, n in [(k, sum(names.values())) for k, names in holds.items()] or [("", used)] * bool(used):
    sum_ += n
    upto = min(wide, max(round(wide * sum_ / of), 1))
    if upto > at: made.append(("━" * (upto - at), ink(kind) if kind else "accent"))
    at = max(at, upto)
  return [*made, ("━" * (wide - at), "line")]

@widget("context")
def context(wide):
  """The context of the agent of this view: its share, its bar and what it cost, on the three rows of the input, which never move. What fills it stands above them while it is open."""
  of = view.read or {}
  used, about, window, holds = filled_then(of["upto"]) if of.get("upto") else filled(view.agent)
  way = "Kind" if of.get("upto") else fills.by
  mark, share, rows = "≈ " * about, used / (window or 1), []
  one = lambda name, n, color, on_=False, part="", **o: text((name, "bold" if on_ else ""), lead=(part + "■ ", color), right=[] if not used and not me.known else [(thousands(n), "" if on_ else "dim"), ((f"{n / window:>7.1%}" if name != "Everything" or not me.beside else f" of {thousands(window)}".rjust(7)) if window else "", "faint")], cut=True, fill="mark" if on_ else "", **o)
  if fills.open:  # it stands on the row of the input and grows upward, so what comes and goes with a press is at its top, and no row moves under the pointer
    rows = [*[text("")] * (not me.beside), *(largest(wide) if me.beside else []), *earlier(wide, window), *[text(*[(f"  {by}  ", "bold mark" if by == way else "dim", f"by {by}") for by in ("Kind", "Cache")], cut=True), text("")] * (not of.get("upto"))]
    those = [one("Everything", used, "dim", bool(view.read) and not of.get("kind"), on="kind ")]
    each = [(kind, sum(names.values())) for kind, names in holds.items()]
    turned = sum(n for kind, n in each if kind in TURNS) if me.beside else 0
    row_ = lambda kind, n, part="": one(kind, n, ink(kind), of.get("kind") == kind, part, on=f"kind {kind}")
    those += [row_(kind, n) for kind, n in each if not turned or kind not in TURNS]
    if turned: those += [text(("Turns", ""), lead=("▾ " if fills.turns else "▸ ", "faint"), right=[(thousands(turned), "dim"), (f"{turned / window:>7.1%}" if window else "", "faint")], cut=True, on="turns"), *[row_(kind, n, "  ") for kind, n in each if kind in TURNS and fills.turns]]
    those += [one("Free", max((window or 0) - used, 0), "line")] * bool(window)
    if way == "Cache":
      paid, until = by_cache(view.agent)
      sum_, high = sum(sum(names.values()) for names in paid.values()), len(those)
      those = [text((name, ""), lead=("■ ", ink(name)), right=[(thousands(n), "dim"), (f"{n / sum_:>7.1%}", "faint")], cut=True, on=f"paid {name}") for name, names in paid.items() for n in names.values()]
      if not paid: those = [text(("The provider has not said what came from its cache", "dim"))]
      elif until: those += [text((f"The cache holds until {clock(until)}" if until > me.now else f"The cache ended at {clock(until)}", "dim"), cut=True)]
      if me.beside: those += [text("")] * (high - len(those))  # it grows upward, and the switch stays under the pointer
      holds = paid or holds
    rows += [*those, text("")]
  says = ("empty" * bool(me.known), "dim") if not used else (f"{mark}{share:.0%}", full(share)) if window else (f"{mark}{thousands(used)}", "")
  counts = f"{thousands(used)} of {thousands(window)}" if window and used else "limit unknown" * bool(used)
  sums = [text(("Context", "dim"), (" ▾" if fills.open else " ▸", "faint"), right=says, cut=True, on="context"), text(*(bar(wide, used, window, holds) if window or not used else [("━" * wide, "line")]), cut=True, on="context"),
    text((f"{spent(view.agent)} by {view.agent}" if me.beside and spent(view.agent) and spent() != spent(view.agent) else spent(view.agent), "dim"), (f"   {'all' if me.beside else 'all agents'} {spent()}" if spent() != spent(view.agent) and (me.beside or not fills.open) else "", "faint"), right=("  " + counts if (fills.open and not me.beside) or not spent() else "", "faint"), cut=True, on="context")]
  if rows and not me.beside: return box(column(*sums, *rows[:-1]), edge="none")  # it hangs from the top row, so the sum stands where the hand is
  return box(column(*rows, *sums), edge="none")  # its rows are counted by tall()

def tall(node): return len(node[2][2])  # of a box around a column alone: a bare column gives the length of its last row, and what stands below in the side is cut

def brief(agent):
  """The same in a few columns of the top row, for a window that has no room beside the input."""
  used, about, window, holds = filled(agent)
  if not used: return []
  cost = [(f"  {spent(agent)}", "faint")] * bool(spent(agent) and me.width >= 80)
  if not window: return [(f"  {'≈ ' * about}{thousands(used)}", "faint", "context"), *cost]
  return [("   ", ""), *[("context ", "faint", "context")] * (me.width >= 60), *[(*piece, "context") for piece in bar(8, used, window, holds)], (f" {'≈' * about}{used / window:.0%}", full(used / window) or "dim", "context"), *cost]

@wrap("input")
def context_beside(below):
  """What fills the context, down from the top row, in a window without the side."""
  wide = breadth()
  if me.beside or below is None or not fills.open: return below
  node, paid_ = show("context", wide - 4), paid_rows(wide - 4)
  return node and column(below, above(me.wide - wide, 1, plate(column(paid_, "", node) if paid_ else node, "float"), wide)) or below

@click("context")
def _(_): fills.open = not fills.open
@click("turns")
def _(_): fills.turns = not fills.turns
@tip("turns")
def _(_): return [("what was said, run and read, one turn after the other", "dim"), ("   press " + ("folds its parts" if fills.turns else "shows its parts"), "faint")]
@click("pasts")
def _(_): fills.past = not fills.past
@tip("pasts")
def _(_): return [("the contexts that it compacted", "dim"), ("   press " + ("folds them" if fills.past else "shows them"), "faint")]
@click("by")
def _(by): fills.by = by
@tip("by")
def _(by): return [("what stands in the context" if by == "Kind" else "what the last answer found in the cache", "dim"), ("   press shows it", "faint")]
@tip("paid")
def _(name): return [(f"{name}  ", ""), (CACHE[name][1], "dim")]
@click("kind")
def _(kind):
  """Opens that part in the place of the talk. The chosen one pressed again gives the whole, and the whole pressed again the talk."""
  of = view.read
  if of and not kind and not of["kind"]: return to_talk()
  if not me.beside: fills.open = False
  read_open("" if of and of["kind"] == kind and of["at"] is None else kind, upto=of["upto"] if of else 0)
@key("esc")
def _():
  if not fills.open or me.beside: return False
  fills.open = False
@tip("context")
def _(_): return [("what its model reads", "dim"), ("   press " + ("folds it" if fills.open else "shows each part"), "faint")]
@tip("kind")
def _(kind):
  open_ = view.read and view.read["kind"] == kind and view.read["at"] is None
  return [(f"{kind or 'Everything'}  ", ""), (kinds()[kind][1] if kind else "all that its model reads, from first to last", "dim"), ("   press " + ("opens it" if not open_ else "shows everything" if kind else "goes back"), "faint")]
@menu("context")
def _(_): return [["fold it" if fills.open else "show what fills it", lambda: fills.update(open=not fills.open)]]

@command
def context_():
  """Show or fold what fills the context of this agent."""
  fills.open = not fills.open

@click("past")
def _(upto):
  """Opens that context whole, and the current one at a second press."""
  if not me.beside: fills.open = False
  read_open((view.read or {}).get("kind", ""), upto=0 if (view.read or {}).get("upto") == int(upto) else int(upto))
@tip("past")
def _(upto):
  n = next((n for row, _, n in pasts() if row - 1 == int(upto)), 0)
  return [("the context before it was compacted", "dim"), (f"  {thousands(n)} tokens" * bool(n), ""), ("   press " + ("goes back to that of now" if (view.read or {}).get("upto") == int(upto) else "opens it"), "faint")]
