"""adopt, in the window: /import shows what another program holds in this project and furb can take over. Each change stands there whole before it is written, and /import undo takes all of it back."""
own = state("adopt", open=False, talks=False, find="", page="", up=0, more=False, last=None, sent={}, took=None)  # sent: what a command of his does now, by the id of the proposal, as (when, what, the proposal as he saw it), so its page stands still and a kit that begins anew knows it. took: the words that he searched by when he took one. talks: the list holds the sessions of other programs alone. last: what the folder gave, so nothing goes from the screen while it is read again, also when a setting loads the kits anew
had = types.SimpleNamespace(wrong={}, said="", since=0.0, got=None, old=None, told=False)  # wrong: why it was not done, till he asks again, and said the last answer. got: the last answer, and old the one before he asked again at since. told: a command of his ended, and what it did is read
KEYS_ = "kits.guard.rules", "kits.guard.on", "kits.guard.keeps", "kits.guard.others", "kits.mcp.on", "kits.mcp.servers", "kits.memory.also"  # those of _KEYS in agent.py
FIRST_ = "furb can take over"  # its rows are the ones that wait for him
UNDOES, WRITES = "Taking it back", "Writing"
HEADS = {"kits.guard.rules": "Commands", "kits.guard.on": "The rules hold", "kits.mcp.servers": "Servers", "kits.mcp.on": "Agents can use them"}  # shorter than the names of the settings, below the title of a change
ASKS = "$import-project Look at how this project works and propose in /import what furb can take over or do better here."

def got_():
  """What stands in the folder of the session, by the settings of now. A proposal of an agent can name more settings, and look.py then says it all once more."""
  more = [key for one in (own.last or {}).get("kept", {}).get("proposed", {}).values() for key, *_ in one["sets"]]
  names_ = {*KEYS_, *more}
  got = look(kit="adopt", said={"keys": {k["key"]: [k["value"], k["file"] or ""] for k in me.config["keys"] if k["key"] in names_}})
  if got and got is not had.got:
    had.got = own.last = got
    if had.told: had.told = False; own.sent = {}
  return own.last
def anew_():
  for key, one in seen.items():
    if key.startswith('{"kit": "adopt"'): one["at"] = 0
  had.old, had.since = had.got, me.now
def reads_(else_=""): return "Reading it again" if had.got is had.old and me.now - had.since < 10 else else_
def every_(): got = got_() or {}; return [*got.get("found", []), *got.get("left", [])]
def page_():
  """The proposal of the open page. While it is written it stands as he saw it, since each setting that is in place leaves the difference."""
  return own.sent[own.page][2] if works_on(own.page) else next((one for one in every_() if one["id"] == own.page), None)
def list_(): return next((d for d in dialogs if getattr(d, "only", "") == "Import"), None)

def sends(line, does, *ids):
  """Send a command for him, and show at its rows what it does meanwhile."""
  now_ = {one["id"]: {**one, "told": place_(one)} for one in every_()}
  own.sent = {**own.sent, **{id: [me.now, does, now_.get(id)] for id in ids}}
  for id in ids: had.wrong.pop(id, None)
  send(command=line, to=view.agent)
def place_(one):
  """Which of those that wait for him it is, as 1 of 3."""
  ids = [each["id"] for each in (got_() or {}).get("found", [])]
  return f"{ids.index(one['id']) + 1} of {len(ids)}" if len(ids) > 1 and one["id"] in ids else ""
def takes(*those): own.took = own.find; sends(f"/take_import at={time.strftime('%Y-%m-%d', time.localtime(me.now + me.offset))} " + " ".join(f"{one['id']}:{one['sha']}" for one in those), WRITES, *[one["id"] for one in those])
def works_on(id):
  """What a command of his does to this one at the moment, or ""."""
  at, does, one = own.sent.get(id, (-99, "", None))
  if me.now - at >= 60: return ""
  if does != WRITES or not one: return does
  again(0.5)
  those, holds = [each for when, _, each in own.sent.values() if when == at and each], {k["key"]: k["value"] for k in me.config["keys"]}
  wrote = {a.words[0] for a in calls.values() if a.kind == "write" and a.end and a.at >= at - 1}
  steps = [holds.get(key) == value for each in those for key, value, _ in each["sets"]] + [any(path.endswith(name) for path in wrote) for each in those for name in each["files"]]
  return f"{does} {min(sum(steps) + 1, len(steps))} of {len(steps)}"
