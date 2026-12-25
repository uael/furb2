"""preferences: every setting with its value and where it comes from, and a change of it in its place."""
form = state("form", so="", edit=None, caret=0, pick=0, was={}, of=None)  # so: what he seeks. edit: what he writes in the field, whose setting is of

def toml(v): return re.sub(r'"([\w-]+)": ', r"\1 = ", json.dumps(v, ensure_ascii=False))  # as the file holds it

def retabled(k, *said):
  """A list of tables with one of them changed, added or taken away."""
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
  aims(key)
  if settle not in dialogs: dialogs.append(settle)

def sought_(k): return all(w in f"{k['key']} {k.get('title')} {k['about']}".lower() for w in form.so.lower().split())
def named_(k): return form.so.strip().lower() in (k.get("title") or k["key"]).lower()
def aims(so):
  """What he types filters the settings, and the first whose name holds it is chosen, never the switch of its kit in its place."""
  form.update(so=so, edit=None, caret=0)
  form.pick = min(enumerate(formed()), key=lambda one: (not named_(one[1]), not sought_(one[1])), default=[0])[0] if so.strip() else 0

def formed():
  """The settings that hold what is sought. Each table of a list has a row of its own below it."""
  group = lambda k: k["key"].rpartition(".")[0]
  own = lambda k, one: {f["key"]: one[f["key"]] for f in k["fields"] if f["key"] in one}  # in the order that its kit gives them
  rows = lambda k: [{**k, "type": "table", "value": own(k, one), "every": k["value"], "at": n} for n, one in enumerate(k["value"] or [])]
  those = me.config["keys"]
  if form.so.strip():  # each under the head of its kit, and first the group with a name that holds just these words
    of = {group(k): 0 for k in those if sought_(k)} | {group(k): 1 for k in those if sought_(k) and named_(k)}
    those = sorted((k for k in those if sought_(k) or group(k) in of and k["key"] == f"{group(k)}.on"), key=lambda k: -of[group(k)])
  return [one for k in those for one in (k, *(rows(k) if k["type"] == "list of tables" else []))]

def edited():
  """The settings that show, and the one that he edits stays chosen when another window takes a row away: no value goes into another row."""
  f, those = form, formed()
  if f.edit is None or not those or not (of := f.of) or named_by(those[f.pick % len(those)]) == of: return those
  at = next((i for i, k in enumerate(those) if named_by(k) == of), None)
  if at is not None: f.pick = at
  else: notice(f"another window took that row away, so this was not saved: {f.edit}", "warn", 15); f.edit = None
  return those
def named_by(k): return [k["key"], toml(k["value"]) if "at" in k else ""]

def settle(name, *x):
  """The keys while the settings are open."""
  f, those = form, edited()
  k = those[f.pick % len(those)] if those else None
  if name in ("esc", "ctrl+c") and f.edit is None: dialogs.remove(settle); return
  if f.edit is not None:
    match name:
      case "esc" | "ctrl+c": f.edit = None
      case "enter":
        f.was = {"pick": f.pick, "edit": f.edit, "caret": f.caret, "of": named_by(k)}
        if (new := f.edit.strip()) and put_setting(k["key"], retabled(k, new) if new[0] == "{" and "table" in k["type"] else new): f.edit = None
      case _: f.edit, f.caret = edit_by(f.edit, f.caret, name, *x)
    return
  match name:
    case "up" | "wheelup": f.pick -= 1
    case "down" | "wheeldown": f.pick += 1
    case "pageup" | "pagedown": f.pick = min(max(f.pick + (10 if name == "pagedown" else -10), 0), max(len(those) - 1, 0))
    case "click" if x[0].startswith("set "): f.pick = int(x[0][4:]); return settle("enter")
    case "delete" | "ctrl+d" if k: put_setting(k["key"], retabled(k) if "at" in k else "default")
    case "enter" | "left" | "right" if k:
      those, value = choices(k), k["value"]
      if those:
        at = those.index(said) if (said := json.dumps(value) if isinstance(value, bool) else value) in those else -1
        put_setting(k["key"], those[(at + (-1 if name == "left" else 1)) % len(those)])
      elif name == "enter":
        new = f"{{{', '.join(o['key'] + ' = ' + '""' * (o['type'] not in ('number', 'secret')) for o in k['fields'][:2])}}}"
        f.edit = new if k["type"] == "list of tables" else value if isinstance(value, str) else toml(value)  # the first two of its kit
        f.caret, f.of = f.edit.find('""') + 1 or len(f.edit), named_by(k)
    case _ if (so := edit_by(f.so, len(f.so), name, *x)[0]) != f.so: aims(so)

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
  names = [f"    {next(iter(k['value'].values()), 'empty')}" if "at" in k else (k.get("title") or k["key"][5:-3]) if k["key"][:-2] in heads and k["key"].endswith(".on") else "  " + (k.get("title") or k["key"].rsplit(".", 1)[1]) if k["key"].rpartition(".")[0] + "." in heads else k.get("title") or k["key"] for k in those]
  told_ = me.width >= 150  # below that a row has its name and its value alone, since what is left for the words would cut each of them
  wide = min(max(map(len, names), default=0) + 3, me.width // 3 if told_ else me.width * 5 // 8)
  worth = min(max([14, *(len(valued(k)) for k in those)]) + 3, me.width // 4) if told_ else me.width - wide - 8
  rows, full = [], []
  for i, k in enumerate(those[lo:hi], lo):
    on, own = i == f.pick, k["file"] is not None
    from_ = f"{k['file'].rsplit('/', 1)[-1]}:{k['line']}" if own else ""
    head = names[i][:1] != " "
    if head and rows and k["key"].endswith(".on"): rows.append("")
    value = edit(f.edit, f.caret, grow=True) if on and f.edit is not None else text((valued(k), "accent" if own else ""), *[("   add one", "faint")] * (k["type"] == "list of tables"), w=worth - 2, cut=True)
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
  if form.edit is not None: return hints(("enter", "save", "enter"), ("esc", "cancel", "esc"))
  k = dict(enumerate(formed())).get(form.pick, {})
  return hints(("enter", "add one" if k.get("type") == "list of tables" else "change", "enter"), ("delete", "take away" if "at" in k else "reset", "delete"), ("esc", "close", "esc"))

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
