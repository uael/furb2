"""starters in the window: what the first page offers to begin with. A press or the arrow down puts one into the input, and nothing is sent before he does. Its row of the input also says how many kits work here, and a press on that, or /kits, turns each on or off."""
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
  low, others = 15 if me.height >= 24 else 9, min(3, len([one for one in show("siblings") or [] if one["id"] != me.session and one["name"]]))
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

# The kits that work here, chosen before the first words as the project and the model are.

powers = state("powers", front=[], open=False, find="")  # front: those that were on as he opened the list, which stands open with the words in find
had = types.SimpleNamespace(sent={})  # what he asked for a moment ago, by kit, as whether it goes on, and when
def list_(): return next((one for one in dialogs if getattr(one, "only", "") == "Kits"), None)
@on("key", "type", "click")
def _(*_):
  p = list_(); powers.open, powers.find = bool(p), p.value if p else ""
@on("drawn")
def _(*_):
  """A kit that goes on or off begins the widgets anew, which ends each list: his comes back, for the next one."""
  if powers.open and not list_(): show("lists", "Kits", "Search kits by name or by what they are for", powers.find); again(0)

def switches():
  """Each kit as (its name, its title, what it is for, whether it is on). What he just chose counts until the session has it."""
  rows = []
  for k in me.config["keys"]:
    if not (one := re.fullmatch(r"kits\.([^.]+)\.on", k["key"])): continue
    want, at = had.sent.get(one[1], (None, -99))
    if want is not None and want != bool(k["value"]) and me.now - at < 20: again(1)
    else: want = bool(k["value"])
    rows.append((one[1], k.get("title") or one[1], k["about"].split("\n")[0], want))
  return rows

def flips(name, on):
  if me.may != "command": return notice("you can read here, and turn no kit on or off", "warn")
  had.sent[name] = on, me.now
  send(command=f"/config kits.{name}.on {'yes' if on else 'no'}", to=me.first)

@wrap("deeds")
def _(below):
  """Those that were on as he opened the list come first, and none moves while he turns them: a second enter would meet another one."""
  if not list_(): return below  # the search of all has each as a setting already
  rows = sorted(switches(), key=lambda row: (row[0] not in powers.front, row[1].lower()))
  return [*(below or []), *(deed(title, lambda name=name, on=on: flips(name, not on), about=about, group="Kits", rare=True, tells=("on", "", "good") if on else ("off", "", ""), stays=True, says=("turn off" if on else "turn on", "")) for name, title, about, on in rows)]

@command
def kits_(find=""):
  """See what furb can do here, each power as a kit, and turn it on or off"""
  powers.front, powers.open, powers.find = [name for name, _, _, on in switches() if on], True, find
  show("lists", "Kits", "Search kits by name or by what they are for", find)

@wrap("steers")
def _(below, agent, person):
  """Before the first words the row of the input says how many kits work here, where all of it has room: the card of the first page has 76 cells at most, of which 26 say how he writes. A model that he chose first is no word of the talk."""
  if person or not below or not me.known or agent != me.first or any(p["text"] for p in state("sent").values()) or not all(getattr(one, "plain", False) or getattr(one, "answers", False) for one in items) or not (on := sum(row[3] for row in switches())): return below
  for those in (below, [(("effort", *one[1:]) if one[0] == "default effort" else one) for one in below]):
    if sum(len(one[0]) for one in those) + 3 + len(f"{on} kits") <= min(76 if me.shown.get("fresh") else 999, me.width - 8) - 26: return [*those, ("   ", ""), (f"{on} kits", "dim", "kits")]
  return below
@click("kits")
def _(_): kits_()
@tip("kits")
def _(_): return [("click to turn kits on or off", "faint")]
