"""shortcuts in the window: /help shows on one screen what he does most and what each sign says, /keys shows what each key does, alt+pageup and alt+pagedown go from one message of a person to the next, and ctrl+l opens what the last command wrote."""
import itertools
view, folds, places, draft = state("view"), state("folds"), state("places"), state("draft", text="", caret=0)
aim = types.SimpleNamespace(key="", tries=0, step=0)  # the message that goes to the top, how often it was put there, and the way when an older page is asked for
own = state("shortcuts", open="", was=None)  # the program and the line whose output ctrl+l opened, and how that program was folded before

# From message to message.

def his(i): return i.sort == "talk" and i.who[:1] == "@" and not getattr(i, "answers", False) and not getattr(i, "plain", False)
def rows_of(i): return me.laid.get(i.key, round(sum(me.laid.values()) / max(len(me.laid), 1)) or 4)

def top():
  """The first thing on the screen, by its place, and how many of its rows are above it."""
  key, skip = places.get(view.agent) or ("", 0)
  at = next((n for n, i in enumerate(items) if i.key == key), len(items) - 1) if key else len(items) - 1
  full = -skip if key else 0
  while at >= 0:
    full += rows_of(items[at])
    if full >= me.room: return at, full - me.room
    at -= 1
  return 0, 0

def leads():
  """Put the message that he goes to on the first row. How tall a thing is that was never drawn is a guess, so it is put there again once that is known."""
  at = next((n for n, i in enumerate(items) if i.key == aim.key), None)
  if at is None: aim.key = ""; return
  aim.tries -= 1
  places[view.agent] = [aim.key, rows_of(items[at]) - me.room]
  emit("shows", view.agent)
  me.dirty = True

def goes(step):
  if view.read or not items: return False
  at, above = top()
  if step < 0: to = next((n for n in range(at if above else at - 1, -1, -1) if his(items[n]) and me.laid.get(items[n].key) != 0), None)
  else: to = next((n for n in range(at + 1, len(items)) if his(items[n]) and me.laid.get(items[n].key) != 0), None)
  if to is None and step > 0: aim.key = ""; press("ctrl+end"); return
  if to is None and behind(): aim.step = step; more(); return
  if to is None: return notice("this is the first message", stay=3)
  aim.key, aim.tries, aim.step = items[to].key, 4, 0
  leads()

@key("alt+pageup")
def before():
  """Go to the message before"""
  return goes(-1)
@key("alt+pagedown")
def after():
  """Go to the next message. Behind the last one, to the newest row"""
  return goes(1)
@on("grown")
def _(many_, place):
  if not many_ and aim.step: step, aim.step = aim.step, 0; goes(step)
@on("laid")
def _(*_):
  if not aim.key: return
  at, above = top()
  if aim.tries <= 0 or (items[at].key == aim.key and not above): aim.key = ""
  else: leads()
@on("key", "type", "wheel", "click")
def _(name="", *_):
  if name[:4] != "alt+": aim.key, aim.step = "", 0  # he goes on by himself

# What the last command wrote.

@key("ctrl+l")
def opens():
  """Open the last output. The same key folds it"""
  if own.open:
    key, line = own.open.rsplit(" ", 1)
    a, was = next((i.call for i in items if i.key == key), None), own.was
    own.open, own.was = "", None
    if a and folds.get(f"{a.agent} {a.name} {line}"):
      pressed(f"more {key}"); folds[key] = was; folds[f"{a.agent} {a.name} {line}"] = False
      return
  for i in reversed(items):
    those = [b for b in programs.get((i.call.agent, i.call.name), ()) if b.kind == "bash" and b.value and str(b.value[1]).count("\n") > 3 and getattr(b, "line", None)] if i.sort == "program" else ()
    if those:
      own.open, own.was = f"{i.key} {those[-1].line}", folds.get(i.key)
      return pressed(f"came {own.open}")
  notice("no command here wrote more than three rows yet", stay=4)

# All keys.

