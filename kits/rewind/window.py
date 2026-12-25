"""rewind in the window: /rewind, or esc twice while nothing runs, goes back to before a message, with the files as they were. What was left folds into one line."""
draft, held = state("draft", text="", caret=0), state("aside")
moments, backs, firsts = {}, {}, {}  # what people said, by agent and row, each going back of an agent, and the first item of what was left
changed_by = {}  # what the commands of an agent changed between two of its replies, by its row, as the kit told it when it kept the files
puts = {}  # since when the files of an agent come back, or 0 once they did, with the row of the command that asked for it: the same rows are heard again when a page of the log comes
pressed = types.SimpleNamespace(at=0.0, row=None)  # when esc was pressed, and what a press in a folded row takes back

@on("line")
def heard(said):
  if "past" in said: firsts.clear()
  for f in [said["entry"]] if "entry" in said else said.get("past") or []:
    agent, row, words = f["agent"], f["row"], f["said"]
    if f.get("undone") and changed_by.pop((agent, row), None): by_.key = None  # a step can be undone after it was seen
    elif words[0] == "done" and words[2] and isinstance(words[2], list) and str(words[2][-1])[:20] == "changed by commands\n" and not f.get("undone"): changed_by[agent, row] = words[2][-1]
    by = puts.get(agent, (0, 0))[1]
    if row > by and (f.get("undone") or words[0] == "reply" or words[0] == "say" and words[3] == f"command{by}"): puts[agent] = 0, by
    if f["cause"] or f.get("undone"): continue
    match words:
      case ["command", *_, line] if row > by and re.match(r"/rewind \w*\d", line) and not re.search(" (files=no|copy=)", line): puts[agent] = f["at"], row
      case ["message", who, to, _, text] if who[:1] == "@" and to != "@people": moments[agent, row] = f["at"], who[1:], text, who == "@" + me.who
      case ["ask", _, _, text, _, who] if who[:1] == "@": moments[agent, row] = f["at"], who[1:], text, who == "@" + me.who
      case ["back", to, _, _, given]: backs.setdefault(agent, {})[row] = to, (given or {}).get("undo", row), (given or {}).get("files"); firsts.clear(); by_.key = None

@on("shows")
def _(agent): firsts.clear()  # each view has its own first item of what was left

def left(agent, upto=float("inf")):
  """The rows that an agent went back from, as it stood after a row: the first, the last, and the one that brings them back."""
  gone = []
  while row := max((r for r in backs.get(agent, {}) if r <= upto), default=0):
    to, undo, _ = backs[agent][row]
    gone.append((to, row - 1, undo))
    upto = to - 1
  return gone

def aside(agent, row):
  """The ways that an agent left and in which a row stands, the outer one first: a way can hold others that were left before it."""
  ways, least, upto = [], 0, float("inf")
  while one := next((one for one in left(agent, upto) if one[0] <= row <= one[1]), None):
    least, upto = max(least, one[0]), one[1]
    ways.append((agent, least, upto, one[2]))
  return ways

def folded(below, i):
  """What was left stands as one line, which a click opens. Each way inside has a line of its own."""
  if i.sort == "talk" and str(i.about if getattr(i, "answers", False) else i.text).startswith(("/revert ", "/unsay ")): return None  # the change itself says it, where he pressed
  if i.sort == "talk" and i.key in unsaid(): me.laid[i.key] = 0; return None
  of = lambda i: aside(m[1], int(m[2])) if (m := re.match(r"(.+)\.(\d+)(\.\D+)?$", i.key)) else []  # a kit names what it puts beside a row by a word after it
  ways, heads = of(i), []
  if not ways or ways[0][3] in cleared.get(ways[0][0], ()): return below  # /clear is of the window itself
  if i.sort == "talk" and not getattr(i, "answers", False) and str(i.text)[:8] == "/rewind ": below = None  # the press by which he left this way, with a row that he never saw
  for deep, way in enumerate(ways):
    agent, lo, hi, undo = way
    name = f"{agent} {lo} {hi} {undo}"
    if way not in firsts: firsts[way] = next(one.key for one in items if way in of(one))
    said = sorted(r for m, r in moments if m == agent and lo <= r <= hi)
    if firsts[way] == i.key and said:  # else he went back from a note of going back alone, as when he brings his message back
      first = next((r for r in said if aside(agent, r)[-1] == way), said[0])  # the words by which he began this way, and not one inside it
      heads.append(row(text(f"“{short(moments[agent, first][2], 38)}”", (f"   {many(len(said), 'message')} rewound", "dim"), lead=["  " * deep, icon("open" if held.get(name) else "folded")], on=f"undone {name}"), text(("   restore", "faint"), on=f"undo {agent} {undo}")))
    if not (said and held.get(name)):
      if not heads: me.laid[i.key] = 0
      return column("", *heads) if heads else None
  return column("", *heads, below) if heads else below

