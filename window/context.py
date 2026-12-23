"""context: how full the window of the model of an agent is, as a bar with a color for each kind of what it reads, beside the input."""

fills = state("context", open=False, kind="")
rates = {}  # how many bytes of an agent made one token of its last answer

KINDS = {  # each kind of what an agent reads, with its color and what it is
  "Messages": ("you", "what people, agents and furb said to it"),
  "Programs": ("accent", "the programs that it wrote"),
  "Results": ("good", "what its programs read, ran and printed"),
  "Memory": ("warn", "the files of the project that say how to work there"),
  "Skills": ("string", "the list of the skills, and each one that it took"),
  "Kits": ("keyword", "the code of the kits, and what they told it"),
  "Engine": ("link", "the code that runs under it, which it reads as its own"),
  "Instructions": ("number", "how to work in furb"),
  "Summary": ("dim", "what stands for the past that it let go"),
}

def ink(kind): return (me.theme or {}).get(KINDS[kind][0], KINDS[kind][0]).removesuffix(" under")  # the color of a link has a line below it, and a square has none

def breadth():
  """How wide the list of agents and the context are, which stand in one column."""
  return min(38 if me.wide >= 140 else 32, me.wide - 4)

def kind_of(name):
  """The kind of a turn, by its name."""
  own = name.removeprefix("from ")
  if own == "past": return "Summary"
  if "/" in own or own.endswith(".md"): return "Memory"
  if own.split(" ")[0] in ("skill", "skills"): return "Skills"
  if name == "reply": return "Programs"
  if own.split(" ")[0] in {"kit", "names"} | {k["key"].split(".")[1] for k in me.config["keys"] if k["key"].startswith("kits.")}: return "Kits"
  if own[:1] == "@" or own.split(" ")[0] in ("turn", "told", "created", "back", "idle", "ask", "room", "setup", "message", "command", *agents): return "Messages"
  return "Results"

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
  return used, about, one.get("window"), {k: {name: used * size / whole for name, size in names.items()} for k, names in sorted(holds.items(), key=lambda k: -sum(k[1].values()))}

@on("line")
def _(said):
  """An answer came or a past was cut: what was seen of it is old."""
  f = said.get("entry") or {}
  for name in [*(said.get("agents") or {}), *[f.get("agent")] * (f.get("said", " ")[0] == "forget")]:
    if (key := json.dumps({"context": True, "to": name})) in seen: seen[key]["at"] = 0

def thousands(n): return f"{n:.0f}" if n < 1000 else f"{n / 1000:.1f}k" if n < 10_000 else f"{n / 1000:.0f}k" if n < 1_000_000 else f"{n / 1_000_000:.1f}M".replace(".0M", "M")
def full(share): return "bad" if share >= 0.85 else "warn" if share >= 0.6 else ""

def bar(wide, used, window, holds):
  """A bar with a segment for each kind, the largest first. What is there takes one column at least, and the rest is free."""
  of, made, at, sum_ = window or used or 1, [], 0, 0
  for kind, n in [(k, sum(names.values())) for k, names in holds.items()] or [("", used)] * bool(used):
    sum_ += n
    upto = min(wide, max(round(wide * sum_ / of), 1))
    if upto > at: made.append(("━" * (upto - at), ink(kind) if kind else "accent"))
    at = max(at, upto)
  return [*made, ("━" * (wide - at), "line")]

@widget("context")
def context(wide):
  """The context of the agent of this view: its share, its counts and its bar, three rows as the input has, which never move. What fills it stands above them while it is open."""
  used, about, window, holds = filled(view.agent)
  mark, share, rows = "≈ " * about, used / (window or 1), []
  one = lambda name, n, color, **o: text((name, "bold" if fills.kind == name else ""), lead=("■ ", color), right=[(thousands(n), "dim"), (f"{n / window:>7.1%}" if window else "", "faint")], cut=True, **o)
  for kind, names in holds.items() if fills.open else ():
    rows.append(one(kind, sum(names.values()), ink(kind), on=f"kind {kind}"))
    each = sorted(names.items(), key=lambda p: -p[1]) if fills.kind == kind else []
    rows += [text((name.rpartition("/")[2] or name, "dim"), lead="    ", right=(thousands(n), "faint"), cut=True) for name, n in each[:6]]
    if len(each) > 6: rows.append(text((f"{len(each) - 6} more", "faint"), lead="    "))
  if rows: rows = [text(""), *rows, *[one("Free", max((window or 0) - used, 0), "line")] * bool(window), text("")]
  says = [("no answer yet", "dim")] if not used else [(f"{mark}{share:.0%}", full(share) or "bold"), (" used", "dim")] if window else [(f"{mark}{thousands(used)}", "bold"), (" read", "dim")]
  sums = [text(("Context", "bold"), (" ▾" if fills.open else " ▸", "faint"), cut=True, on="context"),
    text(*says, right=(f"{thousands(used)} / {thousands(window)}" if window and used else "", "dim"), cut=True, on="context"), text(*bar(wide - 2, used, window, holds), cut=True, on="context")]
  return box(column(*rows, *sums), edge="none", pad=1)  # its rows are counted by tall()

def tall(node): return len(node[2][2])

def brief(agent):
  """The same in a few columns of the top row, for a window that has no room beside the input."""
  used, about, window, holds = filled(agent)
  if not used: return []
  if not window: return [(f"  {'≈ ' * about}{thousands(used)}", "faint", "context")]
  return [("  ", ""), *[(*piece, "context") for piece in bar(8, used, window, holds)], (f" {'≈' * about}{used / window:.0%}", full(used / window) or "dim", "context")]

@wrap("input")
def context_beside(below):
  """The context at the right of the input, on the last rows whatever the height of the input. Under the list of agents it stands in that column, and in a narrow window it comes down from the top row."""
  slim, wide = me.wide < 110, breadth()
  if me.beside or below is None or slim and not fills.open: return below
  node = show("context", wide)
  if node is None: return below
  over_ = above(me.wide - wide, 1 if slim else me.height - 1 - tall(node), box(node, edge="none", fill="float") if fills.open else node, wide)
  return column(below, over_) if slim else column(row([below[0], {**below[1], "grow": True}, *below[2:]], text("", w=wide)), over_)

@click("context")
def _(_): fills.open = not fills.open
@click("kind")
def _(kind): fills.kind = "" if fills.kind == kind else kind
@key("esc")
def _():
  if not fills.open or me.beside: return False
  fills.open = False
@tip("context")
def _(_): return [("what its model reads", "dim"), ("   press " + ("folds it" if fills.open else "shows each part"), "faint")]
@tip("kind")
def _(kind): return [(f"{kind}  ", ""), (KINDS[kind][1], "dim"), ("   press shows the largest", "faint")]
@menu("context")
def _(_): return [["fold it" if fills.open else "show what fills it", lambda: fills.update(open=not fills.open)]]

@command
def context_():
  """Show or fold what fills the context of this agent."""
  fills.open = not fills.open
