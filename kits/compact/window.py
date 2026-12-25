"""context: what the model of an agent reads: how full it is as a bar beside the input, what fills it, each part of it in the place of the talk, and what a compaction made of it."""
import itertools
draft = state("draft")
found, label, spanned, stand, turned, inked = (functools.partial(show, name) for name in ("found", "label", "spanned", "stand", "turned", "inked"))
inked = functools.lru_cache(200)(inked)
fills = state("context", open=False, by="Kind", past=False)
rates = {}  # how many bytes of an agent made one token of its last answer

KINDS = {  # each kind of what an agent reads, with its color and what it is. A kit adds its own by "turn kinds"
  "Instructions": ("dim", "how to work in furb"),
  "Engine": ("rose", "the code of furb and of its kits, which runs under it"),
  "Memory files": ("ember", "what AGENTS.md and files like it say of the work here"),
  "Talk": ("you", "what was said to it, its own programs, and the summary of what it let go"),
  "Results": ("good", "what its programs read, ran and printed"),
  "Files": ("warn", "what its programs read of files and changed in them"),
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

@once
def kit_names(): return {"kit", "names"} | {k["key"].split(".")[1] for k in me.config["keys"] if k["key"].startswith("kits.")}

def kind_of(name):
  """The kind of a turn, by its name."""
  own = name.removeprefix("from ")
  if of_kit := of_kits().get(own.split(" ")[0]): return of_kit[0]
  if name[:4] == "kit ": return "Engine"
  if own == "rules" or "/" in own or own.endswith(".md"): return "Memory files"
  if own == "files": return "Files"
  return "Talk" if own[:1] == "@" or own.split(" ")[0] in {"reply", "first_programs", "past", "turn", "told", "created", "back", "idle", "ask", "room", "setup", "message", "command", *agents, *kit_names()} and name != "from reply" else "Results"

TURNS = ("Talk", "Results", "Files")  # what its turns are made of, which it reads after all else
def as_read(holds):
  """The kinds in the order in which the agent reads them, the parts of its turns last."""
  return sorted(holds.items(), key=lambda k: TURNS.index(k[0]) if k[0] in TURNS else -1)

def filled(agent):
  """What an agent reads as (tokens, whether they are an estimate, how many its model can read, {kind: {name: tokens}}, the exact name of that model). A past that was cut and one that no model read yet are estimates."""
  one, got, holds = agents.get(agent, {}), read_by(agent), {}
  for name, size in got["system"]: holds.setdefault("Instructions" if name == "instructions" else "Engine", {})[name] = size
  for name, size in got["turns"]:
    here = holds.setdefault(kind_of(name), {})
    here[name] = here.get(name, 0) + size
  whole = sum(sum(names.values()) for names in holds.values())
  about = bool(got.get("cut") or not one.get("used"))
  if whole and not about: rates[agent] = whole / one["used"]
  used = round(whole / rates.get(agent, 3.6)) if about else one["used"]
  if came_in.of == (agent, 0) and came_in.parts: holds, whole = came_in.holds, sum(p.tokens for p in came_in.parts)  # by its parts
  model, has = one.get("model") or "", ready(one.get("model") or "").get("has") or {}
  whole_name = max((n for n in has if model == n or model.startswith(n + "/")), key=len, default="")  # an effort can stand behind it
  whole_name = whole_name or next(reversed(has), "")  # a short name has its versions there and not itself: the newest answers, and it stands last
  return used, about, has.get(whole_name) or one.get("window"), {k: {name: used * size / whole for name, size in names.items()} for k, names in as_read(holds)}, whole_name or model

@on("line")
def _(said):
  """An answer came or a past was cut: what was seen of it is old."""
  f = said.get("entry") or {}
  for name in [*(said.get("agents") or {}), *[f.get("agent")] * (f.get("said", " ")[0] == "forget")]:
    if (key := json.dumps({"context": True, "to": name})) in seen: seen[key]["at"] = 0

def filled_then(upto):
  """The same of a context that the agent compacted, by the parts that are open. What stood before its turns is no longer known, and is the rest of what was used."""
  used, holds = next((n for row, _, n in pasts() if row - 1 == upto), 0), came_in.holds if parts() else {}
  known = sum(sum(names.values()) for names in holds.values())
  if known and used > known: holds = {"Instructions": {"instructions": used - known}, **holds}
  return used or known, not used, agents.get(view.agent, {}).get("window"), dict(as_read(holds)), ""

def answered(agent):
  """The last answer of an agent whose provider said what came from its cache, or none."""
  return max((a for a in calls.values() if a.agent == agent and a.kind == "reply" and a.end and a.value and len(a.value) > 2 and "read" in (a.value[2] or {})), key=lambda a: a.end, default=None)

def by_cache(agent):
  """The same tokens by what they cost: {way: {"": tokens}}, and until when the provider keeps them, or None."""
  if not (a := answered(agent)): return {}, None
  got = a.value[2]
  parts_ = zip(CACHE, (got.get(k) or 0 for k in ("read", "written", "new", "out")))
  return {way: {"": n} for way, n in parts_ if n}, a.end + got["keeps"] if got.get("keeps") else None

EARLIER = 5  # how many contexts of before stand in the panel at once. The wheel brings the others
older = types.SimpleNamespace(by=0)  # how far it was turned up from the newest ones
def earlier():
  """The contexts that the agent compacted, each as a row with its hours and its size."""
  those, upto = pasts(), (view.read or {}).get("upto", 0)
  if not those: return []
  older.by = max(0, min(older.by, len(those) - EARLIER))
  first = max(0, len(those) - EARLIER - older.by)
  rows, opened = [], fills.past or upto
  for n_, (row, at, n) in [*enumerate(those)][first:first + EARLIER] if opened else ():
    on_ = row - 1 == upto
    rows.append(text((f"{clock(those[n_ - 1][1])} to {clock(at)}" if n_ else f"until {clock(at)}", "bold" if on_ else "dim"), lead="  ", right=(thousands(n) if n else "", "" if on_ else "faint"), cut=True, fill="mark" if on_ else "", on=f"past {row - 1}"))
  head = text(("Earlier contexts", "dim"), icon(" open" if opened else " folded"), right=(f"  {first + 1}-{first + EARLIER} of {len(those)}" if opened and len(those) > EARLIER else f"  {len(those)}", "faint"), cut=True, on="pasts")
  return [head, *rows, text("")]
@wheel("past", "pasts")
def _(rows): older.by -= 1 if rows > 0 else -1

def full(share): return "bad" if share >= 0.9 else "warn" if share >= 0.7 else ""

def shrinks_at(model, window):
  """At which share the agent compacts by itself, or None while nobody knows the size of its window."""
  return window and compacts_at(model, window) / window

def bar(wide, used, window, holds, mark=None):
  """A bar with a segment for each kind, as they are read. What is there takes one column at least, and the rest is free. The mark stands where the agent compacts by itself."""
  inks, sum_ = [], 0
  for kind, n in [(k, sum(names.values())) for k, names in holds.items()] or [("", used)] * bool(used):
    sum_ += n
    inks += [ink(kind) if kind else "accent"] * (min(wide, max(round(wide * sum_ / (window or used or 1)), 1)) - len(inks))
  inks += ["line"] * (wide - len(inks))
  if mark: inks[min(wide - 1, round(wide * mark))] = ""
  return [("━" * len([*those]) if look_ else "┿", look_ or "dim") for look_, those in itertools.groupby(inks)]

def exactly(n): return f"{n / 1000:.1f}k" if 10_000 <= n < 1_000_000 else thousands(n)
def how_many(kind, names):
  """How many files or skills a kind holds, as words behind it."""
  return f"  {n}" if (kind in ("Memory files", "Files") or kind not in KINDS) and (n := sum(bool(re.search(r"[/ ]|\.md$", name)) or kind == "Files" for name in names)) else ""

def prices(wide):
  """What the agent of this view cost since it began, and at the right what all of them cost, where that has room. The first says that it is the list price, or it reads as a bill."""
  mine, all_ = spent(view.agent), spent()
  if not mine: mine, all_ = f"all agents {all_}" * bool(all_), ""
  own_ = [(mine, "dim"), (" at list price" if "$" in mine else "", "faint")]
  return own_, next(([(f"{whose}{all_}", "faint")] for whose in ("  all agents ", "  all ") if "$" in all_ and all_ != mine and len(whose + all_) < min(wide // 2 + 1, wide - measured(own_))), [])

@widget("context")
def context(wide):
  """The context of the agent of this view: its share, its bar and what it cost, on the three rows of the input, which never move. What fills it stands above them while it is open."""
  of = view.read or {}
  used, about, window, holds, model = filled_then(of["upto"]) if of.get("upto") else filled(view.agent)
  way = "Kind" if of.get("upto") else fills.by
  mark, share, rows = "≈ " * about, used / (window or 1), []
  one = lambda name, n, color, on_=False, some="", **o: text((name, "bold" if on_ else ""), (some, "faint"), lead=icon("swatch", color), right=[] if not used and not me.known else [(thousands(n), "" if on_ else "dim"), (f"{n / window:>7.1%}" if window else "", "faint")] if name != "Everything" else [(exactly(n), "" if on_ else "dim"), (f" of {thousands(window)}" if window else "", "faint")], cut=True, fill="mark" if on_ else "", **o)
  if fills.open:  # it grows upward, so no row moves under the pointer
    rows = [*largest(wide), *earlier(), *[text(*toggle(f"by {way}", ("Kind", "by Kind"), ("Cache", "by Cache")), cut=True), text("")] * (not of.get("upto"))]
    those = [text((model, "dim"), cut=True)] * bool(model) + [one("Everything", used, "dim", bool(view.read) and not of.get("kind"), on="kind ")]
    those += [one(kind, sum(names.values()), ink(kind), of.get("kind") == kind, how_many(kind, names), on=f"kind {kind}") for kind, names in holds.items()]
    those += [one("Free", max((window or 0) - used, 0), "line")] * bool(window)
    if way == "Cache":
      paid, until = by_cache(view.agent)
      sum_, high = sum(sum(names.values()) for names in paid.values()), len(those)
      those = [text((name, ""), lead=icon("swatch", ink(name)), right=[(thousands(n), "dim"), (f"{n / sum_:>7.1%}", "faint")], cut=True, on=f"paid {name}") for name, names in paid.items() for n in names.values()]
      if not paid: those = [text(("The provider has not said what came from its cache", "dim"))]
      elif until: those += [text((f"The cache holds until {clock(until)}" if until > me.now else f"The cache ended at {clock(until)}", "dim"), cut=True)]
      those += [text("")] * (high - len(those))  # it grows upward, and the switch stays under the pointer
      holds = paid or holds
    rows += [*those, text("")]
  says = ("empty" * bool(me.known), "dim") if not used else (f"{mark}{share:.0%}", full(share)) if window else (f"{mark}{thousands(used)}", "")
  (paid_, all_), counts, mark_ = prices(wide), f"{thousands(used)} of {thousands(window)}" if window and used else "limit unknown" * bool(used), None if of.get("upto") else shrinks_at(model, window)
  sums = [text(("Context", "dim"), icon(" open" if fills.open else " folded"), right=says, cut=True, on="context"), text(*(bar(wide, used, window, holds, mark_) if window or not used else [("━" * wide, "line")]), cut=True, on="context"),
    text(*paid_, right=all_ or ("  " + counts if not fills.open and not spent() else "", "faint"), cut=True, on="context")]
  return box(column(*rows, *sums), edge="none")  # its rows are counted by tall()

@widget("context of")
def _(agent):
  """How much another agent reads, for the tip of its name. It is the number that the side has on its page, also right after a compaction."""
  if not read_by(agent)["system"]: return ""
  used, about, *_ = filled(agent)
  return f"{'≈ ' * about}{exactly(used)} tokens in its context"

@widget("brief")
def brief(agent):
  """The same in a few columns of the top row, for a window that has no room beside the input."""
  used, about, window, holds, model = filled(agent)
  if not used: return []
  cost = [(f"  {spent(agent)}", "faint")] * bool(spent(agent) and me.width >= 80)
  if not window: return [(f"  {'≈ ' * about}{thousands(used)}", "faint", "context"), *cost]
  return [("  ", ""), *[("context ", "faint", "context")] * (me.width >= 80), *[(*piece, "context") for piece in bar(8 if me.width >= 80 else 5, used, window, holds)], (f" {'≈' * about}{used / window:.0%}", full(used / window) or "dim", "context"), *cost]

@click("context")
def turns(_=""):
  """Shows what fills the context and folds it again. Without the sidebar it opens that one first, since a narrow window has no other place for it."""
  if me.beside or show("list open") == "Usage": fills.open = not fills.open
  else: fills.open = True; pressed("beside Usage")
@click("pasts")
def _(_): fills.past = not fills.past
@tip("pasts")
def _(_): return [("the contexts that it compacted", "dim"), ("   click to " + ("fold them" if fills.past else "show them"), "faint")]
@click("by")
def _(by): fills.by = by
@tip("by")
def _(by): return [("what stands in the context" if by == "Kind" else "what the last answer found in the cache", "dim"), ("   click to show it", "faint")]
@tip("paid")
def _(name): return [(f"{name}  ", ""), (CACHE[name][1], "dim")]
@click("kind")
def _(kind):
  """Opens that part in the place of the talk. The chosen one pressed again gives the whole, and the whole pressed again the talk."""
  of = view.read
  if of and not kind and not of["kind"]: return to_talk()
  read_open("" if of and of["kind"] == kind and of["at"] is None and not of["name"] else kind, upto=of["upto"] if of else 0)
@tip("context")
def _(_):
  used, about, window, _, model = filled(view.agent)
  at = shrinks_at(model, window)
  all_ = spent()
  return [(f"{used / window:.0%} used   " if window else "", ""), (f"compacts at {at:.0%}   " if at else "", "dim"), (f"all agents {all_} at list price   " if "$" in all_ else "", "dim"), ("click to " + ("fold it" if fills.open else "show each part"), "faint")]
@tip("kind")
def _(kind):
  open_ = view.read and view.read["kind"] == kind and view.read["at"] is None
  return [(f"{kind or 'Everything'}  ", ""), (kinds()[kind][1] if kind else "all that its model reads, from first to last", "dim"), ("   click to " + ("open it" if not open_ else "show everything" if kind else "go back"), "faint")]
@menu("context")
def _(_): return [["Context", None], ["fold it" if fills.open else "show what fills it", turns]]

@command
def context_():
  """See what fills the context. f4 does the same"""
  turns()

@click("past")
def _(upto):
  """Opens that context whole, and the current one at a second press."""
  read_open((view.read or {}).get("kind", ""), upto=0 if (view.read or {}).get("upto") == int(upto) else int(upto))
@tip("past")
def _(upto):
  n = next((n for row, _, n in pasts() if row - 1 == int(upto)), 0)
  return [("the context before it was compacted", "dim"), (f"  {thousands(n)} tokens" * bool(n), ""), ("   click to " + ("go back to that of now" if (view.read or {}).get("upto") == int(upto) else "open it"), "faint")]
@key("f4")
def _():
  if turned(): return False
  context_()

# What an agent reads, in the place of the talk: all of it, one kind or one part. It fills the list of the room, so the scroll, the search and the way back are those of the talk.

PIECE_ROWS = 60  # a long part is cut into pieces of some rows, since the room draws only those near the screen
came_in = types.SimpleNamespace(of=None, texts={}, parts=[], holds={}, top=0)  # the texts of what is open, by the name of their question, and what was made of them
TURN = re.compile(r"(?:\A|(?<=\n\n))#(\S[^\n]{0,200})\n")
TURN_NAMES = re.compile(r"(reply|ask|bash|read|write|files|call|first_programs|config|kit|model)\d+( ended)?$|(from|kit) \S|[@~./]|[\w./-]+\.md$|(turn|past|rules|told|names|idle|created|back|message|command)\d*$")

def read_open(kind="", at=None, name="", upto=0):
  """Open what the agent of this view reads: one kind or all of it, or the one part at that place."""
  one = {"kind": kind, "at": at, "name": name, "upto": upto}
  if one != view.read: leaves_view(view.agent, one)
  view.read = one
  me.held, me.empty = {}, 0
  items[:], heights[:] = [], []
  where.at, where.skip, where.drew, now.hit = None, 0, None, None
  fetch(); fills_in()

def read_by(agent):
  """What the session tells of what an agent reads: the names with their sizes before the first turn and in the turns, and each context that it compacted, the oldest first, as [row, time, tokens]."""
  got = look(context=True, to=agent) if agent in living() else {}
  return {"system": [], "turns": [], "pasts": [], **(got if isinstance(got, dict) and got.get("agent") == agent else {})}
def pasts(): return read_by(view.agent)["pasts"]
def before_turns(): return [name for name, _ in read_by(view.agent)["system"]]

def step_past(by):
  """To the context before or after the one that is open. The last one is that of now."""
  ways = [row - 1 for row, *_ in pasts()] + [0]
  at = (ways.index(view.read["upto"]) if view.read["upto"] in ways else len(ways) - 1) + by
  if 0 <= at < len(ways): read_open(view.read["kind"], upto=ways[at])

def to_talk(): go(view.agent)
@on("shows")
def _(*_):
  """Back to the talk or to another agent, by whatever way: the texts of before go."""
  if view.read or not came_in.of: return
  came_in.of, came_in.texts, came_in.parts, now.hit = None, {}, [], None
  for key in [k for k in seen if k[:6] == "reads "]: del seen[key]
@widget("reads")
def _(read): read_open(read["kind"], read["at"], read["name"], read["upto"])

def fetch():
  """Ask for each text of the view that is not here."""
  if not (r := view.read) or not me.linked: return
  if came_in.of != (of := (view.agent, r["upto"])): came_in.of, came_in.texts, came_in.parts = of, {}, []
  if type(r["upto"]) is str: return came_in.texts or came_in.texts.update({"reads turns": show("whence parts", *of)}) or fills_in()
  for key, more in [("reads turns", {"past": 0, **({"upto": r["upto"]} if r["upto"] else {})}), *[(f"reads part {name}", {"context": name}) for name in before_turns() if not r["upto"]]]:
    one = seen.setdefault(key, {"at": -99, "got": None})
    if key not in came_in.texts and me.now - one["at"] > 20: one["at"] = me.now; do("send", {"look": key, "to": view.agent, **more})

@on("linked")
def _(*_):
  """What was asked over a link that ended gets no answer, so it is asked again at once."""
  for key, one in seen.items():
    if key[:6] == "reads ": one["at"] = -99

@on("read")
def _(said):
  key = said.get("seen", "") if isinstance(said, dict) else ""
  if not view.read or not isinstance(key, str) or key[:6] != "reads ": return
  came_in.texts[key], came_in.parts = said.get("past") or said.get("part") or "", []
  fills_in()

HEAD = re.compile(r"(?:A PART of )?(\$ .*|(?!https?:)[^\s,]*[./][^\s,]*), (?:(\d+) of )?\d+ lines\b(\. )?")
def files_in(said):
  """What a program printed, as (path, what it did, its rows): each file that it read or changed by itself, and all else under no path."""
  made, left = [], None
  for row_ in said.split("\n"):
    m = None if left else HEAD.match(row_)
    if m or left == 0 or not made:
      path, left = m[1] if m and m[1][0] != "$" else "", int(m[2]) if m and m[2] else None
      if path or not made or made[-1][0]: made.append((path, "changed" if m and m[3] else "read", []))
    elif left: left -= not re.fullmatch(r"@\d+", row_)
    made[-1][2].append(row_)
  return made

def parts():
  """Each part of what is open, in the order in which the model reads it."""
  if came_in.parts or not (turns := came_in.texts.get("reads turns")): return came_in.parts
  known = {name for name, _ in read_by(view.agent)["turns"]}
  marks = [] if type(turns) is list else [m for m in TURN.finditer(turns) if m[1].rstrip("0123456789") in known or TURN_NAMES.match(m[1]) or m[1].split(" ")[0].rstrip("0123456789") in {*of_kits(), *kit_names()}]
  those = [(name, came_in.texts.get(f"reads part {name}", ""), "Instructions" if name == "instructions" else "Engine") for name in before_turns()]
  those += [(name, said, kind_of(name.rstrip("0123456789"))) for name, said in turns] if type(turns) is list else [(m[1], turns[m.end():after.start() if after else len(turns)].rstrip("\n"), kind_of(m[1].rstrip("0123456789"))) for m, after in zip(marks, [*marks[1:], None])]
  those = [(path or name, "\n".join(rows), "Files" if path else kind, f"  {did}{part_title(name)[19:]}" * bool(path))
    for name, said, kind in those for path, did, rows in (files_in(said) if name[:10] == "from reply" else [("", "", [said])])]
  rate = rates.get(view.agent, 3.6)
  came_in.parts = [types.SimpleNamespace(at=n, name=name, said=said, kind=kind, how=how, same=1, tokens=(len(said) + len(name) + 8) / rate, title=part_title(name), look=looks_as(name, kind))
    for n, (name, said, kind, how) in enumerate(those) if said and not unread(name)]
  whole = sum(p.tokens for p in came_in.parts) if not (view.read or {}).get("upto") else 0
  scale = filled(view.agent)[0] / whole if whole else 1  # all the parts together are what the panel says of them
  for n, p in enumerate(came_in.parts): p.at = n; p.tokens *= scale or 1
  came_in.holds = {}
  for p in came_in.parts: here = came_in.holds.setdefault(p.kind, {}); here[p.name] = here.get(p.name, 0) + p.tokens
  return came_in.parts

def again_as(p): return p.name if p.kind == "Files" else p.kind == "Results" and p.title

def by_file(those):
  """The same with each file once, however often it was read or changed, and so with a command that ran again, the largest first. A press on one opens all that was read of it."""
  got = {}
  for p in those: got.setdefault(again_as(p) or p.at, []).append(p)
  alone = lambda ps: types.SimpleNamespace(**{**vars(ps[0]), "said": "", "cuts": [(1, "")], "how": f"  {len(ps)} times" * (len(ps) > 1), "same": 1, "tokens": sum(p.tokens for p in ps)})
  return sorted(map(alone, got.values()), key=lambda p: -p.tokens)

TITLES = {"turn": "Whose turn it is", "told": "What it said", "past": "Summary of the earlier context", "rules": "Instructions that changed", "instructions": "How to work in furb",
  "furb": "The engine, read first"}
def part_title(name):
  """A part under a name that a person would say."""
  a = calls.get((view.agent, name.removeprefix("from ").removesuffix(" ended")))
  if name[:10] == "from reply" or name[:5] == "reply": return ("Output of a program" if name[0] == "f" else "Program") + (f"  {clock(a.at)}" if a else "")
  if a and a.kind == "first_programs": return short(re.split(r"[.:,\n]", str(a.words[0]).removeprefix("# "))[0])  # furb gives them a first line that says what they are for
  if name[:4] == "kit ": return f"The kit {name[4:]}"
  word, _, rest = name.partition(" ")
  if word in of_kits() and (rest or "{" not in of_kits()[word][3]): return of_kits()[word][3].format(rest)
  return TITLES.get(name) or ("".join(s for s, _ in pieces(label(a))) if a else name)

def unread(name):
  """Whether it is what a kit ran for itself since the last reply. The session tells each row of that time, and no model reads this one."""
  a = calls.get((view.agent, name.removesuffix(" ended")))
  return a and not a.by and a.kind in ("bash", "files", "read", "write")

def looks_as(name, kind):
  if name[:1] == "@": return "person"
  if kind == "Engine" or name[:5] == "reply" or name.endswith(".py"): return "program"
  return "prose" if kind in ("Instructions", "Memory files") or name == "past" or kind not in KINDS or name.endswith(".md") or name[:3] == "ask" else "plain"

def cut_up(p):
  """A part in pieces of some rows, each with the number of its first line. Prose is cut at an empty line outside of a block of code."""
  if hasattr(p, "cuts"): return p.cuts
  rows, p.cuts, lo, fenced = p.said.split("\n"), [], 0, False
  for n, row_ in enumerate(rows):
    fenced ^= row_.lstrip()[:3] == "```"
    if n - lo >= PIECE_ROWS and (p.look != "prose" or not row_.strip() and not fenced or n - lo >= 3 * PIECE_ROWS): p.cuts.append((lo + 1, "\n".join(rows[lo:n]))); lo = n
  p.cuts.append((lo + 1, "\n".join(rows[lo:])))
  return p.cuts

def parts_shown():
  """The parts that the view shows now."""
  r, those = view.read, parts()
  if r["at"] is not None and r["at"] < len(those) and (one := those[r["at"]]).name == r["name"]: return [p for p in those if p is one or again_as(p) and again_as(p) == again_as(one)]
  if r["kind"] == "Files": return by_file(p for p in those if p.kind == "Files")
  got = []
  for p in those:
    if r["kind"] not in ("", p.kind): continue
    if got and (p.name, p.said) == (got[-1].name, got[-1].said): got[-1].same += 1; continue
    p.same = 1; got.append(p)
  return got  # what the model reads again word for word stands once, with how often

def fills_in():
  """Put what is open into the list of the room, and stand at its first row."""
  if not view.read or not parts(): return
  key = f"part {view.agent} {view.read['upto']}"
  items[:] = [Item("part", n, f"{key} {p.at}.{k}", text=said, part=p, first=not k, last=k == len(cut_up(p)) - 1, line=line_, agent=view.agent) for n, (p, k, line_, said) in enumerate((p, k, line_, said) for p in parts_shown() for k, (line_, said) in enumerate(cut_up(p)))]
  heights[:] = [me.laid.get(i.key, -1) for i in items]
  came_in.top = 30
  if items: now.hold = ""; stand(0, 10 ** 6)  # the press that opened it holds no row of it in place
  me.dirty = True

@on("laid")
def _(*_):
  """The first rows stay in sight until it is known how tall those near them are, or until he moves."""
  if not view.read or not came_in.top or not items: return
  came_in.top -= 1
  was = where.at, where.skip
  now.hold = ""; stand(0, 10 ** 6)
  if (where.at, where.skip) != was: me.dirty = True

@on("key", "wheel")
def _(*_): came_in.top = 0

BEGINS = re.compile(r"[-*+•] |\d+[.)] |[#|>~<=]|```|--|[\w.-]+: ")
@functools.lru_cache(400)
def flowing(said):
  """Prose whose lines its writer broke at some width, as whole paragraphs, since the page breaks them. A short line ended by intent."""
  made, long_, fenced = [], False, False
  for line in said.split("\n"):
    bare_ = line.strip()
    fence = bare_[:3] in ("```", "~~~")
    if long_ and bare_ and not fenced and not BEGINS.match(bare_): made[-1] += " " + bare_
    else: made.append(line)
    fenced ^= fence
    long_ = len(line) > 60 and not fenced and bare_[:1] not in "#|<"
  return "\n".join(made)

@widget("part")
def part_drawn(i):
  p = i.part
  head = ["", text((p.title, "bold"), (p.how + f"  {p.same} times" * (p.same > 1), "dim"), lead=icon("swatch", ink(p.kind)), right=(f"  {thousands(p.tokens)}", "dim"), cut=True, on=f"reading {p.at}"), ""] if i.first else []
  if not p.said: return head[1]
  if p.look == "program":
    inks = inked(plain(p.said))[i.line - 1:] if len(p.said) < 60_000 else inked(plain(i.text))
    body = [text(*one, lead=(f"{n:>5}  ", "faint aside"), fill="quiet") for n, one in enumerate(inks[:i.text.count("\n") + 1], i.line)]
  elif p.look == "person": body = [plate(text(plain(i.text)), "fill", edge="bar", style="you")]
  elif p.look == "prose": body = [box(markdown(flowing(plain(i.text))), edge="none", left=2)]
  else: body = [text([plain(i.text), ""], lead="  ")]
  return column(*head, *body, *([text(""), text(("Next  ", "dim"), (then.title, ""), lead="  ", right=(f"  {thousands(then.tokens)}", "dim"), cut=True, on=f"reading {then.at}")] if i is items[-1] and (then := next_part()) else []))

def next_part():
  """The part of the same kind that the model reads after the one that is open alone, or None."""
  if (r := view.read) and r["at"] is not None: return next((p for p in parts()[r["at"] + 1:] if r["kind"] in ("", p.kind) and (p.name != r["name"] or p.kind != "Files")), None)

def largest(wide):
  """The largest parts of what is open, as rows to press. They stand at the top of the panel."""
  if not view.read or not parts(): return []
  those = by_file(p for p in parts() if view.read["kind"] in ("", p.kind))[:6]
  return [text((f"Largest in {view.read['kind']}" if view.read["kind"] else "Largest", "dim")), *[text((p.title, "bold" if (on_ := view.read["at"] == p.at) else ""), lead="  ", right=(f"  {thousands(p.tokens)}", "" if on_ else "dim"), cut=True, fill="mark" if on_ else "", on=f"reading {p.at}") for p in those], text("")]

@click("reading")
def _(at):
  """Shows that part alone, and all of its kind again at a second press."""
  r, n = view.read, int(at)
  if not r or n >= len(parts()): return
  if r["at"] == n: return read_open(r["kind"], upto=r["upto"])
  read_open(r["kind"], n, parts()[n].name, r["upto"])
@tip("reading")
def _(at):
  p = next((p for p in came_in.parts if str(p.at) == at), None)
  return p and [(p.title, ""), (f"  {many(p.said.count(chr(10)) + 1, 'line')}", "dim"), ("   click to show " + ("all of its kind" if view.read and view.read["at"] == p.at else "it alone"), "faint")]
click("whence")(lambda name: read_open(upto=name))
click("to_talk")(lambda _: to_talk())
tip("to_talk")(lambda _: [("back to the conversation", "dim"), ("   esc", "faint")])

NOT_KEPT = "furb keeps this text only for the current context"

@wrap("room")
def _(below):
  if not (r := view.read): return below
  fetch()
  if items: return below
  return middle(text(("Loading the context" if not came_in.parts else NOT_KEPT if r["upto"] and r["kind"] in ("Instructions", "Engine") else "Nothing of this kind stands in this context", "dim")))

@wrap("top")
def _(below):
  if not (r := view.read): return below
  those = parts_shown()
  told = [(f"  {many(len(those), 'part')}  {thousands(sum(p.tokens * getattr(p, 'same', 1) for p in those))} tokens", "dim")] * bool(those)
  name = those[0].title if r["at"] is not None and those else r["kind"] or ("Everything", "New for this reply")[type(r["upto"]) is str]
  when = next((f"  before {clock(at)}" for row, at, _ in pasts() if row - 1 == r["upto"]), "") if r["upto"] else ""
  if me.width < 100: told = [("  " + one[0].split("  ")[-1].removesuffix(" tokens"), "dim") for one in told]
  return text((name, "bold"), (f" of {view.agent}" * (me.width >= 100), "dim"), (when, "dim"), *told, lead=[(*icon("back"), "to_talk"), *[(*icon("next"), "key alt+right")] * bool(trail.next), ("back to the conversation   " if me.width >= 100 else "back   ", "dim", "to_talk")], right=below[1].get("right", []) if below and below[0] == "t" else [], cut=True)

@wrap("foot")
def _(below):
  if me.tip or draft.text or now.seek is not None or now.quit > me.now or now.halt > me.now or turned() or dialogs: return below
  if not view.read: return below
  ways = [row - 1 for row, *_ in pasts()] + [0]
  at, (total, under) = ways.index(view.read["upto"]) if view.read["upto"] in ways else len(ways) - 1, spanned()
  return hints(("esc", "back to the conversation", "esc"), *[("left", "earlier context", "left")] * (at > 0), *[("right", "later context", "right")] * (at < len(ways) - 1), *[("tab", "next part", "tab")] * bool(next_part()), *[("pageup", "further up", "pageup")] * (total - under > max(me.room, 1)), *[("pagedown", "further down", "pagedown")] * (under > 0), ("ctrl+f", "find", "ctrl+f"))

@key("esc")
def _():
  if not view.read or found() or turned() or now.seek is not None: return False
  to_talk()

@key("tab")
def _():
  if not view.read or draft.text or turned() or dialogs or not (then := next_part()): return False
  read_open(view.read["kind"], then.at, then.name, view.read["upto"])
def moves_on(): return not (draft.text or dialogs or turned() or now.seek is not None)
for name_, by_ in ("left", -1), ("right", 1): key(name_)(lambda by=by_: step_past(by) if view.read and moves_on() else False)

# A compaction: when it comes, by how much, and the summary that its agent works from
@once
def limits(): return {k["key"][13:]: k["value"] for k in me.config["keys"] if k["key"][:13] == "kits.compact."}
def compacts_at(model, window):
  """At how many tokens an agent with this model compacts by itself, as _most() of agent.py reckons it."""
  own = [one for one in limits().get("limits") or [] if one.get("limit") and any(fnmatch.fnmatchcase(model, one.get("name", "") + end) for end in ("", "/*"))]
  return min(max(own, key=lambda one: len(one["name"]))["limit"] if own else limits().get("limit") or 250_000, 0.6 * window)

@on("line")
def _(said):
  """A past that was cut with no question, by the agent itself or since the model took no more of it."""
  for f in [said["entry"]] if "entry" in said else said.get("past") or ():
    match f["said"]:
      case ["forget", by, _, text, *_] if by or text[:12] == "The request ":
        if not (by or "").startswith("command"): put("note", f["at"], f"{f['agent']}.{f['row']}", f["agent"], text="The context was too long for the model. Only its newest part was kept." if text[:12] == "The request " else "Compacted the context", style="dim", parts=True)

def mine(a): return "'keep'" in str(a.words[1]) and "'know'" in str(a.words[1])

NEAR = 1000  # rows
def read_at(agent, rows):
  """What the first of these rows that asked a model says of how much it read. A row that is not near is not known here, and all of them, some 60,000, ended the sandbox."""
  return next((one.value[1] for r in rows[:NEAR] if (one := calls.get((agent, f"reply{r}"))) and one.value and one.value[1]), 0)

def sizes(a):
  """How long the past was before a choice and after it, in tokens, and the parts that stay word for word. The later size comes with the next answer of the model."""
  if hasattr(a, "sizes"): return a.sizes
  row, last = int(a.name[3:]), me.last.get(a.agent, 0)
  cut = next((r for r in range(row, last + 1)[:NEAR] if (a.agent, f"forget{r}") in calls), None) if a.value else None
  if a.value and not cut: return 0, 0, []
  got = read_at(a.agent, range(cut or row, 0, -1)), read_at(a.agent, range(cut, last + 1)) if cut else 0, calls[a.agent, f"forget{cut}"].words[0] if cut else []
  if got[1]: a.sizes = got
  return got

@wrap("parts")
def _(below, a): return below or mine(a) and bool(a.value)

@wrap("inner")
def _(below, a, whole=False):
  if not mine(a): return below
  had, has, stay = sizes(a)
  if not whole:
    size = [(f"  {thousands(had)} to {thousands(has)} tokens" if has else f"  {thousands(had)} tokens{' before' * bool(a.value)}", "dim")] * bool(had and (a.value or a.end is None))  # until its end is known here, no size is said
    return ["Compacting the context" if a.end is None else "Could not compact the context" if a.error else "Compacted the context", *size]
  if not a.value: return text((str(a.words[2]), "dim"), most=12)
  kept = [name for name in a.value["keep"] if name in stay]
  return column(text(("Summary", "bold")), markdown(str(a.value["know"])), "",
    text((f"{many(len(kept), 'part')} {'was' if len(kept) == 1 else 'were'} kept word for word.", "dim")) if kept else None, text(("The agent works from this summary now. You can still read everything above.", "dim")))
known_as("compact", "summarize")
