"""doctor, in the window: /doctor lists what does not work here, each with why and with the one press that repairs it, and in one row what works."""
own = state("doctor", open=False, find="", drawn={})  # drawn: why the window.py of a kit did not load, which is told once and for some seconds
had = types.SimpleNamespace(sent={}, since=0.0, refused={}, came={}, old=None)  # old: what the machine answered before he asked anew. sent: the repairs that he asked for, by the name of the row, and when. refused: the last text of a kit that no agent took, as (when, its path, why). came: when a kit was last taken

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
    if what == "untaken" and (name := re.search(r"/kits/([^/]+)/", words[0])) and one["at"] > had.refused.get(name[1], (0,))[0]: had.refused[name[1]] = one["at"], words[0], words[1]
    elif what == "kit": had.came[words[0]] = max(one["at"], had.came.get(words[0], 0))

def kits_():
  """The kits that are on and do not run, in the agents or in this window. A file that changed since then was told of again if it still had its fault."""
  stood = {name: one for name, one in had.refused.items() if one[0] > had.came.get(name, 0)}
  at = (look(kit="doctor", said={"files": sorted(one[1] for one in stood.values())}) or {}).get("files", {}) if stood else {}
  blames = lambda name, why: (re.findall(r'(?m)^ *File "(\w+)", line', why) or [name])[-1]  # kits that change at once are refused at once, for the fault of one
  lies = {name: own.drawn.get(name, "its window.py has an error") for name, code in kits.items() if name != "furb" and code.strip() and not any(one[0] == name for one in made)}  # one that loaded gave the window something
  those = {**lies, **{name: plain(why).strip().split("\n")[-1] for name, (when, path, why) in stood.items() if path in at and at[path] <= when and blames(name, why) == name}}
  for name, why in those.items():
    if next((k["value"] for k in me.config["keys"] if k["key"] == f"kits.{name}.on"), False) is not True: continue
    yield wrong_(f"kits.{name}", f"it does not run: {why}", "turn it off", run=f"/config kits.{name}.on false", also=("have it repaired", lambda name=name, why=why: (closes_(), emit("fill", f"The kit {name} does not run: {why}. Repair it."))))
def closes_():
  own.open = False
  if p := list_(): p.end(None)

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
  got = look(kit="doctor", said={})
  if not got: return
  if "why" in got: yield wrong_("This machine", got["why"], "look again", anew_); return
  gb = got["free"] / 1e9
  if gb < 10 and got["free"] < got["all"] / 20: yield wrong_("Disk", f"{gb:.1f} GB are free. " + ("Commands and builds fail once it is full" if gb >= 1 else "Commands fail, and furb may lose what it cannot write"), "look again", anew_, sure=gb < 1)
  if not got["writes"]: yield wrong_("Home of furb", f"nothing can be written in {homed(got['home'])}", "look again", anew_)
  if got["git"]: yield wrong_("git", f"{got['git']}. /changes, /rewind and /install need it", *(("install it", None, f"/run print(await bash({got['gets']!r}, ok=None))") if got["gets"][:4] != "sudo" and got["gets"] else ("copy the command", lambda: (copy(got["gets"]), notice(f"copied: {got['gets']}"))) if got["gets"] else ("look again", anew_)))
def anew_():
  """Ask all of it once more. What stands here stays until the answer, so a key that he presses meanwhile finds its row."""
  for key, one in seen.items():
    if key.startswith('{"kit": "doctor"') or key == json.dumps({"models": True}): one["at"] = 0
  had.old, had.since = look_(), me.now
def look_(): return seen.get(json.dumps({"kit": "doctor", "said": {}}), {}).get("got")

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
  got, every = look(kit="doctor", said={}) or {}, look(models=True)
  on = sum(k["value"] is True for k in me.config["keys"] if re.fullmatch(r"kits\.[^.]+\.on", k["key"]))
  yield many(sum(bool(one["ready"]) for one in every), "model")
  yield many(on, "kit")
  if not any(w["key"] != "trust" for w in me.config["wrong"]): yield "settings"
  if got.get("git") == "": yield "git"
  if "free" in got and got["free"] >= min(1e10, got["all"] / 20): yield f"{got['free'] / 1e9:,.0f} GB free"
  yield from (one["name"] for one in show("checks") or [] if not one.get("why"))

def list_(): return next((d for d in dialogs if getattr(d, "only", "") == "Doctor"), None)
def row_(one):
  asked, why = me.now - had.sent.get(one["name"], -99) < 20, one["why"].split(". They answer for ")[0]  # each model that could answer stands in the list of models
  if asked: again(1)
  def does(act=one["does"]): had.sent[one["name"]] = me.now; act()
  got = deed(one["name"], does, about=why[:1].upper() + why[1:], group="Doctor", rare=True, stays=not one["goes"], tells=("repairing" if asked else "" if me.width < 90 else one["run"].split(" ")[0] or one["says"], ""), says=(one["says"], one["also"][0] if one["also"] else ""), also=one["also"] and one["also"][1])
  got.under = "To repair" if one["sure"] else "Worth a look"
  return got

@wrap("deeds")
def _(below):
  """What is wrong stands alone. Once nothing is, one row says what works, so a person sees that it was looked at."""
  if not (p := list_()): return below
  if not me.config["keys"]: again(0.3); return below
  p.kept.setdefault("To repair", 0); p.kept.setdefault("Worth a look", 1)
  rows = [row_(one) for one in found_()]
  if rows: return [*(below or []), *rows]
  if me.linked and (look(kit="doctor", said={}) is had.old or not look(models=True)) and me.now - had.since < 10: again(0.5); return [*(below or []), deed("Looking", lambda: None, group="Doctor", rare=True, stays=True, tells=("", ""), says=("", ""))]
  one = deed("All works", anew_, about=", ".join(works_()), group="Doctor", rare=True, stays=True, tells=("", ""), says=("look again", ""))
  return [*(below or []), one]

@command
def doctor(find=""):
  """See what does not work here, and repair it by one press"""
  anew_()
  own.open = True
  show("lists", "Doctor", "Search what does not work", find)
known_as("doctor", "health", "diagnose", "problems", "status", "repair")

@on("key", "type", "click")
def _(*_):
  p = list_(); own.open = bool(p)
  if p: own.find = p.value
@on("drawn")
def _(*_):
  """A repair can load the kits anew, which ends each list: his comes back."""
  if own.open and not list_() and not dialogs: show("lists", "Doctor", "Search what does not work", own.find); list_().on = True; again(0)

@on("line", "key", "drawn")
def hears_(*_):
  """Why a kit is off is told in a notice alone, which a slow machine can end before the first frame. So it is kept as soon as anything comes."""
  for said, *_ in notices:
    if (m := re.match(r"window\.py of (\w+) has an error, so it is off until it changes: ", said)) and own.drawn.get(m[1]) != said[m.end():]: own.drawn = {**own.drawn, m[1]: said[m.end():]}
hears_()
