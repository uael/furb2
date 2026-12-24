"""projects in the window: the side lists the sessions of this machine under their projects, each with its branch and how it stands. A right click renames one, keeps it at the top, puts it into a group, stops its work or archives it, and so does the cross that stands at its end under the pointer."""
own = state("listed", order=[], shut=[])
told = types.SimpleNamespace(runs=None, at=0.0, asked=None, folders={}, chosen={})
HUES = "you", "accent", "keyword", "good", "rose", "number"
STATES = {"asks": ("asks you", "warn"), "works": ("working", "dim"), "silent": ("not answering", "warn"), "halted": ("stopped", "warn"), "paused": ("paused", "warn")}

def heard(line):
  if line is None:
    if told.runs.why: notice(f"The projects of your sessions do not show: {told.runs.why}", "bad")
    told.runs = None; return
  told.folders, told.chosen = line["folders"], line["chosen"]
  if line.get("why"): notice(line["why"], "bad")
@on("woken")
def _(*_): told.runs, told.asked = None, None  # a program of the window before this one tells this one nothing

def tell(**what):
  if not told.runs: told.runs = Program("places.py", heard, me.session)
  told.runs.say(**what)

def ago(at):
  s = max(0, me.now - at)
  return "now" if s < 60 else f"{s // 60:.0f}m" if s < 3600 else f"{s // 3600:.0f}h" if s < 86400 else f"{s // 86400:.0f}d"

def grouped():
  """The sessions that he keeps, as (title, rows) for each project or group: that of this session first, then those that he keeps at the top. Each keeps its place, so nothing moves under the pointer."""
  rows = show("siblings")
  folders = sorted({one["folder"] for one in rows})
  if folders != told.asked or me.now - told.at >= 10: told.asked, told.at = folders, me.now; tell(folders=folders)
  kept_, pinned = {*told.chosen.get("archived", [])}, told.chosen.get("pinned", [])
  rows = [one for one in rows if one["id"] == me.session or one["id"] not in kept_ or one.get("state") == "asks"]
  if new := [one["id"] for one in sorted(rows, key=lambda one: -(one.get("at") or 0)) if one["id"] not in own.order]: own.order = [*new, *own.order]
  place = {id: (id != me.session, id not in pinned, n) for n, id in enumerate(own.order)}
  got = {}
  for one in sorted(rows, key=lambda one: place[one["id"]]):
    title = told.chosen.get("groups", {}).get(one["id"]) or told.folders.get(one["folder"], {}).get("project") or one["folder"].rstrip("/").rsplit("/", 1)[-1]
    got.setdefault(title, []).append(one)
  return [*got.items()]

def branch(one, room):
  said = told.folders.get(one["folder"], {}).get("branch", "")
  return (f"  {short(said, room)}", "faint") if said and room >= 4 else ("", "")

crossed = types.SimpleNamespace(id="", left=0.0)
def pointed():
  """The session under the pointer. On the way from its name to its cross the pointer rests nowhere for a moment, and the cross stays for that."""
  if me.rests: crossed.id, crossed.left = me.rests.split(" ")[-1], 0.0
  elif crossed.id:
    crossed.left = crossed.left or me.now
    if me.now - crossed.left >= 0.5: crossed.id = ""
    else: again(0.5 - me.now + crossed.left)
  return crossed.id

def listed(one, wide, lead):
  """A session: its name, its branch, and how it stands or how long it has been quiet. The cross takes the place of that while the pointer is there."""
  id, (word, look_) = one["id"], STATES.get(one.get("state"), (ago(one["at"]) if one.get("at") else "", "faint"))
  quiet = one.get("state") not in ("asks", "works") and not one["news"]
  name = short(one["called"], wide - len(word) - 4)
  right = [("  " + " " * (len(word) - 1), ""), ("×", "", f"archive {id}")] if pointed() == id else (f"  {word}", look_)
  return box(text((name, "dim" if quiet else ""), branch(one, wide - len(name) - len(word) - 8), lead=("● ", "") if one["news"] in ("done", "halted") else lead, right=right, cut=True), edge="none", pad=2, on=f"switch {id}")

def sign(title): return "▪ ", HUES[sum(n * ord(c) for n, c in enumerate(title, 1)) % len(HUES)]
def header(title, rows):
  shut = title in own.shut
  return box(text((title, "dim"), lead=sign(title), right=(f"  {len(rows)} ▸", "faint") if shut else None, cut=True), edge="none", pad=2, on=f"project {title}")

@wrap("near")
def _(below, wide, most):
  if not any(one["id"] == me.session for one in show("siblings") or []): return below
  (title, (mine, *beside)), *others = grouped()
  alone, inner = title == mine["called"], ("  ", "")
  parts = [[] if title in own.shut else [listed(one, wide, inner) for one in beside]]
  for name, those in others:
    if len(those) == 1 and those[0]["called"] == name: parts.append([listed(those[0], wide, sign(name))])
    else: parts.append([header(name, those), *([] if name in own.shut else [listed(one, wide, inner) for one in those])])
  gaps = [len(a) > 1 or len(b) > 1 for a, b in zip([[0, 0], *parts[1:]], parts[1:])]  # those of one row each stand together
  airy = sum(map(len, parts)) + sum(gaps) <= most
  rows = [*parts[0], *(row for gap, part in zip(gaps, parts[1:]) for row in ([text(rest=(" ", ""))] * (airy and gap) + part))]
  if len(rows) > most: rows = [*rows[:most - 1], box(text(("find another", "faint"), lead="  ", cut=True), edge="none", pad=2, on="siblings all")]
  return [] if alone else [header(title, beside)], [sign(title) if alone else inner, (mine["called"], "bold"), branch(mine, 14)], rows

@click("project")
def _(title): own.shut = [one for one in own.shut if one != title] if title in own.shut else [*own.shut, title]
@tip("project")
def _(title): return [("click to show its sessions" if title in own.shut else "click to fold its sessions", "faint")]

def called(id): return next((one["called"] for one in show("siblings") or [] if one["id"] == id), "it")
@click("archive")
def archive(id):
  tell(act="archive", id=id)
  told.chosen = {**told.chosen, "archived": [*told.chosen.get("archived", []), id]}
  notice(f"{called(id)} is archived. /sessions still finds it")
@tip("archive")
def _(id): return [("click to archive it: it leaves this list, and its work goes on", "faint")]

@click("names")
async def renames(id):
  if name := await ask("Name this session", called(id)): tell(act="rename", id=id, name=name)
@click("groups")
async def groups(id):
  name = await ask("Put it into which group?", told.chosen.get("groups", {}).get(id, ""), hint="With no name it stands under its project")
  if name is not None: tell(act="group", id=id, name=name)

@menu("switch")
def _(id):
  one, pinned = next((one for one in show("siblings") or [] if one["id"] == id), {}), id in told.chosen.get("pinned", [])
  return [["go there", lambda: pressed(f"switch {id}")], ["rename it", lambda: pressed(f"names {id}")], ["let it go from the top" if pinned else "keep it at the top", lambda: tell(act="unpin" if pinned else "pin", id=id)],
    ["put it into a group", lambda: pressed(f"groups {id}")], *[["stop its work", lambda: tell(act="stop", id=id)]] * (one.get("state") == "works"), ["archive it", lambda: archive(id)]]
