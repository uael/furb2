"""projects in the window: the other sessions of this machine stand in what ctrl+p finds, behind /sessions, on the first screen, and in one row above the input when one of them asks him or ends its work. The side lists the sessions of this machine under their projects, each with its branch and how it stands, and the agents of this one, some in groups that he names. A right click renames a session or an agent, keeps it at the top, puts it into a group, pauses it or stops its work, and the signs that come under the pointer rename and archive it. The sessions of the machines that he names stand there too, and his repositories on GitHub in the list of projects."""
own = state("listed", order=[], shut=[], came=0.0, chose={})  # chose: what of his choices arranges the side, as it was read last, so the first rows stand as he left them
told = types.SimpleNamespace(on="", runs=None, at=0.0, chosen={}, away={}, sent={}, deep="", seen="", opens=0.0, keyed=0.0, to="", took=False, looked=("", 0.0), placed=[])  # away and sent: what he archived or did here and the list does not say yet, with the time. deep: how far the agents are set in. opens, keyed and to: when a new session began to open, his last key since, and its id
draft, spare = state("draft"), state("spare", id="", carries=False)  # spare: the new session that he began from here, where he goes on while nobody said a word in it, and whether his draft goes along
HUES = "you", "accent", "keyword", "good", "rose", "number"

# The other sessions, as furb tells them.

siblings = types.SimpleNamespace(rows=None, wrong=[], said={}, at=0.0, runs=None)
HOW = {"asks": ("asks", "asks you", "warn"), "works": ("", "working", "dim"), "silent": ("", "not answering", "warn"), "halted": ("stuck", "cannot go on", "bad"), "paused": ("paused", "paused", "warn"), "rests": ("", "idle", ""), "ended": ("", "closed", "")}  # the signs and inks of an agent that stands so

def of_agent(id): return "/" in id.partition(" ")[0]  # it names an agent beside the first one of its session. The id of one on another machine has a folder behind its blank
def at_it(one): return sum(t.get("state") == "works" for t in one.get("talks") or []) * (not of_agent(one["id"]))  # how many of its agents work

def has_row(one): return not of_agent(one["id"]) or one.get("state") == "asks" or one["id"] in {*chose("pinned", []), *kept_so().get("groups", {})}  # an agent of another session while it asks him or where he put it: 37 of one project left no room for the rest

def talks_of(one):
  """The rows of a session: itself, then each other agent with which a person talks in it, as session/agent. Those of this session stand below it as its agents."""
  first, *more = one.get("talks") or [one]
  if one["id"] == me.session or not more or "machine" in one: return [one]
  asks_ = {t["name"]: [a for a in one["asks"] if a[0] == t["name"]] for t in more}
  own_ = [a for a in one["asks"] if a[0] not in asks_]
  does_ = lambda t: t["does"] and [t["name"], *t["does"]]
  return [{**one, **first, "name": one["name"], "does": does_(first), "asks": own_, "state": "asks" if own_ else "works" if first["state"] in ("rests", "ended") and at_it(one) else first["state"], "own": first["state"]},
    *({**one, **t, "id": f"{one['id']}/{t['name']}", "named": "person", "does": does_(t), "asks": asks_[t["name"]], "size": None} for t in more)]

def told_sessions(line):
  """furb tells what stands here, and watch.py in far and lost what stands on other machines. None ends what furb tells."""
  if line is None:
    if why := siblings.runs and siblings.runs.why: siblings.wrong = [["The sessions could not be listed", why]]
    siblings.runs, siblings.rows = None, siblings.rows or []
  elif "sessions" in siblings.said.__ior__(line):
    siblings.rows, siblings.wrong = ([*siblings.said.get(here, []), *siblings.said.get(there, [])] for here, there in (("sessions", "far"), ("wrong", "lost")))
    siblings.rows = [row_ for one in siblings.rows for row_ in talks_of(one)]
    for one in siblings.rows: one["project"] = None if homeless(one["folder"], one["id"].split()[0].partition("/")[0]) else one["project"]
    tells_news()

news = types.SimpleNamespace(was={}, began={}, rows={}, first=True)

def tells_news():
  """What opened or ended elsewhere since the last line. What stood there when this window began is no news. How long it worked is told by its own times, since looks at it come late on a busy machine. One that does not answer for a moment, as on a busy machine, still is what it was."""
  for one in siblings.rows:
    id, state_, asks_ = one["id"], one.get("state"), {(a, b): said for a, b, said in one.get("asks") or []}
    if id == me.session or not one.get("name") or state_ == "silent": continue
    before, had = news.was.get(id, (None, ()))
    news.was[id] = state_, tuple(asks_)
    if state_ == "works" and before != "works": news.began[id] = one.get("at") or me.now
    if state_ == "works" or news.rows.get(id, ("",))[0] == "asks" and not asks_: news.rows.pop(id, None)
    if news.first: continue
    if fresh := [k for k in asks_ if k not in had]: news.rows[id] = "asks", asks_[fresh[-1]], me.now
    elif before == "works" and state_ in ("rests", "ended", "halted") and (one.get("at") or me.now) - news.began[id] >= 10: news.rows[id] = "halted" if state_ == "halted" else "done", one.get("why") or "", me.now  # less is a look at the clock, and no work of his
  news.first = False

def newest():
  """The news that still counts: a question while it is open, where no side shows it, and all else for 30 seconds."""
  return sorted(((kind == "asks", at, id, kind, said) for id, (kind, said, at) in news.rows.items() if me.now - at < 30 or kind == "asks" and not me.beside), reverse=True)

@wrap("notices")
def _(below):
  if not (those := newest()): return below
  _, at, id, kind, said = those[0]
  name = next((headed(one) for one in siblings.rows if one["id"] == id), "")
  if me.now - at < 30: again(30 - (me.now - at))
  sign_, word_, look_ = HOW.get(kind, ("new", "is done", ""))
  row_ = text((short(name, 30), "bold"), (f" {word_}" + "  " * bool(said), "dim"), " ".join(said.split()), lead=icon(sign_, look_), right=["  ", *[(f"and {len(those) - 1} more  ", "faint", "siblings")] * (len(those) > 1), ("go there", "accent"), *[(" f8", "faint")] * ("f8" in sorts("over")), "  ", ("hide", "faint", f"unsaid {id}")], cut=True, on=f"switch {id}")
  return column(below, row_) if below else row_
@click("unsaid")
def _(id): news.rows.pop(id, None)
@tip("unsaid")
def _(id): return [("click to hide this row", "faint")]

def asks_near(): siblings.at, siblings.runs = me.now, Program("", told_sessions)
@widget("sessions late")
def comes_late():
  """Whether the sessions are not told yet, for a second at most: an enter meant for one of them would do what stands first without them."""
  return bool(siblings.runs) and siblings.rows is None and me.now - siblings.at < 1

@on("line")
def _(*_):
  """They are asked for as the window begins, so that they stand in the list at its first letter."""
  if siblings.rows is None and not siblings.runs and me.linked and getattr(me, "session", None) and not me.far: asks_near()

def rows_of():
  """The rows of all sessions. A talk beside others in its session is archived here alone, as an agent is."""
  aside = kept_so().get("aside", [])
  return [{**one, "archived": True} if one["id"] in aside else one for one in siblings.rows]

def nearby(every=5):
  """The other sessions, as furb told them: who asks him, then who works, then the latest, without those where nobody spoke. None at first."""
  if getattr(me, "session", None) is None or me.far: return []
  if not siblings.runs and me.now - siblings.at >= every: asks_near()
  again(every)
  rank = {"asks": 0, "works": 1}
  return siblings.rows and sorted((one for one in rows_of() if one["id"] != me.session and one["name"]), key=lambda one: (of_agent(one["id"]) and one.get("state") != "asks", rank.get(one.get("state"), 2), -(one.get("at") or 0)))  # a session goes before its agents

def headed(one):
  """What a session is called. One with no name of its own has the last part of its folder, or its first words."""
  name = " ".join(one["name"].split()) if one["project"] or one["named"] != "folder" else short(one["first"], 40)
  return (name.rstrip("/").rsplit("/", 1)[-1] or name if name[:1] in "~/" else name) + (f" on {one['machine']}" if "machine" in one else "")