for sort in "talk", "program", "ask", "note": wrap(sort)(folded)

called = types.SimpleNamespace(key=None, keys=set())
def unsaid():
  """The messages that a person called back, by their key, from his press on. One that was refused stands there again."""
  asked = [(p["line"].get("to"), p["line"].get("command") or "") for p in state("sent").values()]
  if called.key != (key := (len(orders), len(every), asked)):
    those = {f"{agent}.{line[7:]}" for agent, line in [*asked, *((agent, line) for (agent, _), line in orders.items())] if line[:7] == "/unsay "}
    for row, agent in sorted((int(name[7:]), agent) for (agent, name), line in orders.items() if line == "/unsay 0"):  # it took his last words before it
      those |= {f"{agent}.{last}" for last in [max((r for (a, r), (*_, mine) in moments.items() if a == agent and mine and r < row and f"{a}.{r}" not in those), default=0)]}
    called.key, called.keys = key, those and those - {f"{i.agent}.{i.about[7:]}" for i in every if i.sort == "talk" and str(i.about)[:7] == "/unsay " and getattr(i, "failed", False)}
  return called.keys

@wrap("called back")
def _(below, i):
  if one := state("sent").get(i.key):  # no log has it yet, so it has no row: what takes it back goes right behind it
    if not me.linked and one["at"] >= me.since: del state("sent")[i.key]  # it never left this window
    elif not can(i.agent): return below
    else: one["back"] = True; send(command="/unsay 0", to=i.agent)
    me.dirty = True
    return True
  agent, _, row = i.key.rpartition(".")
  if not row.isdigit() or not can(agent): return below
  send(command=f"/unsay {row}", to=agent)
  return True

@on("told")
def late(line, said):
  if line[:7] == "/unsay " and said[:8] == "Too late": notice("too late to take it back, so what you send now is a new message", "warn")

@widget("unqueues")
def _(i):
  """The mark of his message that no agent read yet. A press on it does what the arrow up does."""
  return [("queued", "dim", f"unqueue {i.key}"), (*icon(" drop", "dim"), f"unqueue {i.key}"), ("  ", "")] if i.who == "@" + me.who and i.text[:1] != "/" and can(i.agent) else None

@click("unqueue")
def _(key):
  i = next((i for i in every if i.key == key), None)
  if draft.text: return notice("send or save what you write first", "warn", 4)
  if i and show("called back", i): emit("fill", f"@{i.agent} " * (i.agent != state("view").agent) + i.text)
@tip("unqueue")
def _(key): return f"Nobody read it yet. Click or press {keyed('up')} to take it back into the input"

@wrap("hides")
def keeps(below, a):
  """The kit keeps the files for nobody in particular, so that is no news for him, however long it takes."""
  return below or not a.by and (a.kind == "bash" and "# furb keeps the files as they are now" in str(a.words[0]) or a.kind == "files" and "../.git/HEAD" in a.words[0])

@on("pressed")
def shuts(name):
  if name[:5] == "fold ": pressed.shut = me.now

@key("click")
def opened(name):
  what, _, which = name.partition(" ")
  if what in ("revert", "reverts"):
    agent, line = which.split(" ", 1)
    those = which.removesuffix(" back=yes")
    stays_.why, pressed.row = {k: v for k, v in stays_.why.items() if k != those}, those if what == "reverts" else None
    return send(command=f"/revert {line}", to=agent) or True
  if what == "undo":
    agent, undo = which.split()
    send(command=f"/rewind {undo}", to=agent)
    if draft.text == stays_.put: draft.text, draft.caret = "", 0  # the message stands in the page again
    return True
  if what != "undone": return False  # the draft that waits has a press named aside
  held[which] = not held.get(which)
  me.dirty = True

