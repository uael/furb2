"""preferences: every setting with its value and where it comes from, and a change of it in its place."""
form = state("form", so="", edit=None, caret=0, pick=0, was={}, of=None, kept={})  # so: what he seeks. edit: what he writes in the field, whose setting is of. kept: what he left there unsaved, by its setting

def toml(v): return re.sub(r'"([\w-]+)": ', r"\1 = ", json.dumps(v, ensure_ascii=False))  # as the file holds it

def retabled(k, *said):
  """A list with one of its values changed, added or taken away."""
  every, at = [*map(toml, k.get("every", k["value"]) or [])], k.get("at", 10**6)
  return f"[{', '.join([*every[:at], *said, *every[at + 1:]])}]"

def put_setting(key, value):
  """Ask the session to change a setting. A secret itself is never sent, since the log would hold it."""
  one = next((k for k in me.config["keys"] if k["key"] == key), None)
  if one and one["type"] == "secret" and value != "default" and value[:1] != "{":
    return notice('say its place, never the secret itself: { env = "NAME" }, { file = "~/a.key" } or { keychain = "service" }', "warn", 15)
  send(command=f"/config {key} {value}", to=me.first)
  return True

@command
def config(change=""):
  """Show every setting and change it in its place, or change one: /config key value."""
  key, _, value = change.partition(" ")
  if value: return put_setting(key, value.strip())
  leaves_it(); aims(key)
  if settle not in dialogs: dialogs.append(settle)

def sought_(k): return all(w in f"{k['key']} {k.get('title')} {k['about']}".lower() for w in form.so.lower().split())
def named_(k): return form.so.strip().lower() in (k.get("title") or k["key"]).lower()
def aims(so):
  """What he types filters the settings, and the first whose name holds it is chosen, never the switch of its kit in its place."""
  form.update(so=so, edit=None, caret=0)
  form.pick = min(enumerate(formed()), key=lambda one: (not named_(one[1]), not sought_(one[1])), default=[0])[0] if so.strip() else 0

def formed():
  """The settings that hold what is sought. Each value of a list has a row of its own below it."""
  group = lambda k: k["key"].rpartition(".")[0]
  own = lambda k, one: {f["key"]: one[f["key"]] for f in k["fields"] if f["key"] in one}  # in the order that its kit gives them
  rows = lambda k: [{**k, "type": k["type"][8:-1], "value": own(k, one) if k["fields"] else one, "every": k["value"], "at": n} for n, one in enumerate(k["value"] or [])]
  those = me.config["keys"]
  if form.so.strip():  # each under the head of its kit, and first the group with a name that holds just these words
    of = {group(k): 0 for k in those if sought_(k)} | {group(k): 1 for k in those if sought_(k) and named_(k)}
    those = sorted((k for k in those if sought_(k) or group(k) in of and k["key"] == f"{group(k)}.on"), key=lambda k: -of[group(k)])
  return [one for k in those for one in (k, *(rows(k) if listed(k) else []))]
def listed(k): return k["type"][:8] == "list of "

def edited():
  """The settings that show, and the one that he edits stays chosen when another window takes a row away: no value goes into another row."""
  f, those = form, formed()
  if f.edit is None or not those or not (of := f.of) or named_by(those[f.pick % len(those)]) == of: return those
  at = next((i for i, k in enumerate(those) if named_by(k) == of), None)
  if at is not None: f.pick = at
  else: notice(f"another window took that row away, so this was not saved: {f.edit}", "warn", 15); f.edit = None
  return those
def named_by(k): return [k["key"], toml(k["value"]) if "at" in k else ""]
def kept_of(k): return form.kept.get(" ".join(named_by(k)))

def begins(k):
  """What the field of a setting holds first: that of a list takes one more value, and of a table the first two parts that its kit names."""
  if k["type"] == "list of tables": return f"{{{', '.join(o['key'] + ' = ' + '""' * (o['type'] not in ('number', 'secret')) for o in k['fields'][:2])}}}"
  return "" if listed(k) else k["value"] if isinstance(k["value"], str) else toml(k["value"])

def leaves_it():
  """What he wrote in a field and did not save stays in its row, also through a restart, but for one that can hold a secret."""
  f, k = form, next((k for k in formed() if named_by(k) == form.of), None)
  if f.edit is not None and k:
    f.kept = {name: said for name, said in f.kept.items() if name != " ".join(f.of)}
    if f.edit.strip() not in ("", begins(k)):
      if "secret" in (k["type"], *(o["type"] for o in k["fields"])): notice("what you wrote was not kept, since a secret can stand in it", "", 8)
      else: f.kept = {**f.kept, " ".join(f.of): f.edit}
  f.edit = None

