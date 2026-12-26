"""views: what stands beside the talk and in its place: the sessions, the model, what fills the context, the settings, the kits, the help, and the list of all that he can do."""

@press("sheet", tip="click for what enter does there")
def _(name):
  """A press on a row of a list does what enter does there."""
  v = holder()
  v.at, v.field = name, None
  if (i := v.here()) and i.name == name and i.does: i.does[0][2]()
press("field", tip="click to choose it")(lambda n: holder().takes(int(n)))

# Beside the talk.

def breadth():
  """How wide the side is, or 0 when the window has no room for it or he hid it."""
  return next((wide for least, wide in ((180, 48), (140, 40), (110, 34)) if me.wide >= least), 0) if view.id and me.notes.get("side") is not False else 0
def bar(parts, wide, of=1.0):
  """Shares of one whole as a line, each as (share, look), and what is left of it. A cell looks as the share at its middle, so many small ones make it no longer."""
  ends = [*itertools.accumulate(share for share, _ in parts)]
  all_ = ends[-1] if ends else 0
  full = min(wide, max(round(all_ / (of or 1) * wide), int(all_ > 0)))
  looks = [next(look_ for end, (_, look_) in zip(ends, parts) if (n + 0.5) * all_ < end * full) for n in range(full)]
  return [*[("━" * len([*some]), look_) for look_, some in itertools.groupby(looks)], ("━" * (wide - full), "line")]
def called(s): return s.get("name") or short(s.get("first", ""), 40) or "a new session"
def near():
  """The sessions of this project that are open, each below the one that began it, the newest first."""
  own, pins = stands.get(view.id, {}).get("project"), me.notes.get("pins") or []
  those = sorted((s for s in stands.values() if s.get("does") != "ended" and s.get("project") == own), key=lambda s: (s["id"] not in pins, -s.get("born", 0)))
  names = {s["id"] for s in those}
  def below(of, deep): return [x for s in those if (s["by"] if s["by"] in names else "") == of for x in ((s, deep), *below(s["id"], deep + 1))] if deep < 9 else []
  return below("", 0)
def ranked(s):
  """Where it stands in a list: what he pinned first, then what asks him, then what works, then the newest."""
  return s["id"] not in (me.notes.get("pins") or []), {"asks": 0, "halted": 0, "works": 1, "opens": 1, "waits": 1}.get(s["does"], 2), -s.get("last", 0)
def afar():
  """The open sessions of his other projects, without the agents that those began, but for one that asks him."""
  own = stands.get(view.id, {}).get("project")
  return sorted((s for s in stands.values() if s.get("does") != "ended" and s.get("project") != own and (s["by"] not in stands or s["does"] == "asks")), key=ranked)
def unread(s):
  """Whether it said something that he has not seen, in a session that he began or where he looked before."""
  said = s.get("said") or {}
  return said.get("who") not in (None, me.who) and said["at"] > me.notes.get(f"seen.{s['id']}", 0 if s["by"] == me.who else me.now)
@on("state", "sessions", "view", "focused")
def _(*_):
  """What stands before him is read, in each window of his and also after a restart."""
  at = (stands.get(view.id, {}).get("said") or {}).get("at", 0)
  if me.focused and at > me.notes.get(f"seen.{view.id}", 0): note(f"seen.{view.id}", at)
def sign(s):
  """How a session stands, as one sign."""
  match s.get("does"):
    case "asks" | "paused" as does: return icon(does)
    case "halted": return icon("stuck")
    case "works" | "opens": return f"{spin()} ", "accent turns aside"
    case "waits": return "· ", "accent aside"
  return icon("unread") if unread(s) else ("  ", "")
def doing(s):
  """What a session does, in a few words."""
  if s["does"] == "opens": return f"opens {s.get('why', '')}"
  return short(unmarked(s.get("question") or ""), 60) if s["does"] == "asks" else s["does"] if s["does"] in ("paused", "ended") else short(bared(s.get("why", "")), 60) if s["does"] in ("halted", "waits") else ""
QUIET = 1200  # seconds with no row, from which on what works has a mark
def since(s): return f"quiet {seconds(me.now - s['last'])}" if s["does"] in ("works", "waits") and me.now - s.get("last", me.now) > setting("quiet", QUIET) else "" if not s.get("since") or s["does"] == "opens" else seconds(int(me.now - s["since"])) if s["does"] in ("works", "waits", "asks") and me.now - s["since"] < 86400 else clock(s["since"])
draws("session", "elsewhere", "model")(lambda below, *x: [])  # kits put theirs into these lists
def session_row(s, deep=0):
  """One row of the list of sessions: how it stands, its name, what it does and since when."""
  if s["does"] in ("works", "waits", "asks", "opens"): again(1 - me.now % 1)
  return text((called(s), "bold" if s["id"] == view.id else "" if s["does"] != "rests" or unread(s) else "dim"), *show("session", s), (f"  {top_of(s).rpartition('/')[2]}" * (s.get("project") != stands.get(view.id, {}).get("project")), "faint"), (f"  {doing(s)}", "faint"), lead=[("  " * deep, ""), sign(s)], right=(f"  {since(s)}", "warn" if since(s)[:5] == "quiet" else "faint"), cut=True, on=f"goes {s['id']}", fill="quiet" if s["id"] == view.id else "")
def counted(those):
  """How many ask him, work and are held, for the head of a list. One that waits for its own command works, since he has nothing to do there."""
  some = lambda *of: sum(s["does"] in of for s in those)
  asks_, new, work_, held_ = some("asks"), sum(map(unread, those)), some("works", "opens", "waits"), some("paused", "halted")
  return [(f"  {asks_} ask{'s' * (asks_ == 1)} you" * bool(asks_), "warn"), (f"  {new} unread" * bool(new), "accent"), *([("  ", ""), *shine(f"{work_} working", soft=True)] if work_ else []), (f"  {held_} paused" * bool(held_), "warn")]