@widget("session name")
def _(id="", others=False):
  """What the page calls a session: this one, or that of an id. With others only when he has another one, for then the input says where his words go."""
  one = next((one for one in siblings.rows or [] if one["id"] == (id or getattr(me, "session", None)) and one["name"]), None)
  return headed(one) if one and (not others or not one.get("archived") and sum(bool(each["name"]) and not each.get("archived") for each in siblings.rows) > 1) else ""
def how(one):
  """The state of a session in a word or two behind its sign, how long ago something happened there, and the ink of that word."""
  sign_, word_, look_ = ("", "folder gone", "") if one.get("gone") else HOW.get(one.get("state"), ("", "", ""))
  return (icon(sign_)[0] if sign_ else "") + word_, ago(one["at"]) if one.get("at") else "", look_

@wrap("deeds")
def _(below):
  made = [deed(headed(one), lambda id=one["id"]: goes_to(id), about="   ".join(["Session in " + "/".join(one["folder"].split("/")[-2:]) if one["project"] else "Session with no folder", *["".join(s for s, *_ in inline(said)) for _, _, said in (one.get("asks") or [])[:1]], *[said for said in (one.get("branch"), one.get("why")) if said]]), group="Sessions", rare=n >= 5, tells=how(one), thing=f"switch {one['id']}") for n, one in enumerate(nearby() or [])]
  made += [deed(id, lambda why=why: notice(why, "bad"), about=why, group="Sessions", rare=len(siblings.rows or []) > 0, tells=((*how_, "not readable")[0], seconds(max(0, me.now - how_[1])) if any(how_[1:]) else "")) for id, why, *how_ in siblings.wrong]
  at = next((n for n, one in enumerate(below) if one.group == "More"), len(below))
  return [*below[:at], *made, *below[at:]]

@command
def sessions():
  """Go on in another session of this machine, in this window"""
  show("lists", "Sessions", "Search sessions")

@widget("siblings")
def told_():
  """The sessions of this machine for a kit, each with what it is called, what came there in this window, and its place in the row that tells it. None until they are known."""
  order = [id for _, _, id, *_ in newest()]
  return nearby(10) and [{**one, "told": order.index(one["id"]) if one["id"] in order else len(order), "called": headed(one), "stands": HOW.get(one.get("state"), ("", "", "")), "news": news.rows.get(one["id"], ("",))[0]} for one in rows_of() if one["name"]]

@click("siblings")
def _(_): sessions()
@tip("siblings")
def _(_): return [("click to find one of them", "faint")]

@click("switch")
def goes_to(id, back=False):
  news.rows.pop(id, None)
  one = next((one for one in siblings.rows or [] if one["id"] == id), None)
  if one and one.get("gone"): return notice(f"{headed(one)} cannot open: its folder is gone from {homed(one['folder'])}, also when another project stands there. Where it is now, furb move {id.partition('/')[0]} goes on with it", "bad")
  at, _, agent = id.partition("/") if " " not in id else (id, "", "")  # a talk beside others in its session
  if id in kept_so().get("aside", []): tell(act="beside", id=id)
  if not back: tell(act="came", id=at.split()[-1], name=left_here())
  notice(f"Opening {headed(one) if one else 'the session'}")  # this page stands until the other window has its own
  do("session", *([at, agent] if agent else [id]))
@tip("switch")
def _(id): return [(one["folder"], "") for one in siblings.rows or [] if one["id"] == id]

# The way back to the session before.

def came_from():
  """The session from which he came to this one, once no other view of this one lies behind him."""
  id, _ = told.chosen.get("came", {}).get(me.session, ("", 0.0))
  return None if trail.was else next((one for one in show("siblings") or [] if one["id"] == id and not one.get("gone")), None)
def goes_back():
  if dialogs or now.seek is not None or not (one := came_from()): return False
  goes_to(one["id"], back=True)
key("back", over=True)(goes_back)
key("alt+left", over=True)(lambda: False if draft.text else goes_back())  # in a draft it goes by a word
@wrap("deeds")
def _(below): return [*below, *[deed(f"Go back to {one['called']}", lambda: goes_to(one["id"], back=True), about="The session from which you came", key="alt+left", group="Here") for one in [came_from()] if one]]
@wrap("offers")
def _(those): return [*[("alt+left", f"back to {short(one['called'], 16)}", "alt+left") for one in [came_from()] if one and not draft.text and not blank()], *(those or [])]  # at rest the foot shows only what stands before the palette

# What he chose for them.

def heard(line):
  if line is None:
    told.opens = 0.0
    if told.runs.why: notice(f"What you chose for your sessions does not show: {told.runs.why}", "bad")
    told.runs = None; return
  told.chosen = line["chosen"]
  own.chose = {what: told.chosen[what] for what in ("pinned", "groups", "grouped", "aside") if what in told.chosen}
  if (at := told.chosen.get("came", {}).get(me.session, ("", 0.0))[1]) != own.came: own.came, trail.was, trail.next = at, [], []  # he came again, so the views of before lie behind him no more
  self_ = me.folder if me.far else me.session  # a window on another machine knows no id of there
  if (text_ := told.chosen.get("carried", {}).get(self_)) and not told.took: told.took = True; draft.text = text_ + draft.text; draft.caret += len(text_); tell(act="carry", id=self_)
  if line.get("begun"): told.to = line["begun"]
  if told.to: goes_on()
  elif told.opens and line.get("why"): told.opens = 0.0
  if line.get("gone"): notice(f"{line['gone']} is in the trash")
  if line.get("why"): told.away.clear(); told.sent.clear(); notice(line["why"], "bad")

def tell(**what):
  if not told.runs: told.runs = Program("chosen.py", heard, me.session)
  told.runs.say(**what)

def kept_so(): return told.chosen or own.chose  # what he chose, and until chosen.py has read it what the last window here knew of it

def chose(what, none):
  """What he chose. Another window of his can have chosen meanwhile, so it is asked for again each ten seconds."""
  if me.now - told.at >= 10: told.at = me.now; tell()
  return kept_so().get(what, none)

@on("drawn", "focused")
def _(*_):
  """While he looks at this session its time is kept, so the others can say what came there since."""
  if me.focused and (told.looked[0] != me.session or me.now - told.looked[1] >= 10): told.looked = me.session, me.now; tell(act="seen", id=me.session)

def unread(one):
  """Whether an agent in a session at rest said something to people since he last looked at it. One that he never saw in a window counts as read."""
  seen = told.chosen.get("seen", {}).get(one["id"])
  return bool(seen) and one["id"] != me.session and (one.get("own") or one.get("state")) in ("rests", "halted", "ended") and (one.get("said") or 0) - seen > 12  # his look is kept each 10 s, so what was said just after it he saw too

def is_new(one): return one["news"] in ("done", "halted") or unread(one)

def ago(at):
  s = max(0, me.now - at)
  return "now" if s < 60 else f"{s // 60:.0f}m" if s < 3600 else f"{s // 3600:.0f}h" if s < 86400 else f"{s // 86400:.0f}d"

def whose_(one): return kept_so().get("groups", {}).get(one["id"]) or one.get("machine") or one["project"] or "No folder"  # the group, the other machine or the project below whose name it stands
def plainly(one): return one["called"].removesuffix(f" on {one['machine']}") if "machine" in one and whose_(one) == one["machine"] else one["called"]  # below the name of its machine a row leaves that out

def order_():
  """The places of the sessions, one order for all his windows, so that none moves as he goes from one to the next. What is new here stands before what the others know."""
  had = told.chosen.get("order") or []
  return [*(id for id in own.order if id not in had), *had] if had else own.order

def grouped():
  """The sessions that he keeps, as (project or group, rows): those that he keeps at the top first. Each keeps its place, so nothing moves under the pointer."""
  rows = show("siblings")
  away_ = {one["id"] for one in rows if one["archived"]}
  told.away = {id: at for id, at in told.away.items() if id not in away_ and me.now - at < 30}  # one that a word brought back before the list was read never says that it was away
  pinned = chose("pinned", [])
  rows = [one for one in rows if one["id"] == me.session or one.get("state") == "asks" or not one["archived"] and one["id"] not in told.away and has_row(one)]
  if new := [one["id"] for one in sorted(rows, key=lambda one: -(one.get("at") or 0)) if one["id"] not in order_()]: own.order = [*new, *order_()]
  if told.runs and told.chosen and (late := [id for id in own.order if id not in {*told.chosen.get("order", [])}]) != told.placed: told.placed = late; late and tell(act="order", name=late)  # also those that got their place before his choices were read, or the next window gives them another one
  place = {id: (id not in pinned, n) for n, id in enumerate(order_())}
  got = {}
  for one in sorted(rows, key=lambda one: place[one["id"]]):
    got.setdefault(whose_(one), []).append(one)
  return [*got.items()]

