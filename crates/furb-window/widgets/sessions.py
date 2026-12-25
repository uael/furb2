"""sessions: the other sessions of this machine, in what ctrl+p finds, behind /sessions and on the first screen, and one row above the input when one of them asks him or ends its work. enter or a press goes on there in this terminal."""

siblings = types.SimpleNamespace(rows=None, wrong=[], at=0.0, runs=None)
HOW = {"asks": ("? ", "asks you", "warn"), "works": ("", "working", "dim"), "silent": ("", "not answering", "warn"), "halted": ("■ ", "cannot go on", "bad"), "paused": ("‖ ", "paused", "warn"), "rests": ("", "idle", ""), "ended": ("", "closed", "")}  # the signs and inks of an agent that stands so

def told_sessions(line):
  if line is None:
    if why := siblings.runs and siblings.runs.why: siblings.wrong = [["The sessions could not be listed", why]]
    siblings.runs, siblings.rows = None, siblings.rows or []
  else:
    siblings.rows, siblings.wrong = line.get("sessions") or [], line.get("wrong") or []
    for one in siblings.rows: one["project"] = None if homeless(one["folder"], one["id"]) else one["project"]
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
  those = [(kind == "asks", at, id, kind, said) for id, (kind, said, at) in news.rows.items() if me.now - at < 30 or kind == "asks" and not me.beside]
  return sorted(those, reverse=True)

@wrap("notices")
def _(below):
  if not (those := newest()): return below
  _, at, id, kind, said = those[0]
  name = next((headed(one) for one in siblings.rows if one["id"] == id), "")
  if me.now - at < 30: again(30 - (me.now - at))
  sign_, word_, look_ = HOW.get(kind, ("● ", "is done", ""))
  row_ = text((short(name, 30), "bold"), (f" {word_}" + "  " * bool(said), "dim"), " ".join(said.split()), lead=(sign_, look_), right=["  ", *[(f"and {len(those) - 1} more  ", "faint", "siblings")] * (len(those) > 1), ("go there", "accent"), "  ", ("hide", "faint", f"unsaid {id}")], cut=True, on=f"switch {id}")
  return column(below, row_) if below else row_
@click("unsaid")
def _(id): news.rows.pop(id, None)
@tip("unsaid")
def _(id): return [("click to hide this row", "faint")]

def asks_near(): siblings.at, siblings.runs = me.now, Program("", told_sessions)
def comes_late():
  """Whether the sessions are not told yet, for a second at most: an enter meant for one of them would do what stands first without them."""
  return bool(siblings.runs) and siblings.rows is None and me.now - siblings.at < 1

@on("line")
def _(*_):
  """They are asked for as the window begins, so that they stand in the list at its first letter."""
  if siblings.rows is None and not siblings.runs and me.linked and getattr(me, "session", None) and not me.far: asks_near()

def nearby(every=5):
  """The other sessions, as furb told them so many seconds ago at most: who asks him, then who works, then the latest. One in which nobody said a word is none. None before the first answer."""
  if getattr(me, "session", None) is None or me.far: return []
  if not siblings.runs and me.now - siblings.at >= every: asks_near()
  again(every)
  rank = {"asks": 0, "works": 1}
  return siblings.rows and sorted((one for one in siblings.rows if one["id"] != me.session and one["name"]), key=lambda one: (rank.get(one.get("state"), 2), -(one.get("at") or 0)))

def headed(one):
  """What a session is called. One with no name of its own has the last part of its folder, or its first words."""
  name = " ".join(one["name"].split()) if one["project"] or one["named"] != "folder" else short(one["first"], 40)
  return name.rstrip("/").rsplit("/", 1)[-1] or name if name[:1] in "~/" else name
def beside_others():
  """The session of this window as each row tells it, when he has another one: then the input says where his words go."""
  those = [one for one in siblings.rows or [] if one["name"] and not one.get("archived")]
  return next((one for one in those if one["id"] == getattr(me, "session", None)), None) if len(those) > 1 else None
def how(one):
  """The state of a session in a word or two behind its sign, how long ago something happened there, and the ink of that word."""
  sign_, word_, look_ = ("", "folder gone", "") if one.get("gone") else HOW.get(one.get("state"), ("", "", ""))
  return sign_ + word_, seconds(max(0, me.now - one["at"])) if one.get("at") else "", look_

@wrap("deeds")
def _(below):
  made = [deed(headed(one), lambda id=one["id"]: goes_to(id), about="   ".join(["Session in " + "/".join(one["folder"].split("/")[-2:]) if one["project"] else "Session with no folder", *["".join(s for s, *_ in inline(said)) for _, _, said in (one.get("asks") or [])[:1]], *[said for said in (one.get("branch"), one.get("why")) if said]]), group="Sessions", rare=n >= 5, tells=how(one), thing=f"switch {one['id']}") for n, one in enumerate(nearby() or [])]
  made += [deed(id, lambda why=why: notice(why, "bad"), about=why, group="Sessions", rare=len(siblings.rows or []) > 0, tells=("not readable", "")) for id, why in siblings.wrong]
  at = next((n for n, one in enumerate(below) if one.group == "More"), len(below))
  return [*below[:at], *made, *below[at:]]

@command
def sessions():
  """Go on in another session of this machine, in this window"""
  lists("Sessions", "Search sessions")

@widget("near")
def near(wide, most):
  """What a kit draws for the sessions in the side, in so many rows: the rows above this one, the pieces of its name behind what sets it in, and the rows of the others. None gives the agents alone."""
@widget("siblings")
def told_():
  """The sessions of this machine for a kit, each as furb lists it, with what it is called, how it stands as (sign, words, ink), and whether something ended there that he has not seen. None where there is no other."""
  return [{**one, "called": headed(one), "stands": HOW.get(one.get("state"), ("", "", "")), "news": news.rows.get(one["id"], ("",))[0]} for one in siblings.rows if one["name"]] if nearby(10) else None

@click("siblings")
def _(_): sessions()
@tip("siblings")
def _(_): return [("click to find one of them", "faint")]

def goes_to(id):
  news.rows.pop(id, None)
  gone = next((one for one in siblings.rows or [] if one["id"] == id and one.get("gone")), None)
  notice(f"{headed(gone)} cannot open, since its folder is gone: {homed(gone['folder'])}. Where it stands now, furb move {id} goes on with it", "bad") if gone else do("session", id)
@click("switch")
def _(id): goes_to(id)
@tip("switch")
def _(id): return [(one["folder"], "") for one in siblings.rows or [] if one["id"] == id]

@wrap("welcome")
def _(below):
  """The three sessions that he most likely wants, below the first words. Their place stands before they are known, so nothing moves."""
  those = nearby(60)
  if those is None: return column(below, *[""] * 5)
  if not those: return below
  return column(below, "", text(("Or go on with", "dim"), lead="  "), *[row(text(" ", w=2), text(headed(one), cut=True, grow=True), text(*((f"{said}  ", look_) for said, look_ in ((word_, ink or "dim"), (ago_, "dim")) if said), w=sum(len(said) + 2 for said in (word_, ago_) if said)), text(" ", w=2), on=f"switch {one['id']}") for one in those[:3] for word_, ago_, ink in [how(one)]])
