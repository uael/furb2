"""rewind in the window: /rewind, or esc twice while nothing runs, takes a message back, with the files as they stood. What was left folds into one line."""
draft, held = state("draft", text="", caret=0), state("aside")
moments, backs, firsts = {}, {}, {}  # what people said, by agent and row, each going back of an agent, and the first item of what was left
pressed = types.SimpleNamespace(at=0.0, put=None)  # when esc was pressed, and the message that went back into the input

@on("line")
def heard(said):
  if "past" in said: firsts.clear()
  for f in [said["entry"]] if "entry" in said else said.get("past") or []:
    agent, row, words = f["agent"], f["row"], f["said"]
    if f["cause"] or f.get("undone"): continue
    match words:
      case ["message", who, to, _, text] if who[:1] == "@" and to != "@people": moments[agent, row] = f["at"], who[1:], text, who == "@" + me.who
      case ["ask", _, _, text, _, who] if who[:1] == "@": moments[agent, row] = f["at"], who[1:], text, who == "@" + me.who
      case ["back", to, _, _, given]: backs.setdefault(agent, {})[row] = to, (given or {}).get("undo", row); firsts.clear()

@on("shows")
def _(agent): firsts.clear()  # each view has its own first item of what was left

def left(agent):
  """The rows that an agent went back from: the first, the last, and the one that brings them back."""
  gone, upto = [], float("inf")
  while row := max((r for r in backs.get(agent, {}) if r <= upto), default=0):
    to, undo = backs[agent][row]
    gone.append((to, row - 1, undo))
    upto = to - 1
  return gone

def aside(i):
  """The rows of which an item is one, when its agent went back from them."""
  agent, _, row = i.key.rpartition(".")
  return next(((agent, *one) for one in left(agent) if one[0] <= int(row) <= one[1]), None)

def folded(below, i):
  """What was left stands as one line, which a click opens."""
  gone = aside(i)
  if not gone or gone[3] in cleared.get(gone[0], ()): return below  # /clear is of the window itself
  name = "{} {} {} {}".format(*gone)
  agent, lo, hi, undo = gone
  if gone not in firsts: firsts[gone] = next(one.key for one in items if aside(one) == gone)
  said = sum(1 for m, r in moments if m == agent and lo <= r <= hi)
  if firsts[gone] == i.key and said:  # else he went back from a note of going back alone, as when he brings his message back
    line = row(text((f"{many(said, 'message')} set aside", "dim"), lead=("▾ " if held.get(name) else "▸ ", "faint"), on=f"undone {name}"), text(("   bring it back" if said == 1 else "   bring them back", "faint"), on=f"undo {agent} {undo}"))
    return column("", line, below if held.get(name) else None)
  if held.get(name) and said: return below
  me.laid[i.key] = 0

for sort in "talk", "program", "ask", "note": wrap(sort)(folded)

@wrap("hides")
def keeps(below, a):
  """The kit keeps the files for nobody in particular, so that is seen only once it lasts."""
  return below or a.lasted < 1 and (a.kind == "bash" and "/ furb keeps the files as they are now" in f"/{a.words[0]}".replace("\n#", "/") or a.kind == "files" and "../.git/HEAD" in a.words[0])

@key("click")
def opened(name):
  what, _, which = name.partition(" ")
  if what == "undo":
    agent, undo = which.split()
    send(command=f"/rewind {undo}", to=agent)
    if draft.text == pressed.put: draft.text, draft.caret = "", 0  # the message stands in the page again
    return True
  if what != "undone": return False  # the draft that waits has a press named aside
  held[which] = not held.get(which)
  me.dirty = True

class Moment:
  """A message that an agent can go back to."""
  def __init__(self, agent, row, at, who, text, mine): self.agent, self.row, self.at, self.who, self.text, self.mine = agent, row, at, who, text, mine
  def __str__(self): return f"{time.strftime('%H:%M', time.localtime(self.at + me.offset))}  {'' if self.mine or not self.who else self.who + ': '}{'' if self.agent == 'main' else 'to ' + self.agent + ': '}{short(self.text, 120)}"

def since(agent, row):
  """How many commands of an agent ran since a row, those that it went back from too: what they did is done."""
  return sum(a.kind == "bash" and bool(a.by) and a.agent == agent and int(re.search(r"\d+$", a.name)[0]) > row for a in calls.values())

OLDER = "… look further back"
HOW = {"the talk and the files": "", "the talk alone": " files=no", "the files alone": " talk=no", "nothing: begin a copy there": " copy="}

@command
async def rewind(line=""):
  """Take a message back: the talk, the files or both are as they were before it. esc esc does the same."""
  if line: send(command=f"/rewind {line}", to="main"); return
  while True:
    those = [Moment(*at, *said) for at, said in sorted(moments.items(), key=lambda m: -m[1][0]) if not any(lo <= at[1] <= hi for lo, hi, _ in left(at[0]))]
    older = [OLDER] if behind() else []
    if not those + older: return notice("nothing was said yet", "warn")
    one = await choose("Go back to before", those + older)
    if one is None: return
    if one != OLDER: break
    more()
    while me.asking and me.linked: await asyncio.sleep(0.1)
  ran = since(one.agent, one.row)
  how = await choose(f"Take back, from {short(one.text, 40)}" + (f". {many(ran, 'command')} ran since, and what {'it' if ran == 1 else 'they'} did elsewhere stays" if ran else ""), [*HOW])
  if how is None: return
  words, to = HOW[how], ""
  if words == " copy=":
    name = await ask("Name the copy", "again")
    if not name: return
    words, to = words + re.sub(r"\W+", "-", name), f"@{name} "
  send(command=f"/rewind {one.row}{words}", to=one.agent)
  if one.mine and words != " talk=no" and not draft.text:
    draft.text = (to or f"@{one.agent} " * (one.agent != "main")) + one.text
    draft.caret, pressed.put = len(draft.text), draft.text

@wrap("foot")
def hint(below):
  if pressed.at <= me.now or draft.text: return below
  again(pressed.at - me.now)
  return text(("esc again takes a message back", "warn"), lead="  ")

def rests():
  """Whether esc twice takes a message back here: else it stops what runs, or leaves a view."""
  return not (draft.text or dialogs or view.agent != "main" or any(a.by for a in running() if a.kind != "ask"))

@wrap("offers")
def _(those): return [*those[:-1], ("esc esc", "take back", "esc"), *those[-1:]] if rests() and any(agent == "main" and mine for (agent, _), (*_, mine) in moments.items()) else those

@key("esc")
def twice():
  if not rests(): return False
  if pressed.at > me.now: pressed.at = 0.0; return call("/rewind", rewind) or True
  pressed.at = me.now + 1
  return False