HOLDS = {"pausing": lambda now_: now_ != "paused", "stopping": lambda now_: now_ == "works", "resuming": lambda now_: now_ == "paused"}
def state_of(one):
  """How a session stands, in a word with its ink and its sign. What he did to it shows at once, also while the session still opens, until the list says so too."""
  word, at = told.sent.get(one["id"], ("", 0))
  if word and me.now - at < 30 and HOLDS[word](one.get("state")): return word, "dim", ""
  told.sent.pop(one["id"], None)
  if one.get("gone"): return "folder gone", "dim", ""
  sign_, word, look_ = one["stands"]
  if one.get("state") == "works" and at_it(one) > 1: word = f"{at_it(one)} working"
  return (word, look_, sign_) if look_ else (ago(one["at"]) if one.get("at") else "", "faint", "")

def folded(whose): return (whose in own.shut) != (whose == id_of(""))  # what he archived is folded until he opens it
def unfolded(whose, rows, asks): return [one for one in rows if not folded(whose) or asks(one)]  # who asks him shows in a folded one too

def titled(whose): return whose.rsplit("/", 1)[-1] if whose[:1] == "/" else whose  # a project is its whole path, since two can have one name

def branch(one, room, whose=""):
  """What goes with its name: its project when it stands there alone, else its branch."""
  said = whose if whose not in ("", one["called"]) else titled(one["project"] or "") if "machine" in one else one["branch"] or ""  # below a machine its project tells more
  return (f"  {short(said, room)}", "faint") if said and room >= 4 else ("", "")

picked = types.SimpleNamespace(ids=None, of="")  # those that he chooses for one act, while he does, and whether they are sessions or agents
def picks(of): return picked.ids is not None and picked.of == of
def ring(id): return icon("picked" if id in picked.ids else "unpicked")
crossed = types.SimpleNamespace(id="", left=0.0)
def pointed():
  """The session or the agent under the pointer. On the way from its name to its cross the pointer rests nowhere for a moment, and the cross stays for that."""
  word, _, id = me.rests.partition(" ")
  if word in ("switch", "archive", "names", "agent", "how"): crossed.id, crossed.left = id_of(id) if word in ("agent", "how") else id, 0.0
  elif crossed.id:
    crossed.left = crossed.left or me.now
    if me.now - crossed.left >= 0.5: crossed.id = ""
    else: again(0.5 - me.now + crossed.left)
  return crossed.id

def signs(id, room):
  """What stands at the end of a row while he points at it: a sign for a new name and one that archives it, in the cells that were free or held its time."""
  return [(" " * max(2, room - 3), ""), ("¶", "", f"names {id}"), (*icon(" close", ""), f"archive {id}")]

def kept_sign(id): return icon(" rises", "faint") if id in kept_so().get("pinned", []) else ("", "")

def listed(one, wide, lead, whose=""):
  """A session: its name, its branch, and how it stands or how long it has been quiet. The cross takes the place of that while the pointer is there."""
  id, (word, look_, sign_), far = one["id"], state_of(one), "machine" in one
  picking = picks("switch") and not far  # what is done to several of them, such as a pause, goes to no other machine
  new_ = is_new(one)
  quiet = one.get("state") not in ("asks", "works", "halted") and not new_
  name = short(plainly(one), wide - len(word) - 6)
  if picking: lead = ring(id)
  elif sign_: lead = icon(sign_, look_)  # in front, as an agent has it, so the ink is not all that tells who asks from who cannot go on
  elif new_: lead = icon("new")
  right = signs(id, len(word) + 2) if not picking and pointed() == id else (f"  {word:>3}", look_)
  return box(text((name, "dim" if quiet else ""), kept_sign(id), branch(one, wide - len(name) - max(3, len(word)) - 10, whose), lead=lead, right=right, cut=True), edge="none", pad=2, on=f"{'joins' if picking else 'tell switch' if picks('switch') else 'switch'} {id}")

logos = state("marks", got={}, at=0.0, cell=None)  # [number, PNG] for dark and for light paper by the path of a project, "" for one that has none, and the cell for which they are made. It outlives the window, so a logo stands from the first frame on
@on("drawn")
def _(*_):
  """The logos are sought where the session runs, once the page stands: for a project that is new here, and all of them again after a day, or in cells of another size."""
  those = sorted({one["project"] for one in show("siblings") or [] if (one["project"] or "")[:1] == "/"})
  if not me.cell or not those or me.may != "command" or me.now - logos.at < 86400 and [*me.cell] == logos.cell and all(one in logos.got for one in those): return
  if (got := look(kit="projects", said={"marks": those, "cell": [*me.cell]})) is not None: logos.at, logos.cell, logos.got = me.now - 85800 * ("why" in got), [*me.cell], {**dict.fromkeys(those, ""), **got.get("marks", {})}

def sign(title, lifted=False):
  """What stands before the name of a project: its logo for this paper where the terminal draws it, else a mark in a color of its own, as on a page behind a sheet, since no image gets darker. lifted: it stands on the sheet itself."""
  shot = next((one for path, one in logos.got.items() if one and titled(path) == title), None) if me.cell and (lifted or not over_page()) else None
  if not shot: return "▪ ", HUES[sum(n * ord(c) for n, c in enumerate(title, 1)) % len(HUES)]
  name, png = shot[int(me.paper[3:5], 16) > 118]  # its green says most of how bright a paper is, and from there on theme() has dark inks
  number = int(name, 16) or 1
  if number not in painted: do("act", {"image": [number, 2, 1, png]})
  painted[number] = me.now
  return seats(2, 1)[0], f"#{number:06x} aside"
def header(whose, rows):
  """The name of a project opens it, and its sign folds what stands in it, as the arrow says that comes there under the pointer. The name of a group folds too."""
  shut, title, folds, opens = whose in own.shut, titled(whose), f"heading {whose}", f"project {whose}"
  lead = icon("folded" if shut else "open", "") if me.rests in (folds, opens) else sign(title, not me.beside)
  return box(text((title, "dim"), lead=(*lead, folds), right=[(f"  {len(rows)}", "faint", folds), (*icon(" folded"), folds)] if shut else None, cut=True), edge="none", pad=2, on=opens if placed(whose) else folds)

@widget("near")
def _(wide, most):
  """What the side draws for the sessions, in so many rows: the rows above this one, the pieces of its name behind what sets it in, and the rows of the others. None gives the agents alone."""
  told.deep = "  " * any(one["id"] == me.session for one in show("siblings") or [])
  if not told.deep: return None
  inner, here, parts = ("  ", ""), None, []
  for whose, those in grouped():
    must = lambda one: one.get("state") == "asks" or one["id"] == me.session
    alone = len(those) == 1 and not folded(whose) and (whose[:1] == "/" or those[0]["called"] == whose)  # one row, its project behind its name. A group that he named keeps its heading
    lead, of = (sign(titled(whose), not me.beside), titled(whose)) if alone else (inner, "")
    if any(one["id"] == me.session for one in those): here = lead, next(one for one in those if one["id"] == me.session), of
    rows = [(None if one["id"] == me.session else listed(one, wide, lead, of), must(one)) for one in (those if alone else unfolded(whose, those, must))]
    parts.append(rows if alone else [(header(whose, those), any(map(must, those))), *rows])
  gaps = [False, *(len(a) > 1 or len(b) > 1 for a, b in zip(parts, parts[1:]))]  # those of one row each stand together
  most += 2 - 2 * picks("switch")  # the row of this session and its heading come on top
  airy = sum(map(len, parts)) + sum(gaps) <= most
  rows = [row for gap, part in zip(gaps, parts) for row in ([(text(rest=(" ", "")), False)] * (airy and gap) + part)]
  cut = [n for n, (_, must) in enumerate(rows) if not must][-(len(rows) - most + 1):] if len(rows) > most else []  # who asks him keeps his row, and so does this session, each with the heading above it
  rows = [row_ for n, (row_, _) in enumerate(rows) if n not in cut]
  at, (lead, mine) = rows.index(None), here[:2]
  others = [*rows[at + 1:], *[box(text(("find another", "faint"), lead="  ", cut=True), edge="none", pad=2, on="siblings all")] * bool(cut), *(several("archive") if picks("switch") else [])]
  return rows[:at], [lead, (mine["called"], "bold"), kept_sign(me.session), branch(mine, 14, here[2])], others