def commanded():
  """The files that commands changed in this session, the last one behind, as {path: (lines that came, lines that went)}. Agents that work in one folder see the same change, so the one that saw the most of a file counts. A checkout is no work on its files."""
  if by_.key != len(changed_by):
    by_.key, by_.got = len(changed_by), {}
    sums, home = {}, me.folder.rstrip("/") + "/"
    back = {agent: [(lo, hi) for lo, hi, _ in left(agent) if backs[agent][hi + 1][2]] for agent, _ in changed_by}  # the files went back too
    for (agent, at), said in sorted(changed_by.items(), key=lambda one: one[0][1]):
      if any(lo <= at <= hi for lo, hi in back[agent]): continue
      rows, top = said.split("\n\n")[0].split("\n")[1:], said.rstrip("\n").rpartition("\n")[2]
      for more, less, path in [one.split("\t", 2) for one in rows] if len(rows) <= 200 else ():
        path = f"{top}/{path}".removeprefix(home)
        had = sums.pop((path, agent), (0, 0))
        sums[path, agent] = had[0] + int(more.strip("-") or 0), had[1] + int(less.strip("-") or 0)  # a file that is no text has - in place of a number
    for (path, _), one in sums.items(): by_.got[path] = max(by_.got.pop(path, (0, 0)), one, key=sum)
  return by_.got
by_ = types.SimpleNamespace(key=None, got={}, mine=types.SimpleNamespace(key=None, got={}, own={}, read=set()))  # own says of each path whether it is a file that a kit keeps for itself

@widget("altered")
def altered():
  """What the calls that this window has seen changed, for a folder that no kit compares with a commit, as `files_changed` of the side reads it: what an agent wrote itself, then what commands did."""
  mine = by_.mine
  those = [a for a in calls.values() if a.kind == "write" and a.end is not None and not a.error and "/.furb/" not in "/".join(["", *a.words[2:3] * (a.words[0][:1] not in "/~"), a.words[0]])] if mine.key != (key := (len(calls), len(running()), *(by := commanded()))) else ()
  spent = 0
  for a in those:  # a page that opens brings a hundred changes at once, and one step has a bound
    if (a.agent, a.name) in mine.read: continue
    if spent > 20000: key = mine.key; again(0.02); break
    spent += str(a.words[1]).count("\n") + 200; mine.read.add((a.agent, a.name)); show("difference", a)
  if mine.key != key:
    mine.key, net = key, {}
    for a in sorted(those, key=lambda a: a.end):
      if a.words[0] not in mine.own: mine.own[a.words[0]] = bool(show("hides", a))
      if mine.own[a.words[0]]: continue
      of = net[path] = net.pop(path := inside(a.words[0]), {})  # what a later change takes back counts no more
      for sign, _, row in show("difference", a):
        if sign in "+-": of[row] = of.get(row, 0) + (1 if sign == "+" else -1)
    got = {path: (sum(n for n in of.values() if n > 0), -sum(n for n in of.values() if n < 0)) for path, of in net.items()}
    mine.got = {**{path: how for path, how in ((inside(path), how) for path, how in by.items()) if not any(f"/{own}".endswith(f"/{path}") for own in got)}, **got}
  return dict(reversed(mine.got.items())), len(mine.got), *(sum(n[i] for n in mine.got.values()) for i in (0, 1))

turned = types.SimpleNamespace(key=None, rows={})
def back(agent):
  """What became of each change that a person took back: True, or False once it came again, by the commands that did it. A command that failed changed no file."""
  if turned.key != (key := (len(calls), len(running()))):
    turned.key, turned.rows = key, {}
    for a in calls.values():
      if a.kind in ("write", "bash") and (a.by or "")[:7] == "command" and a.end is not None and not a.error and (m := re.match(r"/revert (write\d+(?: write\d+)*)( back=yes)?$", orders.get((a.agent, a.by), ""))):
        for name in m[1].split(): turned.rows[a.agent, name] = not m[2]
  return turned.rows

def quieter(x):
  """What a widget drew, with no ground and no color, as for a change that no longer stands in the file."""
  if not isinstance(x, list): return x
  if x[:1] != ["t"]: return [quieter(one) for one in x]
  o = {k: v for k, v in x[1].items() if k != "fill"}
  if "lead" in o: o["lead"] = [[p, "faint" + " aside" * ("aside" in style), *rest] for p, style, *rest in o["lead"]]
  return ["t", o, [[p, "dim", *rest] for p, _, *rest in x[2]]]