KEYS = {
  "Write": {"enter": "Send. Or take the lit row", "shift+enter": "Begin a new line", "up": "Your message before. Or the row above", "tab": "Take what is offered. Or go to the question", "ctrl+r": "Search what you sent. Enter puts it into the input", "ctrl+y": "Write Python. The same key goes back to words", "ctrl+s": "Save the draft. The same key brings it back", "ctrl+g": "Write in your own editor"},
  "Read": {"pageup": "Half a screen up", "pagedown": "Half a screen down", "alt+pageup": "", "alt+pagedown": "", "ctrl+end": "Go to the newest row", "ctrl+f": "Find in this session", "ctrl+l": ""},
  "Go": {"ctrl+p": "Find all that you can do", "f1": "See what you do most, and what each sign says", "f2": "Choose the model", "f3": "Choose the effort", "f4": "Show what fills the context", "f6": "Change the settings", "ctrl+b": "Show or hide the sidebar", "shift+tab": "Go to the next agent", "f8": "", "ctrl+n": "Begin a new talk. From an empty one, back to the one before", "alt+left": "Go to the view before. In a draft one word back", "alt+right": "Go to the view after. In a draft one word on", "f7": "Begin this window anew. Your draft stays"},
  "Stop": {"esc": "Go one step back. Twice stops the work, or rewinds at rest", "ctrl+c": "Empty the input. Or close what is open", "ctrl+d": "Close the window. Work goes on"},
  "Edit": {"left": "One character back", "right": "One character on. Or take the grey rest", "home": "To the start of the row", "end": "To the end of the row. While you write nothing to the newest row", "ctrl+e": "To the end of the row", "backspace": "Delete the character before", "delete": "Delete the character behind", "alt+backspace": "Delete the word before", "alt+delete": "Delete the word behind", "ctrl+u": "Delete to the start of the row", "ctrl+k": "Delete to the end of the row", "shift+left": "Select with the arrows", "ctrl+x": "Cut what is selected"},
}
NONE = {"type", "paste", "click", "*", "wheelup", "wheeldown", "back", "forward"}  # these are no keys, and the last two are the side buttons of a mouse

def keys_():
  """Each key that does something now, by its group. Those of one function are one row, and a kit says in the first line of its docstring what its key does."""
  those, by = {**sorts("over"), **{one: TAKES.get(one) or REACHES[one] for one in {**REACHES, **TAKES}}, **sorts("key")}, {}
  known = {one: (group, words) for group, all_ in KEYS.items() for one, words in all_.items()}
  for one, f in those.items():
    if one not in NONE and one not in known: by.setdefault(f, []).append(one)
  made, theirs = [], []
  for one, (group, words) in known.items():
    if not (f := those.get(one)): continue
    also = [k for k in by.pop(f, [])]
    made.append((group, one, also, words or said_by(f)))
  for f, (one, *also) in by.items(): theirs.append(("Of your kits", one, also, said_by(f)))
  return [one for one in made if one[0] == "Write"] + theirs + [one for one in made if one[0] != "Write"]
def said_by(f): return (inspect.getdoc(f) or "").split("\n")[0].rstrip(".") or "It says nothing of itself"

@wrap("deeds")
def _(below):
  d = dialogs[-1] if dialogs else None
  if getattr(d, "only", "") == "Keys":
    rows = []
    for group, one, also, words in keys_():
      name, _, about = words.partition(". ")  # a name has 30 columns, and a function can have ten more keys
      about = ". ".join([about] * bool(about) + ["Also " + "  ".join(map(keyed, also))] * bool(also))
      rows.append(deed(name, lambda one=one: press(one, over=True), key=one, about=about, group="Keys", tells=("", keyed(one)), says=("press it", "")))
      rows[-1].under = group
    return [*(below or []), *rows]
  if not isinstance(below, list): return below
  had = {one.key for one in below}
  if not any(map(his, items)): return below
  return below + [deed(name, lambda one=one: press(one), key=one, about=about, group="Here") for one, name, about in (("alt+pageup", "Go to the message before", "Up through what people said here"), ("alt+pagedown", "Go to the next message", "Down through what people said here"), ("ctrl+l", "Open the last output", "All that the last command wrote. The same key folds it")) if one not in had]

