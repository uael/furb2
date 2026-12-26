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
  """Shares of one whole as a line, each as (share, look), and what is left of it."""
  made, at, end = [], 0, 0.0
  for share, look_ in parts:
    end += share / (of or 1)
    n = max(min(round(end * wide), wide) - at, int(share > 0 and at < wide))
    made.append(("━" * n, look_)); at += n
  return [*made, ("━" * (wide - at), "line")]
def called(s): return s.get("name") or short(s.get("first", ""), 40) or "a new session"
def near():
  """The sessions of this project that are open, each below the one that began it, the newest first."""
  own = stands.get(view.id, {}).get("project")
  those = sorted((s for s in stands.values() if s.get("does") != "ended" and s.get("project") == own), key=lambda s: -s.get("born", 0))
  names = {s["id"] for s in those}
  def below(of, deep): return [x for s in those if (s["by"] if s["by"] in names else "") == of for x in ((s, deep), *below(s["id"], deep + 1))] if deep < 9 else []
  return below("", 0)
def sign(s):
  """How a session stands, as one sign."""
  match s.get("does"):
    case "asks" | "paused" as does: return icon(does)
    case "halted": return icon("stuck")
    case "works": return f"{spin()} ", "accent turns aside"
    case "waits": return "· ", "accent aside"
  return "  ", ""
def doing(s):
  """What a session does, in a few words."""
  if s["does"] == "waits": return next((worded(a, 60) for a in running(talks.get(s["id"])) if shown(a)), "") if s["id"] in talks else short(s.get("why", ""), 60)
  return short(unmarked(s.get("question") or ""), 60) if s["does"] == "asks" else s["does"] if s["does"] in ("paused", "ended") else short(s.get("why", ""), 60) if s["does"] == "halted" else ""
QUIET = 1200  # seconds with no row, from which on what works has a mark
def since(s): return f"quiet {seconds(me.now - s['last'])}" if s["does"] in ("works", "waits") and me.now - s.get("last", me.now) > setting("quiet", QUIET) else "" if not s.get("since") else seconds(int(me.now - s["since"])) if s["does"] in ("works", "waits", "asks") and me.now - s["since"] < 86400 else clock(s.get("last") or s["since"])
@draws("session")
def _(below, s, wide, deep=0):
  """One row of the list of sessions: how it stands, its name, what it does and since when."""
  if s["does"] in ("works", "waits", "asks"): again(1 - me.now % 1)
  return text((called(s), "bold" if s["id"] == view.id else "" if s["does"] != "rests" else "dim"), (f"  {doing(s)}", "faint"), lead=[("  " * deep, ""), sign(s)], right=(f"  {since(s)}", "warn" if since(s)[:5] == "quiet" else "faint"), cut=True, on=f"goes {s['id']}", fill="quiet" if s["id"] == view.id else "")
def counted(those):
  """How many ask him, work, wait and are held, for the head of a list."""
  some = lambda *of: sum(s["does"] in of for s in those)
  said = lambda n, word_, look_: (f"  {n} {word_}{'s' * (n == 1 and word_ != 'paused')}" * bool(n), look_)
  asks_ = some("asks")
  return [(f"  {asks_} ask{'s' * (asks_ == 1)} you" * bool(asks_), "warn"), said(some("works"), "work", "dim"), said(some("waits"), "wait", "dim"), said(some("paused", "halted"), "paused", "warn")]