@draws("sessions")
def _(below, wide):
  """The sessions of this project, then those of his others. How many work, wait and ask him stands in the head, and those that are paused elsewhere are one row."""
  those, others, fit = near(), afar(), max(4, me.height - 22)
  awake = [s for s in others if s["does"] != "paused"]
  all_, held_ = len(those) + len(awake), len(others) - len(awake)
  head = text(("Sessions", "bold"), *counted([*[s for s, _ in those], *awake]), right=(keyed("ctrl+b"), "faint", "key ctrl+b"), cut=True, on="view sessions")
  if len(those) > fit: those = [x for n, x in enumerate(those) if x[0]["does"] != "rests" or x[0]["id"] == view.id or n < fit // 2][:fit]
  awake = awake[:max(3, fit - len(those))]
  more = all_ - len(those) - len(awake)
  return column(head, *[session_row(s, deep) for s, deep in those], *map(session_row, awake), text((f"  {more} more", "faint"), on="view sessions") if more else None, text((f"{held_} paused", "dim"), lead=icon("paused"), on="view sessions") if held_ else None)
@draws("work")
def _(below, wide):
  """What this session changed, each file once. A kit puts its own under it."""
  files_ = {}
  for a in view.talk.acts.values():
    if a.kind != "write" or not a.end or a.error or not a.words: continue
    more, less, _ = files_.get(str(a.words[0]), (0, 0, 0))
    files_[str(a.words[0])] = more + (a.lines or 0), less + (a.gone or 0), a.row
  if not files_: return None
  last = sorted(files_, key=lambda path: -files_[path][2])
  counts = lambda path: [("  ", ""), (f"+{files_[path][0]}", "good"), (f" −{files_[path][1]}" * bool(files_[path][1]), "bad")]
  return column("", text(("Changed", "bold"), (f"  {many(len(files_), 'file')}", "dim")), *[text(*named(tailed(untemp(inside(path)), wide - 4 - measured(counts(path))), lit=True), right=counts(path), cut=True, on=f"file {path}") for path in last[:6]], text((f"  {len(last) - 6} more", "faint")) if len(last) > 6 else None)
@draws("accounts")
def _(below, wide):
  """What each account has left, by the limit that comes first."""
  those = [(a, max(a.get("limits") or [], key=lambda one_: one_[1], default=None), show("account", a)) for a in me.accounts]
  silent = {}
  for a, most, says in those:
    if says and not most: silent.setdefault(str(says), (says, []))[1].append(a["name"])
  those = [(a["name"], most, says) for a, most, says in those if most] + [(names_[0] if len(names_) == 1 else many(len(names_), "account"), None, says) for says, names_ in silent.values()]
  if not those: return None
  first = min(max(len(name) for name, *_ in those), wide // 3)
  over = 2 + max((len(clock(most[2])) for _, most, _ in those if most and most[2]), default=-2)  # when it opens again
  if wide - first - 8 - over < 5: over = 0
  line = wide - first - 8 - over
  def left_(most, says):
    if not most: return text(says)
    _, share, until = most
    return text(*(bar([(share, "bad" if share >= 1 else "warn" if share > 0.8 else "accent")], line) if line > 3 else []), right=[(f"  {clock(until)}" if until and (over or share > 0.8) else "", "faint"), (f"{min(share, 1):>6.0%}", "warn" if share > 0.8 else "dim")], cut=True)
  return column(text(("Accounts", "bold"), right=("resets  used" if over else "used", "faint")), *[row(text(short(name, first), w=first + 2), left_(most, says)) for name, most, says in those], "")
@draws("side")
def _(below):
  """What stands at the right of a wide window."""
  if not (wide := breadth()): return None
  s, inner = view.talk.state, breadth() - 4
  all_ = filling()[1]
  used, whole_ = sum(all_.values()), most_()
  above_ = [show("sessions", inner), show("work", inner)]
  kinds = [text(("■ ", KINDS[kind]), (kind, "dim"), right=(size(n), "faint"), on="view context") for kind, n in all_.items() if n >= 1]
  accounts_ = show("accounts", inner)
  if me.height - 6 < sum(tall(x, inner) for x in (*above_, accounts_, *kinds) if x): kinds.clear()  # what fills it stands there while there is room
  return column(*above_, column(grow=True), accounts_,
    text(("Context", "bold"), (" ▸", "faint"), right=[(size(used) if used or whole_ else "", "dim"), (f" of {size(whole_)}" if whole_ else "", "faint")], on="view context"), text(*context_bar(inner), on="view context"), *kinds,
    text((f"${s['cost']:,.2f}" if s.get("cost") else "", "faint", "orders /usage"), right=(short(s.get("model", ""), 18), "faint", "view model"), cut=True), w=wide, left=2, inset=2)
@key("ctrl+b")
def _():
  """Show or hide what stands beside the talk."""
  if me.wide >= 110: note("side", me.notes.get("side") is False)
  elif keys.on == "Sessions": keys.on = ""
  else: show_view("Sessions")

# The sessions.

def renames(s):
  show_view("Sessions", at=s["id"])
  one("Sessions").asks(f"A new name for {called(s)}", lambda said: said.strip() and send("name", s["id"], name=said.strip()), text=s.get("name", ""))
def named_all(those): return called(those[0]) if len(those) == 1 else f"these {len(those)}"
def removes(those):
  show_view("Sessions", at=those[0]["id"])
  one("Sessions").asks(f"Remove {named_all(those)}, with all that was said there? Its files go to the trash", lambda _: [send("remove", s["id"]) for s in those])
def pins_(those):
  """Keep sessions at the top of their list, or let them go from there."""
  ids, pins = [s["id"] for s in those], me.notes.get("pins") or []
  note("pins", [id for id in pins if id not in ids] + ids * (ids[0] not in pins))
def groups_(those, name=None):
  """Put sessions under a name of his own, or with no name back under their projects."""
  had = me.notes.get("groups") or {}
  if name is not None: return note("groups", {**{k: v for k, v in had.items() if k not in [s["id"] for s in those]}, **({s["id"]: name.strip() for s in those} if name.strip() else {})})
  show_view("Sessions", at=those[0]["id"])
  one("Sessions").asks(f"A group for {named_all(those)}, or no name for none" + (f". So far: {', '.join(dict.fromkeys(had.values()))}" if had else ""), lambda said: groups_(those, said), text=had.get(those[0]["id"], ""))
def acts_on(s, chosen=()):
  """What he can do with a session or with all those that he chose, in its row and by the right button."""
  those = [*chosen] or [s]
  open_, some = [one_ for one_ in those if one_["does"] != "ended"], f" {len(those)}" * (len(those) > 1)
  held_ = s["does"] == "paused"
  return [("enter", "open", lambda: (setattr(keys, "on", ""), goes_to(s["id"]))), *[("ctrl+r", "rename", lambda: renames(s))] * (not some),
    *[("ctrl+k", ("go on" if held_ else "pause") + some, lambda: [run("resume()" if held_ else "pause()", one_["id"]) for one_ in open_]), ("ctrl+e", "archive" + some, lambda: [send("end", one_["id"]) for one_ in open_])] * bool(open_),
    ("ctrl+t", ("unpin" if s["id"] in (me.notes.get("pins") or []) else "pin") + some, lambda: pins_(those)), ("ctrl+g", "group" + some, lambda: groups_(those)), ("ctrl+x", "remove" + some, lambda: removes(those))]
@menu("goes")
def _(name): return [(what, f) for _, what, f in acts_on(next(s for s in stands.values() if name in (s["id"], s["name"])))]
def top_of(s): return str(s.get("top") or s["folder"])
def every_session():
  """Those of all projects, the archived too."""
  those = {s["id"]: s for s in given("sessions", 20, folder=None, ended=True) or []}
  return [*(those | {k: {**those.get(k, {}), **s} for k, s in stands.items()}).values()]
class Sessions(Sheet):
  over, hint, empty, chosen = True, "Search sessions", "No other session yet", ()
  def counts(self): return counted([s for s, _ in near()])
  def rows(self):
    """By his groups and by project, this one first. In each those that he pinned come first, then those that ask, then those that work."""
    all_, places, made = every_session(), {}, []
    own, groups = stands.get(view.id, {}).get("project"), me.notes.get("groups") or {}
    chosen = [s for s in all_ if s["id"] in self.chosen]
    for s in all_: places.setdefault((2, "Archived") if s["does"] == "ended" else (0, groups[s["id"]]) if s["id"] in groups else (1, s["project"]), []).append(s)
    for (sort, title), some in sorted(places.items(), key=lambda p: (p[0][0] == 2, p[0] != (1, own), p[0][0], -max(s["last"] for s in p[1]))):
      top = top_of(some[0])
      made.append(item("", [(title, "bold")] if sort != 1 else [(top.rpartition("/")[2] or "/", "bold"), (f"  {homed(top)}", "faint")], ("new session", "accent", f"begins {top}") if sort == 1 else ""))
      made += [self.row(s, sort != 1, chosen) for s in sorted(some, key=ranked)]
    return made + self.elsewhere()
  def elsewhere(self):
    """Those of his other machines, which a kit knows. One that sleeps says so."""
    made = []
    for one_ in show("elsewhere"):
      made.append(item("", [(one_["machine"], "bold"), (f"  {one_['why']}" * bool(one_.get("why")), "warn")]))
      made += [item(f"{one_['machine']} {s['id']}", [sign(s), (called(s), ""), (f"  {s['folder']}", "faint")], (since(s), "dim"), [("enter", "open", lambda s=s, one_=one_: do("becomes", ["furb", "--at", one_["machine"], s["id"]]))]) for s in one_["sessions"]]
    return made
  def row(self, s, away_, chosen):
    said, top = " ".join((s.get("said") or {}).get("text", "").split()), top_of(s)
    words_ = self.words(s)
    place_ = [top.rpartition("/")[2]] * away_ + [s["folder"].rstrip("/").rpartition("/")[2]] * (s["folder"] != top)
    return item(s["id"], [icon("ticked") if s in chosen else sign(s), (called(s), "bold" if s["id"] == view.id else ""), *[(" ", ""), icon("pinned")] * (s["id"] in (me.notes.get("pins") or [])), (f"  of {called(stands[s['by']])}" if s["by"] in stands else "", "faint"), ("  " + "/".join(place_) if place_ else "", "faint"), *show("session", s), (f"  {unmarked(words_)}", "dim")],
      [(f"{size(s['used'])}  " if s.get("used") else "", "faint"), (since(s), "warn" if since(s)[:5] == "quiet" else "dim")],
      [*acts_on(s, chosen), ("tab", "choose", lambda: self.chooses(s["id"])), ("ctrl+n", "new session there", lambda: begins_in(top))], lambda: self.told(s), find=f"{s.get('first', '')} {said} {s['folder']} {s['does']}")
  def words(self, s):
    """What its row says of it: what it does now, else its first words, or its last ones where the first are its name."""
    return doing(s) or (s.get("first", "") if s.get("name") else "") or " ".join((s.get("said") or {}).get("text", "").split())
  def told(self, s):
    """What its row does not say yet: its first words, the last ones, who began it, and where it works on which model."""
    who = called(stands[s["by"]]) if s["by"] in stands else "you" if s["by"] == me.who else s["by"]
    said, seen = s.get("said") or {}, [self.words(s), *[s.get("first", "")] * (not s.get("name"))]
    more_ = [w for w in dict.fromkeys(" ".join(w.split()) for w in (s.get("first", ""), said.get("text", ""))) if w and w not in map(lambda w: " ".join(w.split()), seen)]
    return [*[text((f"“{unmarked(w)}”", "dim"), cut=True) for w in more_], text((f"{who} began it {clock(s['born'])}" + f"   {homed(s['folder'])}" * (s["folder"] != s.get("top")) + f"   {s['model']}" + f"   ${s['cost']:,.2f}" * bool(s.get("cost")), "faint"), cut=True)]
  def chooses(self, id):
    """One more of those for which the next key counts, or one less."""
    self.chosen = [k for k in self.chosen if k != id] + [id] * (id not in self.chosen)
    self.at = id; self.moves(1)
  def ends(self):
    if self.chosen: self.chosen = ()
    else: super().ends()
@command
def sessions_(words_=""):
  """Search your sessions: open one, or give it another name."""
  show_view("Sessions", sought=words_)
@command
def begin_(name=""):
  """Begin a new session beside this one."""
  begins(name)
key("ctrl+n")(lambda: begins())
@command
def pin_():
  """Keep this session at the top of its list, or let it go from there."""
  pins_([view.talk.state])
@command
def group_(name=""):
  """Put this session into a group, by its name. With no name it leaves its group."""
  groups_([view.talk.state], name)

# Where a new session works.

def fresh(): return bool(view.id and view.talk.come and not page())
def begins_in(folder):
  """Begin a session in another folder. One in view that has no word yet makes place for it, and his draft comes along."""
  keys.on = ""
  was, said = (view.id, whole()) if fresh() else ("", "")
  begins(folder=folder, then=lambda: was and (fills(said), send("remove", was)))
press("begins", tip="click to begin a session there")(begins_in)
class Projects(Sheet):
  title, over, hint, empty = "Begin in", True, "Type to find, or the path of a folder", "No folder has a session yet. Type the path of one"
  def rows(self):
    tops = {}
    for s in every_session(): tops.setdefault(top_of(s), []).append(s["last"])
    made = [item(top, [(top.rpartition("/")[2] or "/", "bold" if top == me.folder else ""), (f"  {homed(top)}", "faint")], (f"{many(len(those), 'session')}  {clock(max(those))}", "faint"), [("enter", "begin there", lambda top=top: begins_in(top))]) for top, those in sorted(tops.items(), key=lambda t: -max(t[1]))]
    typed_ = given("paths", word=self.sought, folders=True) or [] if self.sought[:1] in ("/", "~", ".") and self.sought else []
    return made + [item(path, path, ("folder", "faint"), [("enter", "begin there", lambda path=path: begins_in(path.replace("~", me.home, 1)))], find=self.sought) for path in typed_]
@draws("place")
def _(below):
  """Where a session with no word yet works and with what, in the row of the input. Each is a press away from another one. In a narrow window its name stands in the first row alone."""
  if not fresh(): return []
  on_ = sum(bool(k["on"]) for k in me.kits.values())
  those = [("this machine", "sessions")] * bool(show("elsewhere")) + [(top_of(view.talk.state).rpartition("/")[2] or "/", "projects"), *[(view.talk.name, "sessions")] * (me.width > 90), (many(on_, "kit"), "kits")]
  return [one_ for word_, name in those for one_ in (("  ", ""), (word_, "", f"view {name}"), (" ▾", "faint", f"view {name}"))]

# What he sent before.

class History(Sheet):
  title, empty, over, hint = "Messages", "You sent nothing in this project yet", True, "Search what you sent in this project"
  def rows(self): return [item(str(at), (" ".join(said.split()), ""), "", [("enter", "put it in", lambda said=said: brings(said))], find=said) for said, at in {p["text"]: p["at"] for p in reversed(given("sent", 20, most=500) or [])}.items()][::-1]
def brings(said):
  """Put what he sent into the input. esc brings his draft back."""
  keys.on = ""
  if said.startswith("/run ") != bool(draft.python): switch()
  said, draft.held = said.removeprefix("/run "), whole()
  fills(said)
  draft.back = 1
@command
def history_(words_=""):
  """Search what you sent, in this project, and put it into the input."""
  show_view("History", sought=words_)
key("ctrl+r")(history_)

# The model.

def model_now(named=None):
  """The model of the session, and how much it thinks. The name of a model can hold a slash itself."""
  whole_ = view.talk.state.get("model", "") if named is None else named
  name = max((m["name"] for m in given("models", 60) or [] if whole_ == m["name"] or whole_.startswith(m["name"] + "/")), key=len, default=whole_)
  return name, whole_[len(name) + 1:]
def takes_model(name, level=""):
  """The next reply takes it. After one that failed the agent goes on with it at once."""
  run("me.model = {name}", name=name + ("/" + level) * bool(level))
  keys.on = ""
  last = next((a for a in reversed(view.talk.log) if isinstance(a, Act) and a.kind == "reply"), None)
  if not last or not last.error or last.code or stopped(last) or last.end is None: return
  if q := asked_here(): answers(q, "Go on")
  else: send("say", text="Go on")
class Model(Sheet):
  """The models by who serves them, the one in use first, with how much the lit one can think as buttons at the end of its row."""
  title, empty, over, hint, levels = "Change the model", "Looking which models there are", True, "Type to filter", {}
  def level(self, m, now=None):
    now_, level = now or model_now()
    return self.levels.get(m["name"], level if m["name"] == now_ or level in m["efforts"] else "")
  def steps(self, m, by):
    those = ["", *m["efforts"]]
    self.levels = {**self.levels, m["name"]: those[max(0, min(those.index(self.level(m)) + by, len(those) - 1))]}
  def type(self, name, said):
    was = self.sought
    super().type(name, said)
    if self.sought != was: self.at = ""
  def found(self):
    those, now, parts = given("models", 60) or [], model_now(), re.split(r"[/\s]+", self.sought.lower().strip("/ "))
    those = [*those, *({**a, "efforts": [], "window": 0} for a in me.accounts if a.get("why") and a["name"] not in {m.get("by") for m in those})]  # an account with which nobody can sign in yet names no model
    if those and now[0] and now[0] not in [m["name"] for m in those]: those.append({"name": now[0], "kit": "", "efforts": [], "window": 0})  # one that he wrote by hand
    of_ = lambda m: "More models" if m.get("why") else (m["name"].split("/")[0] if "/" in m["name"] else m["kit"] or "yours").capitalize()
    if self.sought.strip():
      seek = re.compile(".*?".join(map(re.escape, parts)))
      those = sorted((m for m in those if seek.search(f"{m['name']} {m.get('version') or ''}".lower())), key=lambda m: (not m["name"].lower().startswith(parts[0]), not m["name"].lower().rpartition("/")[2].startswith(parts[-1]), len(m["name"])))
    else:
      those.sort(key=lambda m: m["name"] != now[0])
      heads = [*dict.fromkeys(map(of_, those))]
      those.sort(key=lambda m: (bool(m.get("why")), heads.index(of_(m)), m["name"] != now[0], m["name"].count("/")))
    room_, made, group = me.width - 2 * edge() - 4, [], None
    at = self.at if self.at in [m["name"] for m in those] else those[0]["name"] if those else ""
    broad = min(max([n for m in those if (n := len(m["name"])) <= (24 if room_ < 86 else 44)] or [22]) + 2, room_ * 12 // 20)
    for m in those:
      if not self.sought.strip() and of_(m) != group: group = of_(m); made.append(item("", (group, "dim")))
      lit, name = m["name"] == at, m["name"].removeprefix(f"{(group or '').lower()}/")
      bar_ = self.bar(m, lit, now, room_ - len(name) - 2)
      wide = broad if len(name) + 2 <= broad else min(len(name) + 2, room_ - measured(bar_) - 2)
      told_ = about_model(m, now[0])
      now_, left_ = "current  " * (m["name"] == now[0]), room_ - wide - measured(bar_) - 2
      name_ = lettered(tailed(name, wide - 2), self.sought.strip(), "", "")
      made.append(item(m["name"], [*name_, (" " * (wide - measured(name_)), ""), (now_ * (left_ > 8), "accent"), (short(told_, max(1, left_ - len(now_))) * (left_ > 15), "" if lit else "dim")], bar_, self.does(m), said=told_))
    return made
  def bar(self, m, lit, now, room_):
    """How much a model can think: each level a button while it is lit, else the one that it has."""
    if m.get("why") or not m["efforts"]: return []
    has = self.level(m, now)
    if not lit: return [("  " + (has or "default" * (m["name"] in self.levels) or "effort"), "dim", f"level {m['name']} {has or 'default'}")]
    pad = " " * (me.width >= 80)
    those = whole_ = [(f"{pad}{one_} ", "bold mark" if one_ == (has or "default") else "", f"level {m['name']} {one_}") for one_ in ("default", *m["efforts"])]
    while len(those) > 3 and measured(those) + 4 * (those != whole_) > room_:  # those near the lit one stay
      those = those[:-1] if 2 * next((k for k, one_ in enumerate(those) if one_[1]), 0) < len(those) else those[1:]
    return [("… ", "faint")] * (those[0] != whole_[0]) + those + [("… ", "faint")] * (those[-1] != whole_[-1])
  def does(self, m):
    if m.get("why"): return [("enter", f"run {to[0]}" if (to := READY.search(m["why"])) else "say why", lambda: self.readies(m))]
    whole_ = "/".join(filter(None, (m["name"], self.level(m))))
    return [("enter", f"use {short(whole_, 30)}", lambda: takes_model(m["name"], self.level(m))), *[("left right", "effort", lambda: self.steps(m, 1)), ("left", "", lambda: self.steps(m, -1)), ("right", "", lambda: self.steps(m, 1))] * bool(m["efforts"]),
      ("ctrl+s", "and for new sessions", lambda: (send("set", name="model", value=whole_, place="person"), takes_model(m["name"], self.level(m))))]
  def readies(self, m):
    """What makes a model ready stands as a command in the reason why it is not."""
    if to := READY.search(m["why"]): keys.on = ""; order(to[0])
    else: notice(f"{m['name']}: {m['why']}", "warn", 30)
@press("level", tip="click for so much effort")
def _(to):
  v, (name, _, level_) = one("Model"), to.rpartition(" ")
  v.at, v.levels = name, {**v.levels, name: level_ * (level_ != "default")}
READY = re.compile(r"/[a-z_]+( [\w-]+)*")
def about_model(m, now_=""):
  """What a list says of a model: which one a short name means now and what it holds, or what it needs first."""
  if m.get("why"): return f"not ready: {m['why']}"
  by_ = m.get("by") or m["kit"]
  return ", ".join(filter(None, (m.get("version") or f"by {by_}" * bool(by_ and by_ not in m["name"].split("/")), f"{size(m['window'])} context" if m.get("window") else "")))
@press("model", tip="click to take this one")
def _(rest_): takes_model(*rest_.split(" "))
@command
def model_(name: "model" = ""):
  """Change the model, and how much it thinks."""
  takes_model(name) if name else show_view("Model")
key("f2")(model_)

# What fills the context.

KINDS = {"What people said": "you", "Programs": "keyword", "Thinking and images": "warn", "What came of them": "good", "Files": "number", "Skills": "rose", "furb and its kits": "faint"}
def kind_of(name):
  first = name.split(" ")[0]
  if first[:1] == "@" or first in (s["name"] for s in stands.values()): return "What people said"
  return {"program": "Programs", "by": "Programs", "skill": "Skills"}.get(first) or ("What came of them" if re.fullmatch(r"[a-z_]+\d+", first) else "Files" if "/" in name or re.search(r"\.\w+$", name) else "furb and its kits")
was_full = types.SimpleNamespace(at=None)
def filling():
  """What the model read last, as [its place, its name, its kind, its tokens, its first words], and how much each kind has. Three letters are about a token. What the parts leave of the whole no text shows: what the model thought, and the images."""
  now_ = view.id, view.talk.state.get("used"), view.talk.state.get("read")
  parts = []
  for n, p in enumerate(given("context", 1 << 30 if now_ == was_full.at else 0) or []):
    name, head = part_named(p["name"], p.get("head", ""))
    parts.append([n, name, kind_of(p["name"] if re.match("program |by the hand of ", p["name"]) else name), p["size"] / 3, head])
  if me.linked: was_full.at = now_
  used, told_ = view.talk.state.get("used", 0), sum(p[3] for p in parts)
  if used and told_ > used: parts = [[*p[:3], p[3] * used / told_, p[4]] for p in parts]
  all_ = dict.fromkeys(KINDS, 0)
  for _, _, kind, n, _ in parts: all_[kind] += n
  all_["Thinking and images"] = max(0, used - told_)
  if cut_ := fresh_cut():
    parts = [p for p in parts if p[2] in STAYS and p[1] not in ("what holds now", "fault")] + [[-1, "what it kept", "What came of them", len(cut_.more) / 3, short(cut_.more, 120), cut_.more]]
    all_ = {kind: n if kind in STAYS else 0 for kind, n in all_.items()} | {"What came of them": len(cut_.more) / 3}
  return parts, all_
STAYS = ("What people said", "furb and its kits")
def fresh_cut():
  """The cut of the past after which no reply was asked yet: what the last one read is gone by then."""
  for x in reversed(view.talk.log):
    if x.row <= view.talk.state.get("read", 0): return None
    if isinstance(x, Said) and x.sort == "cut": return x
def most_():
  """How many tokens the past can hold: the last reply said it, and before the first one the list of models."""
  s = view.talk.state
  return s.get("window") or next((m["window"] for m in given("models", 600) or [] if m["name"] == model_now()[0]), 0) if s.get("model") else 0
def context_bar(wide):
  _, all_ = filling()
  return bar([(n, KINDS[kind]) for kind, n in all_.items()], wide, most_() or max(200_000, sum(all_.values())))
@draws("filled")
def _(below):
  """How full the past is, in the row under the input of a window with no side."""
  used = sum(filling()[1].values())
  return [("  ", ""), *[(*one_, "view context") for one_ in context_bar(8)], (f" {used / most_():.0%}" if most_() else f" {size(used)}", "dim", "view context")]
def part_named(name, head):
  """What a part of the past is, and its first words. What came before the first reply has one name, and its text says whose it is."""
  if by_ := re.match(r"by the hand of (\S+), not yours", name): return f"{by_[1]} ran", re.sub(r"^# @\S+(?:\\n|\s)*", "", head).partition("\\n")[0]
  if name != "first": return {"furb": "furb itself", "turn": "what holds now", "program first": "ran at the start"}.get(name, "the " * (name[:4] == "kit ") + name), head.strip("'\"").partition("\\n")[0]
  if of_ := re.match(r'"""([\w-]+): ?(.*)', head): return f"the kit {of_[1]}", of_[2].rstrip('"')
  return (head, "") if re.fullmatch(r"\S*/\S+", head) else ("at the start", head)
class Context(Sheet):
  kind, empty, opens = "", "Nothing yet: the model reads this at its first reply", -1
  heads = property(lambda self: len(KINDS) + 3 if me.height > 34 else 3)
  def head(self):
    s, (parts, all_) = view.talk.state, filling()
    used, whole_, cached = sum(all_.values()), most_(), 0 if fresh_cut() else s.get("cached", 0)
    kinds = [text(("■ ", KINDS[kind]), (kind, "bold" if kind == self.kind else ""), right=(f"  {size(n)}", "dim"), on=f"kind {kind}", w=min(40, me.width - 8)) for kind, n in all_.items() if n >= 1]
    return column(text(("Context", "bold"), (f"  {size(used)}" + f" of {size(whole_)}" * bool(whole_) + " tokens", ""), (f"  {used / whole_:.0%}" if whole_ else "", "dim"), (f"  {cached / used:.0%} of it from the cache" if cached and used else "", "dim"), (f"  “{self.sought}”" * bool(self.sought), "accent"), left=2, cut=True),
      box(column(text(*context_bar(min(100, me.width - 8))), *kinds * (me.height > 34), show("context", me.width - 8)), edge="none", left=2))
  def row(self, n, name, kind, tokens, head="", said=None):
    return item(str(n), [("■ ", KINDS[kind]), (name, ""), (f"  {unmarked(head)}", "dim")], (size(max(1, tokens)), "dim"), [("enter", "read it", lambda: show_view("Part", number=n, title=name, said=said)), ("tab", "one kind", self.steps)], find=f"{kind} {head}")
  def rows(self):
    """In the order in which the model reads them: each past that became shorter, what the last reply read, and what came since."""
    s, late, cut_ = view.talk.state, [], fresh_cut()
    for x in view.talk.log:
      if x.row <= (cut_.row if cut_ else s.get("read", 0)): continue
      if isinstance(x, Act): late += [(f"program {x.name}", x.code)] + [(f"from {x.name}", x.printed)] * bool(x.printed)
      elif x.sort == "talk" and not x.own: late.append((x.who, x.text))
    pasts = [] if self.kind else [item(f"past {row_}", [icon("back"), (f"the past until {clock(at)}", "")], does=[("enter", "go there", lambda row_=row_: jumps(row_))]) for row_, at in s.get("cuts") or []]
    now_ = [self.row(*p) for p in filling()[0] if self.kind in ("", p[2])]
    next_ = [self.row(f"late {n}", name, kind_of(name), len(said) / 3, short(said, 120), said) for n, (name, said) in enumerate(late) if self.kind in ("", kind_of(name))]
    return [item("", ("Before", "bold")), *pasts] * bool(pasts) + [item("", ("What stays of it" if cut_ else "What the last reply read", "bold"))] * bool(pasts or next_) + now_ + [item("", ("Comes with the next reply", "bold")), *next_] * bool(next_)
  def steps(self):
    those = ["", *(kind for kind in KINDS if any(p[2] == kind for p in filling()[0]))]
    self.kind = those[(those.index(self.kind) + 1) % len(those)] if self.kind in those else ""
  def ends(self):
    if self.kind and not self.sought: self.kind = ""
    else: super().ends()
def jumps(row_):
  """Show the talk at a row of the log, however old it is."""
  keys.on = ""
  if any(key_of(one_) == str(row_) for one_ in page()): place.key, place.skip = str(row_), 0
  elif not view.talk.whole: older(row_, lambda: jumps(row_))
@press("kind", tip="click to see these alone")
def _(name): (v := one("Context")).kind = "" if v.kind == name else name
class Part(Page):
  """One part of what the model read, whole."""
  number, said = 0, None
  def body(self):
    got = [{"text": self.said}] if self.said is not None else given("context", 1e9, part=self.number)
    if got is None: return [text(*shine("loading", "dim"))]
    said = got[0].get("text", "").rstrip() if got else "It is no part of the past any more"
    return [fenced(said, "py")] if kind_of(self.title) == "Programs" else [markdown(said)] if kind_of(self.title) == "What people said" else [text((line, "")) for line in plain(said).split("\n")]
  def ends(self): keys.on = "Context"
@command
def context_():
  """What fills the context, and all that the model was given."""
  show_view("Context")
key("f4")(context_)

# The settings and the kits.

def settings_():
  """Each setting as it is now, the one that he changed too. The folder of a kit stands here only where a file names it."""
  return [k for k in (given("settings", 20) or {}).get("keys") or me.settings if k["key"][-5:] != ".from" or k.get("file")]
def in_words(k, value):
  """A value as it stands in its row."""
  if value is not None and (named := (k.get("words") or {}).get(str(value).lower(), (k.get("words") or {}).get("*"))): return named.replace("*", str(value))
  if k["type"] == "secret": return "set" if value else "none"
  if isinstance(value, list): return ", ".join(told(v) for v in value) or "none"
  if type(value) is int and value >= 10_000 and not value % 1000: return size(value)
  if isinstance(value, dict): return told(value) or "none"
  if type(value) is bool: return "yes" if value else "no"
  return "none" if value in (None, "") else f"{value} seconds" if k["type"] == "seconds" and "econds" not in (k.get("title") or "") else str(value)
def ended_(said, most):
  """A value cut to its row. A path or a model tells more by its end."""
  return short(said, most) if "/" not in said or ", " in said or len(said) <= most else "…" + said[1 - most:]
def sets(k, value, place="", holds_=lambda: None):
  """Change a setting in the file that gives it now, or in his own."""
  def comes(got, why):
    if why: return notice(f"{k['key']}: {why}", "bad", 30)
    holds_()
    k.update(got or {"value": value}); me.did = me.now
  path = (k.get("file") or [""])[0]
  send("set", then=comes, name=k["key"], value=value, place=place or ("session" if view.id in path else "project" if "/.furb/furb.toml" in path and path.startswith(me.folder) else "person"))
def read_as(k, said):
  """What he typed, as the type that the setting takes."""
  sort = k["type"]
  if sort in ("number", "seconds"):
    if not re.fullmatch(r"-?\d+(\.\d+)?", said.strip()): raise ValueError("it takes a number")
    return float(said) if "." in said else int(said)
  if sort == "secret" and said.strip()[:1] == "{": return json.loads(re.sub(r"(\w+)\s*=", r'"\1":', said))  # where it stands, as { env = "NAME" }
  if sort[:4] != "list" and sort != "table": return said
  if sort[:4] == "list" and said.strip()[:1] != "[": return [one_.strip() for one_ in said.split(",") if one_.strip()]
  try: return json.loads(said)
  except ValueError: raise ValueError("it takes a value as JSON writes it") from None
class Config(Sheet):
  title, empty = "Settings", "Loading the settings"
  def rows(self):
    made, of = [], None
    if me.wrong: made += [item("", ("These lines count as not there", "bold warn")), *[item(f"{file}:{line}", [(f"{homed(file)}:{line}", ""), (f"  {why}", "warn")], does=[("enter", "open it", lambda file=file, line=line: do("open", f"{file}:{line}"))]) for file, line, why in me.wrong]]
    for k in sorted(settings_(), key=lambda k: k["key"].split(".")[1] if k["key"][:5] == "kits." else ""):
      _, kit, last = k["key"].split(".", 2) if k["key"][:5] == "kits." and k["key"].count(".") > 1 else ("", "", k["key"])
      if last == "on" and kit: continue  # /kits has it
      if kit != of: made.append(item("", (me.kits.get(kit, {}).get("title") or kit or "furb", "bold"))); of = kit
      made.append(item(k["key"], (k.get("title") or last.replace("_", " ").replace(".", " ").capitalize(), ""), ("not saved", "warn") if k["key"] in form.drafts else (ended_(in_words(k, k["value"]), 40), "accent" if k.get("file") else "dim"), self.does(k), lambda k=k: self.told(k), find=k["about"]))
    return made
  def told(self, k):
    file = k.get("file")
    return [text((k["about"], "dim")), text((f"{k['key']}   {k['type']}, by itself {in_words(k, k['default'])}", "faint"), (f"   {homed(file[0])}:{file[1]}" if file else "", "faint", f"file {file[0]}:{file[1]}" if file else ""))]
  def does(self, k): return [("enter", "change", lambda: self.changes(k)), *[("delete", "as it was", lambda: sets(k, None))] * bool(k.get("file"))]
  def changes(self, k):
    if k["type"] == "yes or no": return sets(k, not k["value"])
    if k["type"][:4] == "list" or k["type"] == "table": form.of, form.path = k["key"], []; return show_view("Form")
    those = [m["name"] + "/" * bool(e) + e for m in given("models", 60) or [] for e in ("", *m["efforts"])] if k["type"] == "model" else k["type"].split(" or ") if " or " in k["type"] else []
    takes_ = lambda said: sets(k, read_as(k, said))
    if those: return self.asks("", takes_, those=[(one_, in_words(k, one_)) for one_ in those], pick=those.index(k["value"]) if k["value"] in those else 0)
    self.asks("", takes_, text="" if k["value"] is None or k["type"] == "secret" else str(k["value"]), hidden=k["type"] == "secret")
@command
def config_(words_=""):
  """Change a setting, or see what each one is for."""
  show_view("Config", sought=words_)
key("f6")(config_)

form = state("form", of="", path=[], drafts={})  # the setting whose parts he sees, the way down into it, and each one that he changed and did not save
class Form(Sheet):
  """A setting with parts: a row for each value. What he did not save waits here."""
  heads = 2
  def k(self): return next((k for k in settings_() if k["key"] == form.of), None)
  def whole(self): return form.drafts.get(form.of, (self.k() or {}).get("value"))
  def part(self): return functools.reduce(lambda v, step: v[step], form.path, self.whole())
  def fields(self): return (self.k().get("fields") or {}) if len(form.path) == 1 and "tables" in self.k()["type"] else {}
  def head(self): return column(super().head(), text(("".join(f" ▸ {int(step) + 1 if type(step) is int else step}" for step in form.path), "dim"), ("  not saved yet" * (form.of in form.drafts), "warn"), left=2))
  def draw(self): self.title = (self.k() or {}).get("title", "Setting"); return super().draw()
  def changes(self, f):
    """Change the part in view, in a copy of the whole that waits until he saves it."""
    was, now_ = form.drafts, json.loads(json.dumps(self.whole()))
    f(functools.reduce(lambda v, step: v[step], form.path, now_))
    form.drafts = {**was, form.of: now_}
  def rows(self):
    if not self.k(): return []
    part_, fields = self.part(), self.fields()
    names_ = [*fields, *(n for n in part_ if n not in fields)] if isinstance(part_, dict) else [*range(len(part_))]
    made = []
    for n in names_:
      value, about = (part_.get(n) if isinstance(part_, dict) else part_[n]), fields.get(n, {}).get("about", "")
      sort = fields.get(n, {}).get("type") or (self.k()["type"].removeprefix("list of ").rstrip("s") if isinstance(part_, list) and not form.path else "number" if type(value) in (int, float) else "yes or no" if type(value) is bool else "list" if isinstance(value, list) else "table" if isinstance(value, dict) else "text")
      words_ = in_words({"type": sort}, value)
      does = [("enter", "open" if sort in ("table", "tables") or sort[:4] == "list" else "change", lambda n=n, value=value, sort=sort: self.takes_up(n, value, sort)), ("delete", "remove", lambda n=n: self.changes(lambda v: v.pop(n, None) if isinstance(v, dict) else v.pop(n)))]
      if isinstance(part_, list) and n: does.append(("alt+up", "move up", lambda n=n: self.changes(lambda v: v.insert(n - 1, v.pop(n)))))
      made.append(item(str(n), [(f"{n:<12}" if isinstance(part_, dict) else words_, ""), (f"  {about}", "dim")], (ended_(words_, 40), "accent" if value is not None else "dim") if isinstance(part_, dict) else "", does))
    return made + [item("+", [("add one", "dim")], does=[("enter", "add", self.adds)])] * (not fields)
  def takes_up(self, n, value, sort):
    if sort in ("table", "tables") or sort[:4] == "list":
      if value is None: self.changes(lambda v: v.__setitem__(n, [] if sort[:4] == "list" else {}))
      form.path, self.at, self.sought = [*form.path, n], "", ""
    elif sort == "yes or no": self.changes(lambda v: v.__setitem__(n, not value))
    else:
      self.at = str(n)
      self.asks("", lambda said: self.changes(lambda v: v.__setitem__(n, read_as({"type": sort}, said))), text="" if value is None or sort == "secret" else str(value))
  def adds(self):
    sort, self.at = self.k()["type"].removeprefix("list of ").rstrip("s"), "+"
    if isinstance(self.part(), dict):
      def names_it(said):
        name, _, value = (x.strip() for x in said.partition("="))
        if not name or not value: raise ValueError("write its name and its value, as opus = 300000")
        self.changes(lambda v: v.__setitem__(name, float(value) if "." in value else int(value) if re.fullmatch(r"-?\d+", value) else value))
      return self.asks("Its name and its value, as opus = 300000", names_it, text="")
    if sort == "table" and not form.path:
      n = len(self.part())
      self.changes(lambda v: v.append({}))
      form.path = [n]
    else: self.asks("", lambda said: self.changes(lambda v: v.append(read_as({"type": "text" if sort == "list" else sort}, said))), text="")
  def saves(self):
    k, of = self.k(), form.of
    sets(k, self.whole(), holds_=lambda: setattr(form, "drafts", {name: v for name, v in form.drafts.items() if name != of}))
  def keys(self):
    those = super().keys()
    if self.field or form.of not in form.drafts: return those
    return [*those[:1], ("ctrl+s", "save", self.saves), ("ctrl+z", "as it was", lambda: (setattr(form, "path", []), setattr(form, "drafts", {name: v for name, v in form.drafts.items() if name != form.of}))), *those[1:]]
  def ends(self):
    if self.sought: self.sought = ""
    elif form.path: self.at, form.path = str(form.path[-1]), form.path[:-1]
    else: show_view("Config", at=form.of)
class Kits(Sheet):
  def rows(self):
    those = {k["key"].split(".")[1]: k for k in settings_() if re.fullmatch(r"kits\.[\w-]+\.on", k["key"])}
    made = []
    for name in sorted({*those, *me.kits}):
      had, k = me.kits.get(name, {}), those.get(name) or {"key": f"kits.{name}.on", "type": "yes or no", "value": me.kits.get(name, {}).get("on", True)}
      made.append(item(name, [(f"{had.get('title') or name:<20}", "" if k["value"] else "dim"), (f"  {had.get('about') or k.get('about', '')}", "dim")], ("on" if k["value"] else "off", "accent" if k["value"] else "faint"),
        [("enter", "turn off" if k["value"] else "turn on", lambda k=k: sets(k, not k["value"])), ("ctrl+s", "its settings", lambda name=name: show_view("Config", sought=f"kits.{name}."))]))
    return made
@command
def kits_(words_=""):
  """See what each kit is for, and turn it on or off."""
  show_view("Kits", sought=words_)

# What came while he was away.

away = types.SimpleNamespace(rows=[], asked=False)
@on("goes")
def leaves_it(*_):
  """He looks elsewhere, or closes this window: what each session had cost until now tells later how much it did meanwhile."""
  note("left", {"at": me.now, "cost": {s["id"]: s.get("cost", 0) for s in stands.values()}})
def comes_back():
  """What ended meanwhile, the largest work first."""
  if not (had := me.notes.get("left")): return
  size_ = lambda s: (s.get("cost", 0) - had["cost"].get(s["id"], 0), s["last"] - max(s["born"], had["at"]))
  those = [s for s in stands.values() if s["does"] in ("rests", "ended") and s.get("first") and s["since"] > had["at"]]
  away.rows = sorted(those, key=size_, reverse=True) if any(s["id"] != view.id for s in those) else []
on("focused")(lambda here_: comes_back() if here_ else leaves_it())
@on("view")
def _(id):
  if not away.asked: away.asked = True; comes_back()
class Returned(View):
  """What ended while he was away stands over the input until he sends something or presses esc."""
  def stands(self): return bool(away.rows)
  def draw(self):
    fit = max(3, me.height // 6)
    row_ = lambda s: text((called(s), ""), (f"  {short(unmarked((s.get('said') or {}).get('text', '')), 120)}", "dim"), lead=icon("done"), right=(f"  {clock(s['since'])}", "faint"), cut=True, on=f"goes {s['id']}")
    return column(plate(column(text(("While you were away", "bold"), (f"  {many(len(away.rows), 'session')} ended", "dim"), right=("esc", "faint", "key esc")), *[row_(s) for s in away.rows[:fit]], text((f"{len(away.rows) - fit} more", "dim"), on="view sessions") if len(away.rows) > fit else None), "quiet", edge="bar", style="dim"), "")

# All that he can do.

HELP = """Write
enter|Send, or answer the question above
shift+enter|Begin a new line
up|What you sent before, or back to a message that still waits
right|Take the line in grey
tab|Take the name that is lit
ctrl+y|Write Python in place of words
ctrl+s|Put the draft away, and bring it back
ctrl+g|Write the draft in your editor
/|Give a command
@|Name a file or a session
$|Name a skill
Look back
pageup|Half a screen up
end|Go to the newest row
ctrl+f|Find in this session
ctrl+r|Find what you sent before
Go
ctrl+p|Find all that you can do
esc|Close what is open, or go back to the session before
ctrl+n|Begin a session beside this one
ctrl+b|Show or hide what stands beside the talk
Steer the work
esc esc|Stop all that runs here
ctrl+z|Hold the agent, and let it go on
ctrl+c|Refuse the question, let the draft go, or close this window at the second press
f2|Choose the model
f4|See what fills the context
f6|Change the settings
f7|Take the newest furb
ctrl+d|Close this window. What runs goes on"""
def begins_command(c, was=""):
  """A command that needs words goes into the input, and any other runs."""
  was, keys.on = was or keys.on, ""
  if any(w["must"] for w in c["words"]): show_view("Words", of=c, was=was)
  else: order(f"/{c['name']}")
key("f3")(lambda: begins_command(command_of("effort")))
def command_rows(those): return [item(f"/{c['name']}", [(f"/{c['name']:<14}", ""), (f"  {c['about']}", "dim")], (" ".join(f"{w['name']}" if w["must"] else f"[{w['name']}]" for w in c["words"]), "faint"), [("enter", "do it", lambda c=c: begins_command(c))]) for c in sorted(those, key=lambda c: c["name"])]
class Help(Sheet):
  def rows(self):
    made, known = [], set()
    presses_ = lambda name: (setattr(keys, "on", ""), [strikes("type", name) if len(name) == 1 else strikes(one_) for one_ in name.split()])
    for line in HELP.split("\n"):
      name, _, what = line.partition("|")
      known.add(name)
      made.append(item(name, [(f"{name:<15}", ""), (f"  {what}", "dim")], does=[("enter", "press it", lambda name=name: presses_(name))]) if what else item("", (name, "bold")))
    own = [(name, those[-1][1].__doc__) for (sort, name), those in doors.items() if sort == "key" and name not in (*known, "paste") and those[-1][0] != "furb" and those[-1][1].__doc__]
    if own: made += [item("", ("From kits", "bold")), *[item(name, [(f"{name:<15}", ""), (f"  {what.splitlines()[0]}", "dim")], does=[("enter", "press it", lambda name=name: presses_(name))]) for name, what in own]]
    kits_of = {}
    for c in all_commands(): kits_of.setdefault(c.get("kit", ""), []).append(c)
    for kit_, those in kits_of.items(): made += [item("", (f"Commands of {me.kits.get(kit_, {}).get('title') or kit_}" if kit_ else "Commands", "bold")), *command_rows(those)]
    return made
@command
def help_(words_=""):
  """See what you can do: each key and each command."""
  show_view("Help", sought=words_)
@draws("deeds")
def deeds(below):
  """All that he can do now, as its group, its name in plain words, what it does, its command, all that is said of it, its key and how it stands."""
  made = [deed(f"Answer {q.talk.name}", lambda q=q: goes_to(q.talk.id), about=short(unmarked(q.text)), group="Waits for you", says="open") for q in questions()]
  stands_, own_ = dict(zip(("model", "effort"), model_now())), {name for sort, name in doors if sort == "command"}
  every = sorted(all_commands(), key=lambda c: (c["name"] not in own_, FIRST.index(c["name"]) if c["name"] in FIRST else 99, c.get("kit") or "furb", c["name"]))
  for c in every:
    made.append(deed(phrase(c["about"]), lambda c=c: begins_command(c, "Palette"), f"/{c['name']}", c["about"], key_for(c["name"]), "Here" if c["name"] in own_ else "More", stands_.get(c["name"], "")))
    if c["name"] == "cd": made.append(deed("Hide the sidebar" if breadth() else "Show the sidebar", lambda: doors["key", "ctrl+b"][-1][1](), about="Sessions, accounts and context", key="⌃B"))
  if place.key: made.insert(len(questions()), deed("Go to the latest message", lambda: doors["key", "ctrl+end"][-1][1](), about="The newest message and work", key=keyed("ctrl+end")))
  others = [deed(called(s), lambda s=s: goes_to(s["id"]), about=f"Session in {homed(s['folder'])}   {doing(s)}", group="Sessions", now_=HOW.get(s["does"], ""), says="open", sign=sign(s)) for s in stands.values() if s["id"] != view.id and s["does"] != "ended"]
  at = next((n for n, one_ in enumerate(made) if one_.group == "More"), len(made))
  return [*made[:at], *others, *made[at:]]
def deed(name, does, slash="", about="", key="", group="Here", now_="", says="run", sign=None):
  """One thing that he can do, as the list of ctrl+p shows it. A kit adds its own: draws("deeds")(lambda below: [*below, deed("Review the changes", review, key="f5")])."""
  return types.SimpleNamespace(name=name, does=does, slash=slash, about=about, key=key, group=group, now=now_, says=says, sign=sign, lit=set())
def fits_word(word_, one_):
  """How well a word that he typed fits a thing, 0 for best, with the places in its name that fit. None when it does not."""
  low, own_ = one_.name.lower(), re.escape(word_)
  if m := re.search(rf"\b{own_}", low): return m.start() / 100, range(m.start(), m.end())
  if one_.slash[1:].lower().startswith(word_): return 0.6, ()
  if any(old.startswith(word_) and new == one_.slash[1:] for old, new in OLDER.items()): return 0.7, ()
  if (at := low.find(word_)) >= 0: return 1, range(at, at + len(word_))
  if word_ in one_.slash.lower(): return 1.5, ()
  if re.search(rf"\b{own_}", f"{one_.about} {one_.now}".lower()): return 3, ()
  if len(word_) > 1 and (m := re.search(r"\b" + "(?:.*?)".join(f"({re.escape(c)})" for c in word_), low)): return 4 + (m.end() - m.start()) / 100, [m.start(k) for k in range(1, len(word_) + 1)]
key("f1")(help_)
class Palette(Sheet):
  """All that he can do, found by a few letters: enter or a press does the thing."""
  title, over, hint = "Go to", True, "Search commands, sessions and settings"
  def type(self, name, said):
    was = self.sought
    super().type(name, said)
    if self.sought != was: self.at = ""  # a word that he types lights the first
  def found(self):
    every, said = show("deeds") or [], self.sought.strip()
    if not said:
      last = [one_ for name in used.used[:4] for one_ in every if one_.slash == f"/{name}"]
      for one_ in last: one_.group = "Lately"
      return self.drawn_rows(sorted(every, key=lambda one_: (one_.group != "Waits for you", one_ not in last, last.index(one_) if one_ in last else 0)))
    words_, got = said.lower().split(), []
    every += [deed(k.get("title") or k["key"], lambda k=k: show_view("Config", sought=k["key"]), "", f"{k['key']}  {k['about'].split(chr(10))[0]}", group="Settings", now_=short(in_words(k, k["value"]), 24)) for k in settings_() if k["key"][-3:] != ".on"]
    for one_ in every:
      each = [fits_word(w, one_) for w in words_]
      if None in each or one_.slash == "/find" and not "find".startswith(words_[0]): continue  # the row at the end finds these very words
      one_.lit, one_.group = {n for _, places_ in each for n in places_}, "Commands" if one_.group in ("Here", "More") else one_.group
      got.append((sum(score for score, _ in each) + 2 * (one_.group == "Settings") - 0.3 * (one_.slash[1:] in FIRST) - 0.5 * (one_.slash[1:] in used.used), max(score for score, _ in each), one_))
    near_, other, loose = [sorted((g for g in got if (g[1] >= 2) + (g[1] >= 4) == n), key=lambda g: g[0]) for n in range(3)]
    got = [one_ for _, _, one_ in sorted([*near_, *other[:max(0, 5 - len(near_))]], key=lambda g: g[0])]  # a word that only what a thing is for has brings a crowd, so it fills what few names leave
    kinds = [*dict.fromkeys(one_.group for one_ in got)]
    got.sort(key=lambda one_: kinds.index(one_.group))
    got.append(deed(f"Find “{short(said, 30)}” in this session", lambda: find_(said), "/find", "Search from the end", "⌃F", "With these words"))
    if not draft.text: got.append(deed(f"Write “{short(said, 30)}” to {view.talk.name or 'furb'}", lambda: fills(said), "", "It goes into the input and is not sent yet", "", "With these words"))
    for _, _, one_ in loose[:max(0, 5 - len(near_) - len(other))]: one_.group = "Similar"; got.append(one_)  # letters that lie apart are a guess, so they come last
    for path, _ in values({"type": "path"}, said)[:3] if len(said) > 1 else []:
      got.append(deed(tailed(path, min(30, me.width - 20)), lambda path=path: one("Input").type("type", f"@{path} "), about=f"Names {path} in your message", group="Files", says="put it in"))
      got[-1].lit = {*places_of(said, got[-1].name)}
    return self.drawn_rows(got)
  def drawn_rows(self, those):
    """Each thing as a row, under the head of its group: what it does, its command and its key in columns."""
    room_, made, group = me.width - 2 * edge() - 4, [], None
    slashes = min(20 if room_ >= 86 else 15, max((len(one_.slash) for one_ in those), default=0) + 2)
    at = self.at if self.at in [one_.slash or one_.name for one_ in those] else those[0].slash or those[0].name if those else ""
    for one_ in those:
      lit = (one_.slash or one_.name) == at
      if one_.group != group: group = one_.group; made.append(item("", (group, "warn" if group == "Waits for you" else "dim")))
      sign_ = 2 * bool(one_.sign)
      wide = (44 if room_ >= 86 else room_ - slashes - 11) - 2 - sign_
      now_ = short(one_.now, max(6, wide - len(one_.name) - 2)) if one_.now else ""
      name_ = lettered(short(one_.name, wide - (len(now_) + 2) * bool(now_)), one_.lit, "", "") + [(f"  {now_}", "" if lit else "dim")] * bool(now_)
      slash_ = one_.slash + " " * (slashes - len(one_.slash))
      left = [*([one_.sign] if one_.sign else []), *name_, *([(" " * max(1, 42 - sign_ - measured(name_)), ""), (slash_, "" if lit else "faint")] if room_ >= 86 else [])]
      does_ = lambda one_=one_: (setattr(keys, "on", ""), one_.does())
      made.append(item(one_.slash or one_.name, left, [*[(slash_, "" if lit else "faint")] * (room_ < 86), (f"{one_.key:>7}", "" if lit else "faint")], [("enter", one_.says, does_)], said=one_.about))
    return made
THINKS = {"none": "Answers at once with no thought", "minimal": "Hardly thinks, answers soonest", "low": "Thinks little, answers soon", "medium": "Thinks a while, takes longer", "high": "Thinks hard, takes long", "xhigh": "Thinks harder, takes much longer", "max": "Thinks all it can, slowest of all"}
class Words(Sheet):
  """What a command can be told: what completes its word, or his own words."""
  over, of = True, None
  def found(self):
    c, said = self.of, self.sought.strip()
    self.title, w = phrase(c["about"]), c["words"][0]
    those = [g for g in values(w, self.sought) if said.lower() in g[0].lower()][:200]
    self.hint = "Type to filter" if those or said else "Type a value, then press enter"
    now_ = model_now()[1] if c["name"] == "effort" else None
    wide = min(max((len(g[0]) for g in those), default=0), me.width // 2) + 2
    made = [item(name, [*lettered(short(name, wide - 2), said, ""), (" " * max(2, wide - len(name)), ""), ("current  " * (name == now_), "accent"), (THINKS.get(name, about) if now_ is not None else about, "dim")], "", [("enter", "select", lambda name=name: self.gives(name))], said=c["about"]) for name, about in those]
    if said and said not in [g[0] for g in those]: made.append(item("as typed", f"Use “{short(said, 40)}” as typed", "", [("enter", "select", lambda: self.gives(said))], said=c["about"]))
    self.empty = "This model has no levels to choose from" if now_ is not None else "Type a value, then press enter"
    return made
  def gives(self, value): keys.on = ""; order(f"/{self.of['name']} {value}")
  def ends(self):
    if self.sought: self.sought = ""
    else: keys.on = self.was
key("ctrl+p")(lambda: show_view("Palette"))

class Menu(View):
  """What the right button offers on a thing. It stands over the page, where he pressed."""
  floats, those, pick, was = True, [], 0, ""
  def stands(self): return bool(self.those) and keys.on == "Menu"
  def draw(self):
    wide = max(len(what) for what, _ in self.those) + 6
    x, y = self.at
    return above(max(0, min(x, me.wide - wide)), max(0, min(y + 1, me.height - len(self.those) - 2)), plate(column(*[text((what, ""), lead="    ", fill="mark" if n == self.pick else "", on=f"picks {n}") for n, (what, _) in enumerate(self.those)]), "float", soft=False, pad=0), wide)
  def keys(self): return [("enter", "do it", lambda: self.picks(self.pick)), ("up", "", lambda: self.moves(-1)), ("down", "", lambda: self.moves(1)), ("esc", "close", self.ends), ("ctrl+c", "", self.ends)]
  def moves(self, by): self.pick = (self.pick + by) % len(self.those)
  def type(self, name, said): self.ends(); return False
  def picks(self, n):
    f = self.those[n][1]
    self.ends(); f()
  def ends(self): self.those, keys.on = [], self.was
press("picks", tip="click to do it")(lambda n: one("Menu").picks(int(n)))
@on("menu")
def _(name, x, y):
  """The right button on a thing: what a kit or furb offers there, and in a list what the keys do with that row."""
  sort, _, rest_ = name.removeprefix("tell ").partition(" ")
  v = holder()
  those = [pair for kit_, f, _ in doors.get(("menu", sort), []) for got in [guarded(kit_, f"the menu of {sort}", f, rest_)] if got and got is not FAILED for pair in got]
  if sort == "sheet" and isinstance(v, Sheet) and (i := next((i for i in v.rows() if i.name == rest_), None)): v.at = rest_; those += [(what, f) for _, what, f in i.does if what]
  if not those: those = [("copy the last answer", copy_), ("find in this session", seeks), ("what fills the context", context_), ("all that you can do", lambda: show_view("Palette"))]
  m = one("Menu")
  m.was, m.those, m.pick, m.at = "" if keys.on == "Menu" else keys.on, those, 0, (x, y)
  keys.on = "Menu"
