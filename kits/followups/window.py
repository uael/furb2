"""followups in the window: alt+enter leaves what he wrote for after the work. It stands above the input until then, and the arrow up takes it back."""
ICONS["edit"] = "↑", "faint"
draft, sent, view = state("draft", text="", caret=0), state("sent"), state("view")
own = state("followups", last={}, who="")  # what waited at the last frame, by agent, and who he is: a window that begins shows it until the session told what is open
its = types.SimpleNamespace(on=False, gone=set(), given=set())  # whether what leaves now waits for the end of the work, what he took back, and what stands in the talk

def can(agent): return me.may == "command" and (any(one["name"] == "queue" for one in me.commands.get(agent) or []) or not me.whole and agent in own.last)
def he(): return "@" + (me.who or own.who)
def works(agent): return any(a.by for a in running(agent))

def all_waits(): return {a.agent: {"those": how["those"], "held": how["held"]} for a in asked_here() if (how := posture(a.words) or {}).get("state") == "queue"}
def waits_for(agent):
  """What waits for the end of the work of an agent, and whether a stop holds it."""
  how = all_waits().get(agent) or ({} if me.whole else own.last.get(agent, {}))
  return [one for one in how.get("those", ()) if (agent, one["id"]) not in its.gone], how.get("held", False)

def named(words): return [one[:2] for one in show("chipped", [plainly(words), ""]) or [[plainly(words), ""]]]  # each name by its sign and ink, and a press on the row edits it
def plainly(words): return " ".join(re.sub(r"!\[([^\]\n]*)\]\([^)\n]*\)", r"\1", re.sub(r"(?s)<pasted lines=\"(\d+)\">.*?</pasted>", r"\1 pasted lines", words)).split())

@key("alt+enter")
def leaves():
  """Leave it for after the work. It waits above the input"""
  if not draft.text.strip() or getattr(draft, "python", False) or not can(view.agent): return False
  its.on = True
  try: press("enter")
  finally: its.on = False

@wrap("says")
def _(below, said):
  """The same way out as by enter, so what he sees and what is kept of it is the same."""
  now_ = below or said
  if not its.on or "say" not in now_: return below
  to, words = fronted(now_["say"])
  if to not in agents: to, words = now_.get("to") or view.agent, now_["say"]
  return {**{k: v for k, v in now_.items() if k != "say"}, "command": f"/queue {words}", "to": to}

@wrap("input")
def stands(below):
  agent = view.agent
  those, held = waits_for(agent)
  fresh = [p["text"][7:] for p in sent.values() if p["text"][:7] == "/queue " and p["line"].get("to") == agent]
  if not below or not those and not fresh: return below
  wide, last = me.width >= 80, those[-1]["id"] if those else 0
  def one_(one):
    mine, on_ = one["who"] == he(), f"{agent} {one['id']}"
    ways = [("   ", ""), (*icon("edit"), f"queue edit {on_}"), ("edit", "faint", f"queue edit {on_}")] * (wide and one["id"] == last) + [("   send now", "faint", f"queue now {on_}")] * wide + [("  ", ""), (*icon(" drop"), f"queue drop {on_}")] if mine and can(agent) else []
    return text(*named(one["text"]), lead=[("queued  " if mine else f"queued by {one['who'][1:]}  ", "dim")], right=ways or None, cut=True, left=2, inset=2, **({"on": f"queue edit {on_}"} if mine and can(agent) else {}))
  rows = [one_(one) for one in those] + [text(*named(words), lead=[("queued  ", "dim")], cut=True, left=2, inset=2) for words in fresh]
  more = [text((f"{len(rows) - 3} more", "faint"), lead="  ", left=2)] if len(rows) > 3 else []
  why = [text(("They wait for your next message, since you stopped the work" if len(rows) > 1 else "It waits for your next message, since you stopped the work", "faint"), cut=True, left=2, inset=2)] if held and those else []
  return column(*rows[-3:], *more, *why, "", below)

def takes(agent, id, words=""):
  """Take one out of the queue. With words they stand in the input again."""
  its.gone.add((agent, id))
  send(command=f"/unqueue {id}", to=agent)
  if words: emit("fill", f"@{agent} " * (agent != view.agent) + words)
  me.dirty = True

@on("drawn")
def _(*_):
  if me.whole and (now_ := all_waits()) != own.last: own.last, own.who = now_, me.who

@key("up")
def back():
  if draft.text or getattr(draft, "python", False) or getattr(draft, "back", 0) or any(a.agent == view.agent for a in questions()) or not can(view.agent): return False
  mine = [one for one in waits_for(view.agent)[0] if one["who"] == he()]
  if not mine: return False
  takes(view.agent, mine[-1]["id"], mine[-1]["text"])

@click("queue")
def _(rest):
  what, agent, id = rest.split(" ")
  one = next((one for one in waits_for(agent)[0] if one["id"] == int(id)), None)
  if not one: return
  if what == "edit" and draft.text: return notice("send or save what you write first", "warn", 4)
  takes(agent, one["id"], one["text"] if what == "edit" else "")
  if what == "now": send(say=one["text"], to=agent)
@tip("queue")
def _(rest): return {"edit": f"The agent gets this once its work is done. Click or press {keyed('up')} to take it back into the input", "now": "Send it now, while the agent works", "drop": f"Take it out of the queue. {keyed('up')} in the input finds its words again"}[rest.split(" ")[0]]

@on("told")
def late(line, said):
  if line[:9] == "/unqueue " and said[:8] == "Too late": notice("too late to take it back, so what you send now is a new message", "warn")

@on("line")
def heard(said):
  """What was given after the work stands in the talk as the message of who wrote it, at the moment when the agent got it."""
  for f in [said["entry"]] if "entry" in said else said.get("past") or said.get("open") or []:
    how = posture(f["said"][2:]) if f["said"][0] == "ask" and f["said"][2] == "@people" else None
    if not how or how["state"] != "queue" or not (gave := how.get("gave")) or f.get("undone") or (key := f"{f['agent']}.{f['row']}") in its.given: continue
    its.given.add(key)
    put("talk", f["at"], f"{key}.gave", f["agent"], who=gave["who"], text=gave["text"], to=f["agent"] if f["agent"] != me.first else "", about="", mine=gave["who"] == he())

@wrap("talk")
def quiet(below, i):
  """The rows above the input say what these two did, so the talk has no line of them. A refusal stands there."""
  line = str(i.about if getattr(i, "answers", False) else i.text)
  if not line.startswith(("/queue ", "/unqueue ")) or getattr(i, "failed", False) and "Too late" not in i.text: return below
  me.laid[i.key] = 0

@wrap("offers")
def _(below): return [("alt+enter", "after the work", "alt+enter"), *(below or [])] if draft.text and not getattr(draft, "python", False) and draft.text[:1] != "/" and works(view.agent) and can(view.agent) else below
known_as("queue", "followup", "follow-up")