@draws("sessions")
def _(below, wide):
  """The sessions of this project: how many work, wait and ask him stands in the head."""
  those, fit = near(), max(4, me.height - 22)
  head = text(("Sessions", "bold"), *counted([s for s, _ in those]), right=(keyed("ctrl+b"), "faint", "key ctrl+b"), cut=True, on="view sessions")
  if len(those) > fit: those = [x for n, x in enumerate(those) if x[0]["does"] != "rests" or x[0]["id"] == view.id or n < fit // 2][:fit]
  return column(head, *[show("session", s, wide, deep) for s, deep in those], text((f"  {len(near()) - len(those)} more", "faint"), on="view sessions") if len(near()) > len(those) else None)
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
  return column("", text(("Changed", "bold"), (f"  {many(len(files_), 'file')}", "dim")), *[text((untemp(inside(path)), ""), lead="  ", right=counts(path), cut=True, on=f"file {path}") for path in last[:6]], text((f"  {len(last) - 6} more", "faint")) if len(last) > 6 else None)
@draws("accounts")
def _(below, wide):
  """What each account has left, by the limit that comes first."""
  those = [(a, max(a["limits"], key=lambda one_: one_[1])) for a in me.accounts if a.get("limits")]
  if not those: return None
  first = min(max(len(a["name"]) for a, _ in those), wide // 3)
  line = wide - first - 20
  return column(text(("Accounts", "bold"), right=("used", "faint")), *[text(f"{short(a['name'], first):<{first}}  ", *(bar([(share, "bad" if share >= 1 else "warn" if share > 0.8 else "accent")], line) if line > 3 else []), right=[(f"  {clock(until)}" if until and share > 0.8 else "", "faint"), (f"  {min(share, 1):.0%}", "warn" if share > 0.8 else "dim")], cut=True) for a, (_, share, until) in those], "")
@draws("side")
def _(below):
  """What stands at the right of a wide window."""
  if not (wide := breadth()): return None
  s, inner = view.talk.state, breadth() - 4
  used, whole_ = sum(filling()[1].values()), s.get("window", 0)
  return column(show("sessions", inner), show("work", inner), column(grow=True), show("accounts", inner),
    text(("Context", "bold"), (" ▸", "faint"), right=[(size(used), "dim"), (f" of {size(whole_)}" if whole_ else "", "faint")], on="view context"), text(*context_bar(inner), on="view context"),
    text((f"${s['cost']:,.2f}" if s.get("cost") else "", "faint", "orders /usage"), right=(short(s.get("model", ""), 18), "faint", "view model"), cut=True), w=wide, left=2, inset=2)
@key("ctrl+b")
def _():
  """Show or hide what stands beside the talk."""
  if me.wide < 110: return show_view("Sessions")
  me.notes["side"] = shown_ = me.notes.get("side") is False
  send("note", "", name="side", value=shown_)

# The sessions.

def pauses(s): run("resume()" if s["does"] == "paused" else "pause()", s["id"])
def renames(s):
  show_view("Sessions", at=s["id"])
  one("Sessions").asks(f"A new name for {called(s)}", lambda said: said.strip() and send("name", s["id"], name=said.strip()), text=s.get("name", ""))
def removes(s):
  show_view("Sessions", at=s["id"])
  one("Sessions").asks(f"Remove {called(s)}, with all that was said there? Its files go to the trash", lambda _: send("remove", s["id"]))
def acts_on(s):
  """What he can do with a session, in its row and by the right button."""
  open_ = s["does"] != "ended"
  return [("enter", "open", lambda: (setattr(keys, "on", ""), goes_to(s["id"]))), ("ctrl+r", "rename", lambda: renames(s)), *[("ctrl+k", "go on" if s["does"] == "paused" else "pause", lambda: pauses(s)), ("ctrl+e", "archive", lambda: send("end", s["id"]))] * open_, ("ctrl+x", "remove", lambda: removes(s))]
@menu("goes")
def _(name): return [(what, f) for _, what, f in acts_on(next(s for s in stands.values() if name in (s["id"], s["name"])))]
class Sessions(Sheet):
  empty = "No other session yet"
  def head(self):
    made = super().head()
    made[1]["right"] = pieces(counted([s for s, _ in near()]))
    return made
  def rows(self):
    those = {s["id"]: s for s in given("sessions", 20, folder=None, ended=True) or []}
    those |= {k: {**those.get(k, {}), **s} for k, s in stands.items()}
    own, made = stands.get(view.id, {}).get("project"), []
    for title, fits in (("", lambda s: s["project"] == own and s["does"] != "ended"), ("Archived", lambda s: s["project"] == own and s["does"] == "ended"), ("In other folders", lambda s: s["project"] != own)):
      if some := sorted(filter(fits, those.values()), key=lambda s: -s.get("last", 0)): made += [item("", (title, "bold"))] * bool(title) + [self.row(s, title) for s in some]
    return made
  def row(self, s, title):
    said = " ".join((s.get("said") or {}).get("text", "").split())
    words_ = doing(s) or (s.get("first", "") if s.get("name") else "") or said
    return item(s["id"], [sign(s), (called(s), "bold" if s["id"] == view.id else ""), (f"  of {called(stands[s['by']])}" if s["by"] in stands else "", "faint"), (f"  {homed(s['folder'])}" if "other" in title else "", "faint"), (f"  {short(unmarked(words_), 120)}", "dim")],
      [(f"{size(s.get('used', 0))}  ", "faint"), (since(s), "warn" if since(s)[:5] == "quiet" else "dim")], acts_on(s), lambda: self.told(s), find=f"{s.get('first', '')} {said} {s['folder']} {s['does']}")
  def told(self, s):
    """Who began it and for what, and where it works on which model."""
    who = called(stands[s["by"]]) if s["by"] in stands else "you" if s["by"] == me.who else s["by"]
    return [text((f"“{s['first']}”", "dim"), cut=True) if s.get("first") else None, text((f"{who} began it {clock(s['born'])}   {homed(s['folder'])}   {s['model']}" + f"   ${s['cost']:,.2f}" * bool(s.get("cost")), "faint"), cut=True)]
@command
def sessions_(words_=""):
  """Find each session, open it, or give it another name."""
  show_view("Sessions", sought=words_)
@command
def begin_(name=""):
  """Begin a session beside this one."""
  begins(name)
key("ctrl+n")(lambda: begins())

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
  empty, levels = "Looking which models there are", {}
  def level(self, m):
    now_, level = model_now()
    return self.levels.get(m["name"], level if m["name"] == now_ or level in m["efforts"] else "")
  def steps(self, m, by):
    those = ["", *m["efforts"]]
    self.levels = {**self.levels, m["name"]: those[max(0, min(those.index(self.level(m)) + by, len(those) - 1))]}
  def rows(self):
    those, (now_, _), made, of = given("models", 60) or [], model_now(), [], None
    those = [*those, *({**a, "efforts": [], "window": 0} for a in me.accounts if a.get("why") and a["name"] not in {m.get("by") for m in those})]  # an account with which nobody can sign in yet names no model
    for m in sorted(those, key=lambda m: (m["name"] != now_, bool(m.get("why")))):
      group = "In use" if m["name"] == now_ else "Not ready" if m.get("why") else "Ready"
      if group != of: made.append(item("", (group, "bold"))); of = group
      of_ = m.get("version") or m.get("by") or m["kit"]
      efforts_ = [] if m.get("why") else [(f" {one_} ", "bold mark" if one_ == self.level(m) else "faint", f"model {m['name']} {one_}") for one_ in m["efforts"]]
      wide = me.width >= 100  # else the efforts stand below the one row where he is
      made.append(item(m["name"], [(f"{m['name']:<{24 if wide else 16}}", "dim" if m.get("why") else "bold" if m["name"] == now_ else ""), (f"  {size(m['window'])} tokens" * bool(m.get("window")), "faint"), (f"  {m['why'].split('. ')[0] if m.get('why') else of_}", "faint")],
        efforts_ if wide else [], self.does(m), [text(*efforts_)] if efforts_ and not wide else None, find=f"{of_} {m.get('by', '')}"))
    return made
  def does(self, m):
    if m.get("why"): return [("enter", "make it ready", lambda: self.readies(m))]
    return [("enter", "use it", lambda: takes_model(m["name"], self.level(m))), *[("left", "", lambda: self.steps(m, -1)), ("right", "effort", lambda: self.steps(m, 1))] * bool(m["efforts"]),
      ("ctrl+s", "and for new sessions", lambda: (send("set", name="model", value="/".join(filter(None, (m["name"], self.level(m)))), place="person"), takes_model(m["name"], self.level(m))))]
  def readies(self, m):
    """What makes a model ready stands as a command in the reason why it is not."""
    if to := re.search(r"/[a-z_]+( [\w-]+)*", m["why"]): keys.on = ""; order(to[0])
    else: notice(f"{m['name']}: {m['why']}", "warn", 30)
@press("model", tip="click to take this one")
def _(rest_): takes_model(*rest_.split(" "))
@command
def model_(name: "model" = ""):
  """Choose another model, and how much it thinks."""
  takes_model(name) if name else show_view("Model")
key("f2")(lambda: show_view("Model"))

# What fills the context.

KINDS = {"What people said": "you", "Programs": "keyword", "What came of them": "call", "Files": "number", "Skills": "rose", "furb and its kits": "faint"}
def kind_of(name):
  first = name.split(" ")[0]
  if first[:1] == "@" or first in (s["name"] for s in stands.values()): return "What people said"
  return {"program": "Programs", "skill": "Skills"}.get(first) or ("What came of them" if re.fullmatch(r"[a-z_]+\d+", first) else "Files" if "/" in name or re.search(r"\.\w+$", name) else "furb and its kits")
was_full = types.SimpleNamespace(at=None)
def filling():
  """What the model read last, as [its place, its name, its kind, its tokens, its first words], and how much each kind has. What the parts leave of the whole is what stands before them: the engine and the instructions."""
  now_ = view.id, view.talk.state.get("used"), view.talk.state.get("read")
  parts = []
  for n, p in enumerate(given("context", 1 << 30 if now_ == was_full.at else 0) or []):
    name, head = part_named(p["name"], p.get("head", ""))
    parts.append([n, name, kind_of(p["name"] if p["name"][:8] == "program " else name), p["size"] / 4, head])
  if me.linked: was_full.at = now_
  used, told_ = view.talk.state.get("used", 0), sum(p[3] for p in parts)
  if used and told_ > used: parts = [[*p[:3], p[3] * used / told_, p[4]] for p in parts]
  all_ = dict.fromkeys(KINDS, 0)
  for _, _, kind, n, _ in parts: all_[kind] += n
  all_["furb and its kits"] += max(0, used - told_)
  return parts, all_
def context_bar(wide):
  _, all_ = filling()
  return bar([(n, KINDS[kind]) for kind, n in all_.items()], wide, view.talk.state.get("window") or max(200_000, sum(all_.values())))
@draws("filled")
def _(below):
  """How full the past is, in the row under the input of a window with no side."""
  s = view.talk.state
  return [("  ", ""), *[(*one_, "view context") for one_ in context_bar(8)], (f" {s['used'] / s['window']:.0%}" if s.get("window") else f" {size(s.get('used', 0))}", "dim", "view context")]
def part_named(name, head):
  """What a part of the past is, and its first words. What came before the first reply has one name, and its text says whose it is."""
  if name != "first": return {"furb": "furb itself", "turn": "what holds now", "program first": "ran at the start"}.get(name, name), head.strip("'\"")
  if of_ := re.match(r'"""(\w+): ?(.*)', head): return f"the kit {of_[1]}", of_[2].rstrip('"')
  return (head, "") if re.fullmatch(r"\S*/\S+", head) else ("at the start", head)
class Context(Sheet):
  kind, empty, heads, opens = "", "Nothing yet: the model reads this at its first reply", 9, -1
  def head(self):
    s, (parts, all_) = view.talk.state, filling()
    used, whole_, cached = s.get("used") or sum(all_.values()), s.get("window", 0), s.get("cached", 0)
    kinds = [text(("■ ", KINDS[kind]), (kind, "bold" if kind == self.kind else ""), right=(f"  {size(n)}", "dim"), on=f"kind {kind}", w=min(40, me.width - 8)) for kind, n in all_.items() if n >= 1]
    return column(text(("Context", "bold"), (f"  {size(used)}" + f" of {size(whole_)}" * bool(whole_) + " tokens", ""), (f"  {used / whole_:.0%}" if whole_ else "", "dim"), (f"  {cached / used:.0%} of it from the cache" if cached and used else "", "dim"), (f"  “{self.sought}”" * bool(self.sought), "accent"), left=2, cut=True),
      box(column(text(*context_bar(min(100, me.width - 8))), *kinds * (me.height > 34), show("context", me.width - 8)), edge="none", left=2))
  def row(self, n, name, kind, tokens, head="", said=None):
    return item(str(n), [("■ ", KINDS[kind]), (name, ""), (f"  {unmarked(head)}", "dim")], (size(max(1, tokens)), "dim"), [("enter", "read it", lambda: show_view("Part", number=n, title=name, said=said)), ("tab", "one kind", self.steps)], find=f"{kind} {head}")
  def rows(self):
    """In the order in which the model reads them: each past that became shorter, what the last reply read, and what came since."""
    s, late = view.talk.state, []
    for x in view.talk.log:
      if x.row <= s.get("read", 0): continue
      if isinstance(x, Act): late += [(f"program {x.name}", x.code)] + [(f"from {x.name}", x.printed)] * bool(x.printed)
      elif x.sort == "talk" and x.who != view.talk.name: late.append((x.who, x.text))
    pasts = [] if self.kind else [item(f"past {row_}", [icon("back"), (f"the past until {clock(at)}", "")], does=[("enter", "go there", lambda row_=row_: jumps(row_))]) for row_, at in s.get("cuts") or []]
    now_ = [self.row(*p) for p in filling()[0] if self.kind in ("", p[2])]
    next_ = [self.row(f"late {n}", name, kind_of(name), len(said) / 4, short(said, 120), said) for n, (name, said) in enumerate(late) if self.kind in ("", kind_of(name))]
    return [item("", ("Before", "bold")), *pasts] * bool(pasts) + [item("", ("What the last reply read", "bold"))] * bool(pasts or next_) + now_ + [item("", ("Comes with the next reply", "bold")), *next_] * bool(next_)
  def steps(self):
    those = ["", *(kind for kind, n in filling()[1].items() if n >= 1)]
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
  show_view("Context", kind="")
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
  """See and change each setting."""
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
      does = [("enter", "open" if sort in ("table", "tables") or sort[:4] == "list" else "change", lambda n=n, value=value, sort=sort: self.opens(n, value, sort)), ("delete", "remove", lambda n=n: self.changes(lambda v: v.pop(n, None) if isinstance(v, dict) else v.pop(n)))]
      if isinstance(part_, list) and n: does.append(("alt+up", "move up", lambda n=n: self.changes(lambda v: v.insert(n - 1, v.pop(n)))))
      made.append(item(str(n), [(f"{n:<12}" if isinstance(part_, dict) else words_, ""), (f"  {about}", "dim")], (ended_(words_, 40), "accent" if value is not None else "dim") if isinstance(part_, dict) else "", does))
    return made + [item("+", [("add one", "dim")], does=[("enter", "add", self.adds)])] * (not fields)
  def opens(self, n, value, sort):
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
  me.notes["left"] = now_ = {"at": me.now, "cost": {s["id"]: s.get("cost", 0) for s in stands.values()}}
  send("note", "", name="left", value=now_)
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
def begins_command(c):
  """A command that needs words goes into the input, and any other runs."""
  keys.on = ""
  if any(w["must"] for w in c["words"]): fills(f"/{c['name']} ")
  else: order(f"/{c['name']}")
def command_rows(those): return [item(f"/{c['name']}", [(f"/{c['name']:<14}", ""), (f"  {c['about']}", "dim")], (" ".join(f"{w['name']}" if w["must"] else f"[{w['name']}]" for w in c["words"]), "faint"), [("enter", "do it", lambda c=c: begins_command(c))]) for c in sorted(those, key=lambda c: c["name"])]
class Help(Sheet):
  def rows(self):
    made, known = [], set()
    presses_ = lambda name: (setattr(keys, "on", ""), [strikes("type", name) if len(name) == 1 else strikes(one_) for one_ in name.split()])
    for line in HELP.split("\n"):
      name, _, what = line.partition("|")
      known.add(name)
      made.append(item(name, [(f"{name:<15}", ""), (f"  {what}", "dim")], does=[("enter", "press it", lambda name=name: presses_(name))]) if what else item("", (name, "bold")))
    own = [(name, those[-1][1].__doc__) for (sort, name), those in doors.items() if sort == "key" and name not in known and those[-1][0] != "furb" and those[-1][1].__doc__]
    if own: made += [item("", ("From kits", "bold")), *[item(name, [(f"{name:<15}", ""), (f"  {what.splitlines()[0]}", "dim")], does=[("enter", "press it", lambda name=name: presses_(name))]) for name, what in own]]
    kits_of = {}
    for c in all_commands(): kits_of.setdefault(c.get("kit", ""), []).append(c)
    for kit_, those in kits_of.items(): made += [item("", (f"Commands of {me.kits.get(kit_, {}).get('title') or kit_}" if kit_ else "Commands", "bold")), *command_rows(those)]
    return made
@command
def help_(words_=""):
  """Each key and each command, with what it does."""
  show_view("Help", sought=words_)
key("f1")(help_)
class Palette(Sheet):
  title = "Go to"
  def rows(self):
    those = [item(f"q {q.key}", [icon("asks"), (short(unmarked(q.text), 80), ""), (f"  {q.talk.name}", "dim")], does=[("enter", "answer", lambda q=q: (setattr(keys, "on", ""), goes_to(q.talk.id)))]) for q in questions()]
    those += command_rows(all_commands())
    those += [item(s["id"], [sign(s), (called(s), "")], ("session", "faint"), acts_on(s)[:1]) for s in stands.values() if s["id"] != view.id and s["does"] != "ended"]
    if len(self.sought) > 1: those += [item(path, (path, ""), ("file", "faint"), [("enter", "name it", lambda path=path: (setattr(keys, "on", ""), one("Input").type("type", f"@{path} ")))], find=self.sought) for path, _ in values({"type": "path"}, self.sought)[:30]]
    return those
  def found(self):
    low = self.sought.lower()
    return sorted(super().found(), key=lambda i: not i.name.lstrip("/").lower().startswith(low)) if low else self.rows()
key("ctrl+p")(lambda: show_view("Palette"))

class Menu(View):
  """What the right button offers on a thing. It stands over the page, where he pressed."""
  floats, those, pick, was = True, [], 0, ""
  def stands(self): return bool(self.those) and keys.on == "Menu"
  def draw(self):
    wide = max(len(what) for what, _ in self.those) + 6
    x, y = self.at
    return above(max(0, min(x, me.wide - wide)), max(0, min(y + 1, me.height - len(self.those) - 2)), plate(column(*[text((what, ""), lead="  ", fill="mark" if n == self.pick else "", on=f"picks {n}") for n, (what, _) in enumerate(self.those)]), "float", soft=False), wide)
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
