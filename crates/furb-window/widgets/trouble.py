# What went wrong before anything could begin: one sentence, the place, and what helps.

WAYS = "In a terminal, `furb rollback` opens this session with the furb of before."

def failed_at(why):
  """The last line of a trace, which says what failed, and where that was. Any other reason is its own sentence."""
  if "Traceback (most recent call last)" not in why: return why, None
  said = next(line.strip() for line in reversed(why.splitlines()) if line.strip())
  places_ = re.findall(r'File "([^"<]+)", line (\d+)', why)
  return said, ":".join(places_[-1]).replace("furb:", "engine.py:") if places_ else None

def sentence(agent, why):
  said, at = failed_at(why)
  if said == why: return [text((f"{agent} stands still: {why}", "bad"), lead=("■ ", "bad"))]
  whole = trouble.whole == agent
  return [text((f"{agent} cannot go on: {said}", "bad"), lead=("■ ", "bad")), text((homed(at), "dim"), lead="  ") if at else None, text(*inline(WAYS), lead="  "),
    text((f"{'▾' if whole else '▸'} all of it", "dim"), lead="  ", on=f"trace {agent}"), text((why.strip(), "dim"), lead="    ") if whole else None]

trouble = types.SimpleNamespace(whole=None)
@click("trace")
def _(agent): trouble.whole = None if trouble.whole == agent else agent
@tip("trace")
def _(agent): return [("Click to fold it again" if trouble.whole == agent else "Click to read each step that led there", "dim")]

def mistakes():
  """What is wrong in the settings and somebody has to mend. A name that a project shares and this furb does not know yet is no mistake of his, and what waits for his trust has a row of its own that asks him."""
  return [w for w in me.config["wrong"] if not w.get("unknown") and w["key"] != "trust"]

def misread():
  """Each line of the settings that cannot be, with the click that reads the files again."""
  those, newer = mistakes(), [w for w in me.config["wrong"] if w.get("unknown")]
  rows = [text((f"This furb does not know {newer[0]['key'] if len(newer) == 1 else many(len(newer), 'setting')} yet: ", "dim"), (homed(newer[0]["file"]), "dim", f"file {newer[0]['file']}"), lead="  ", cut=True)] if newer else []
  if not those: return rows
  for w in those[:3]:
    file = homed(w["file"])
    rows += [text((f"Could not read {file.rpartition('/')[2]}{f', line {w["line"]}' if w['line'] else ''}: {w['key'] + ': ' if w['key'] else ''}{w['why']}", "bad"), lead=("■ ", "bad"), most=3), text((file + f":{w['line']}" * bool(w["line"]), "dim"), lead="  ", cut=True)]
  return [*rows, *[text((f"and {len(those) - 3} more, which /config names", "dim"), lead="  ")] * (len(those) > 3), text(("Fix this, then click here to load it again", "accent"), lead="  ", on="reread")]
@click("reread")
def _(_name): order("/reload")
@tip("reread")
def _(_name): return [("Read the settings again. All other lines hold meanwhile", "dim")]

@wrap("requests")
def _(below):
  """The agents that stand still, and the settings that could not be read, above the input."""
  rows = [*misread(), *[line for agent, why in halted for line in sentence(agent, why)]]
  return column(*rows, below) if rows else below
# A session that is there and says nothing: what he sent waits, so he reads since when, and one press begins it again. Nothing of it is lost, since all of it stands in its log.
silent = types.SimpleNamespace(runs=None, why="", after=6)
def silent_since():
  """Since when the session owes him a word on what he sent, or None. One that reads its log says nothing either, so the time counts from its last word."""
  late = [one["at"] for one in state("sent").values() if not one["got"]] if me.linked else []
  return max(min(late), me.heard, me.tied) if late else None

@wrap("requests")
def quiet_(below):
  since_ = silent_since()
  if since_ is None: silent.why = ""; return below
  if me.now - since_ < silent.after: again(silent.after - me.now + since_); return below
  again(1)
  took = f"  {seconds(int(me.now - since_))}"
  if silent.runs: rows = [text(*shine("Restarting the session", "warn"), lead="  ")]
  elif me.heard < me.tied and me.now - since_ < 60: rows = [text(("The session reads its log", "warn"), (took, "dim"), lead="  ", cut=True)]
  else: rows = [text(("The session does not answer", "warn"), (took, "dim"), *[("   ", ""), ("restart it", "bold accent", "revive")] * (not me.far), lead="  ", cut=True)]
  return column(*rows, text((silent.why, "bad"), lead="  ", most=2) if silent.why else None, below)