def here_(id): return id.startswith(f"{me.session}/")  # an agent of this session, and no talk of another one
def held(id):
  """Whether a session or an agent is paused, so that the act on it is to let it go on."""
  if here_(id): return any(how["state"] == "paused" for how, _ in states(id.partition("/")[2]))
  return any(state_of(one)[0] in ("paused", "pausing") for one in show("siblings") or [] if one["id"] == id)

def several(*last):
  """The two rows below what he chooses from: how many, with all or none of them, and what one press does to those."""
  acts = [(f"{'  ' * (n > 0)}{'go on' if act == 'resume' else act}", "accent" if picked.ids else "faint", *[f"several {act}"] * bool(picked.ids)) for n, act in enumerate(("resume" if picked.ids and all(map(held, picked.ids)) else "pause", "stop", *last))]
  return [box(text(*said, lead="  ", cut=True), edge="none", pad=2, fill="fill", on="tell several") for said in ([(f"{len(picked.ids)} chosen", ""), ("  all", "accent", "several all"), ("  cancel", "dim", "several")], acts)]

# The same sign before the name of a project wherever he reads it, and the list of all sessions under these names.

def signed(one, lifted=False): return sign(titled(whose_(one)), lifted)
def at_work(one):
  """The one thing that he wants to know of a session, in plain words: what it asks him, what it does and with how many, or at rest what it was for."""
  (_, kind_, said), asks, first_ = one.get("does") or ("", "", ""), one.get("asks") or [], (one["first"] or "").strip()
  if asks: return "".join(s for s, *_ in inline(asks[0][2].strip().split("\n")[0]))
  if one.get("gone"): return "folder gone"
  if one.get("state") == "silent": return "not answering now"
  if one["stands"][0]: return one["stands"][1] + f": {one['why']}" * bool(one.get("why") and one["stands"][1] != "paused")
  many = at_it(one)
  if not kind_ and one.get("state") == "works": return f"{many} agents working" if many > 1 else "1 agent working" if many and one.get("own") != "works" else "at work"
  if not kind_: return "" if first_[:1] in "~/" or first_ == one["called"] else first_.split("\n")[0]
  return {"reply": "thinking", "bash": "running a command", "read": "reading files", "write": "changing files", "ask": "waiting for " + said.lstrip("@").split(" ")[0]}.get(kind_, f"at work on {kind_}") + f", {many} agents working" * (many > 1)

@wrap("deeds")
def _(below):
  rows = {f"switch {one['id']}": one for one in show("siblings") or []}
  p = listing("Sessions")
  mine = [a for a in below if a.thing in rows]
  for a in mine:
    one = rows[a.thing]
    a.sign = signed(one, True)
    if not p: continue
    new_, state_, whose = unread(one) and (not one["stands"][0] or one.get("state") == "silent") and not one["archived"], one.get("state"), titled(whose_(one))
    sign_ = one["stands"]
    if not p.value.strip() and not one["archived"]: a.name = plainly(one)
    a.beside = whose if whose != a.name and not a.name.endswith(f" on {whose}") else ""
    a.sign = icon("new", "accent") if new_ else icon(sign_[0], sign_[2]) if sign_[0] and state_ != "silent" else ("  ", "")
    a.about = "new answer" if new_ and not one.get("does") else at_work(one)
    a.tells = "", (ago(one["at"]) if one.get("at") else ""), "accent" if new_ else a.tells[2] if state_ in ("asks", "halted") else ""
    p.heads = getattr(p, "heads", None) or {}  # a row keeps its place while he looks
    if not p.value.strip(): a.under = "Archived" if one["archived"] else p.heads.setdefault(a.thing, "Waits for you" if new_ or one.get("asks") or state_ in ("asks", "halted") else "Working" if state_ == "works" else "Idle")
  if not p or p.value.strip(): return below
  by = getattr(p, "by", "state")
  def turns(): p.by, p.kept, p.saw, p.pick = {"state": "time", "time": "name", "name": "state"}[by], None, None, 0
  place = {id: n for n, id in enumerate(order_())}  # those at work keep their place while they work
  rank = lambda a, one: (bool(one["archived"]), {"asks": 0, "works": 1}.get(one.get("state"), 2), place.get(one["id"], -1) if one.get("state") == "works" else -(one.get("at") or 0))
  mine.sort(key=lambda a: (["Waits for you", "Working", "Idle", "Archived"].index(a.under), rank(a, rows[a.thing])))
  mine = [a for a in mine if a.under == "Waits for you" or not of_agent(rows[a.thing]["id"])]  # the other agents of a session are found by a word
  mine, aside = [a for a in mine if a.under != "Archived"], [a for a in mine if a.under == "Archived"]
  if by != "state": mine.sort(key=lambda a: a.name.lower() if by == "name" else -(rows[a.thing].get("at") or 0))
  for a in mine: a.under, a.also, a.says = {"time": "Latest first", "name": "By name"}.get(by, a.under), turns, ("open", {"state": "sort by time", "time": "sort by name", "name": "sort by state"}[by])
  if aside and not getattr(p, "aside", False):  # one row until he opens it
    more = deed(f"{len(aside)} archived", lambda: setattr(p, "aside", True), group="Sessions", stays=True, says=("show", ""), tells=("", "", ""), thing="archived")
    more.under, aside = mine[-1].under if mine else "Archived", [more]
  return [*mine, *aside, *(a for a in below if a.thing not in rows)]

@wrap("welcome")
def _(below):
  """The sessions that he most likely wants, below the first words: those of this project as many as have room, else three of all, and in each who asks him, then who works, then the latest. Their place stands before they are known, so nothing moves."""
  rows = show("siblings")
  if not rows: return column(below, *[""] * 5) if rows is None else below
  those = sorted((one for one in rows if one["id"] != me.session and has_row(one)), key=lambda one: ({"asks": 0, "works": 1}.get(one.get("state"), 2), -(one.get("at") or 0)))
  def drawn(one):
    word, look_, sign_ = state_of(one)
    if look_ == "faint" and unread(one): word, look_ = "unread", ""
    said = [*([icon(sign_, look_)] if sign_ else []), (f"{word}  ", look_), *[(f"{ago(one.get('at') or 0)}  ", "faint")] * (look_ != "faint" and bool(one.get("at")))]
    return row(text(signed(one), w=2), text(one["called"], cut=True, grow=True), text(*said, w=sum(len(words) for words, _ in said)), text(" ", w=2), on=f"switch {one['id']}")
  asks, whose = sum(one.get("state") == "asks" for one in those), raw_().get("project")
  near_ = [one for one in those if whose and one["project"] == whose and "machine" not in one and (not one["archived"] or one.get("state") == "asks")]
  those = near_[:(most := max(3, min(8, me.height - 40)))] + [one for one in those if one not in near_][:max(0, 3 - len(near_))]
  return column(below, "", *[text((f"{asks} sessions ask you", "warn"), lead="  ", on="siblings all"), ""] * (asks > 3), text(("Or go on with", "dim"), lead="  "), *map(drawn, those), *[text((f"{len(near_) - most} more", "faint"), lead="  ", on="siblings all")] * (len(near_) > most))

@wrap("top")
def _(below):
  one = next((one for one in show("siblings") or [] if one["id"] == me.session), None)
  if not one or not below or below[0] != "t" or titled(whose_(one)) not in [p[0] for p in below[2]]: return below
  n = next(n for n, p in enumerate(below[2]) if p[0] == titled(whose_(one)) or p[-1] == "folder" and p[0])  # before the whole path, which no sign parts
  return ["t", below[1], [*below[2][:n], [*signed(one)], *below[2][n:]]]

# The sessions of his other machines. watch.py asks each one that kits.projects.machines names, or that a program in the folder ways of furb leads to, beside this window.

def setting(key): return next((one["value"] for one in me.config["keys"] if one["key"] == f"kits.projects.{key}"), None)
def listing(title): return next((d for d in reversed(dialogs) if getattr(d, "only", "") == title), None)  # the list of that name, while it is open

abroad = types.SimpleNamespace(names=([], False), ways=[], runs=None, rows=[], lost=[], seeks=None, at=0.0)
ssh = state("afar", hosts=[], been=[], ways=False)  # the machines that his ssh knows by a name, those where he has been, and whether programs can lead to more

