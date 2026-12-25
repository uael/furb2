"""starters, in the window: what a person meets first. The first page offers what stands open in the folder, /demo plays a real piece of work with no account, /doctor repairs what does not work, and /import takes over what another program holds here."""
# What the first page offers. A press or the arrow down puts one into the input, and nothing is sent before he does

draft = state("draft", text="", caret=0)
own = state("starters", rows=[], said="")  # what the last look found, so a window that begins again shows it at once, and the one that stands in the input
SAID = {"part": "offers", "cwd": "."}

def look_(): return seen.get(json.dumps({"kit": "starters", "said": SAID})) or {}
def failed():
  """The check of the pull request that failed, when the kit git knows one. Nobody is asked for it here."""
  for key, one in seen.items():
    if '"kit": "git"' in key and '"pull"' in key and isinstance(one.get("got"), dict): return next((name for name, _ in (one["got"].get("checks") or {}).get("bad", [])), "")
  return ""

def room_():
  """How many rows are free below the keys. The page of `opening` begins at two fifths of what it leaves."""
  low, others = 15 if me.height >= 24 else 9, min(3, len([one for one in show("siblings") or [] if one["id"] != me.session and one["name"]]))
  return me.height - 1 - max(1, (me.height - low) * 2 // 5) - low - (2 + others) * bool(others) - 2

def offered():
  """What stands there now: on the first page alone, and gone once he writes words of his own."""
  if not me.shown.get("fresh", me.held.get("fresh")) or me.may != "command" or getattr(draft, "python", False) or draft.text not in ("", own.said) or homeless_(): return []
  those = [*(f"Find out why the check {short(plain(name), 40)} fails, and repair it" for name in [failed()] if name), *map(plain, own.rows)]
  return those[:max(0, min(3, room_()))]
def homeless_(): return homeless(me.folder, getattr(me, "session", ""))  # a talk with no folder

@on("drawn")
def _(*_):
  """Asked for once the page stands, since a look in the first frame would hold it back."""
  if not me.whole or not me.shown.get("fresh") or homeless_() or me.may != "command": return
  one = look_()
  if not one or me.now - one["at"] > (10 if (one.get("got") or {}) and "why" in one["got"] else 60): look(kit="starters", said=SAID)
  if isinstance(got := look_().get("got"), list) and got != own.rows: own.rows = got; me.dirty = True

@wrap("foot")
def _(below):
  if me.shown.get("fresh") and isinstance(look_().get("got"), dict): again(10)  # a busy machine gave nothing in time, so it is asked once more
  if not (those := offered()): return below
  rows = [text(one.strip(), lead="  ", cut=True, on=f"starter {one}", **({"fill": "mark"} if one == draft.text else {})) for one in those]
  return column(below, "", text(("Or begin with", "dim"), lead="  ", right=[icon("more"), " "]), *rows)

def puts(said):
  """Into the input in place of the one before, where he can change it."""
  draft.text, draft.caret, own.said = "", 0, said
  if said: emit("fill", said)

@click("starter")
def _(said): puts(said)
@tip("starter")
def _(_): return "Click to put it into the input. You can change it before you send it"

@key("down")
def _():
  """Put the next offer of the first page into the input."""
  if not (those := offered()): return False
  at = those.index(draft.text) + 1 if draft.text in those else 0
  if at < len(those): puts(those[at])
@key("up")
def _():
  """Put the offer before it into the input."""
  if not draft.text or draft.text not in (those := offered()): return False
  at = those.index(draft.text)
  puts(those[at - 1] if at else "")

# /demo: a session in which one real run plays again, and a card there that says each step in plain words

view = state("view")
told = types.SimpleNamespace(runs=None, now="", keyed=0.0, to="", config=None, back=None)  # now: what the beginning does. keyed: his last key or press since. to: the session that stands. back: where that of a demo was begun

STEPS = [
  ("Look at what changed", "furb asks git which files are new, as a colleague does first."),
  ("Play the tests", "A test that fails says where a bug is, so it looks before it touches a file."),
  ("Give each file to an agent of its own", "An agent is a helper with a talk of its own. Three of them read three files at the same time."),
  ("Repair the files, all at the same time", "Each agent finds the bug in its file, repairs it and plays the tests."),
  ("Play all tests again and report", "What three repaired apart must also hold together. Then you read what was wrong."),
]

def from_():
  """The session from which this demo was begun, and None in a session that is no demo."""
  if told.config is not me.config:
    told.config, runs = me.config, next((k["value"] for k in me.config["keys"] if k["key"] == "kits.starters.runs"), None)
    told.back = (runs[0].get("back") or "") if runs else None
  return told.back

def step_():
  """Which step is in work, by what the first agent did, and one past the last once it has told its result."""
  own = sorted((a for a in calls.values() if a.agent == me.first), key=lambda a: a.at)
  tests = [a for a in own if a.kind == "bash" and "unittest" in a.words[0]]
  given = [a for a in own if a.kind == "ask" and a.words[0][:1] != "@"]
  if given and all(a.end and not a.error for a in given): return 5 if any(a.kind == "say" and a.at > max(b.end for b in given) and not str(a.words[-1]).startswith("This replay ") for a in own) else 4  # those words answer his, and tell no result
  return 3 if given else 0 if not tests else 2 if tests[0].end else 1

def stands():
  """Whether nothing goes on any more, as after a stop. Between two steps some moments pass too."""
  if any(a.by or a.kind == "reply" for name in living() for a in running(name)): return False
  again(1)
  return me.now - max((a.end or a.at for a in calls.values()), default=me.now) > 6

def way_(*those):
  """What he can press, in one row when it fits."""
  made = [((sign, "accent", on), (f"  {says}", "dim", on)) for sign, says, on in those]
  wide = sum(len(sign) + len(says) + 6 for sign, says, _ in those)
  return text(*[piece for one in made for piece in (*one, ("    ", ""))]) if wide < me.width - 4 else column(*[text(*one) for one in made])

def card():
  at, low = step_(), me.height < 32
  if at == 5:
    return column(text(("That was a real piece of work", "bold")),
      text((f"The agents, their commands, the tests and the changed files are real: they came to be on this machine just now, in {homed(me.folder)}. Only the words of the model were kept, from one run of Claude Sonnet, so this cost nothing.", "dim")), "",
      way_(("/login", "sign in to a model of your own", "demo login"), ("back", "to your session", "demo back")))
  if stands(): return column(text(("The demo stopped here", "bold")), text(("What it did so far stands above.", "dim")), "", way_(("/demo", "play it from the start", "demo"), ("/login", "sign in to a model of your own", "demo login"), ("back", "to your session", "demo back")))
  rows = []
  for n, (what, why) in enumerate(STEPS):
    if low and n != at: continue
    rows.append(text(what if n == at else (what, "dim" if n < at else "faint"), lead=(spin() + " ", "accent") if n == at else icon("done") if n < at else "  ", right=(f"{at + 1} of {len(STEPS)}", "faint") if n == at else None))
    if n == at: rows.append(text((why, "dim"), lead="  "))
  return column(text(("Demo", "bold"), ("  The words of the model are kept from a real run. All else happens now", "dim")), *[""] * (not low), *rows, *[""] * (not low), way_((ICONS["stop"][0], "stop", "demo stop"), ("back", "to your session", "demo back")))

def begins_():
  """How far the beginning is, in one row."""
  if told.to: return text(("The demo stands", "bold"), ("  click to go to it", "accent"), lead="  ", on="demo go")
  return text((told.now, "dim"), lead=(spin() + " ", "accent")) if told.runs else None

@wrap("dialog")
def _(below):
  if mine := begins_(): pass
  elif from_() is not None and not dialogs and me.whole: mine = plate(card(), "quiet")
  else: return below
  return column(mine, below)

@wrap("welcome")
def _(below):
  """The first page has no place for a dialog, so the offer and the beginning stand here."""
  one, mine = ready(agents.get(view.agent, {}).get("model") or ""), begins_()
  if not below or below[0] != "c" or not mine and (not one or one["ready"] or me.far): return below
  return [*below[:2], [*below[2], mine or text(("/demo", "accent"), ("  click to watch a real piece of work first, with no account", "dim"), lead="  ", on="demo")]]

def heard(line):
  if line is None:
    if told.runs and told.runs.why: notice(f"The demo did not begin: {told.runs.why}", "bad")
    told.runs = None
  elif line.get("why"): notice(f"The demo did not begin: {line['why']}", "bad", 20)
  elif line.get("now"): told.now = line["now"]
  elif line.get("begun"):
    told.to = line["begun"]
    if me.now - told.keyed < 9: goes()

def goes(): id, told.to = told.to, ""; do("session", id)

@on("key", "type", "click")
def _(*_):
  """To go to a session needs a key of his, and this one stands some seconds after it: so each key or press meanwhile promises it, for ten seconds."""
  if me.acting and told.runs: told.keyed = me.now; do("promise", {"key": "session"})

@command
def demo():
  """Watch one real piece of work, with each step in plain words and no account needed"""
  if me.far: return notice("This session is on another machine, and the demo runs where you sit: begin it by furb alone", "warn")
  if told.runs: return
  told.now, told.to = "Making a small project for the demo", ""
  told.runs = Program("begin.py", heard, me.session)
  if me.acting: told.keyed = me.now; do("promise", {"key": "session"})

@click("demo")
def _(what=""):
  if what == "go": goes()
  elif what == "stop": order(f"/stop agent={me.first}")
  elif what == "login": order("/login")
  elif what == "back": do("session", from_())
  else: demo()

# /doctor: what does not work here, each with why and with the one press that repairs it, and in one row what works

doctor_own = state("doctor", open=False, on=True, find="", drawn={})  # drawn: why the window.py of a kit did not load, which is told once and for some seconds
MACHINE = {"part": "machine"}
doctor_had = types.SimpleNamespace(sent={}, since=0.0, refused={}, came={}, old=None)  # old: what the machine answered before he asked anew. sent: the repairs that he asked for, by the name of the row, and when. refused: the last text of a kit that no agent took, as (when, its path, why). came: when a kit was last taken

def wrong_(name, why, says="repair it", does=None, run="", sure=True, also=None, goes=False):
  """One thing that does not work. run is the command that repairs it, or does is what the press does. also is a second way, as (its word, what it does). One that goes leaves the list for another page. sure is false for what still works."""
  return {"name": name, "why": why, "says": says, "does": does or (lambda: order(run)), "run": run, "sure": sure, "also": also, "goes": goes}

def models_():
  """Each model that cannot be asked now and that an agent here asks, or that he set, with the agents that stand still for it."""
  stuck, every = {}, look(models=True)
  for a in asked_here():
    if (how := posture(a.words)) and how["state"] == "stuck": stuck.setdefault((agents.get(a.agent, {}).get("model") or "", how["why"], how.get("wake") or ""), []).append(a.agent)
  for (name, why, wake), whom in stuck.items():
    way = show("mends", ready(name)) if ready(name).get("ready") is False else ""
    if every and name and not ready(name): yield wrong_(named_(whom), why, "change model", lambda: press("f2"), "/model", goes=True); continue
    yield wrong_(named_(whom), why, "repair it" if way else "try again", run=way or wake, goes=bool(way), also=("change model", lambda: press("f2")))
  names = {how.get("model") for how in agents.values() if not how.get("ended")} | {k["value"] for k in me.config["keys"] if k["key"] == "model"}
  for name in sorted(filter(None, names - {of[0] for of in stuck})):
    one = ready(name)
    if every and not one.get("ready"): way = show("mends", one) if one else ""; yield wrong_(name, one.get("why") or "no kit answers for this model", "repair it" if way else "change model", None if way else lambda: press("f2"), way or "/model", goes=True)
def named_(those): return ("Agent" + "s" * (len(those) > 1) + " ") * (len(those) < 4) + listed_(those)
def listed_(those): return " and ".join(filter(None, [", ".join(those[:-1]), those[-1]])) if len(those) < 4 else many(len(those), "agent")

@on("line")
def _(said):
  """Each text of a kit that no agent took, and each that they did, as the log tells them, in whatever order it comes."""
  for one in [said["entry"]] if "entry" in said else said.get("past") or []:
    what, *words = one["said"]
    if what == "untaken" and (name := re.search(r"/kits/([^/]+)/", words[0])) and one["at"] > doctor_had.refused.get(name[1], (0,))[0]: doctor_had.refused[name[1]] = one["at"], words[0], words[1]
    elif what == "kit": doctor_had.came[words[0]] = max(one["at"], doctor_had.came.get(words[0], 0))

def kits_():
  """The kits that are on and do not run, in the agents or in this window. A file that changed since then was told of again if it still had its fault."""
  stood = {name: one for name, one in doctor_had.refused.items() if one[0] > doctor_had.came.get(name, 0)}
  at = (look(kit="starters", said={"part": "machine", "files": sorted(one[1] for one in stood.values())}) or {}).get("files", {}) if stood else {}
  blames = lambda name, why: (re.findall(r'(?m)^ *File "(\w+)", line', why) or [name])[-1]  # kits that change at once are refused at once, for the fault of one
  lies = {name: doctor_own.drawn.get(name, "its window.py has an error") for name, code in kits.items() if name != "furb" and code.strip() and not any(one[0] == name for one in made)}  # one that loaded gave the window something
  those = {**lies, **{name: plain(why).strip().split("\n")[-1] for name, (when, path, why) in stood.items() if path in at and at[path] <= when and blames(name, why) == name}}
  for name, why in those.items():
    if next((k["value"] for k in me.config["keys"] if k["key"] == f"kits.{name}.on"), False) is not True: continue
    yield wrong_(f"kits.{name}", f"it does not run: {why}", "turn it off", run=f"/config kits.{name}.on false", also=("have it repaired", lambda name=name, why=why: (doctor_closes(), emit("fill", f"The kit {name} does not run: {why}. Repair it."))))
def doctor_closes():
  doctor_own.open = False
  if p := doctor_list(): p.end(None)

def settings_():
  """What the files of settings hold that cannot count, all of one kit as one row."""
  known, rows = {k["key"] for k in me.config["keys"]}, {}
  for w in me.config["wrong"]:
    if w["key"] == "trust": continue
    key = ".".join(w["key"].split(".")[:2]) if w["why"].startswith("no kit has") else w["key"]
    rows.setdefault((w["file"], key or w["line"]), (key, w))
  for (file, _), (key, w) in rows.items():
    opens = lambda file=file: do("open", file)
    place = "/".join(homed(file).split("/")[-2 if file.endswith("/kit.toml") else -1:]) + f" line {w['line']}" * bool(w["line"])
    name, why = (key, f"{w['why'].rstrip('.')}  ({place})") if key else (place, w["why"])
    if not key: yield wrong_(name, why, "read it again", run="/reload", also=("open file", opens))
    elif w.get("unknown"): yield wrong_(name, f"{why}. A newer furb may know it", "open file", opens, sure=False)
    elif key in known: yield wrong_(name, why, "use the default", run=f"/config {key} default", also=("open file", opens))
    else: yield wrong_(name, why, "comment it out", run=f"/mend_setting key={key} {file}", also=("open file", opens))

def machine_():
  """What the machine of the session lacks."""
  got = look(kit="starters", said=MACHINE)
  if not got: return
  if "why" in got: yield wrong_("This machine", got["why"], "look again", doctor_anew); return
  gb = got["free"] / 1e9
  if gb < 10 and got["free"] < got["all"] / 20: yield wrong_("Disk", f"{gb:.1f} GB are free. " + ("Commands and builds fail once it is full" if gb >= 1 else "Commands fail, and furb may lose what it cannot write"), "look again", doctor_anew, sure=gb < 1)
  if not got["writes"]: yield wrong_("Home of furb", f"nothing can be written in {homed(got['home'])}", "look again", doctor_anew)
  if got["git"]: yield wrong_("git", f"{got['git']}. /changes, /rewind and /install need it", *(("install it", None, f"/run print(await bash({got['gets']!r}, ok=None))") if got["gets"][:4] != "sudo" and got["gets"] else ("copy the command", lambda: (copy(got["gets"]), notice(f"copied: {got['gets']}"))) if got["gets"] else ("look again", doctor_anew)))
def doctor_anew():
  """Ask all of it once more. What stands here stays until the answer, so a key that he presses meanwhile finds its row."""
  for key, one in seen.items():
    if key.startswith('{"kit": "starters", "said": {"part": "machine"') or key == json.dumps({"models": True}): one["at"] = 0
  doctor_had.old, doctor_had.since = doctor_look(), me.now
def doctor_look(): return seen.get(json.dumps({"kit": "starters", "said": MACHINE}), {}).get("got")

def found_():
  """All that is wrong, what stops an agent first."""
  if not me.linked: yield wrong_("The session", me.why or "it does not answer", "restart it", run="/restart")
  for agent, why in halted: yield wrong_(agent, "it stands still: " + short(plain(why).strip().split("\n")[-1], 200), "restart the session", run="/restart")
  yield from models_()
  if me.config.get("waits"): yield wrong_("This folder", "it brings settings or kits, which count once you say yes", "look at them", run="/config trust", sure=False, goes=True)
  yield from kits_()
  yield from settings_()
  yield from machine_()
  for one in show("checks") or []:
    if one.get("why"): yield wrong_(**one)

def works_():
  """What works, in a few words."""
  got, every = look(kit="starters", said=MACHINE) or {}, look(models=True)
  on = sum(k["value"] is True for k in me.config["keys"] if re.fullmatch(r"kits\.[^.]+\.on", k["key"]))
  yield many(sum(bool(one["ready"]) for one in every), "model")
  yield many(on, "kit")
  if not any(w["key"] != "trust" for w in me.config["wrong"]): yield "settings"
  if got.get("git") == "": yield "git"
  if "free" in got and got["free"] >= min(1e10, got["all"] / 20): yield f"{got['free'] / 1e9:,.0f} GB free"
  yield from (one["name"] for one in show("checks") or [] if not one.get("why"))

def doctor_list(): return next((d for d in dialogs if getattr(d, "only", "") == "Doctor"), None)
def doctor_row(one):
  asked, why = me.now - doctor_had.sent.get(one["name"], -99) < 20, one["why"].split(". They answer for ")[0]  # each model that could answer stands in the list of models
  if asked: again(1)
  def does(act=one["does"]): doctor_had.sent[one["name"]] = me.now; act()
  got = deed(one["name"], does, about=why[:1].upper() + why[1:], group="Doctor", rare=True, stays=not one["goes"], tells=("repairing" if asked else "" if me.width < 90 else one["run"].split(" ")[0] or one["says"], ""), says=(one["says"], one["also"][0] if one["also"] else ""), also=one["also"] and one["also"][1])
  got.under = "To repair" if one["sure"] else "Worth a look"
  return got

@wrap("deeds")
def _(below):
  """What is wrong stands alone. Once nothing is, one row says what works, so a person sees that it was looked at."""
  if not (p := doctor_list()): return below
  if not me.config["keys"]: again(0.3); return below
  p.kept.setdefault("To repair", 0); p.kept.setdefault("Worth a look", 1)
  rows = [doctor_row(one) for one in found_()]
  if rows: return [*(below or []), *rows]
  if me.linked and (look(kit="starters", said=MACHINE) is doctor_had.old or not look(models=True)) and me.now - doctor_had.since < 10: again(0.5); return [*(below or []), deed("Looking", lambda: None, group="Doctor", rare=True, stays=True, tells=("", ""), says=("", ""))]
  one = deed("All works", doctor_anew, about=", ".join(works_()), group="Doctor", rare=True, stays=True, tells=("", ""), says=("look again", ""))
  return [*(below or []), one]

@command
def doctor(find=""):
  """See what does not work here, and repair it by one press"""
  doctor_anew()
  doctor_own.open = True
  show("lists", "Doctor", "Search what does not work", find)
known_as("doctor", "health", "diagnose", "problems", "status", "repair")

@on("key", "type", "click")
def _(*_):
  p = doctor_list(); doctor_own.open = bool(p)
  if p: doctor_own.find = p.value
@on("drawn")
def _(*_):
  """A repair can load the kits anew, which ends each list: his comes back."""
  if doctor_own.open and not doctor_list() and not dialogs: show("lists", "Doctor", "Search what does not work", doctor_own.find); doctor_list().on = doctor_own.on; again(0)
  if (p := doctor_list()) and p.on != doctor_own.on: doctor_own.on = p.on

@on("line", "key", "drawn")
def hears_(*_):
  """Why a kit is off is told in a notice alone, which a slow machine can end before the first frame. So it is kept as soon as anything comes."""
  for said, *_ in notices:
    if (m := re.match(r"window\.py of (\w+) has an error, so it is off until it changes: ", said)) and doctor_own.drawn.get(m[1]) != said[m.end():]: doctor_own.drawn = {**doctor_own.drawn, m[1]: said[m.end():]}
hears_()

# /import: what another program holds in this project and furb can take over. Each change stands there whole before it is written, and /import undo takes all of it back

import_own = state("adopt", open=False, on=True, talks=False, find="", page="", up=0, more=False, last=None, sent={}, took=None)  # sent: what a command of his does now, by the id of the proposal, as (when, what, the proposal as he saw it), so its page stands still and a kit that begins anew knows it. took: the words that he searched by when he took one. talks: the list holds the sessions of other programs alone. last: what the folder gave, so nothing goes from the screen while it is read again, also when a setting loads the kits anew
import_had = types.SimpleNamespace(wrong={}, said="", since=0.0, got=None, old=None, told=False)  # wrong: why it was not done, till he asks again, and said the last answer. got: the last answer, and old the one before he asked again at since. told: a command of his ended, and what it did is read
KEYS_ = "kits.guard.rules", "kits.guard.on", "kits.guard.keeps", "kits.guard.others", "kits.mcp.on", "kits.mcp.servers", "kits.memory.also"  # those of _KEYS in agent.py
FIRST_ = "furb can take over"  # its rows are the ones that wait for him
UNDOES, WRITES = "Taking it back", "Writing"
HEADS = {"kits.guard.rules": "Commands", "kits.guard.on": "The rules hold", "kits.mcp.servers": "Servers", "kits.mcp.on": "Agents can use them"}  # shorter than the names of the settings, below the title of a change
ASKS = "$import-project Look at how this project works and propose in /import what furb can take over or do better here."

def got_():
  """What stands in the folder of the session, by the settings of now. A proposal of an agent can name more settings, and look.py then says it all once more."""
  more = [key for one in (import_own.last or {}).get("kept", {}).get("proposed", {}).values() for key, *_ in one["sets"]]
  names_ = {*KEYS_, *more}
  got = look(kit="starters", said={"part": "project", "keys": {k["key"]: [k["value"], k["file"] or ""] for k in me.config["keys"] if k["key"] in names_}})
  if got and got is not import_had.got:
    import_had.got = import_own.last = got
    if import_had.told: import_had.told = False; import_own.sent = {}
  return import_own.last
def import_anew():
  for key, one in seen.items():
    if key.startswith(('{"kit": "starters", "said": {"part": "project"', '{"kit": "starters", "said": {"part": "sessions"')): one["at"] = 0
  import_had.old, import_had.since = import_had.got, me.now
def reads_(else_=""): return "Reading it again" if import_had.got is import_had.old and me.now - import_had.since < 10 else else_
def every_(): got = got_() or {}; return [*got.get("found", []), *got.get("left", [])]
def page_():
  """The proposal of the open page. While it is written it stands as he saw it, since each setting that is in place leaves the difference."""
  return import_own.sent[import_own.page][2] if works_on(import_own.page) else next((one for one in every_() if one["id"] == import_own.page), None)
def import_list(): return next((d for d in dialogs if getattr(d, "only", "") == "Import"), None)

def sends(line, does, *ids):
  """Send a command for him, and show at its rows what it does meanwhile."""
  now_ = {one["id"]: {**one, "told": place_(one)} for one in every_()}
  import_own.sent = {**import_own.sent, **{id: [me.now, does, now_.get(id)] for id in ids}}
  for id in ids: import_had.wrong.pop(id, None)
  send(command=line, to=view.agent)
def place_(one):
  """Which of those that wait for him it is, as 1 of 3."""
  ids = [each["id"] for each in (got_() or {}).get("found", [])]
  return f"{ids.index(one['id']) + 1} of {len(ids)}" if len(ids) > 1 and one["id"] in ids else ""
def takes(*those): import_own.took = import_own.find; sends(f"/take_import at={time.strftime('%Y-%m-%d', time.localtime(me.now + me.offset))} " + " ".join(f"{one['id']}:{one['sha']}" for one in those), WRITES, *[one["id"] for one in those])
def works_on(id):
  """What a command of his does to this one at the moment, or ""."""
  at, does, one = import_own.sent.get(id, (-99, "", None))
  if me.now - at >= 60: return ""
  if does != WRITES or not one: return does
  again(0.5)
  those, holds = [each for when, _, each in import_own.sent.values() if when == at and each], {k["key"]: k["value"] for k in me.config["keys"]}
  wrote = {a.words[0] for a in calls.values() if a.kind == "write" and a.end and a.at >= at - 1}
  steps = [holds.get(key) == value for each in those for key, value, _ in each["sets"]] + [any(path.endswith(name) for path in wrote) for each in those for name in each["files"]]
  return f"{does} {min(sum(steps) + 1, len(steps))} of {len(steps)}"
def import_closes():
  import_own.open, import_own.page = False, ""
  for p in [p for p in dialogs if p is import_list() or type(p).__name__ == "Offer"]: dialogs.remove(p)
def changes(one): import_closes(); emit("fill", f"Change the proposal “{one['title']}” of /import: ")
def asks_(): import_closes(); send(say=ASKS, to=view.agent)

def heads_(said):
  """Where the lines below it go: a setting by its name for people, or a file."""
  key, _, at = said.partition(" in ")
  if key in HEADS: return text((HEADS[key], "bold"), (f"  {said}", "faint"), lead="  ", cut=True)
  title = next((k["title"] for k in me.config["keys"] if k["key"] == key and k.get("title")), "")
  return text((title or said, "bold"), (f"  {said}" * bool(title), "faint"), lead="  ", cut=True)

def turns_(said, how):
  """A kit that goes on or off, in one row."""
  key, was, now_ = said.partition(" in ")[0], *how.split(" > ")
  return text((HEADS.get(key) or f"The kit {key[5:-3]}", "bold"), (f"  {was} ", "dim"), icon("next"), (now_, "good" if now_ == "on" else "bad"), (f"  {said}", "faint"), lead="  ", cut=True)

class Offer(View):
  """One change, whole: why, and each line that it writes. enter takes it."""
  back = "back"
  def sheet(self):
    if not (one := page_()): return sheet("Import", text(("This is no longer proposed" if import_own.last else "Reading this project", "dim"), lead="  "))
    wrong = import_had.wrong.get(one["id"], "")
    rows, high = one["diff"].split("\n"), max(4, me.height - 20 - len(one["not"]) - 4 * bool(wrong))
    rows = [each for n, row in enumerate(rows) for each in ([""] * (n > 0 and row[:2] in ("@ ", "= ")) + ([row + "\n" + rows[n + 1]] if row[:2] == "= " else [] if n and rows[n - 1][:2] == "= " else [row]))]  # how a switch stands goes into its own row
    import_own.up = max(0, min(import_own.up, len(rows) - high))
    lines = [heads_(row[2:]) if row[:2] == "@ " else turns_(*row[2:].split("\n")) if row[:2] == "= " else text((row, {"+": "good", "-": "bad"}.get(row[:1], "dim")), lead="  ", cut=True, role="code") for row in rows[import_own.up:import_own.up + high]]
    more = len(rows) - import_own.up - high; import_own.more = more > 0
    under = [text((f"{many(more, 'more line')} below", "faint"), lead="  ")] * (more > 0) + ["", *[text((f"Not taken: {why}", "warn"), lead="  ", measure=READS) for why in one["not"]]] * bool(one["not"]) + ["", text((wrong, "bad"), lead="  ", measure=READS)] * bool(wrong)
    return sheet(one["title"], text(one["why"], lead="  ", measure=READS), "", *lines, *under, told=one["told"] if "told" in one else place_(one))
  def move(self, by): import_own.up += by
  def foot(self):
    """What goes on takes the place of the keys, as many rows as they had, so the page above does not move."""
    below = super().foot()
    return column(text((does, "dim"), lead="  "), *[""] * (len(below[2]) - 1 if below[0] == "c" else 0)) if (does := works_on(import_own.page)) else below
  def __call__(self, name, *x): return super().__call__(name, *x) if not works_on(import_own.page) or name in ("esc", "ctrl+c", "q") or name in STEPS else None
  def keys(self):
    if not (one := page_()): return []
    left = [each for each in got_()["found"] if each["id"] != one["id"]]
    out = one["id"] in [each["id"] for each in got_()["left"]]
    keys_ = [("enter", "take", lambda: takes(one)), ("c", "change", lambda: changes(one)), ("l", "propose again" if out else "leave", lambda: (sends(f"/leave_import id={one['id']}" + " on=no" * out, "Bringing it back" if out else "Leaving it out", one["id"]), self.end()))]
    return keys_ + [("a", f"take all {len(left) + 1}", lambda: takes(one, *left))] * bool(left and not out) + [("pagedown", "read on", lambda: self.move(5))] * import_own.more
  def end(self): super().end(); import_own.page = ""; opens_(); import_list().on = True
def looks(id): import_own.page, import_own.up = id, 0; Offer.open()

def import_row(name, does, about, under, says=("look at it", ""), also=None, stays=True):
  one = deed(name, does, about=about, group="Import", rare=True, stays=stays, tells=("", ""), says=says, also=also, thing=f"import {under} {name}")  # one that was taken is another row than it was
  one.under = under
  return one

@wrap("deeds")
def _(below):
  """What furb can take over comes first, then what only an agent can judge, what was taken and what works already."""
  if not (p := import_list()): return below
  p.counts = lambda those: many(len(those), "session") if import_own.talks else f"{len((import_own.last or {}).get('found', []))} to take"
  if import_own.talks: return [*(below or []), *talks_(30)]
  if not me.config["keys"]: again(0.3); return below
  for n, head in enumerate((FIRST_, "What needs judgment", "Sessions of Claude Code", "Taken", "Left out", "Works already")): p.kept.setdefault(head, n)
  if not (got := got_()): again(0.5); return [*(below or []), import_row("Reading this project", lambda: None, "", "Import", ("", ""))]
  if "why" in got: return [*(below or []), import_row("This project cannot be read", import_anew, reads_(got["why"]), "Import", ("look again", ""))]
  rows = []
  for head, those in (FIRST_, got["found"]), ("Left out", got["left"]):
    for one in those:
      if works_on(one["id"]): again(1)
      rows.append(import_row(one["title"], lambda id=one["id"]: looks(id), import_had.wrong[one["id"]] if one["id"] in import_had.wrong else does if (does := works_on(one["id"])) and does != UNDOES else one["brief"][:1].upper() + one["brief"][1:] if " " in one["brief"].split(",")[0] else one["brief"], head, ("look at it", "take it"), lambda one=one: takes(one)))
  if not got["found"]: rows.insert(0, import_row("Nothing more" if got["taken"] or got["left"] else "Nothing yet", import_anew, reads_(f"All that furb can take over by itself is {'taken' if got['taken'] else 'left out'}" if got["taken"] or got["left"] else "No other program holds something here that furb lacks"), FIRST_, ("look again", "")))
  asks = got["asks"]
  rows.append(import_row("Ask an agent to look", asks_, (" and ".join(filter(None, [", ".join(asks[:-1]), asks[-1]])) if asks else "Habits that a setting or a kit can hold") + ". It proposes and writes nothing", "What needs judgment", ("ask it", ""), stays=False))
  rows += talks_(5)
  rows += [import_row(one["title"], lambda id=one["id"]: sends(f"/undo_import id={id}", UNDOES, id), UNDOES if works_on(one["id"]) == UNDOES else import_had.wrong[one["id"]] if one["id"] in import_had.wrong else time.strftime("On %-d %B", time.strptime(one["at"], "%Y-%m-%d")) if one["at"] else "", "Taken", ("take it back", "")) for one in got["taken"]]
  if got["works"]: rows.append(import_row(", ".join(got["works"]), import_anew, reads_(), "Works already", ("look again", "")))
  if p.saw and p.saw[1] not in [one.thing for one in rows]: p.pick, p.saw = min(p.pick, max(0, len(got["found"]) - 1)), None  # what he took is gone from its place, so the next one is lit, and never a row whose enter takes it back
  return [*(below or []), *rows]

def talks_(most):
  """The sessions that another program holds of this folder, a row each. enter goes on with one here."""
  got = look(kit="starters", said={"part": "sessions", "sessions": 30})
  if got is None: again(0.5); return [import_row("Reading the sessions", lambda: None, "", "Sessions", ("", ""))] if import_own.talks else []
  if "why" in got: return [import_row("The sessions cannot be read", import_anew, got["why"], "Sessions", ("look again", ""))]
  if not got["sessions"] and import_own.talks: return [import_row("No session stands for this folder", import_anew, "Claude Code keeps its own below ~/.claude/projects", "Sessions", ("look again", ""))]
  when = lambda one: "in use there now" if me.now - one["when"] < 120 else time.strftime("%-d %b %H:%M", time.localtime(one["when"] + me.offset))
  return [import_row(one["title"], lambda one=one: (import_closes(), send(command=f"/import_session {one['id'][:8]}", to=view.agent)), " · ".join(filter(None, [when(one), one["last"] if one["last"] != one["title"] else ""])), f"Sessions of {one['program']}", ("go on with it here", ""), stays=False) for one in got["sessions"][:most]]

def opens_():
  import_own.open = True
  if not import_list(): show("lists", "Import", "Search the sessions of this folder" if import_own.talks else "Search what furb can take over", import_own.find)

@command
def import_(what=""):
  """Bring a project from Claude Code, Codex, Cursor or another program. Each change is shown before it is written, and undo takes them back. session goes on with one of Claude Code"""
  if what.strip() == "undo": return sends("/undo_import", UNDOES, *[one["id"] for one in (import_own.last or {}).get("taken", [])])
  if not import_own.open: import_own.last = None
  import_own.talks = what.split()[:1] == ["session"]
  import_own.find = what.strip()[7:].strip() if import_own.talks else what
  import_anew(); opens_()
known_as("import", "migrate", "adopt")

@on("told")
def _(line, said):
  """What a command did stands in the folder now, so it is read again."""
  if re.match(r"/(take|leave|undo)_import\b", str(line)): import_had.told = True; import_anew(); again(0); import_own.page and not Offer.shown() and Offer.open(); goes_on(); import_wrong(plain(str(said)).strip()); finds_()
@on("ran")
def _(line, failed):
  """What was not done says why at its own rows, since the answer stands behind them."""
  if failed and re.match(r"/(take|leave|undo)_import\b", str(line)): import_had.wrong.update({id: import_had.said for id in import_own.sent if id not in import_had.wrong})
def import_wrong(said):
  """Of several that he took at once each has a line, by its title, with 'taken' or why not."""
  first = lambda text: text[:1].upper() + text[1:]
  import_had.said = first(said)
  for one in every_():
    for row in said.split("\n") if one["id"] in import_own.sent else []:
      if row.startswith(f"{one['title']}: ") and not row.startswith(f"{one['title']}: taken"): import_had.wrong[one["id"]] = first(row[len(one["title"]) + 2:].rstrip("."))
def finds_():
  """The words that found what he took would show it alone, where enter takes it back. So they go with it, unless he writes others by now."""
  took, import_own.took = import_own.took, None
  if took and took == import_own.find and not all(id in import_had.wrong for id in import_own.sent):
    import_own.find = ""
    if p := import_list(): p.sets("")
def goes_on():
  """The page of what he took gives way to the next one, and the list comes back after the last."""
  if (p := Offer.shown()) and page_() is None: p.end()

@on("key", "type", "click")
def _(*_):
  p = import_list(); import_own.open = bool(p or Offer.shown())
  if p: import_own.find = p.value
@on("drawn")
def _(*_):
  """A setting that changes loads the kits anew, which ends the list: his comes back, below the page that he reads. A page whose proposal is gone gives way."""
  if import_own.open and not import_list() and not Offer.shown() and not dialogs: opens_(); import_list().on = import_own.on; again(0)
  if (p := import_list()) and p.on != import_own.on: import_own.on = p.on  # what an agent opened has the keys only once he took them
  if Offer.shown() and import_own.last and not page_() and not works_on(import_own.page): Offer.shown().end(); again(0)

@wrap("hides")
def _(below, a):
  """The record that undo needs is no change of his files."""
  return below or a.kind == "write" and "/imports/" in str(a.words[0]) and str(a.words[0]).endswith(".json")

@wrap("talk")
def answers_only(below, i, on=False, high=0):
  """What /import sends for him leaves no row with its digests: the answer names what came of it. The list shows what is left out, so of that no answer stays either. What went wrong stays."""
  if getattr(i, "plain", False) and i.text.startswith(("/take_import ", "/leave_import ", "/undo_import")): return None
  if getattr(i, "answers", False) and i.about.startswith("/leave_import") and not getattr(i, "failed", False): return None
  return below
