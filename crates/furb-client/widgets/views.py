"""views: what stands beside the talk and in its place: the sessions, the model, what fills the context, the settings, the kits, the help, and the list of all that he can do."""

@press("sheet")
def _(name):
  """A press on a row of a list does what enter does there."""
  v = holder()
  v.at, v.field = name, None
  if (i := v.here()) and i.name == name and i.does: i.does[0][2]()
press("field")(lambda n: holder().takes(int(n)))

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
def size(n): return f"{n:,.0f}" if n < 1000 else f"{n / 1000:.1f}k" if n < 9950 else f"{n / 1000:.0f}k" if n < 999_500 else f"{n / 1e6:.1f}M"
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
  if s["does"] == "waits": return next((worded(a, 60) for a in running(talks.get(s["id"])) if a.by), "") if s["id"] in talks else short(s.get("why", ""), 60)
  return short(unmarked(s.get("question") or ""), 60) if s["does"] == "asks" else s["does"] if s["does"] in ("paused", "ended") else short(s.get("why", ""), 60) if s["does"] == "halted" else ""
def since(s): return "" if not s.get("since") else seconds(int(me.now - s["since"])) if s["does"] in ("works", "waits", "asks") and me.now - s["since"] < 86400 else clock(s.get("last") or s["since"])
@draws("session")
def _(below, s, wide, deep=0):
  """One row of the list of sessions: how it stands, its name, what it does and since when."""
  if s["does"] in ("works", "waits", "asks"): again(1 - me.now % 1)
  return text((called(s), "bold" if s["id"] == view.id else "" if s["does"] != "rests" else "dim"), (f"  {doing(s)}", "faint"), lead=[("  " * deep, ""), sign(s)], right=(f"  {since(s)}", "faint"), cut=True, on=f"goes {s['id']}", fill="quiet" if s["id"] == view.id else "")