def revived(said):
  if said is None: silent.why, silent.runs = silent.runs.why if silent.runs else "", None
@click("revive")
def revive(_name=""):
  if not silent.runs: silent.why, silent.runs = "", Program("restart", revived)
@tip("revive")
def _(_name): return [("End the program that runs this session and begin it again. Its agents go on where they were, and what you sent goes out once", "dim")]
@on("woken")
def _(*_): silent.runs = None

@command
def restart():
  """Begin the program of this session again, as when it does not answer. Its agents go on where they were."""
  if me.far: return notice("this session runs on another machine: `furb restart` there does it", "warn")
  revive()

@once
def outages():
  """The replies that wait since one provider gives no answer at all, by the moment since when: many agents stand still for one cause, which he reads once."""
  got = {}
  for a in running():
    if a.kind == "reply" and (flow := live.get((a.agent, a.name))) and flow.waits and flow.down: got.setdefault(int(flow.down), []).append((a, flow))
  return got
def out_of(a): return any(a is one for those in outages().values() for one, _ in those)

@wrap("requests")
def out_(below):
  """Each provider that gives no answer, once: whom it holds up, since when and why, the next try, and the press that asks another model."""
  rows = []
  for those in [*outages().values()][:3]:
    names_ = [*dict.fromkeys(a.agent for a, _ in those)]
    said, next_ = those[0][1].waits, min((flow.until for _, flow in those if flow.until), default=0)
    why = said[:end] if (end := said.find("). ") + 1) else re.split(r"[.] ", said)[0]
    again(1)
    soon = f"next try in {seconds(int(next_ - me.now))}" if next_ - me.now >= 1 else "trying again" if next_ else ""
    rows += [text((names_[0] if len(names_) == 1 else many(len(names_), "agent"), "bold"), (" waits" if len(names_) == 1 else " wait", "bold"), (f"   {soon}" if soon else "", "dim"), *[("   ", ""), ("change the model", "accent", "key f2")] * (view.agent in names_), lead=("■ ", "warn"), cut=True), text((why.rstrip("."), "dim"), lead="  ", most=2)]
  return column(*rows, below) if rows else below

def broken():
  """What does not work at this moment, by a name of its own: whom it stops, how one says that it goes again, and why it fails."""
  got = {f"stuck {why}": [[*on], "work again", why] for why, on in causes().items()}
  got.update({f"halted {agent}": [[agent], "work again", failed_at(why)[0]] for agent, why in halted})
  got.update({f"wrong {w['file']}": [[w["file"].rpartition("/")[2]], "can be read again", w["why"]] for w in mistakes()})
  if not me.linked and me.now - me.since >= 10: got["link"] = [["The session"], "answers again", me.why or "its link was lost"]
  return got

faults = state("faults", those={})  # what fails, with its time, until it goes again and he was told so
@on("drawn")
def _(_):
  """What failed goes again: one quiet line says so with what was wrong, once he looks. A try can fail like the one before, so an agent works again only once a reply of it stands for ten seconds or has ended."""
  if not (fails_ := broken()) and not faults.those: return
  those = {**faults.those}
  for key, (who, says, why) in fails_.items():
    had = those.get(key, [[], says, why, me.now, 0])
    those[key] = [[*had[0], *(one for one in who if one not in had[0])], says, why, had[3], 0]  # its agents go again one after the other
  for key, (who, says, why, at, gone) in [*those.items()]:
    if key in fails_: continue
    if not gone: those[key] = [who, says, why, at, me.now]
    tries = says == "work again" and any(a.kind == "reply" and a.agent in who and me.now - a.at < 10 for a in running())
    if not gone or me.now - gone < 2 or tries or not me.focused: again(2); continue
    whom = f"{who[0]} {says.replace('work ', 'works ')}" if len(who) == 1 else f"{many(len(who), 'agent') if len(who) > 3 else ' and '.join([', '.join(who[:-1]), who[-1]])} {says}"
    notice(f"{whom} after {seconds(gone - at)}. What was wrong: {short(re.split(r'[.] ', why)[0], 160).rstrip('.')}", stay=30)
    del those[key]
  if those != faults.those: faults.those = those
@key("f7", over=True)
@command
def refresh():
  """Begin this window anew at once, with your message and your place as they are. f7 does the same."""
  do("anew")
