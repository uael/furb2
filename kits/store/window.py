"""store, in the window: /made lists each change of furb that was made in this session, with what it changes, to keep, alter or drop."""

given = {}  # what he did to one a moment ago, until the session says so. One that draws begins the widgets anew a moment after that, which empties this: a question that he opened before would be lost

def on_(name): return next((bool(one["value"]) for one in me.config["keys"] if one["key"] == f"kits.{name}.on"), False)
def told_(one): return one["about"] or f"It changes {listed_(one['does'])}" if one["does"] or one["about"] else "It says nothing of itself"
def listed_(words): return " and ".join(filter(None, [", ".join(words[:-1]), *words[-1:]]))
def ago_(at):
  s = max(0, me.now - at)
  return "now" if s < 60 else f"{s // 60:.0f}m ago" if s < 3600 else f"{s // 3600:.0f}h ago" if s < 86400 else f"{s // 86400:.0f}d ago"

def does_(one, act):
  """What he chose for one of them. To give it to others takes words that say what it does, so one with none gets those that its code tells."""
  name = one["name"]
  if act == "alter":
    own.open = False
    for p in [p for p in dialogs if type(p).__name__ == "Palette"]: p.end(None)
    return emit("fill", f"Change the kit {name}: ")
  given[name] = act, me.now
  place = {"mine": "mine", "project": "project"}.get(act)
  if place: send(command=f"/make_kit {name} place={place}" if one["about"] else f"/run await make_kit({name!r}, place={place!r}, about={told_(one)!r})", to=me.first)
  else: send(command=f"/make_kit {name}" + " on=no" * (act == "drop"), to=me.first)

@click("made")
async def _(name):
  one = next((one for one in (look(kit="store", said={}) or {}).get("made", []) if one["name"] == name), None)
  if not one: return
  if me.may != "command": return notice("You can read here, and change no kit", "warn")
  ways = {**({"keep it for all my sessions": "mine", "keep it for all who work in this folder": "project"} if on_(one["name"]) else {"try it again": "again"}), "alter it": "alter", **({"drop it": "drop"} if on_(one["name"]) else {})}
  chosen = await choose(f"{one['name']}: {short(told_(one), 60)}", [*ways])
  if chosen: does_(one, ways[chosen])
  if ways.get(chosen) in ("mine", "project"): own.find = ""  # it is no try any more, so it leaves the list
  if chosen != "alter it": made(find=own.find); own.open = True  # the press ended the list, and there he finds the next one

@on("told")
def _(line, *_):
  if "make_kit" in line: seen.pop(json.dumps({"kit": "store", "said": {}}), None)

@wrap("deeds")
def _(below):
  if not list_(): return below
  rows = []
  for one in (look(kit="store", said={}) or {}).get("made", []):
    act, at = given.get(one["name"], ("", 0))
    stands = {"mine": "keeping …", "project": "keeping …", "drop": "dropping …", "again": "turning on …"}[act] if act and me.now - at < 20 and (act in ("mine", "project") or one.get("drawn") or on_(one["name"]) != (act == "again")) else "on" if on_(one["name"]) else "off"
    if stands[-1] == "…": again(1)
    rows.append(deed(one["name"], lambda one=one: opens_(one["name"]), about="   ".join(filter(None, [one["about"], ", ".join(one["does"])])), group="Tries", rare=True, stays=True, tells=(stands, ago_(one["at"])), also=lambda one=one: does_(one, "alter"), says=("keep, alter or drop", "alter")))
  return [*(below or []), *rows]

@command
def made(*, find=""):
  """See what was changed in furb here, to keep, alter or drop each"""
  show("lists", "Tries", "Search what was made in this session", find)

own = state("made", open=False, find="")
def opens_(name): own.find = list_().value; pressed(f"made {name}")
def list_(): return next((d for d in dialogs if getattr(d, "only", "") == "Tries"), None)
def keeps_():
  own.open = bool(list_())

@on("key", "type", "click")
def _(*_): keeps_()

@on("drawn")
def _(*_):
  """A kit that goes on or off begins the widgets anew, which ends each list: that of his changes comes back, for the next one."""
  if own.open and not list_():
    made(find=own.find)
    list_().on = True
    again(0)
known_as("made", "tried", "changes of furb")

# A kit that is off, found behind a slash by its name and by that of each of its commands. enter turns it on, and that command then stands in the input.

turning = state("turning", verb="", until=0.0)  # the one that he turned on a moment ago, kept while a kit with a part of the window begins that window anew
def there_(name): return name in sorts("command") or any(name in (c["name"], c.get("kit")) for c in me.commands.get(view.agent, []))

@once
def asleep_():
  off = [(k["key"][5:-3], k) for k in me.config["keys"] if re.fullmatch(r"kits\.[^.]+\.on", k["key"]) and k["value"] is False]
  says = {name: (kit, k, f"Comes with {k.get('title') or kit}") for kit, k in off for name in k.get("commands") or []} | {kit: (kit, k, k["about"].split("\n")[0]) for kit, k in off}
  return {name: ("Off now. " + about, "turn on", lambda name=name, kit=kit, k=k: wakes_(name, kit, k)) for name, (kit, k, about) in says.items() if not there_(name)}
@wrap("asleep")
def _(below): return {**(below or {}), **asleep_()}

def wakes_(name, kit, k):
  turning.verb, turning.until = name, me.now + 20
  notice(f"{k.get('title') or kit}: turning it on", stay=4)
  send(command=f"/config kits.{kit}.on yes" if k["file"] else f"/kit {kit}", to=view.agent)  # what he turned off in a file comes back there alone
@on("drawn")
def _(_):
  if not turning.verb: return
  if turning.until < me.now: turning.verb = ""; return
  if not there_(turning.verb): return again(0.3)
  if not state("draft").text: emit("fill", f"/{turning.verb}")
  turning.verb = ""
