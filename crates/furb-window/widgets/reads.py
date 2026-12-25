"""reads: what an agent reads, in the place of the talk: all of it, one kind or one part. It fills the list of the room, so the scroll, the search and the way back are those of the talk."""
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

def to_talk():
  """Back to the talk, at the row where he left it."""
  if view.read: leaves_view(view.agent, None)
  view.read, came_in.of, came_in.texts, came_in.parts = None, None, {}, []
  me.held = {}
  for key in [k for k in seen if k[:6] == "reads "]: del seen[key]
  where.at, where.skip, where.drew, now.hit = None, 0, None, None
  refill()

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
  those = [(name, came_in.texts.get(f"reads part {name}", ""), {"instructions": "Instructions", "furb": "Engine"}.get(name, "Kits")) for name in before_turns()]
  those += [(name, said, kind_of(name.rstrip("0123456789"))) for name, said in turns] if type(turns) is list else [(m[1], turns[m.end():after.start() if after else len(turns)].rstrip("\n"), kind_of(m[1].rstrip("0123456789"))) for m, after in zip(marks, [*marks[1:], None])]
  those = [(path or name, "\n".join(rows), "Files" if path else kind, f"  {did}{part_title(name)[19:]}" * bool(path))
    for name, said, kind in those for path, did, rows in (files_in(said) if name[:10] == "from reply" else [("", "", [said])])]
  rate = rates.get(view.agent, 3.6)
  came_in.parts = [types.SimpleNamespace(at=n, name=name, said=said, kind=kind, how=how, same=1, tokens=(len(said) + len(name) + 8) / rate, title=part_title(name), look=looks_as(name, kind))
    for n, (name, said, kind, how) in enumerate(those) if said]
  whole = sum(p.tokens for p in came_in.parts) if not (view.read or {}).get("upto") else 0
  scale = filled(view.agent)[0] / whole if whole else 1  # all the parts together are what the panel says of them
  for n, p in enumerate(came_in.parts): p.at = n; p.tokens *= scale or 1
  came_in.holds = {}
  for p in came_in.parts: here = came_in.holds.setdefault(p.kind, {}); here[p.name] = here.get(p.name, 0) + p.tokens
  return came_in.parts

def by_file(those):
  """The same with each file once, however often it was read or changed, the largest first. A press on one opens all that was read of it."""
  got = {}
  for p in those: got.setdefault(p.name if p.kind == "Files" else p.at, []).append(p)
  alone = lambda ps: types.SimpleNamespace(**{**vars(ps[0]), "said": "", "cuts": [(1, "")], "how": f"  {len(ps)} times" * (len(ps) > 1), "same": 1, "tokens": sum(p.tokens for p in ps)})
  return sorted(map(alone, got.values()), key=lambda p: -p.tokens)

TITLES = {"turn": "Whose turn it is", "told": "What it said", "past": "Summary of the earlier context", "rules": "Instructions that changed", "instructions": "How to work in furb",
  "furb": "The engine, read first"}
def part_title(name):
  """A part under a name that a person would say."""
  a = calls.get((view.agent, name.removeprefix("from ").removesuffix(" ended")))
  if name[:10] == "from reply" or name[:5] == "reply": return ("Output of a program" if name[0] == "f" else "Program") + (f"  {clock(a.at)}" if a else "")
  if name[:4] == "kit ": return f"The kit {name[4:]}"
  word, _, rest = name.partition(" ")
  if rest and word in of_kits(): return of_kits()[word][3].format(rest)
  return TITLES.get(name) or ("".join(s for s, _ in pieces(label(a))) if a else name)

def looks_as(name, kind):
  if name[:1] == "@": return "person"
  if kind in ("Programs", "Engine") or kind == "Kits" and name in before_turns() or name.endswith(".py"): return "program"
  return "prose" if kind in ("Instructions", "Summary") or kind not in KINDS or name.endswith(".md") or name[:3] == "ask" else "plain"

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
  if r["at"] is not None and r["at"] < len(those) and (one := those[r["at"]]).name == r["name"]: return [p for p in those if p is one or p.kind == "Files" and p.name == one.name]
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
  head = ["", text((p.title, "bold"), (p.how + f"  {p.same} times" * (p.same > 1), "dim"), lead=("■ ", ink(p.kind)), right=(f"  {thousands(p.tokens)}", "dim"), cut=True, on=f"reading {p.at}"), ""] if i.first else []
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
  return p and [(p.title, ""), (f"  {many(p.said.count(chr(10)) + 1, 'line')}", "dim"), ("   press shows " + ("all of its kind" if view.read and view.read["at"] == p.at else "it alone"), "faint")]