def closes_():
  own.open, own.page = False, ""
  for p in [p for p in dialogs if p is list_() or type(p).__name__ == "Offer"]: dialogs.remove(p)
def changes(one): closes_(); emit("fill", f"Change the proposal “{one['title']}” of /import: ")
def asks_(): closes_(); send(say=ASKS, to=view.agent)

def heads_(said):
  """Where the lines below it go: a setting by its name for people, or a file."""
  key, _, at = said.partition(" in ")
  if key in HEADS: return text((HEADS[key], "bold"), (f"  {said}", "faint"), lead="  ", cut=True)
  title = next((k["title"] for k in me.config["keys"] if k["key"] == key and k.get("title")), "")
  return text((title or said, "bold"), (f"  {said}" * bool(title), "faint"), lead="  ", cut=True)

def turns_(said, how):
  """A kit that goes on or off, in one row."""
  key, was, now_ = said.partition(" in ")[0], *how.split(" > ")
  return text((HEADS.get(key) or f"The kit {key[5:-3]}", "bold"), (f"  {was} ", "dim"), icon("next"), (now_, "good" if now_ == "on" else "bad"), (f"  {said}", "faint"), lead="  ", cut=True)

class Offer(View):
  """One change, whole: why, and each line that it writes. enter takes it."""
  back = "back"
  def sheet(self):
    if not (one := page_()): return sheet("Import", text(("This is no longer proposed" if own.last else "Reading this project", "dim"), lead="  "))
    wrong = had.wrong.get(one["id"], "")
    rows, high = one["diff"].split("\n"), max(4, me.height - 20 - len(one["not"]) - 4 * bool(wrong))
    rows = [each for n, row in enumerate(rows) for each in ([""] * (n > 0 and row[:2] in ("@ ", "= ")) + ([row + "\n" + rows[n + 1]] if row[:2] == "= " else [] if n and rows[n - 1][:2] == "= " else [row]))]  # how a switch stands goes into its own row
    own.up = max(0, min(own.up, len(rows) - high))
    lines = [heads_(row[2:]) if row[:2] == "@ " else turns_(*row[2:].split("\n")) if row[:2] == "= " else text((row, {"+": "good", "-": "bad"}.get(row[:1], "dim")), lead="  ", cut=True, role="code") for row in rows[own.up:own.up + high]]
    more = len(rows) - own.up - high; own.more = more > 0
    under = [text((f"{many(more, 'more line')} below", "faint"), lead="  ")] * (more > 0) + ["", *[text((f"Not taken: {why}", "warn"), lead="  ", measure=READS) for why in one["not"]]] * bool(one["not"]) + ["", text((wrong, "bad"), lead="  ", measure=READS)] * bool(wrong)
    return sheet(one["title"], text(one["why"], lead="  ", measure=READS), "", *lines, *under, told=one["told"] if "told" in one else place_(one))
  def move(self, by): own.up += by
  def foot(self):
    """What goes on takes the place of the keys, as many rows as they had, so the page above does not move."""
    below = super().foot()
    return column(text((does, "dim"), lead="  "), *[""] * (len(below[2]) - 1 if below[0] == "c" else 0)) if (does := works_on(own.page)) else below
  def __call__(self, name, *x): return super().__call__(name, *x) if not works_on(own.page) or name in ("esc", "ctrl+c", "q") or name in STEPS else None
  def keys(self):
    if not (one := page_()): return []
    left = [each for each in got_()["found"] if each["id"] != one["id"]]
    out = one["id"] in [each["id"] for each in got_()["left"]]
    keys_ = [("enter", "take", lambda: takes(one)), ("c", "change", lambda: changes(one)), ("l", "propose again" if out else "leave", lambda: (sends(f"/leave_import id={one['id']}" + " on=no" * out, "Bringing it back" if out else "Leaving it out", one["id"]), self.end()))]
    return keys_ + [("a", f"take all {len(left) + 1}", lambda: takes(one, *left))] * bool(left and not out) + [("pagedown", "read on", lambda: self.move(5))] * own.more
  def end(self): super().end(); own.page = ""; opens_()
