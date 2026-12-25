"""upstream in the window: the list of projects also has his repositories on GitHub. Enter fetches one into the folder that its row names, and a row above the input then leads to a new session there."""
own = state("upstream", rows=[], root="", form="", at=0.0, here=[])  # what GitHub said last, so the list stands at once, and here: [name, folder] of those that were fetched and wait for him
now_ = types.SimpleNamespace(lists=None, why="", fetches={})  # fetches: [folder, since when] by the name

def open_(): return next((d for d in reversed(dialogs) if getattr(d, "only", "") == "Projects"), None)
def able(): return not me.far and me.may == "command"  # what is fetched must stand where the session runs

def listed(line):
  if line is None:
    now_.why, now_.lists, own.at = now_.lists.why or now_.why, None, me.now
  elif "why" in line: now_.why = line["why"]
  else: now_.why, own.rows, own.root, own.form = "", line["rows"], line["root"], line["form"]
  me.dirty = True

@on("drawn")
def _(*_):
  """GitHub is asked only while he looks at his projects."""
  if not open_() or not able() or now_.lists or me.now - own.at < 60 or (those := show("siblings")) is None: return
  now_.lists = Program("hub.py", listed, "list", *dict.fromkeys(one["project"] for one in those if (one["project"] or "")[:1] == "/" and not one.get("gone")))

def fetch(name, folder):
  if name in now_.fetches: return notice(f"{name} is on its way", "dim")
  why = []
  def heard(line):
    if line is None:
      now_.fetches.pop(name, None)
      if runs.why or why: notice(f"{name} was not fetched: {(why or [runs.why])[0]}", "bad")
    elif "why" in line: why.append(line["why"])
    elif "fetched" in line: now_.fetches.pop(name, None); own.here, own.at = [*own.here, [name, line["fetched"]]], 0.0
  now_.fetches[name] = folder, me.now
  runs = Program("hub.py", heard, "fetch", name, folder)

@wrap("deeds")
def _(below):
  if not (p := open_()) or not able(): return below
  said = p.value.strip()
  rows = [*own.rows]
  if re.fullmatch(r"[\w-][\w.-]*/[\w.-]*\w", said) and own.root and all(said.lower() != name.lower() for name, *_ in rows): rows.insert(0, [said, "", f"{own.root}/{own.form.format(said, said.split('/')[1])}", False])  # any other one, by its name
  made = [deed(plain(name), lambda name=name, folder=folder, there=there: begins(folder) if there else fetch(name, folder), about="   ".join([homed(folder) if there else f"goes into {homed(folder)}", *[" ".join(plain(about).split())] * bool(about)]), group="Projects", rare=True, tells=("fetching" if name in now_.fetches else "" if there else "on GitHub", ""), says=("begin there" if there else "fetch it", "")) for name, about, folder, there in rows]
  if now_.why or not rows: made.append(deed("Your repositories on GitHub", lambda: notice(now_.why or "GitHub was asked, and has not answered yet", "warn" if now_.why else "dim"), about=now_.why, group="Projects", rare=True, tells=("not here" if now_.why else "looking …" if now_.lists or not own.at else "none", ""), stays=True, says=("say why", "")))
  return [*(below or []), *made]

def begins(folder):
  own.here = [one for one in own.here if one[1] != folder]
  order(f"/new {folder}")

@wrap("notices")
def _(below):
  rows = []
  for name, (folder, since) in now_.fetches.items():
    again(1 - me.now % 1)
    rows.append(text((f"Fetching {name}", ""), (f" into {homed(folder)}", "dim"), right=(f"  {seconds(max(0, me.now - since))}", "faint"), lead="  ", cut=True))
  for name, folder in own.here: rows.append(text((name, "bold"), (f" is in {homed(folder)}", "dim"), lead=icon("new"), right=["  ", ("begin there", "accent"), "  ", ("hide", "faint", f"fetched {folder}")], cut=True, on=f"begins {folder}"))
  return column(*[below] * bool(below), *rows) if rows else below
@click("begins")
def _(folder): begins(folder)
@tip("begins")
def _(folder): return [("click to begin a new session there. What you wrote goes along", "faint")]
@click("fetched")
def _(folder): own.here = [one for one in own.here if one[1] != folder]
@tip("fetched")
def _(_): return [("click to hide this row. The folder stays", "faint")]
