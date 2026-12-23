"""rewind in the window: /rewind, or esc twice while nothing runs, takes a message back, with the files as they stood. What was left folds into one line."""
draft, held = state("draft", text="", caret=0), state("aside")
moments, places, backs, firsts = {}, {}, {}, {}  # what people said, by mind and row, the mind and the row of each fact, each going back of a mind, and the first item of what was left
pressed = types.SimpleNamespace(at=0.0)

@on("line")
def heard(said):
  if "older" in said: firsts.clear()
  for f in [said["fact"]] if "fact" in said else said.get("older") or []:
    mind, row, words = f["mind"], f["row"], f["said"]
    places[f"n{f['n']}"] = mind, row
    if f["cause"] or f.get("cut"): continue
    match words:
      case ["say", who, to, about, text] if who[:1] == "@" and to != "@people": moments[mind, row] = f["at"], who[1:], text, who == "@" + me.who
      case ["prompt", id, _, text, *_] if "." not in (id or ""): moments.setdefault((mind, row), (f["at"], "", text, False))
      case ["back", to, _, _, given]: backs.setdefault(mind, {})[row] = to, (given or {}).get("undo", row); firsts.clear()

def left(mind):
  """The rows that a mind went back from: the first, the last, and the one that brings them back."""
  gone, upto = [], float("inf")
  while row := max((r for r in backs.get(mind, {}) if r <= upto), default=0):
    to, undo = backs[mind][row]
    gone.append((to, row - 1, undo))
    upto = to - 1
  return gone

def aside(i):
  """The rows of which an item is a part, when its mind went back from them."""
  mind, row = places.get(i.key, ("", 0))
  return next(((mind, *one) for one in left(mind) if one[0] <= row <= one[1]), None)

def folded(below, i):
  """What was left stands as one line, which a click opens."""
  gone = aside(i)
  if not gone: return below
  name = "{} {} {} {}".format(*gone)
  mind, lo, hi, undo = gone
  if gone not in firsts: firsts[gone] = next(one.key for one in items if aside(one) == gone)
  if firsts[gone] == i.key:
    said = sum(1 for m, r in moments if m == mind and lo <= r <= hi)
    line = text((f"{many(said, 'message')} set aside", "dim"), (f"  /rewind {undo} brings it back", "faint"), lead=("▾ " if held.get(name) else "▸ ", "faint"), cut=True, on=f"aside {name}")
    return column("", line, below if held.get(name) else None)
  if held.get(name): return below
  me.laid[i.key] = 0

for sort in "talk", "work", "ask", "note": wrap(sort)(folded)

@wrap("hides")
def keeps(below, a):
  """The kit keeps the files for nobody in particular, so that is seen only once it lasts."""
  return below or a.lasted < 1 and (a.kind == "bash" and "/ furb keeps the files as they are now" in f"/{a.words[0]}".replace("\n#", "/") or a.kind == "files" and "../.git/HEAD" in a.words[0])

@key("click")
def opened(name):
  what, _, which = name.partition(" ")
  if what != "aside": return False
  held[which] = not held.get(which)
  me.dirty = True

class Moment:
  """A message that a mind can go back to."""
  def __init__(self, mind, row, at, who, text, mine): self.mind, self.row, self.at, self.who, self.text, self.mine = mind, row, at, who, text, mine
  def __str__(self): return f"{time.strftime('%H:%M', time.localtime(self.at + me.offset))}  {'' if self.mine or not self.who else self.who + ': '}{'' if self.mind == 'main' else 'to ' + self.mind + ': '}{short(self.text, 120)}"

OLDER = "… look further back"
HOW = {"the talk and the files": "", "the talk alone": " files=no", "the files alone": " talk=no", "nothing: begin a copy there": " copy="}

@command
async def rewind(line=""):
  """Take a message back: the talk, the files or both are as they were before it. esc esc does the same."""
  if line: send(command=f"/rewind {line}", to="main"); return
  while True:
    those = [Moment(*at, *said) for at, said in sorted(moments.items(), key=lambda m: -m[1][0]) if not any(lo <= at[1] <= hi for lo, hi, _ in left(at[0]))]
    older = [OLDER] if me.first > 1 else []
    if not those + older: return notice("nothing was said yet", "warn")
    one = await choose("Go back to before", those + older)
    if one is None: return
    if one != OLDER: break
    first = me.first
    more()
    while me.first == first and me.linked: await asyncio.sleep(0.1)
  how = await choose(f"Take back, from {short(one.text, 40)}", [*HOW])
  if how is None: return
  words, to = HOW[how], ""
  if words == " copy=":
    name = await ask("Name the copy", "again")
    if not name: return
    words, to = words + re.sub(r"\W+", "-", name), f"@{name} "
  send(command=f"/rewind {one.row}{words}", to=one.mind)
  if one.mine and words != " talk=no" and not draft.text:
    draft.text = (to or f"@{one.mind} " * (one.mind != "main")) + one.text
    draft.caret = len(draft.text)

@wrap("foot")
def hint(below):
  if pressed.at <= me.now or draft.text: return below
  again(pressed.at - me.now)
  return text(("esc again takes a message back", "warn"), lead="  ")

@key("esc")
def twice():
  if draft.text or dialogs or any(a.by for a in running() if a.kind != "prompt"): return False
  if pressed.at > me.now: pressed.at = 0.0; return call("/rewind", rewind) or True
  pressed.at = me.now + 1
  return False
