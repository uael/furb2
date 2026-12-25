"""roaming: what he began to write stands in each window of his on this session. The daemon keeps it for him alone, by the line `keep`, and gives it a number, so a client that has not read the newest one never writes over it."""
import types
draft, by, past = state("draft", text="", caret=0, start=None, back=0, held="", python=False, other=""), state("put by", text="", python=False), state("past", said=[])
own = state("roaming", base={}, until="", gone=[])  # base: what the daemon held as this window last agreed with it. until: the key that the message of this draft will bear. gone: such keys of messages that went out here
link = types.SimpleNamespace(told=False, numbers={}, waits=None, heard="", refused={}, seen={}, at={}, since={})  # what holds for one link alone. heard: the last until that another window said. at and since: when a value changed last, and since when it is not told
RESTS, MOST = 0.4, 2  # seconds after his last key, and while he types on

def next_key(): me.count += 1; return f"{me.id}.{me.count}"
def called(): return f"draft@{me.opened}" if me.opened else "draft"
def of_now(name):
  """What stands here, or None. While he goes through what he sent, his draft is the one that waits for him."""
  if name == "aside": return {"text": by.text, "python": by.python} if by.text else None
  one = {"text": draft.held if draft.back else show("as sent", draft.text), "python": bool(draft.python), "other": draft.other}
  return one if one["text"] or one["other"] else None
def plain_(one): return one and {k: v for k, v in one.items() if k != "at"}

def shows(name, one):
  one = one or {}
  if name == "aside": by.text, by.python = one.get("text", ""), one.get("python", False); return
  old, at = draft.text, draft.caret
  draft.python, draft.other, draft.back, draft.start = one.get("python", False), one.get("other", ""), 0, None
  emit("fill", one.get("text", ""))
  if at < len(old) and draft.text[:at] == old[:at]: draft.caret = at
def lays(one):
  """Words that lost their place wait where ctrl+s finds them, and what waited there goes where the arrows do."""
  if not one["text"].strip(): return
  if by.text and by.text != one["text"]: past.said = [*past.said, "/run " * by.python + by.text]
  by.text, by.python = one["text"], one["python"]

def takes(name, one):
  """What another window of his said, or None once it was sent or dropped."""
  mine, had, theirs, left = of_now(name), own.base.get(name), plain_(one["value"]) if one else None, None
  link.numbers[name] = one["is"] if one else 0
  if one and one.get("until") in own.gone: theirs, left = None, None if one["until"] in state("sent") else {}  # it went out here, and the log does not hold it yet, or never will
  elif name != "aside" and one: own.until = link.heard = one.get("until") or own.until
  elif name != "aside" and own.until == link.heard: own.until = ""  # over, so what he writes next is another message
  if mine == had or not mine: shows(name, theirs) if mine != theirs else None
  elif theirs and mine["python"] == theirs["python"] and theirs["text"].startswith(mine["text"]): shows(name, theirs)
  elif theirs and name == "aside": past.said = [*past.said, "/run " * theirs["python"] + theirs["text"]]
  elif theirs and not (mine["python"] == theirs["python"] and mine["text"].startswith(theirs["text"])): lays(theirs)
  own.base = {**own.base, name: theirs or left}

@on("line")
def _(said):
  match said:
    case {"keeps": those}:
      if not link.told: link.told, own.until, those = True, "", {**dict.fromkeys([called(), "aside"]), **those}  # the first one is whole, so what it lacks is over
      for name in (called(), "aside"):
        if name in those: takes(name, those[name])
    case {"kept": key, "is": number} if link.waits and link.waits[0] == key:
      _, name, value, _, until = link.waits
      link.waits, link.numbers[name], own.base = None, number if value else 0, {**own.base, name: None if until in own.gone else value}
    case {"kept": key} if key in own.gone and "row" not in said and link.numbers.get(called()): own.base = {**own.base, called(): {}}  # as /allow: no log holds this key, so the daemon learns from here alone that the draft is over
    case {"refused": key} if link.waits and link.waits[0] == key:
      link.refused[link.waits[1]], link.waits = link.waits[2:], None  # said again once one of the three is another

@on("linked", "lost")
def _(*_): link.told, link.waits, link.heard, link.numbers, link.refused = False, None, "", {}, {}

def until_(name): return "" if name == "aside" else own.until
def due(name):
  """When this one is to be told, or None."""
  value = of_now(name)
  if value != link.seen.get(name): link.seen[name], link.at[name] = value, me.now
  if value == own.base.get(name): link.since.pop(name, None); return None
  since = link.since.setdefault(name, me.now)
  if not link.told or link.waits or link.refused.get(name) == (value, link.numbers.get(name, 0), until_(name)): return None
  return min(link.at.get(name, 0) + RESTS, since + MOST)

@wrap("side")
def _(below):
  for at in filter(None, map(due, (called(), "aside"))): again(max(0.1, at - me.now))
  return below
@on("drawn")
def _(*_):
  for name in (called(), "aside"):
    if (at := due(name)) is None or at > me.now: continue
    value, key = of_now(name), f"{next_key()}.keep"
    if name != "aside" and not own.until: own.until = next_key()
    link.waits = key, name, value, link.numbers.get(name, 0), until_(name)
    link.since.pop(name, None)
    do("send", {"key": key, "keep": name, "value": value and {**value, "at": me.now}, "was": link.waits[3], **({"until": link.waits[4]} if value and link.waits[4] else {})})

@wrap("says")
def _(below, said):
  """The message that he wrote bears the key of its draft, so it ends that draft in each window as the log holds it."""
  now_ = below or said
  words = next((str(now_[k]) for k in ("say", "command", "value") if k in now_), None)
  if words is None or not me.acting or draft.text and show("as sent", draft.text).strip() not in words or not own.until: return below
  key, own.until = own.until, next_key()
  own.gone, own.base = [*own.gone[-20:], key], {**own.base, called(): None}
  return {**now_, "key": key}