def can(agent): return me.may == "command" and any(one["name"] == "revert" for one in me.commands.get(state("view").agent, []))
def sent_at(agent, line):
  """When he sent this command, while its end has not come."""
  return next((p["at"] for p in state("sent").values() if p["line"].get("to") == agent and p["line"].get("command") == line), None)

@wrap("call write")
def takes(below, a, named=False, whole=False):
  """Under a change that he reads stands the press that takes back this one alone."""
  if below is None or a.error or a.end is None or (a.by or "")[:7] == "command" or not can(a.agent): return below
  gone, file = back(a.agent).get((a.agent, a.name)), a.words[0].rpartition("/")[2]
  sent_ = sent_at(a.agent, f"/revert {a.name}" + " back=yes" * bool(gone))
  if sent_ is not None and me.now - sent_ >= 0.3: return column(below, text((f"{'Brings back' if gone else 'Reverts'} {file}", "dim"), lead="  "))
  if sent_ is not None: again(0.3 - me.now + sent_)  # most are done by then, and a word that comes and goes at once flickers
  why = stays_.why.get(f"{a.agent} {a.name}")
  if why: below = column(below, text((why, "warn"), lead="  "))
  press = {} if sent_ is not None else {"on": f"revert {a.agent} {a.name}"}
  return column(quieter(below) if gone else below, text("Reverted", ("   bring it back", "dim", *[f"{on} back=yes" for on in press.values()]), lead="  ") if gone else text((f"Revert {file}", "dim"), lead="  ", **press))

@wrap("undoes")
def _(below, agent, names):
  """At the end of the folded row that last changed files stands one press for all that it changed, once its agent rests. It takes none for a moment after a press folded that row, whose pointer can rest on it."""
  those = [a for name in names for a in programs.get((agent, name), ()) if a.kind == "write" and a.end is not None and not a.error]
  if not those or not can(agent) or any(a.agent == agent and a.by for a in running()): return below
  gone = all(back(agent).get((agent, a.name)) for a in those)
  those = [a for a in those if gone or not back(agent).get((agent, a.name))]
  line, paths = " ".join(a.name for a in those) + " back=yes" * gone, [*dict.fromkeys(a.words[0] for a in those)]
  if (at := sent_at(agent, f"/revert {line}")) is not None and me.now - at >= 0.3: return [("bringing back" if gone else "reverting", "dim")]
  files = paths[0].rpartition("/")[2] if len(paths) == 1 else many(len(paths), "file")
  if (left := getattr(pressed, "shut", 0) + 1.5 - me.now) > 0: again(left)
  press = () if at is not None or left > 0 else (f"reverts {agent} {line}",)
  return [("reverted   ", "faint"), ("bring back", "dim", *press)] if gone else [(f"revert {short(files, 24)}", "dim", *press)]

stays_ = state("stays", why={}, put=None)  # why a change was not taken back, by its agent and name, and the message that went back into the input: a window that begins anew keeps both
@on("told")
def refused(line, said):
  """Why a change stays, with no name that he never saw."""
  if line[:8] != "/revert ": return
  for i in every[-9:]:
    if i.sort == "talk" and i.about == line:
      those = f"{i.agent} {line[8:].removesuffix(' back=yes')}"
      stays_.why = {**stays_.why, those: why} if (why := re.sub(r"\bwrite\d+", "this change", re.sub(r", by write\d+(, write\d+)*", ", by a later one", said)).replace("rewind(row, talk=False) takes back all files since a row", "esc esc takes back all files since a message")) and i.failed else {}  # one that went can free the others
      if i.failed and pressed.row == those: notice(why, "warn")  # what says it stands in the folded program

@tip("revert")
def _(rest): return "Takes back this change alone. The talk and later changes stay" if "back=" not in rest else "Makes this change again"
@tip("reverts")
def _(rest): return "Takes back what this work wrote. The talk stays" if "back=" not in rest else "Makes these changes again"

class Moment:
  """A message that an agent can go back to."""
  def __init__(self, agent, row, at, who, text, mine): self.agent, self.row, self.at, self.who, self.text, self.mine = agent, row, at, who, text, mine
  def __str__(self): return f"{clock(self.at)}  {'' if self.mine or not self.who else self.who + ': '}{'' if self.agent == 'main' else 'to ' + self.agent + ': '}{short(self.text, 120)}"

