"""starters in the window: what the first page offers to begin with. A press or the arrow down puts one into the input, and nothing is sent before he does."""
draft = state("draft", text="", caret=0)
own = state("starters", rows=[], said="")  # what the last look found, so a window that begins again shows it at once, and the one that stands in the input
SAID = {"cwd": "."}

def look_(): return seen.get(json.dumps({"kit": "starters", "said": SAID})) or {}
def failed():
  """The check of the pull request that failed, when the kit git knows one. Nobody is asked for it here."""
  for key, one in seen.items():
    if '"kit": "git"' in key and '"pull"' in key and isinstance(one.get("got"), dict): return next((name for name, _ in (one["got"].get("checks") or {}).get("bad", [])), "")
  return ""

def room_():
  """How many rows are free below the keys. The page of `opening` begins at two fifths of what it leaves."""
  low, others = 14 if me.height >= 22 else 9, min(3, len([one for one in show("siblings") or [] if one["id"] != me.session and one["name"]]))
  return me.height - 1 - max(1, (me.height - low) * 2 // 5) - low - (2 + others) * bool(others) - 2

def offered():
  """What stands there now: on the first page alone, and gone once he writes words of his own."""
  if not me.shown.get("fresh", me.held.get("fresh")) or me.may != "command" or getattr(draft, "python", False) or draft.text not in ("", own.said) or homeless_(): return []
  those = [*(f"Find out why the check {short(plain(name), 40)} fails, and repair it" for name in [failed()] if name), *map(plain, own.rows)]
  return those[:max(0, min(3, room_()))]
def homeless_(): return not me.folder or me.folder.endswith(f"/{getattr(me, 'session', '')}/files")  # a talk with no folder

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
  return column(below, "", text(("Or begin with", "dim"), lead="  ", right=[("↓  ", "faint")]), *rows)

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
