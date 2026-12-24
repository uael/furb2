"""projects in the window: the side lists the sessions of this machine under their projects, each with its branch and how it stands. A right click renames one, keeps it at the top, puts it into a group, stops its work or archives it, and so does the cross that stands at its end under the pointer."""
own = state("listed", order=[], shut=[])
told = types.SimpleNamespace(runs=None, at=0.0, chosen={}, away=set())  # away: what he archived here and the list does not say yet
HUES = "you", "accent", "keyword", "good", "rose", "number"
STATES = {"asks": ("asks you", "warn"), "works": ("working", "dim"), "silent": ("not answering", "warn"), "halted": ("stopped", "warn"), "paused": ("paused", "warn")}

def heard(line):
  if line is None:
    if told.runs.why: notice(f"What you chose for your sessions does not show: {told.runs.why}", "bad")
    told.runs = None; return
  told.chosen = line["chosen"]
  if line.get("why"): told.away.clear(); notice(line["why"], "bad")
@on("woken")
def _(*_): told.runs, told.at = None, 0.0  # a program of the window before this one tells this one nothing

def tell(**what):
  if not told.runs: told.runs = Program("chosen.py", heard, me.session)
  told.runs.say(**what)

def ago(at):
  s = max(0, me.now - at)
  return "now" if s < 60 else f"{s // 60:.0f}m" if s < 3600 else f"{s // 3600:.0f}h" if s < 86400 else f"{s // 86400:.0f}d"

def grouped():
  """The sessions that he keeps, as (project or group, rows): that of this session first, then those that he keeps at the top. Each keeps its place, so nothing moves under the pointer."""
  rows = show("siblings")
  if me.now - told.at >= 10: told.at = me.now; tell()  # another window of his can have chosen meanwhile
  told.away -= {one["id"] for one in rows if one["archived"]}
  pinned = told.chosen.get("pinned", [])
  rows = [one for one in rows if one["id"] == me.session or not one["archived"] and one["id"] not in told.away or one.get("state") == "asks"]
  if new := [one["id"] for one in sorted(rows, key=lambda one: -(one.get("at") or 0)) if one["id"] not in own.order]: own.order = [*new, *own.order]
  place = {id: (id != me.session, id not in pinned, n) for n, id in enumerate(own.order)}
  got = {}
  for one in sorted(rows, key=lambda one: place[one["id"]]):
    got.setdefault(told.chosen.get("groups", {}).get(one["id"]) or one["project"] or "No folder", []).append(one)
  return [*got.items()]

def titled(whose): return whose.rsplit("/", 1)[-1] if whose[:1] == "/" else whose  # a project is its whole path, since two can have one name

def branch(one, room):
  said = one["branch"] or ""
  return (f"  {short(said, room)}", "faint") if said and room >= 4 else ("", "")

picked = types.SimpleNamespace(ids=None)  # those that he chooses for one act, while he does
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
  if picked.ids is not None: lead = ("◉ ", "accent") if id in picked.ids else ("○ ", "dim")
  elif one["news"] in ("done", "halted"): lead = "● ", ""
  right = [("  " + " " * (len(word) - 1), ""), ("×", "", f"archive {id}")] if picked.ids is None and pointed() == id else (f"  {word}", look_)
  return box(text((name, "dim" if quiet else ""), branch(one, wide - len(name) - len(word) - 8), lead=lead, right=right, cut=True), edge="none", pad=2, on=f"switch {id}" if picked.ids is None else f"joins {id}")

def sign(title): return "▪ ", HUES[sum(n * ord(c) for n, c in enumerate(title, 1)) % len(HUES)]
def header(whose, rows):
  shut, title = whose in own.shut, titled(whose)
  return box(text((title, "dim"), lead=sign(title), right=(f"  {len(rows)} ▸", "faint") if shut else None, cut=True), edge="none", pad=2, on=f"project {whose}")

@wrap("near")
def _(below, wide, most):
  if not any(one["id"] == me.session for one in show("siblings") or []): return below
  (whose, (mine, *beside)), *others = grouped()
  alone, inner = (title := titled(whose)) == mine["called"], ("  ", "")
  parts = [[] if whose in own.shut else [listed(one, wide, inner) for one in beside]]
  for name, those in others:
    if len(those) == 1 and those[0]["called"] == titled(name): parts.append([listed(those[0], wide, sign(titled(name)))])
    else: parts.append([header(name, those), *([] if name in own.shut else [listed(one, wide, inner) for one in those])])
  gaps = [len(a) > 1 or len(b) > 1 for a, b in zip([[0, 0], *parts[1:]], parts[1:])]  # those of one row each stand together
  most -= picked.ids is not None
  airy = sum(map(len, parts)) + sum(gaps) <= most
  rows = [*parts[0], *(row for gap, part in zip(gaps, parts[1:]) for row in ([text(rest=(" ", ""))] * (airy and gap) + part))]
  if len(rows) > most: rows = [*rows[:most - 1], box(text(("find another", "faint"), lead="  ", cut=True), edge="none", pad=2, on="siblings all")]
  if picked.ids is not None:
    acts = [(f"  {act}", "accent" if picked.ids else "faint", *[f"several {act}"] * bool(picked.ids)) for act in ("pause", "stop", "archive")]
    rows = [*rows, box(text((f"{len(picked.ids)} chosen", ""), *acts, ("  cancel", "dim", "several"), lead="  ", cut=True), edge="none", pad=2, fill="fill", on="tell several")]
  return [] if alone else [header(whose, beside)], [sign(title) if alone else inner, (mine["called"], "bold"), branch(mine, 14)], rows

@click("project")
def _(whose): own.shut = [one for one in own.shut if one != whose] if whose in own.shut else [*own.shut, whose]
@tip("project")
def _(whose): return [("click to show its sessions" if whose in own.shut else "click to fold its sessions", "faint")]

def called(id): return next((one["called"] for one in show("siblings") or [] if one["id"] == id), "it")
def does(act, ids):
  for id in ids: tell(act=act, id=id)
  if act != "archive": return
  told.away.update(ids)
  notice(f"{called(ids[0])} is archived. /sessions still finds it" if len(ids) == 1 else f"{len(ids)} sessions are archived. /sessions still finds them")
@click("archive")
def _(id): does("archive", [id])

@click("joins")
def _(id): picked.ids ^= {id}
@tip("joins")
def _(id): return [("click to choose it for one act on several", "faint")]
@click("several")
def _(act):
  if act: does(act, [*picked.ids])
  picked.ids = None
@tip("several")
def _(act): return [({"pause": "each holds its work until you let it go on", "stop": "what each does now ends", "archive": "each leaves this list, and its work goes on"}.get(act, "chooses none"), "faint")]
@key("esc")
def _():
  if picked.ids is None: return False
  picked.ids = None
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
    ["put it into a group", lambda: pressed(f"groups {id}")], ["choose several", lambda: setattr(picked, "ids", {id})], ["let it go on", lambda: does("resume", [id])] if one.get("state") == "paused" else ["pause it", lambda: does("pause", [id])],
    *[["stop its work", lambda: does("stop", [id])]] * (one.get("state") == "works"), ["archive it", lambda: does("archive", [id])]]