def looks(id): own.page, own.up = id, 0; Offer.open()

def row_(name, does, about, under, says=("look at it", ""), also=None, stays=True):
  one = deed(name, does, about=about, group="Import", rare=True, stays=stays, tells=("", ""), says=says, also=also, thing=f"import {under} {name}")  # one that was taken is another row than it was
  one.under = under
  return one

@wrap("deeds")
def _(below):
  """What furb can take over comes first, then what only an agent can judge, what was taken and what works already."""
  if not (p := list_()): return below
  p.counts = lambda those: many(len(those), "session") if own.talks else f"{len((own.last or {}).get('found', []))} to take"
  if own.talks: return [*(below or []), *talks_(30)]
  if not me.config["keys"]: again(0.3); return below
  for n, head in enumerate((FIRST_, "What needs judgment", "Sessions of Claude Code", "Taken", "Left out", "Works already")): p.kept.setdefault(head, n)
  if not (got := got_()): again(0.5); return [*(below or []), row_("Reading this project", lambda: None, "", "Import", ("", ""))]
  if "why" in got: return [*(below or []), row_("This project cannot be read", anew_, reads_(got["why"]), "Import", ("look again", ""))]
  rows = []
  for head, those in (FIRST_, got["found"]), ("Left out", got["left"]):
    for one in those:
      if works_on(one["id"]): again(1)
      rows.append(row_(one["title"], lambda id=one["id"]: looks(id), had.wrong[one["id"]] if one["id"] in had.wrong else does if (does := works_on(one["id"])) and does != UNDOES else one["brief"][:1].upper() + one["brief"][1:] if " " in one["brief"].split(",")[0] else one["brief"], head, ("look at it", "take it"), lambda one=one: takes(one)))
  if not got["found"]: rows.insert(0, row_("Nothing more" if got["taken"] or got["left"] else "Nothing yet", anew_, reads_(f"All that furb can take over by itself is {'taken' if got['taken'] else 'left out'}" if got["taken"] or got["left"] else "No other program holds something here that furb lacks"), FIRST_, ("look again", "")))
  asks = got["asks"]
  rows.append(row_("Ask an agent to look", asks_, (" and ".join(filter(None, [", ".join(asks[:-1]), asks[-1]])) if asks else "Habits that a setting or a kit can hold") + ". It proposes and writes nothing", "What needs judgment", ("ask it", ""), stays=False))
  rows += talks_(5)
  rows += [row_(one["title"], lambda id=one["id"]: sends(f"/undo_import id={id}", UNDOES, id), UNDOES if works_on(one["id"]) == UNDOES else had.wrong[one["id"]] if one["id"] in had.wrong else time.strftime("On %-d %B", time.strptime(one["at"], "%Y-%m-%d")) if one["at"] else "", "Taken", ("take it back", "")) for one in got["taken"]]
  if got["works"]: rows.append(row_(", ".join(got["works"]), anew_, reads_(), "Works already", ("look again", "")))
  if p.saw and p.saw[1] not in [one.thing for one in rows]: p.pick, p.saw = min(p.pick, max(0, len(got["found"]) - 1)), None  # what he took is gone from its place, so the next one is lit, and never a row whose enter takes it back
  return [*(below or []), *rows]