def given(k, new):
  """What the session gets for what he wrote: a list has it as one of its values, or is all of it when it begins with a bracket."""
  if not listed(k) and "at" not in k or listed(k) and new[0] == "[": return new
  return retabled(k, json.dumps(new, ensure_ascii=False) if k["type"].endswith(("text", "texts")) and new[0] != '"' else new)

def settle(name, *x):
  """The keys while the settings are open."""
  f, those = form, edited()
  k = those[f.pick % len(those)] if those else None
  if name in ("esc", "ctrl+c") and f.edit is None: dialogs.remove(settle); return
  if f.edit is not None:
    match name:
      case "esc" | "ctrl+c": leaves_it()
      case "enter":
        f.was = {"pick": f.pick, "edit": f.edit, "caret": f.caret, "of": named_by(k)}
        if (new := f.edit.strip()) and put_setting(k["key"], given(k, new)): f.edit, f.kept = None, {name: said for name, said in f.kept.items() if name != " ".join(named_by(k))}
      case _: f.edit, f.caret = edit_by(f.edit, f.caret, name, *x)
    return
  match name:
    case "up" | "wheelup": f.pick -= 1
    case "down" | "wheeldown": f.pick += 1
    case "pageup" | "pagedown": f.pick = min(max(f.pick + (10 if name == "pagedown" else -10), 0), max(len(those) - 1, 0))
    case "click" if x[0].startswith("set "): f.pick = int(x[0][4:]); return settle("enter")
    case "delete" | "ctrl+d" if k and kept_of(k): f.kept = {name: said for name, said in f.kept.items() if name != " ".join(named_by(k))}
    case "delete" | "ctrl+d" if k: put_setting(k["key"], retabled(k) if "at" in k else "default")
    case "enter" | "left" | "right" if k:
      those, value = choices(k), k["value"]
      if those:
        at = those.index(said) if (said := json.dumps(value) if isinstance(value, bool) else value) in those else -1
        put_setting(k["key"], those[(at + (-1 if name == "left" else 1)) % len(those)])
      elif name == "enter":
        f.edit, f.of = kept_of(k) or begins(k), named_by(k)
        f.caret = "at" not in k and not kept_of(k) and f.edit.find('""') + 1 or len(f.edit)
    case _ if (so := edit_by(f.so, len(f.so), name, *x)[0]) != f.so: aims(so)

def told(k):
  """The value of a setting in its row, or what he wrote there and did not save. A list says how many it has, since each stands below it."""
  if kept := kept_of(k): return [("not saved  ", "warn"), (kept, "")]
  return [(valued({**k, "type": "list of tables"} if listed(k) else k), "accent" if k["file"] is not None else ""), *[("   add one", "faint")] * listed(k)]