def heard_abroad(line, run=None):
  """What watch.py tells, or None at its end. Then none of theirs stands in the list any more."""
  if run is not abroad.runs: return  # the one before, for other names
  if line is None and abroad.runs and abroad.runs.why: notice(f"Your other machines are not in the list: {abroad.runs.why}", "bad")
  if line is None: abroad.runs = None
  abroad.rows, abroad.lost, abroad.ways = (line["sessions"], line["wrong"], line["ways"]) if line else ([], [], [])
  told_sessions({"far": abroad.rows, "lost": abroad.lost})

@on("line")
def _(*_):
  """The names can change while the window is open."""
  if me.linked and not me.far: watches()
def watches():
  names = [*dict.fromkeys([*(setting("machines") or []), *ssh.been])]
  if (names, ssh.ways) == abroad.names: return
  if abroad.runs: abroad.runs.end()
  abroad.names, abroad.runs = (names, ssh.ways), None
  if names or ssh.ways: abroad.runs = run = Program("watch.py", lambda line: heard_abroad(line, run), *names)
  else: heard_abroad(None)

# Before the first words he chooses the machine, as he chooses the project and the model.

def machine_here(): return me.folder.partition(":")[0] if me.far else ""

@on("drawn")
def _(*_):
  """The names that ssh knows are read where he sits, as the window begins and once an hour. A window that reached another machine keeps the name of that one, so its sessions stand in his list from then on."""
  if me.whole and me.linked and not abroad.seeks and me.now - abroad.at >= 3600: seeks_hosts(*[machine_here()] * bool(me.far))
def seeks_hosts(*words): abroad.seeks = Program("hosts.py", heard_hosts, *words)
def heard_hosts(line):
  if line is None: abroad.seeks, abroad.at = None, me.now
  elif (line["hosts"], line["been"], line["ways"]) != (ssh.hosts, ssh.been, ssh.ways):
    ssh.hosts, ssh.been, ssh.ways, me.dirty = line["hosts"], line["been"], line["ways"], True
    if not me.far: watches()

@wrap("deeds")
def _(below):
  if not (p := listing("Machines")): return below
  said, away, named = p.value.strip(), {one[0]: one[1] for one in abroad.lost}, setting("machines") or []
  def one(name, to, about, tells=""): return deed(name, lambda: begins(to) if to else p.end(), about=about, group="Machines", rare=True, tells=(tells, "", "warn" if tells == "away" else ""), says=("stay" if not to else "go back" if to == ":" else "begin there", ""))
  rows = [one("this machine", ":" * bool(me.far), "Where you sit", "" if me.far else "you are here")]
  for machine in dict.fromkeys([*[machine_here()] * bool(me.far), *named, *abroad.ways, *ssh.been, *ssh.hosts]):
    if machine == machine_here(): rows.append(one(machine, "", "No folder" if homeless(me.folder, "") else me.folder.partition(":")[2], "you are here")); continue
    rows.append(one(machine, f"{machine}:", away.get(machine) or "A session with no folder there", "away" if machine in away else ""))
    if machine in ssh.been and machine not in [*named, *abroad.ways]: rows[-1].also, rows[-1].says = lambda machine=machine: seeks_hosts(f"-{machine}"), ("begin there", "leave it out of your list")
    places_ = {}
    for each in abroad.rows:
      if each["machine"] == machine and each["project"] and not each.get("gone"): places_.setdefault(each["project"], []).append(each)
    for project, those in places_.items(): folder = project if project[:1] == "/" else those[0]["folder"]; rows.append(one(f"{project.rstrip('/').rpartition('/')[2]} on {machine}", f"{machine}:{folder}", folder, f"{len(those)} session{'s' * (len(those) != 1)}"))
  if re.fullmatch(r"([^-/~:\s][^/:\s]*):(\S*)", said): rows.insert(0, one(said, said, "Begin there, as furb MACHINE:FOLDER does"))
  return [*(below or []), *rows]

@command
def machines_():
  """Choose another machine, on which a new session begins, or go back to this one"""
  if not abroad.seeks: seeks_hosts()
  show("lists", "Machines", "Search your machines, or type one with its folder, as mini:~/shop")

@wrap("steers")
def _(below, agent, person):
  """Before the first words the row of the input says on which machine they go to work. It stands there with no other one known too, or the row would move under the pointer once they are."""
  if person or not blank() or me.width < 76: return below
  return [*(below or []), ("   ", ""), (machine_here() or "here", "" if me.far else "dim", "machines")]
@click("machines")
def _(_): machines_()
@tip("machines")
def _(_): return [("click to go back, or to another machine" if me.far else "click to begin on another machine", "faint")]

# A new talk is a session of its own, in this project or in another one that he picks.

def blank():  # a model or a kit that he chose first is no word of the talk
  return me.known and all(getattr(one, "plain", False) or getattr(one, "answers", False) for one in items) and view.agent == me.first and not any(p["text"] for p in state("sent").values())
@widget("blank")
def _(): return blank()  # for a kit that offers a choice of its own there
def raw_(): return next((one for one in siblings.rows or [] if one["id"] == me.session), {})  # also one with no word yet, which stands in no list
def mine_(): return next((one for one in show("siblings") or [] if one["id"] == me.session), None)
def loose(): return homeless(me.folder, me.session)  # it works in a place of its own
def called_here(): return "No folder" if loose() else titled(mine_()["project"]) if mine_() and mine_()["project"] else me.folder.rstrip("/").rpartition("/")[2] or "/"

def places():
  """Where a new session can begin, as (name, folder, how many he has there): this project, then the others, the latest first."""
  got = {}
  for one in sorted(show("siblings") or [], key=lambda one: (one["id"] != me.session, -(one.get("at") or 0))):
    if one["project"] and not one.get("gone") and "machine" not in one: got.setdefault(one["project"], []).append(one)
  return [(titled(whose), whose if whose[:1] == "/" else those[0]["folder"], len(those)) for whose, those in got.items()] or [(called_here(), me.folder, 1)] * (not loose())

def placed(whose):
  """The folder of a project by its name or its path, or none for a group that he named."""
  return next((folder for name, folder, _ in places() if whose in (folder, name)), "")
@click("project")
def _(whose):
  """Its page: an empty input, with its sessions below. None of these opens or wakes."""
  if blank() and (mine_() or raw_()).get("project") == whose: go(me.first)
  else: begins(placed(whose))
@tip("project")
def _(whose): return [(f"{titled(whose)}   ", ""), ("click to begin in it, with its sessions below", "faint")]

def begins(folder):
  """Go to a new session there, or with no folder to one in a place of its own. What he wrote before the first words of this one goes along, and a folder that is gone leaves him here. One on another machine is mini:~/shop, or mini: with no folder, and : leads from there back to this one."""
  if me.far and ":" not in folder: return notice("This session is on another machine: say on which one the new one begins, as mini:~/shop", "warn")
  if folder == ":" and not me.far: return notice("You are on this machine already")
  if me.now - told.opens < 60: return  # one is under way
  told.opens, spare.carries = me.now, blank()
  notice("Going back to this machine" if folder == ":" else f"Opening a new session in {homed(folder)}" if folder.partition(":")[2] or folder and ":" not in folder else f"Opening a new session{f' on {folder[:-1]}' if folder[:-1] else ' with no folder'}", "dim")
  keeps_right()
  tell(act="home" if folder == ":" else "begin", id=left_here() if folder == ":" else folder, name=draft.text * spare.carries)
def left_here(): return told.chosen.get("came", {}).get(me.folder, ("", 0.0))[0] if me.far else me.session  # the session here from which he went to other machines
def keeps_right():
  """Going to a session needs a key of his, and this one stands some seconds after it: so each key that he presses meanwhile promises it, for ten seconds."""
  if me.acting and told.opens: told.keyed = me.now; do("promise", {"key": "session"})
def goes_on():
  """Go to the session that began, once all that he wrote here meanwhile goes along too."""
  if spare.carries and told.chosen.get("carried", {}).get(told.to.split()[-1], "") != draft.text: return tell(act="carry", id=told.to.split()[-1], name=draft.text)
  if spare.carries: draft.text, draft.caret = "", 0
  else: spare.id = told.to
  id, told.to, told.opens = told.to, "", 0.0
  if me.now - told.keyed < 9:
    if " " in id: tell(act="came", id=id.split()[-1], name=left_here())
    elif not spare.carries and not me.far: tell(act="came", id=id, name=me.session)
    do("session", id)
  else: notice("The new session stands. It took long, so go there from the list")