@command
def keys():
  """Show what each key does, find one by its words, and press it."""
  show("lists", "Keys", "Search keys")
known_as("keys", "hotkeys", "keybindings", "shortcuts")

# The help: what he does most, by what he wants, and what each sign says.

SIGNS = (SPIN[0], "accent", "Runs now"), ("?", "warn", "Needs you"), ("‖", "warn", "Paused"), ("✗", "bad", "Failed"), ("■", "bad", "Cannot go on"), ("●", "", "Done, and not seen yet"), ("◆", "", "Wrote to you, not read yet")
SHOWN = {"Write": "enter shift+enter up ctrl+r ctrl+y / @ $", "Look back": "pageup alt+pageup ctrl+end ctrl+f ctrl+l", "Go": "ctrl+p shift+tab alt+left ctrl+n ctrl+b", "Steer the work": "f2 f3 f4 f6 esc"}
TYPED = {"/": "Give a command", "@": "Name a file or an agent", "$": "Name a skill", "esc": "Go back. Twice stops the work"}
reads = state("help", first=0)  # the first row that shows, in a window too low for all

def helps(key_):
  """What a key of the help does, once the help is gone."""
  Help.shown().end()
  press("type", key_) if len(key_) == 1 else press(key_, over=True)
click("helps")(helps)

class Help(View):
  """What he does most, on one screen. A key that stands there does its act from there too."""
  def groups(self):
    said = {one: words.partition(". ")[0] for _, one, _, words in keys_()} | TYPED
    return {group: [one for one in those.split() if one in said] for group, those in SHOWN.items()}, said
  def sheet(self):
    those, said = self.groups()
    line = lambda sign_, words, **o: row(text(sign_, w=13), text((words, "dim"), cut=True, grow=True), **o)
    parts = [[text((group, "bold")), *[line(keyed(one), said[one], on="" if one[-5:] == "enter" else f"helps {one}") for one in ones]] for group, ones in those.items()]
    parts.append([text(("Signs", "bold")), *[line((sign_, look_), words) for sign_, look_, words in SIGNS]])
    under = lambda some: [x for part in some for x in ["", *part]][1:]
    rows, wide, high = under(parts), (me.width - 2 * edge() - 7) // 2, max(3, me.height - 11)
    if me.width >= 90: rows = [row(column(left, w=wide), text("", w=3), column(right, w=wide)) for left, right in itertools.zip_longest(under(parts[:2]), under(parts[2:]), fillvalue="")]
    reads.first = max(0, min(reads.first, len(rows) - high))
    return sheet("Help", *rows[reads.first:reads.first + high], told=f"rows {reads.first + 1} to {reads.first + high} of {len(rows)}" if len(rows) > high else "")
  def move(self, by): reads.first += by
  def keys(self): return [("k", "all keys", lambda: (self.end(), keys())), ("ctrl+p", "all commands", lambda: helps("ctrl+p"))]
  def __call__(self, name, *x):
    one = x[0][:1] if name == "type" else name
    if one == "f1": return self.end()
    return helps(one) if one not in ("esc", "up", "pageup", "enter") and any(one in ones for ones in self.groups()[0].values()) else super().__call__(name, *x)

@command
def help():
  """See what you do most, with its key, and what each sign says."""
  if not Help.shown(): reads.first = 0; Help.open()

@wrap("offers")
def _(below):
  mine = [("alt+pageup", "message before", "alt+pageup"), ("alt+pagedown", "next one", "alt+pagedown")] if places.get(view.agent) and any(map(his, items)) else []
  return [*(below or []), *mine] if where.at is None else [*mine, *(below or [])]  # while he reads further up they are what he wants