@draws("sessions")
def _(below, wide):
  """The sessions of this project: who works and who waits for him stands in the head."""
  those, fit = near(), max(4, me.height - 22)
  asks_, busy = (sum(s["does"] in of for s, _ in those) for of in (("asks",), ("works", "waits")))
  head = text(("Sessions", "bold"), (f"  {asks_} ask{'s' * (asks_ == 1)} you" * bool(asks_), "warn"), (f"  {busy} working" * bool(busy), "dim"), right=(keyed("ctrl+b"), "faint", "key ctrl+b"), cut=True, on="view sessions")
  if len(those) > fit: those = [x for n, x in enumerate(those) if x[0]["does"] != "rests" or x[0]["id"] == view.id or n < fit // 2][:fit]
  return column(head, *[show("session", s, wide, deep) for s, deep in those], text((f"  {len(near()) - len(those)} more", "faint"), on="view sessions") if len(near()) > len(those) else None)
@draws("work")
def _(below, wide):
  """What this session changed, each file once. A kit puts its own under it."""
  files_ = {}
  for a in view.talk.acts.values():
    if a.kind == "write" and a.end and not a.error and a.words: (now_ := files_.setdefault(str(a.words[0]), [0, 0, 0]))[:] = now_[0] + (a.lines or 0), now_[1] + (a.gone or 0), a.row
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
  used, whole_ = s.get("used", 0), s.get("window", 0)
  return column(show("sessions", inner), show("work", inner), column(grow=True), show("accounts", inner),
    text(("Context", "bold"), (" ▸", "faint"), right=[(size(used), "dim"), (f" of {size(whole_)}" if whole_ else "", "faint")], on="view context"), text(*context_bar(inner), on="view context"),
    text((f"${s.get('cost', 0):,.2f}" if s.get("cost") else "", "faint"), right=(s.get("model", ""), "faint", "view model"), cut=True), w=wide, left=2, inset=2)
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
    return item(s["id"], [sign(s), (called(s), "bold" if s["id"] == view.id else ""), (f"  {homed(s['folder'])}" if "other" in title else "", "faint"), (f"  {short(unmarked(words_), 120)}", "dim")],
      [(f"{size(s.get('used', 0))}  ", "faint"), (since(s), "dim")], acts_on(s), find=f"{s.get('first', '')} {said} {s['folder']} {s['does']}")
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
  run("me.model = {name}", name=name + ("/" + level) * bool(level))
  keys.on = ""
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
    for m in sorted(those, key=lambda m: (m["name"] != now_, bool(m.get("why")))):
      group = "In use" if m["name"] == now_ else "Not ready" if m.get("why") else "Ready"
      if group != of: made.append(item("", (group, "bold"))); of = group
      made.append(item(m["name"], [(f"{m['name']:<24}", "dim" if m.get("why") else "bold" if m["name"] == now_ else ""), (f"  {size(m['window'])} tokens" * bool(m.get("window")), "faint"), (f"  {m.get('why') or m['kit']}", "faint")],
        [] if m.get("why") else [x for one_ in m["efforts"] for x in ((f" {one_} ", "bold mark" if one_ == self.level(m) else "faint", f"model {m['name']} {one_}"),)], self.does(m), find=m["kit"]))
    return made
  def does(self, m):
    if m.get("why"): return [("enter", "make it ready", lambda: self.readies(m))]
    return [("enter", "use it", lambda: takes_model(m["name"], self.level(m))), *[("left", "", lambda: self.steps(m, -1)), ("right", "effort", lambda: self.steps(m, 1))] * bool(m["efforts"]),
      ("ctrl+s", "and for new sessions", lambda: (send("set", name="model", value="/".join(filter(None, (m["name"], self.level(m)))), place="person"), takes_model(m["name"], self.level(m))))]
  def readies(self, m):
    """What makes a model ready stands as a command in the reason why it is not."""
    if to := re.search(r"/([a-z_]+)( [\w-]+)?", m["why"]): keys.on = ""; order(to[0])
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
  return {"program": "Programs", "from": "What came of them", "skill": "Skills"}.get(first) or ("Files" if "/" in name or re.search(r"\.\w+$", name) else "furb and its kits")
was_full = types.SimpleNamespace(at=None)
def filling():
  """What the model read last, as [its place, its name, its kind, its tokens], and how much each kind has. What the parts leave of the whole is what stands before them: the engine and the instructions."""
  now_ = view.id, view.talk.state.get("used"), view.talk.state.get("read")
  parts = [[n, p["name"], kind_of(p["name"]), p["size"] / 4] for n, p in enumerate(given("context", 60 if now_ == was_full.at else 0 if keys.on == "Context" else 9) or [])]
  if keys.on == "Context": was_full.at = now_
  used, told_ = view.talk.state.get("used", 0), sum(p[3] for p in parts)
  if used and told_ > used: parts = [[*p[:3], p[3] * used / told_] for p in parts]
  all_ = dict.fromkeys(KINDS, 0)
  for *_, kind, n in parts: all_[kind] += n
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
class Context(Sheet):
  kind, empty, heads = "", "Nothing yet: the model reads this at its first reply", 9
  def head(self):
    s, (parts, all_) = view.talk.state, filling()
    used, whole_, cached = s.get("used") or sum(all_.values()), s.get("window", 0), s.get("cached", 0)
    kinds = [text(("■ ", KINDS[kind]), (kind, "bold" if kind == self.kind else ""), right=(f"  {size(n)}", "dim"), on=f"kind {kind}", w=min(40, me.width - 8)) for kind, n in all_.items() if n >= 1]
    return column(text(("Context", "bold"), (f"  {size(used)}" + f" of {size(whole_)}" * bool(whole_) + " tokens", ""), (f"  {used / whole_:.0%}" if whole_ else "", "dim"), (f"  {cached / used:.0%} of it from the cache" if cached and used else "", "dim"), (f"  “{self.sought}”" * bool(self.sought), "accent"), left=2, cut=True),
      box(column(text(*context_bar(min(100, me.width - 8))), *kinds * (me.height > 34), show("context", me.width - 8)), edge="none", left=2))
  def row(self, n, name, kind, tokens, said=None):
    return item(str(n), [("■ ", KINDS[kind]), (name, "")], (size(tokens), "dim"), [("enter", "read it", lambda: show_view("Part", number=n, title=name, said=said)), ("tab", "one kind", self.steps)], find=kind)
  def rows(self):
    """The newest first. What came since the last reply began stands over what that one read."""
    read_, late = view.talk.state.get("read", 0), []
    for x in view.talk.log:
      if x.row <= read_: continue
      if isinstance(x, Act): late += [(f"program {x.name}", x.code)] + [(f"from {x.name}", x.printed)] * bool(x.printed)
      elif x.sort == "talk" and x.who != view.talk.name: late.append((x.who, x.text))
    rows_ = [self.row(f"late {n}", name, kind_of(name), len(said) / 4, said) for n, (name, said) in reversed([*enumerate(late)]) if self.kind in ("", kind_of(name))]
    return [item("", ("Comes with the next reply", "bold")), *rows_, item("", ("What the last one read", "bold"))] * bool(rows_) + [self.row(*p) for p in reversed(filling()[0]) if self.kind in ("", p[2])]
  def steps(self):
    those = ["", *(kind for kind, n in filling()[1].items() if n >= 1)]
    self.kind = those[(those.index(self.kind) + 1) % len(those)] if self.kind in those else ""
  def ends(self):
    if self.kind and not self.sought: self.kind = ""
    else: super().ends()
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
  """Each setting as it is now, the one that he changed too."""
  return (given("settings", 20) or {}).get("keys") or me.settings
def in_words(k, value):
  """A value as it stands in its row."""
  if value is not None and (named := (k.get("words") or {}).get(str(value).lower(), (k.get("words") or {}).get("*"))): return named.replace("*", str(value))
  if k["type"] == "secret": return "set" if value else "none"
  if isinstance(value, list): return ", ".join(told(v) for v in value) or "none"
  return {None: "none", "": "none", True: "yes", False: "no"}.get(value, f"{value} seconds" if k["type"] == "seconds" else str(value)) if not isinstance(value, dict) else told(value) or "none"
def sets(k, value, place=""):
  """Change a setting in the file that gives it now, or in his own."""
  def comes(got, why):
    if why: return notice(f"{k['key']}: {why}", "bad", 30)
    k.update(got or {"value": value}); me.did = me.now
  path = (k.get("file") or [""])[0]
  send("set", then=comes, name=k["key"], value=value, place=place or ("session" if view.id in path else "project" if "/.furb/furb.toml" in path and path.startswith(me.folder) else "person"))
def read_as(k, said):
  """What he typed, as the type that the setting takes."""
  sort = k["type"]
  if sort in ("number", "seconds"):
    if not re.fullmatch(r"-?\d+(\.\d+)?", said.strip()): raise ValueError("it takes a number")
    return float(said) if "." in said else int(said)
  if sort[:4] != "list" and sort != "table": return said
  if sort[:4] == "list" and said.strip()[:1] != "[": return [one_.strip() for one_ in said.split(",") if one_.strip()]
  try: return json.loads(said)
  except ValueError: raise ValueError("it takes a value as JSON writes it") from None
class Config(Sheet):
  title, empty = "Settings", "Loading the settings"
  def rows(self):
    made, of = [], None
    for k in sorted(settings_(), key=lambda k: (k["key"][:5] == "kits.", k["key"].split(".")[:2])):
      _, kit, last = k["key"].split(".", 2) if k["key"][:5] == "kits." and k["key"].count(".") > 1 else ("", "", k["key"])
      if last == "on" and kit: continue  # /kits has it
      if kit != of: made.append(item("", (me.kits.get(kit, {}).get("title") or kit or "furb", "bold"))); of = kit
      made.append(item(k["key"], (k.get("title") or last.replace("_", " ").replace(".", " ").capitalize(), ""), (short(in_words(k, k["value"]), 40), "accent" if k.get("file") else "dim"), self.does(k), lambda k=k: self.told(k), find=k["about"]))
    return made
  def told(self, k):
    file = k.get("file")
    return [text((k["about"], "dim")), text((f"{k['key']}   {k['type']}, by itself {in_words(k, k['default'])}", "faint"), (f"   {homed(file[0])}:{file[1]}" if file else "", "faint", f"file {file[0]}:{file[1]}" if file else ""))]
  def does(self, k): return [("enter", "change", lambda: self.changes(k)), *[("delete", "as it was", lambda: sets(k, None))] * bool(k.get("file"))]
  def changes(self, k):
    if k["type"] == "yes or no": return sets(k, not k["value"])
    those = [m["name"] + "/" * bool(e) + e for m in given("models", 60) or [] for e in ("", *m["efforts"])] if k["type"] == "model" else k["type"].split(" or ") if " or " in k["type"] else []
    takes_ = lambda said: sets(k, read_as(k, said))
    if those: return self.asks("", takes_, those=[(one_, in_words(k, one_)) for one_ in those], pick=those.index(k["value"]) if k["value"] in those else 0)
    self.asks("", takes_, text="" if k["value"] is None or k["type"] == "secret" else json.dumps(k["value"]) if isinstance(k["value"], (dict, list)) and any(isinstance(v, (dict, list)) for v in k["value"]) or isinstance(k["value"], dict) else ", ".join(map(str, k["value"])) if isinstance(k["value"], list) else str(k["value"]))
@command
def config_(words_=""):
  """See and change each setting."""
  show_view("Config", sought=words_)
key("f6")(config_)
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
press("picks")(lambda n: one("Menu").picks(int(n)))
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