def settings():
  f, those = form, edited()
  if not me.config["keys"]: return middle(text(("this session has no settings", "dim")))
  if those: f.pick %= len(those)
  space, high = [1 + k["key"].endswith(".on") for k in those], max(3, me.height - 15 - len(me.config["wrong"]))
  lo, hi = f.pick, min(f.pick + 1, len(those))
  while lo > 0 or hi < len(those):
    up = lo > 0 and (hi == len(those) or f.pick - lo <= hi - f.pick)
    if sum(space[lo - up:hi + (not up)]) > high: break
    lo, hi = lo - up, hi + (not up)
  heads = {k["key"][:-2] for k in those if re.fullmatch(r"kits\.[^.]+\.on", k["key"])}
  names = [f"    {next(iter(k['value'].values()), 'empty') if k['fields'] else k['at'] + 1}" if "at" in k else (k.get("title") or k["key"][5:-3]) if k["key"][:-2] in heads and k["key"].endswith(".on") else "  " + (k.get("title") or k["key"].rsplit(".", 1)[1]) if k["key"].rpartition(".")[0] + "." in heads else k.get("title") or k["key"] for k in those]
  told_ = me.width >= 150  # below that a row has its name and its value alone, since what is left for the words would cut each of them
  wide = min(max(map(len, names), default=0) + 3, me.width // 3 if told_ else me.width * 5 // 8)
  worth = min(max([14, *(len("".join(said for said, _ in told(k))) for k in those)]) + 3, me.width // 4) if told_ else me.width - wide - 8
  rows, full = [], []
  for i, k in enumerate(those[lo:hi], lo):
    on, own = i == f.pick, k["file"] is not None
    from_ = f"{k['file'].rsplit('/', 1)[-1]}:{k['line']}" if own else ""
    head = names[i][:1] != " "
    if head and rows and k["key"].endswith(".on"): rows.append("")
    value = edit(f.edit, f.caret, grow=True) if on and f.edit is not None else text(*told(k), w=worth - 2, cut=True)
    says = None if on and f.edit is not None or not told_ else text(("" if "at" in k else k["about"].split("\n")[0], "dim"), right=(from_, "dim", f"file {k['file']}") if own else None, grow=True, cut=True)
    rows.append(row(text(" ", w=2), text((names[i] if len(names[i]) < wide - 1 else names[i][:wide - 3] + "…", "bold" if head else ""), w=wide), value, *[text(" ", w=2), says] * bool(says), text(" ", w=2), fill="pick" if on else "", on=f"set {i}"))
    if on:
      kind = "a list, each with " + ", ".join(one["key"] for one in k["fields"]) if "table" in k["type"] else k["type"]
      held = not told_ or "\n" in k["about"].strip() or len(k["about"]) > min(me.width, 116) - 8 - wide - worth - len(from_)
      at = next((f"{o['key']}: {o['about']}" for o in k["fields"] if f.edit and re.search(rf"\b{o['key']} *=[^=]*$", f.edit[:f.caret])), "")
      full = ["", text((at or k["about"], ""), most=4, measure=READS) if held or at else None, text((f"Accepts {kind}. Default: {valued({**k, 'value': k['default']})}.", "dim"), cut=True), text((k["key"], "faint"), *[("   ", ""), (from_, "dim", f"file {k['file']}")] * bool(from_ and not told_), cut=True)]
  wrong = [text((f"{w['file']}{':%d' % w['line'] if w['line'] else ''} {w['key'] + ': ' if w['key'] else ''}{w['why']}", "dim" if w.get("unknown") else "bad"), most=3) for w in me.config["wrong"]]
  inner = lambda *x: box(column(*x), edge="none", left=2, inset=2)  # a lit row reaches both edges of the page, as in each view
  return column(inner(text(("Settings  ", "bold"), (f.so or "type to filter", "" if f.so else "faint"), right=(many(sum("at" not in k and sought_(k) for k in those), "setting") if those else "no match", "faint"), cut=True), *wrong), "", *rows, full and inner(*full))

@wrap("room")
def _(room): return column(paged(settings()), middle("")) if settle in dialogs else room
@wrap("input")
def _(box_): return None if settle in dialogs else box_
@wrap("foot")
def _(foot):
  if settle not in dialogs or me.tip: return foot
  if form.edit is not None: return hints(("enter", "save", "enter"), ("esc", "leave", "esc"))
  k = dict(enumerate(formed())).get(form.pick, {})
  return hints(("enter", "add one" if k and listed(k) else "change", "enter"), ("delete", "forget what you wrote" if k and kept_of(k) else "take away" if "at" in k else "reset", "delete"), ("esc", "close", "esc"))

@on("caret")
def _(at, how):
  if settle in dialogs: form.caret = min(at, len(form.edit or ""))
@on("told")
def _(line, said):
  if settle in dialogs: notice(said, "", 6)
@on("refused")
def _(one, why):
  """What the session refused stands in its field again, but for one in which he writes by now."""
  if settle in dialogs and (one or {}).get("line", {}).get("command", "").startswith("/config ") and form.edit is None: form.update(form.was)

ACTS = {"look": ("/config trust", "Shows each of them, with its file. Nothing starts."), "use": ("/config trust yes", "Takes them as they are now. A later change asks again.")}

@wrap("requests")
def _(below):
  """A row at the input while this folder brings what he has not said yes to. It says that nothing of it is in use yet, and goes once nothing waits. The names give way to the two presses, and no key takes one, since a stranger wrote what would start."""
  names = sorted(me.config.get("waits") or {})  # .furb, its settings and kits, stands first
  if not names: return below
  folder = homed(me.folder) if me.width >= 90 else ""
  if not folder or len(folder) > 30: folder = short(me.folder.rstrip("/").rpartition("/")[2] or "/", 24)
  acts = [("look", "accent", "waits look"), ("   ", ""), ("use them", "accent", "waits use"), ("  ", "")] if me.may == "command" else []
  still = "   not in use yet" if me.width >= 90 else ""
  room_, n = me.width - 6 - len(f"{folder} brings {still}") - sum(len(p[0]) for p in acts), len(names)
  while n > 1 and len(", ".join(names[:n])) + 5 * (n < len(names)) > room_: n -= 1
  said = short(", ".join(names[:n]), max(room_ - 5 * (n < len(names)), 12)) + (f", …+{len(names) - n}" if n < len(names) else "")
  return column(below, "", text((f"{folder} brings ", "warn"), said, (still, "dim"), lead=("  ? ", "warn"), right=["  ", *acts], cut=True))

@click("waits")
def _(what): send(command=ACTS[what][0], to=view.agent)
@tip("waits")
def _(what): return [(ACTS[what][1], "")]