@on("open")
def _(*_): tell()  # a draft can have come along

def new_(project=""):
  """Begin a new talk in this folder, or in another project. From one with no word yet it leads back to the one before. ctrl+n does the same."""
  if project: return begins(next((folder for name, folder, _ in places() if name == project), project))
  rows = show("siblings") or []
  if not blank(): return pressed(f"switch {spare.id}") if spare.id and all(one["id"] != spare.id for one in rows) else begins(f"{me.folder.partition(':')[0]}:" if me.far and loose() else "" if loose() else me.folder)
  pressed(f"switch {before['id']}") if (before := left_()) else notice("This one is new already: say what you want")
command(new_)
@key("ctrl+n")
def _(): "Begin a new talk. From an empty one go back to the one before"; new_()
@key("f8", over=True)
def next_():
  """Go to the next session that asks you. Else to one with news"""
  rows = show("siblings")
  those = sorted((one for one in rows or [] if one["id"] != me.session and not one.get("gone")), key=lambda one: (one["told"], one["id"] <= me.session, one["id"]))  # first the one of the row above the input, which names this key. Else the order needs no memory, since each window begins anew
  to = next((one for one in those if one.get("state") == "asks"), None) or next(filter(is_new, those), None)
  pressed(f"switch {to['id']}") if to else notice("Your sessions are not known yet. Press f8 again in a moment" if rows is None else "No other session asks you or has news", stay=4)
known_as("new", "project", "projects", "thread")
@complete("/new")
def _(_): return [(name, homed(folder)) for name, folder, _ in places()]

@wrap("deeds")
def _(below):
  p = listing("Projects")
  said = p.value.strip() if p else ""
  rows = [*places(), *[(said, said, 0)] * (said[:1] in ("/", "~")), ("no folder", "", 0)]
  made = [deed(name if p else f"New session in {name}" if folder else "New session with no folder", lambda folder=folder: begins(folder), about=folder or "It works in a place of its own", group="Projects", rare=True, tells=(f"{n} session{'s' * (n != 1)}" if n else "", ""), says=("begin there", "")) for name, folder, n in rows]
  for one, (name, *_) in zip(made, rows): one.sign = sign(name, True)
  return [*(below or []), *made]

@click("projects")
def _(_): show("lists", "Projects", "Search your projects, or type a folder such as ~/shop")
@tip("projects")
def _(_): return [("click to begin in another project", "faint")]
@wrap("steers")
def _(below, agent, person):
  """Before the first words the row of the input says in which project they go to work."""
  keeps_right()
  if me.far or person or not blank(): return below
  if me.width < 64: below = [one for one in below or [] if "key type @" not in one][1:]  # in so few cells the choices go before the name of the one agent that is there
  return [*(below or []), ("   ", ""), (*sign(called_here()), "projects"), (called_here(), "", "projects")]
def left_():
  """The session to which an empty new one leads back: that from which he came, else the latest of this project, else of all."""
  return came_from() or min((one for one in show("siblings") or [] if one["id"] != me.session and not one["archived"] and not one.get("gone") and "machine" not in one), key=lambda one: (one["folder"] != me.folder and one["project"] != (mine_() or {}).get("project"), -(one.get("at") or 0)), default=None)
@wrap("offers")
def _(those):
  back_ = [("ctrl+n", "back", "ctrl+n")] * bool(blank() and left_())  # the way out of an empty talk stands before the palette, since at rest the foot shows only that
  return [*[("f8", "go to who asks you", "f8")] * any(one["id"] != me.session and one.get("state") == "asks" and (me.beside or one["news"] != "asks") for one in show("siblings") or []), *back_, *(those or []), *[("ctrl+n", "new", "ctrl+n")] * (not back_)]
@menu("heading")
def _(whose):
  if "/" in whose[1:] and whose.startswith(f"{me.session}/"): return []  # a group of agents
  at = placed(whose)
  return [[whose.rpartition("/")[2], None], *[["new session here", lambda: begins(at)]] * bool(at), ["show what stands in it" if folded(whose) else "fold it", lambda: pressed(f"heading {whose}")]]

# His repositories on GitHub stand in the list of projects, with kits.projects.github. Enter fetches one into the folder that its row names, and a row above the input then leads to a new session there.

repos = state("upstream", rows=[], root="", form="", at=0.0, here=[])  # what GitHub said last, so the list stands at once, and here: [name, folder] of those that were fetched and wait for him
hub = types.SimpleNamespace(lists=None, why="", fetches={})  # fetches: [folder, since when] by the name

def able(): return setting("github") and not me.far and me.may == "command"  # what is fetched must stand where the session runs

def heard_hub(line):
  if line is None: hub.why, hub.lists, repos.at = hub.lists.why or hub.why, None, me.now
  elif "why" in line: hub.why = line["why"]
  else: hub.why, repos.rows, repos.root, repos.form = "", line["rows"], line["root"], line["form"]
  me.dirty = True

@on("drawn")
def _(*_):
  """GitHub is asked only while he looks at his projects."""
  if not listing("Projects") or not able() or hub.lists or me.now - repos.at < 60 or (those := show("siblings")) is None: return
  hub.lists = Program("hub.py", heard_hub, "list", *dict.fromkeys(one["project"] for one in those if (one["project"] or "")[:1] == "/" and not one.get("gone")))

def fetch(name, folder):
  if name in hub.fetches: return notice(f"{name} is on its way", "dim")
  why = []
  def heard(line):
    if line is None:
      hub.fetches.pop(name, None)
      if runs.why or why: notice(f"{name} was not fetched: {(why or [runs.why])[0]}", "bad")
    elif "why" in line: why.append(line["why"])
    elif "fetched" in line: hub.fetches.pop(name, None); repos.here, repos.at = [*repos.here, [name, line["fetched"]]], 0.0
  hub.fetches[name] = folder, me.now
  runs = Program("hub.py", heard, "fetch", name, folder)

@wrap("deeds")
def _(below):
  if not (p := listing("Projects")) or not able(): return below
  said = p.value.strip()
  rows = [*repos.rows]
  if re.fullmatch(r"[\w-][\w.-]*/[\w.-]*\w", said) and repos.root and all(said.lower() != name.lower() for name, *_ in rows): rows.insert(0, [said, "", f"{repos.root}/{repos.form.format(said, said.split('/')[1])}", False])  # any other one, by its name
  made = [deed(plain(name), lambda name=name, folder=folder, there=there: begins_in(folder) if there else fetch(name, folder), about="   ".join([homed(folder) if there else f"goes into {homed(folder)}", *[" ".join(plain(about).split())] * bool(about)]), group="Projects", rare=True, tells=("fetching" if name in hub.fetches else "" if there else "on GitHub", ""), says=("begin there" if there else "fetch it", "")) for name, about, folder, there in rows]
  if hub.why or not rows: made.append(deed("Your repositories on GitHub", lambda: notice(hub.why or "GitHub was asked, and has not answered yet", "warn" if hub.why else "dim"), about=hub.why, group="Projects", rare=True, tells=("not here" if hub.why else "looking …" if hub.lists or not repos.at else "none", ""), stays=True, says=("say why", "")))
  return [*(below or []), *made]

@click("begins")
def begins_in(folder): hides_repo(folder); begins(folder)
@click("fetched")
def hides_repo(folder): repos.here = [one for one in repos.here if one[1] != folder]

@wrap("notices")
def _(below):
  rows = []
  for name, (folder, since) in hub.fetches.items():
    again(1 - me.now % 1)
    rows.append(text((f"Fetching {name}", ""), (f" into {homed(folder)}", "dim"), right=(f"  {seconds(max(0, me.now - since))}", "faint"), lead="  ", cut=True))
  for name, folder in repos.here: rows.append(text((name, "bold"), (f" is in {homed(folder)}", "dim"), lead=icon("new"), right=["  ", ("begin there", "accent"), "  ", ("hide", "faint", f"fetched {folder}")], cut=True, on=f"begins {folder}"))
  return column(*[below] * bool(below), *rows) if rows else below
@tip("begins")
def _(folder): return [("click to begin a new session there. What you wrote goes along", "faint")]
@tip("fetched")
def _(_): return [("click to hide this row. The folder stays", "faint")]

# The agents of this session. One stands in what he chose as session/name.

def id_of(agent): return f"{me.session}/{agent}"

