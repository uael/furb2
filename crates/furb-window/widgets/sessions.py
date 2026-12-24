"""sessions: the other sessions of this machine, in what ctrl+p finds, behind /sessions and on the first screen. enter or a press goes on there in this terminal."""

siblings = types.SimpleNamespace(rows=None, wrong=[], at=0.0, runs=None)
HOW = {"asks": "asks you", "works": "working", "silent": "not answering", "halted": "stopped", "paused": "paused", "rests": "idle", "ended": "closed"}

def told_sessions(line):
  if line is None:
    if why := siblings.runs and siblings.runs.why: siblings.wrong = [["The sessions could not be listed", why]]
    siblings.runs, siblings.rows = None, siblings.rows or []
  else: siblings.rows, siblings.wrong = line.get("sessions") or [], line.get("wrong") or []

@on("woken")
def _(*_): siblings.runs = None  # a program of the window before this one tells this one nothing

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
  """What a session is called. One with no name of its own bears the whole path of its folder, whose last part is enough."""
  name = " ".join(one["name"].split())
  return name.rstrip("/").rsplit("/", 1)[-1] or name if name[:1] in "~/" else name
def how(one):
  """The state of a session in a word or two, and how long ago something happened there."""
  return HOW.get(one.get("state"), ""), seconds(max(0, me.now - one["at"])) if one.get("at") else ""

@wrap("deeds")
def _(below):
  made = [deed(headed(one), lambda id=one["id"]: do("session", id), about="   ".join([f"Session in {one['folder']}", *[said for _, _, said in (one.get("asks") or [])[:1]], *[said for said in [one.get("why")] if said]]), group="Sessions", rare=n >= 5, tells=how(one)) for n, one in enumerate(nearby() or [])]
  made += [deed(id, lambda why=why: notice(why, "bad"), about=why, group="Sessions", rare=len(siblings.rows or []) > 0, tells=("not readable", "")) for id, why in siblings.wrong]
  at = next((n for n, one in enumerate(below) if one.group == "More"), len(below))
  return [*below[:at], *made, *below[at:]]

@command
def sessions():
  """Go on in another session of this machine, in this window"""
  find_session()

def find_session():
  one = Palette("", [], hint="Search sessions")
  one.only = "Sessions"
  one.on = True

def session_row(one):
  """A session as a row of the side: its name, and that it asks, works or stands, or how long it has been quiet."""
  state_, (word, _) = one.get("state"), how(one)
  says = (word, "dim" if state_ == "works" else "warn") if state_ in ("asks", "works", "silent", "halted", "paused") else (since(max(0, me.now - one["at"])) if one.get("at") else "", "faint")
  return box(text((headed(one), "" if state_ in ("asks", "works") else "dim"), right=("  " + says[0], says[1]), cut=True), edge="none", pad=2, on=f"switch {one['id']}")

@widget("near")
def near():
  """The name of this session and a row for each other one of the machine, or None where there is no other."""
  those = nearby(10)
  if not those: return None
  return next((headed(one) for one in siblings.rows if one["id"] == me.session and one["name"]), "This session"), [session_row(one) for one in those]

@click("siblings")
def _(_): find_session()
@tip("siblings")
def _(_): return [("click to find one of them", "faint")]

@click("switch")
def _(id): do("session", id)
@tip("switch")
def _(id): return [(one["folder"], "") for one in siblings.rows or [] if one["id"] == id]

@wrap("welcome")
def _(below):
  """The three sessions that he most likely wants, below the first words. Their place stands before they are known, so nothing moves."""
  those = nearby(60)
  if those is None: return column(below, *[""] * 5)
  if not those: return below
  return column(below, "", text(("Or go on with", "dim"), lead="  "), *[row(text(" ", w=2), text(headed(one), cut=True, grow=True), *[text((f"{said}  ", "dim"), w=len(said) + 2) for said in ["  ".join(filter(None, how(one)))] if said], text(" ", w=2), on=f"switch {one['id']}") for one in those[:3]])