def talks_(most):
  """The sessions that another program holds of this folder, a row each. enter goes on with one here."""
  got = look(kit="adopt", said={"sessions": 30})
  if got is None: again(0.5); return [row_("Reading the sessions", lambda: None, "", "Sessions", ("", ""))] if own.talks else []
  if "why" in got: return [row_("The sessions cannot be read", anew_, got["why"], "Sessions", ("look again", ""))]
  if not got["sessions"] and own.talks: return [row_("No session stands for this folder", anew_, "Claude Code keeps its own below ~/.claude/projects", "Sessions", ("look again", ""))]
  when = lambda one: "in use there now" if me.now - one["when"] < 120 else time.strftime("%-d %b %H:%M", time.localtime(one["when"] + me.offset))
  return [row_(one["title"], lambda one=one: (closes_(), send(command=f"/import_session {one['id'][:8]}", to=view.agent)), " · ".join(filter(None, [when(one), one["last"] if one["last"] != one["title"] else ""])), f"Sessions of {one['program']}", ("go on with it here", ""), stays=False) for one in got["sessions"][:most]]

def opens_():
  own.open = True
  if not list_(): show("lists", "Import", "Search the sessions of this folder" if own.talks else "Search what furb can take over", own.find)
  list_().on = True

@command
def import_(what=""):
  """Bring a project from Claude Code, Codex, Cursor or another program. Each change is shown before it is written, and undo takes them back. session goes on with one of Claude Code"""
  if what.strip() == "undo": return sends("/undo_import", UNDOES, *[one["id"] for one in (own.last or {}).get("taken", [])])
  if not own.open: own.last = None
  own.talks = what.split()[:1] == ["session"]
  own.find = what.strip()[7:].strip() if own.talks else what
  anew_(); opens_()
known_as("import", "migrate", "adopt")

@on("told")
def _(line, said):
  """What a command did stands in the folder now, so it is read again."""
  if re.match(r"/(take|leave|undo)_import\b", str(line)): had.told = True; anew_(); again(0); own.page and not Offer.shown() and Offer.open(); goes_on(); wrong_(plain(str(said)).strip()); finds_()
@on("ran")
def _(line, failed):
  """What was not done says why at its own rows, since the answer stands behind them."""
  if failed and re.match(r"/(take|leave|undo)_import\b", str(line)): had.wrong.update({id: had.said for id in own.sent if id not in had.wrong})
def wrong_(said):
  """Of several that he took at once each has a line, by its title, with 'taken' or why not."""
  first = lambda text: text[:1].upper() + text[1:]
  had.said = first(said)
  for one in every_():
    for row in said.split("\n") if one["id"] in own.sent else []:
      if row.startswith(f"{one['title']}: ") and not row.startswith(f"{one['title']}: taken"): had.wrong[one["id"]] = first(row[len(one["title"]) + 2:].rstrip("."))
def finds_():
  """The words that found what he took would show it alone, where enter takes it back. So they go with it, unless he writes others by now."""
  took, own.took = own.took, None
  if took and took == own.find and not all(id in had.wrong for id in own.sent):
    own.find = ""
    if p := list_(): p.sets("")
def goes_on():
  """The page of what he took gives way to the next one, and the list comes back after the last."""
  if (p := Offer.shown()) and page_() is None: p.end()

@on("key", "type", "click")
def _(*_):
  p = list_(); own.open = bool(p or Offer.shown())
  if p: own.find = p.value
@on("drawn")
def _(*_):
  """A setting that changes loads the kits anew, which ends the list: his comes back, below the page that he reads. A page whose proposal is gone gives way."""
  if own.open and not list_() and not Offer.shown() and not dialogs: opens_(); again(0)
  if Offer.shown() and own.last and not page_() and not works_on(own.page): Offer.shown().end(); again(0)

@wrap("hides")
def _(below, a):
  """The record that undo needs is no change of his files."""
  return below or a.kind == "write" and "/imports/" in str(a.words[0]) and str(a.words[0]).endswith(".json")

@wrap("talk")
def answers_only(below, i, on=False, high=0):
  """What /import sends for him leaves no row with its digests: the answer names what came of it. The list shows what is left out, so of that no answer stays either. What went wrong stays."""
  if getattr(i, "plain", False) and i.text.startswith(("/take_import ", "/leave_import ", "/undo_import")): return None
  if getattr(i, "answers", False) and i.about.startswith("/leave_import") and not getattr(i, "failed", False): return None
  return below