@widget("kept")
@once
def _():
  """The agents that he keeps, each with its place: at the top, behind all others in its group, or last once he archived it. One keeps its place there while others work."""
  if told.chosen and told.seen != me.session and (every_ := look(agents=True)):  # one can have got its name while no window of his was open here
    told.seen = me.session
    for one in every_:
      for was in one.get("was") or (): renamed(was, one["name"])
  pinned, groups, got = chose("pinned", []), chose("groups", {}), {}
  ids, aside = chose("grouped", []), chose("aside", [])
  names = [groups[id] for id in ids]
  for agent in living():
    if agent == me.first: continue
    if (id := id_of(agent)) in aside: got[agent] = 3, aside.index(id)
    elif group := groups.get(id): got[agent] = 2, names.index(group), id not in pinned, ids.index(id)
    elif id in pinned: got[agent] = 0, pinned.index(id)
  return got

def renamed(was, name):
  if any(id_of(was) in kept_so().get(kept_, ()) for kept_ in ("pinned", "groups", "aside")): tell(act="renamed", id=id_of(was), name=id_of(name))
@on("line")
def _(line):
  if one := line.get("named"): renamed(one["was"], one["is"])

def apart(agent, rank): return rank != 0 and id_of(agent) in chose("aside", [])  # who asks him shows in his place, also after he archived him
@on("drawn")
def _(*_):
  """Who goes to an agent that he archived brings it back. Another window that stands there already does not."""
  was, told.on = told.on, view.agent
  if was not in ("", view.agent) and id_of(view.agent) in kept_so().get("aside", []): tell(act="beside", id=id_of(view.agent))

@widget("ranks")
def _(rows):
  """The rows of the agents, with each group behind those that stand in none: its name, and its agents below it. Those that he archived come last. None in rows stands for all that have no row."""
  parts = {}
  for one in rows: parts.setdefault("" if not one else None if apart(one[0], one[1][0]) else chose("groups", {}).get(id_of(one[0]), ""), []).append(one)
  first, last = parts.pop("", []), parts.pop(None, [])
  for name, those in [*parts.items(), *[("", last)] * bool(last)]:
    shut, busy = folded(whose := id_of(name)), sum(how[0] == 1 for _, how in those)
    first.append(box(text((name or "Archived", "faint"), lead=told.deep + "  ", right=[(f"  {f'{busy} working  ' if busy else ''}{len(those)}", "faint"), icon(" folded")] if shut else None, cut=True), edge="none", pad=2, on=f"heading {whose}"))
    first += unfolded(whose, those, lambda one: one[1][0] == 0)
  return first

@widget("picks")
def _(): return several("archive", "retire") if picks("agent") else []

@wrap("card")
def _(below, agent, how):
  if not below or below[0] != "b" or agent == me.first: return below
  _, o, (_, more, said) = below
  (sign_, look_, *how_), *rest = more["lead"]
  if picks("agent"): o["on"], (mark_, look_), how_ = f"joins {id_of(agent)}", ring(id_of(agent)), []; sign_ = sign_[:-2] + mark_
  elif pointed() == id_of(agent):
    more["right"] = text("", right=signs(id_of(agent), sum(len(said_) for said_, *_ in more["right"])))[1]["right"]
  if apart(agent, how[0]) or kept_so().get("groups", {}).get(id_of(agent)): sign_ = "  " + sign_; said[0] = [said[0][0].removesuffix("  "), *said[0][1:]]  # what each one does still begins in one column
  if (star := kept_sign(id_of(agent)))[0]: said[0:1] = [[said[0][0].rstrip(), *said[0][1:]], [*star], [" " * max(0, len(said[0][0]) - len(said[0][0].rstrip()) - 2), ""]]
  more["lead"] = [[sign_, look_, *how_], *rest]
  return below

@click("heading")
def _(whose): own.shut = [one for one in own.shut if one != whose] if whose in own.shut else [*own.shut, whose]
@tip("heading")
def _(whose): return [("click to show what stands in it" if folded(whose) else "click to fold it", "faint")]

def called(id): return next((one["called"] for one in show("siblings") or [] if one["id"] == id), "it")
def does(act, ids):
  if me.may == "read": return notice("you can only read here", "warn", 4)
  if act == "archive" and (talks_ := [*filter(of_agent, ids)]):
    if id_of(view.agent) in ids: go(me.first)
    for id in talks_: tell(act="aside", id=id)
    if not (ids := [id for id in ids if id not in talks_]): return notice(f"{talks_[0].partition('/')[2]} is archived, and its work goes on" if len(talks_) == 1 else f"{len(talks_)} agents are archived, and their work goes on")
  over = {one["id"] for one in show("siblings") or [] if one.get("state") == "ended"} if act == "pause" else ()  # nothing goes on there, and a pause would begin its furb
  if all(id in over for id in ids): return notice(f"nothing goes on in {called(ids[0]) if len(ids) == 1 else 'these'}, so there is nothing to pause", "dim")
  for id in ids:
    if id in over: continue
    if here_(id): acts(act, id.partition("/")[2]); continue
    tell(act=act, id=id, name=called(id))  # the list has no name of it any more once it is gone
    if act in (words_ := {"pause": "pausing", "stop": "stopping", "resume": "resuming"}): told.sent[id] = words_[act], me.now
  if act in ("archive", "remove", "retire"): told.away.update(dict.fromkeys(ids, me.now))
  if act != "archive": return
  notice(f"{called(ids[0])} is archived. /sessions still finds it" if len(ids) == 1 else f"{len(ids)} sessions are archived. /sessions still finds them")
@click("archive")
def _(id): does("archive", [id])
@click("removes")
async def _(id):
  one = next(one for one in show("siblings") if one["id"] == id)
  if await sure(f"Move {one['called']} to the trash? What still runs there ends, and {'the folder in which it worked stays' if one['project'] else 'its files go along'}"): does("remove", [id])

def acts(act, agent):
  if act == "resume": pressed(f"goes {agent}")
  elif act == "pause": send(command="/pause", to=agent)
  elif act == "retire": send(command=f"/retire {agent}", to=me.first)
  elif any(a.by for a in running(agent)): order(f"/stop agent={agent}")

@click("retires")
async def _(ids):
  those = [id.partition("/")[2] for id in ids.split()]
  if await sure(f"Retire {those[0] if len(those) == 1 else f'{len(those)} agents'}? What still runs there ends, and what was said stays to read"): does("retire", ids.split())

@click("joins")
def _(id): picked.ids ^= {id}
@tip("joins")
def _(id): return [("click to choose it for one act on several", "faint")]
@click("several")
def _(act):
  if act == "all": picked.ids = {id_of(agent) for agent in living() if agent != me.first} if picks("agent") else {one["id"] for _, those in grouped() for one in those if one["id"] != me.session and "machine" not in one}; return
  those, picked.ids = [*(picked.ids or ())], None
  if act == "retire": pressed(f"retires {' '.join(those)}")
  elif act: does(act, those)
@tip("several")
def _(act): return [({"pause": "each holds its work until you let it go on", "resume": "each goes on with its work", "stop": "what each does now ends", "archive": "each leaves this list, and its work goes on", "retire": "each ends for good, once you said yes", "all": "chooses each one in this list"}.get(act, "chooses none"), "faint")]
@key("esc")
def _():
  if picked.ids is None: return False
  picked.ids = None
@tip("names")
def _(id): return [("click to give it another name", "faint")]
@tip("archive")
def _(id): return [("click to archive it: it leaves this list, and its work goes on", "faint")]

@click("names")
async def renames(id):
  if agent := of_agent(id) and id.partition("/")[2]:
    if not (name := "-".join((await ask("Name this agent", agent) or "").split())) or name == agent: return
    if here_(id): send(command=f"/rename {agent} {name}", to=me.first)
    else: tell(act="rename", id=id, name=name)
  elif name := await ask("Name this session", called(id).removesuffix(f" on {id.partition(' ')[2].partition(':')[0]}")): tell(act="rename", id=id, name=name)
@click("groups")
async def groups(id):
  name = await ask("Put it into which group?", kept_so().get("groups", {}).get(id, ""), hint="With no name it stands in none")
  if name is not None: tell(act="group", id=id, name=name)