def since(agent, row):
  """How many commands of an agent ran since a row, those that it went back from too: what they did is done."""
  return sum(a.kind == "bash" and bool(a.by) and a.agent == agent and int(re.search(r"\d+$", a.name)[0]) > row for a in calls.values())

def goes(agent, row):
  """What going back takes away, in his words. A command can have changed more files than these, so they are those that the agent wrote."""
  later = sum(name == agent and at > row for name, at in moments)
  wrote = {a.words[0] for a in calls.values() if a.kind == "write" and a.by and a.agent == agent and a.end is not None and not a.error and int(re.search(r"\d+$", a.name)[0]) > row}
  gone = [many(later, "later message")] * bool(later) + [f"changes of {many(len(wrote), 'file')}"] * bool(wrote)
  return f": {' and '.join(gone)} {'goes' if later == 1 and not wrote else 'go'}" if gone else ""

OLDER = "… older messages"
HOW = {"messages and files": "", "only the messages": " files=no", "only the files": " talk=no", "nothing, start a copy from there": " copy="}

@command
async def rewind(line=""):
  """Rewind to before a message: the messages, the files or both. esc esc does the same."""
  if line: send(command=f"/rewind {line}", to=me.first); return
  while True:
    those = [Moment(*at, *said) for at, said in sorted(moments.items(), key=lambda m: -m[1][0]) if not any(lo <= at[1] <= hi for lo, hi, _ in left(at[0]))]
    older = [OLDER] if behind() else []
    if not those + older: return notice("there is no message to rewind to yet", "warn")
    one = await choose("Rewind to before", those + older)
    if one is None: return
    if one != OLDER: break
    more()
    while me.asking and me.linked: await asyncio.sleep(0.1)
  ran = since(one.agent, one.row)
  how = await choose(f"Rewind to before “{short(one.text, 40)}”{goes(one.agent, one.row)}" + (f". {many(ran, 'command')} ran since. What {'it' if ran == 1 else 'they'} changed elsewhere stays" if ran else ""), [*HOW])
  if how is None: return
  words, to = HOW[how], ""
  if words == " copy=":
    base = one.agent.rstrip("0123456789") or one.agent
    name = await ask("Name the copy", next(f"{base}{n}" for n in range(2, 9999) if f"{base}{n}" not in agents))
    if not name: return
    words, to = words + re.sub(r"\W+", "-", name), f"@{name} "
  send(command=f"/rewind {one.row}{words}", to=one.agent)
  if one.mine and words != " talk=no" and not draft.text:
    draft.text = (to or f"@{one.agent} " * (one.agent != me.first)) + one.text
    draft.caret, stays_.put = len(draft.text), draft.text

@wrap("requests")
def comes_back(below):
  """What goes on while the files come back, once that takes longer than a moment: the agent says it only at the end, and what the kit runs for it stands nowhere."""
  at = puts.get(view.agent, (0,))[0]
  if not at: return below
  if me.now - at < 1: again(1 - me.now + at); return below
  again(1)
  return column(text(*shine("Putting the files back"), (f"  {seconds(int(me.now - at))}", "dim"), lead="  ", cut=True), below)

@wrap("foot")
def hint(below):
  if pressed.at <= me.now or draft.text: return below
  again(pressed.at - me.now)
  return text(("esc again to rewind", "warn"), lead="  ")

def begins():
  """Whether words were just said and their reply has not begun: nothing runs for some tenths of a second then. It lasts longer only while an agent is held."""
  at = max((m[0] for (agent, _), m in moments.items() if agent == me.first), default=0)
  if any(not one["got"] for one in state("sent").values()): return True
  if me.now - at > 5 or any(a.at >= at for a in calls.values() if a.kind == "reply" and a.agent == me.first): return False
  again(5 - (me.now - at))
  return True

def rests():
  """Whether esc twice takes a message back here: else it stops what runs, or leaves a view."""
  return not (draft.text or dialogs or view.agent != me.first or view.read or begins() or any(a.by for a in running() if a.kind != "ask"))

@wrap("offers")
def _(those): return [*those[:-1], ("esc esc", "rewind", "esc"), *those[-1:]] if rests() and any(agent == me.first and mine for (agent, _), (*_, mine) in moments.items()) else those

@key("esc")
def twice():
  if not rests(): return False
  if pressed.at > me.now: pressed.at = 0.0; return call("/rewind", rewind) or True
  pressed.at = me.now + 1
  return False
known_as("rewind", "undo", "checkpoint", "tree")