click("whence")(lambda name: read_open(upto=name))
click("to_talk")(lambda _: to_talk())
tip("to_talk")(lambda _: [("back to the conversation", "dim"), ("   esc", "faint")])

NOT_KEPT = "furb keeps this text only for the current context"

@wrap("room")
def _(below):
  if not (r := view.read): return below
  fetch()
  if items: return below
  return middle(text(("Loading the context" if not came_in.parts else NOT_KEPT if r["upto"] and r["kind"] in ("Instructions", "Engine", "Kits") else "Nothing of this kind stands in this context", "dim")))

@wrap("top")
def _(below):
  if not (r := view.read): return below
  those = parts_shown()
  told = [(f"  {many(len(those), 'part')}  {thousands(sum(p.tokens * getattr(p, 'same', 1) for p in those))} tokens", "dim")] * bool(those)
  name = those[0].title if r["at"] is not None and those else r["kind"] or ("Everything", "New for this reply")[type(r["upto"]) is str]
  when = next((f"  before {clock(at)}" for row, at, _ in pasts() if row - 1 == r["upto"]), "") if r["upto"] else ""
  if me.width < 100: told = [("  " + one[0].split("  ")[-1].removesuffix(" tokens"), "dim") for one in told]
  return text((name, "bold"), (f" of {view.agent}" * (me.width >= 100), "dim"), (when, "dim"), *told, lead=[("← ", "dim", "to_talk"), *[("→ ", "dim", "key alt+right")] * bool(trail.next), ("back to the conversation   " if me.width >= 100 else "back   ", "dim", "to_talk")], right=below[1].get("right", []) if below and below[0] == "t" else [], cut=True)

@wrap("foot")
def _(below):
  if me.tip or draft.text or now.seek is not None or now.form or now.quit > me.now or now.halt > me.now or turned() or dialogs: return below
  if fills.open and not me.beside: return hints(("esc", "close the context", "esc"))
  if not view.read: return below
  ways = [row - 1 for row, *_ in pasts()] + [0]
  at, (total, under) = ways.index(view.read["upto"]) if view.read["upto"] in ways else len(ways) - 1, spanned()
  return hints(("esc", "back to the conversation", "esc"), *[("left", "earlier context", "left")] * (at > 0), *[("right", "later context", "right")] * (at < len(ways) - 1), *[("tab", "next part", "tab")] * bool(next_part()), *[("pageup", "further up", "pageup")] * (total - under > max(me.room, 1)), *[("pagedown", "further down", "pagedown")] * (under > 0), ("ctrl+f", "find", "ctrl+f"))

@key("esc")
def _():
  if fills.open and not me.beside: return False  # the panel lies over it, so it goes first
  if not view.read or found() or turned() or now.seek is not None: return False
  to_talk()

@key("tab")
def _():
  if not view.read or draft.text or turned() or dialogs or not (then := next_part()): return False
  read_open(view.read["kind"], then.at, then.name, view.read["upto"])
for name_, by_ in ("left", -1), ("right", 1): key(name_)(lambda by=by_: step_past(by) if view.read and moves_on() else False)

def steps(from_, to):
  """One view back or forward, as he left it. That of an agent that is gone is left out."""
  while from_ and from_[-1][0] not in agents: from_.pop()
  if not from_: return False
  agent, read, *stood = from_.pop()  # a step within one view says where he stood in it
  to.append([view.agent, view.read, *[places.get(view.agent)] * len(stood)])
  trail.steps = True
  try:
    if agent != view.agent: go(agent)
    if read: read_open(read["kind"], read["at"], read["name"], read["upto"])
    elif view.read: to_talk()
    if stood: places[agent] = stood[0]; refill()
  finally: trail.steps = False

# The side buttons of a mouse go as in a browser, also over a draft, which stays in the input. What lies over the page is the last place where he went, so back shuts that first.
@key("back", over=True)
def _():
  if dialogs or now.form or now.seek is not None: press("esc")
  elif trail.was: steps(trail.was, trail.next)
  elif view.agent != home(): go(home())
@key("forward", over=True)
def _():
  if not dialogs and trail.next: steps(trail.next, trail.was)

def moves_on(): return not (draft.text or dialogs or turned() or now.form or now.seek is not None)
# In a draft these keys go by a word, and with none by a view.
for name_, from_, to_ in ("alt+left", "was", "next"), ("alt+right", "next", "was"):
  key(name_, over=True)(lambda one=from_, to=to_: steps(getattr(trail, one), getattr(trail, to)) if moves_on() else False)