def choices(id, of, goes, works, last):
  """What the second button offers for a session or for an agent, in one order and the same words."""
  pinned = id in kept_so().get("pinned", [])
  def several_(): picked.ids, picked.of = {id}, of
  arranged = [["let it go from the top" if pinned else "keep it at the top", lambda: tell(act="unpin" if pinned else "pin", id=id)], ["put it into a group", lambda: pressed(f"groups {id}")], ["choose several", several_]]
  return [*goes, ["rename it", lambda: pressed(f"names {id}")], *arranged * bool(show("side") or show("list open")),  # with no side and no list nothing would show what these do
    ["let it go on", lambda: does("resume", [id])] if held(id) else ["pause it", lambda: does("pause", [id])],
    *[["stop its work", lambda: does("stop", [id])]] * bool(works), *last]

def before_him():
  """What he looks at, as its id and its name: an agent, and on the page of the first one the session. A window on another machine knows no id of that one here."""
  if me.far: return notice("What stands on another machine is arranged by a right click in a window on this one", "warn"), ""
  return (id_of(view.agent), view.agent) if view.agent != me.first else (me.session, "This session")
@command
def pin(on=True):
  """Keep the session or the agent that you look at at the top of its list. /pin no lets it go from there"""
  id, name = before_him()
  if id: tell(act="pin" if on else "unpin", id=id); notice(f"{name} stays at the top of its list" if on else f"{name} is no longer kept at the top")
@command
def group(name=""):
  """Put the session or the agent that you look at into a group by its name. With no name it leaves its group"""
  id, which = before_him()
  if id: tell(act="group", id=id, name=name); notice(f"{which} stands in the group {name} now" if name else f"{which} stands in no group now")

@menu("switch", "own")
def _(id):
  state_ = next((one.get("state") for one in show("siblings") or [] if one["id"] == id), "")
  all_ = choices(id, "switch", [["go there", lambda: pressed(f"switch {id}")]], state_ == "works", [["archive it", lambda: does("archive", [id])], ["retire it", lambda: pressed(f"retires {id}")] if of_agent(id) else ["remove it", lambda: pressed(f"removes {id}")]])
  if state_ == "ended": all_ = [one for one in all_ if one[0] != "pause it"]
  mine = ("rename it", "let it go from the top", "keep it at the top", "put it into a group", "pause it", "let it go on", "stop its work") if id == me.session else ("go there", "rename it", "let it go from the top", "keep it at the top", "put it into a group", "archive it", "remove it") if " " in id else ()  # a blank: one of another machine, where a pause does not go
  return [[called(id), None], *[one for one in all_ if not mine or one[0] in mine]]

@menu("agent", "how")
def _(agent):
  all_ = choices(id_of(agent), "agent", [["go there", lambda: pressed(f"agent {agent}")]], any(a.by for a in running(agent)), [*[["show where it began", lambda: pressed(f"maker {agent}")]] * ("maker" in sorts("click")), ["copy its name", lambda: copy(agent)], ["bring it back", lambda: tell(act="beside", id=id_of(agent))] if id_of(agent) in chose("aside", []) else ["archive it", lambda: does("archive", [id_of(agent)])], ["retire it", lambda: pressed(f"retires {id_of(agent)}")]])
  return all_ if agent != me.first else [one for one in all_ if one[0] not in ("show where it began", "let it go from the top", "keep it at the top", "put it into a group", "choose several", "archive it", "retire it")]

@click("own")
def _(_): go(me.first)
@tip("own")
def _(_): return [("this session   ", ""), (f"click to open {me.first}", "faint")]

# What he sent in the other sessions of this project, for the arrow up and the grey rest in this one.

sent = types.SimpleNamespace(at=0.0, got=[], mine=None, all=None)
@on("drawn")
def _(*_):
  """It is asked for once the page stands, so nothing waits for it, and again after ten minutes in which something is drawn."""
  if me.now - sent.at < 600: return
  got = look(kit="projects", said=(said := {"who": "@" + me.who, "but": me.secret.pattern}))
  if got is None: return
  sent.at, sent.got, sent.all = me.now, got.get("said", []), None
  seen.pop(json.dumps({"kit": "projects", "said": said}), None)  # it is 200,000 letters, and stands here now

from_here = state("from here", took=False)
@on("drawn")
def _(*_):
  """A window with no history of its own, such as one on another machine, takes what he said in this session from its rows, once."""
  if from_here.took or not me.whole: return
  past = state("past")
  said_ = [i.text for i in every[-2000:] if i.sort == "talk" and i.who == "@" + me.who and i.text.strip() and not getattr(i, "answers", False) and i.text not in past.said and not me.secret.search(i.text)]
  past.said, from_here.took = [*dict.fromkeys(said_), *past.said][-2000:], True

@widget("all sent")
def all_sent():
  """What he sent in the project with the ids of the sessions, the oldest first. What he sent here has none and stands last. Each key asks for it, so it is made once."""
  mine = state("past").said
  if sent.all is None or sent.mine is not mine: here = dict.fromkeys(mine or (), ""); sent.mine, sent.all = mine, {**{text_: id for text_, id in reversed(sent.got) if text_ not in here}, **here}
  return sent.all

# The list behind ctrl+r: all of it, found by its words.

sought = types.SimpleNamespace(key=None, got=[])
def one_sent(said, whose, words):
  """A row of that list: the line that holds most of his words, the name of the session, and how many lines more it has."""
  rows = [" ".join(row.split()) for row in said.splitlines() if row.strip()]
  line = max(rows, key=lambda row: sum(word in row.lower() for word in words))
  if (at := min((at for word in words if (at := line.lower().find(word)) >= 0), default=0)) > 40: line = "…" + line[at - 20:]
  one = deed(line[:200], lambda: show("brings", said), f" {said}", " ".join(rows)[:400] if len(rows) > 1 or len(line) > 200 else "", group="Messages", tells=(whose, f"+{plural}" if (plural := many(len(rows) - 1, "line")) and len(rows) > 1 else ""), says=("put it in", ""))
  one.lit = {k for word in words if (at := one.name.lower().find(word)) >= 0 for k in range(at, at + len(word))}
  return one
def gives(said):
  """What he sent that holds each of these words, the newest first. It is worked out once for each search."""
  python, called = state("draft").python, {one["id"]: one["called"] for one in show("siblings") or []}
  if (key_ := (said, python, sent.at, len(called))) != sought.key:
    words = said.lower().split()
    those = [(text_[5 * python:], id) for text_, id in reversed(all_sent().items()) if not python or text_[:5] == "/run "]
    sought.key, sought.got = key_, [one_sent(text_, short(called.get(id, ""), 20), words) for text_, id in [one for one in those if all(word in one[0].lower() for word in words)][:200]]
  return sought.got
@command
def history(find=""):
  """Search what you sent, in all sessions of this project, and put it into the input again. ctrl+r does the same."""
  sought.key = None
  if not gives(""): return notice("You sent nothing yet. What you send can be found here")
  show("lists", "Messages", "Search what you sent in this project", find, gives)
@key("ctrl+r")
def _():
  """It begins with what he wrote, when something that he sent holds that."""
  draft = state("draft")
  if me.may == "read": return False
  said = " ".join((draft.held if draft.back else draft.text).split())
  history(said if said and gives(said) else "")
@wrap("offers")
def _(below): return [*below[:1], ("ctrl+r", "search", "ctrl+r"), *below[1:]] if below and state("draft").back else below

# What an agent here said to one in another session.

def finds(node, on):
  """The words of the node that takes this press."""
  if isinstance(node, dict): return node if node.get("on") == on and "right" in node else None
  return next((got for one in node if (got := finds(one, on))), None) if isinstance(node, (list, tuple)) else None

reads = state("reads", rows=[])  # the words that were read there, so nobody looks for them again

@wrap("talk")
def _(below, i):
  """Whether the agent there has read it: it did once a reply of it began behind these words."""
  agent, _, id = (i.to or "").rpartition("@")
  if not agent or i.who[:1] in ("@", "") or not below or not (row_ := finds(below, f"more {i.key}")): return below
  key = f"{i.agent} {i.key}"
  if key not in reads.rows:
    got = (look(kit="projects", said={"read": [id, agent, f"{i.who}@{me.session}", i.at]}) or {}).get("read")
    if got == "read": reads.rows = [*reads.rows, key][-500:]
    elif me.now - i.at < 600: again(5)
    if got is None: return below
  said = ("read", "dim") if key in reads.rows else ("queued", "dim") if got == "queued" else ("not there yet", "warn")
  row_["right"] = [["  ", ""], [*said], ["  ", ""], *row_["right"][1:]]
  return below
