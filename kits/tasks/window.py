"""tasks in the window: what waits for you, what is new and what is open, at the top of the side, and all of it with your words in the panel of /tasks."""
HERE = ".furb/tasks.jsonl"
PLACES = [*(up + name for up in ("../" * n for n in range(7)) for name in (".git", ".git/HEAD")), HERE]  # as in agent.py
own = state("tasks", on="", pick=0, lit="", text="", caret=0, names=False, since=0.0)  # on: the task that is open. names: he writes its title. pick, lit: the chosen row and what it is, since others come and go above it. since: what ended later is new to him
cache = types.SimpleNamespace(text=None, rows=[], wrong="", did={}, first=0)  # did: what he did a moment ago, until the list says so
SIGNS = {"asks": icon("asks"), "new": icon("new"), "open": ("  ", ""), "done": icon("done"), "dropped": ("  ", "")}
HEADS = {"asks": "To review", "new": "Just done", "open": "Open", "done": "Done", "dropped": "Dropped"}

def flat(said): return " ".join(said.split())
def day(at): return re.sub(r"^(\w+) \d\d:\d\d$", r"\1", clock(at))  # of an earlier day its hour says nothing in a list
def whose(r): return (who := r.get("by", "").strip("@")) and ("you" if who == me.who else who)

def place():
  """Where the list stands, found as _where() of agent.py does."""
  got = dict(look(files=PLACES, most=300))
  if HERE in got: return HERE
  for path, text_ in got.items():
    if path[-4:] == "HEAD": return f"{path[:-5]}/furb/tasks.jsonl"
    if link := re.match(r"gitdir: (.+)", text_):
      folder = link[1].strip().partition("/worktrees/")[0]
      if folder[0] == "/": return folder + "/furb/tasks.jsonl"
      whole = path[:-4] + folder
      while (short_ := re.sub(r"[^/]+(?<!\.\.)/\.\./", "", whole, count=1)) != whole: whole = short_
      return whole + "/furb/tasks.jsonl"
  return HERE

@once
def those():
  """The tasks of the file, as it was last seen, with what he did a moment ago."""
  said = "".join(text_ for _, text_ in look(files=[place()]))
  if said != cache.text:
    cache.text = said
    try: cache.rows, cache.wrong = [{"result": "", **json.loads(line)} for line in said.splitlines() if line.strip()], ""
    except ValueError: cache.wrong = f"A line of {place()} was changed by hand and cannot be read. Repair it there"
  if own.since == 0.0 and me.whole: own.since = me.now
  did = {id: (at, more) for id, (at, more) in cache.did.items() if me.now - at < 6}
  if did: again(1)  # one that the session refused shows as it was
  return [{**r, **did[r["id"]][1]} if r["id"] in did and r["changed"] < int(did[r["id"]][0]) else r for r in cache.rows]

@on("line")
def written(said):
  """An agent wrote the list, so it is looked at now and not at the next turn of the clock."""
  match said:
    case {"entry": {"agent": agent, "said": ["done", id, *_]}} if (a := calls.get((agent, id))) and a.kind == "write" and str(a.words[0]).endswith("furb/tasks.jsonl"):
      for key in seen:
        if "tasks.jsonl" in key: seen[key]["at"] = 0

@wrap("hides")
def housekeeping(below, a): return below or a.kind in ("write", "files") and "furb/tasks.jsonl" in str(a.words[0])

def how(r):
  if r.get("ended"): return "dropped" if r.get("state") == "dropped" else "new" if r["ended"] > own.since > 0 and whose(r) != "you" else "done"
  return "asks" if r["result"] else "open"

def goal_of(r):
  """How far its goal is, as its agent says it: how often its command ran after a turn, and the last line that it wrote."""
  got = next((said["goals"][r["id"]] for a in asked_here() if (said := posture(a.words) or {}).get("state") == "goal" and r["id"] in said.get("goals", {})), None)
  return ": ".join(one for one in (f"Round {got[0]}" * bool(got[0]), got[2]) if one) if got and how(r) == "open" else None

def in_work(r): return how(r) == "open" and bool(goal_of(r) or any(r["title"].casefold() in str(a.words).casefold() for a in running() if a.kind == "ask" and "'state'" not in str(a.words)))

def sorted_(rows): return sorted(rows, key=lambda r: ([*HEADS].index(how(r)), not in_work(r), -r["changed"]))

def about(r):
  """What matters of it now, in one line: what he can try, how its goal stands, or his own words."""
  if r["result"] and how(r) != "dropped": return flat(r["result"])
  if got := goal_of(r): return got
  return flat(r.get("why") or next((one for one in r["words"] if flat(one).casefold() != r["title"].casefold()), ""))

# At the top of the side, and in the foot where no side shows.

def tally(rows):
  many_ = lambda *which: sum(how(r) in which for r in rows)
  return [(f"  {n} {word}", look_) for n, word, look_ in ((many_("asks"), "to review", "warn"), (many_("new"), "just done", ""), (many_("open"), "open", "faint")) if n]

@wrap("work")
def work(below, wide, most):
  rows = [r for r in sorted_(those()) if how(r) in ("asks", "new", "open")]
  if not rows: return below
  most = min(5, max(1, most))
  def one(r):
    at = clock(r["ended"]) if how(r) == "new" else ""
    name = short(r["title"], wide - 4 - len(at))
    return text(*(shine(name) if in_work(r) else [(name, "" if how(r) != "open" else "dim")]), lead=SIGNS[how(r)], right=(f"  {at}" * bool(at), "faint"), cut=True, on=f"task {r['id']}")
  left, told = len(rows) - most, tally(rows)
  while measured(told) + 5 > wide: told.pop()  # a number that is cut says another one
  return column(text(("Tasks", "dim"), *told, on="tasks"), *map(one, rows[:most]), *[text((f"{left} more", "faint"), lead="  ", on="tasks")] * (left > 0), *[below] * bool(below))

@wrap("counts")
def counted(below):
  if me.beside or Tasks.shown(): return below
  rows = those()
  told = [(said.strip().replace(" open", " task" if said.split()[0] == "1" else " tasks"), look_, "tasks") for said, look_ in tally(rows)][:1 if me.width < 90 else 2]
  return [*(below or []), *[piece for one in told for piece in (("   ", ""), one)][0 if below else 1:]]

@wrap("requests")
def broken(below): return column(below, text((cache.wrong, "bad"), lead=icon("failed"), most=3)) if cache.wrong else below

# The panel: the list, or one task of it.

def sends(verb, r, said="", **more):
  """What he does goes as the command that an agent has too, and shows at once."""
  if more: cache.did = {**cache.did, r["id"]: (me.now, more)}
  send(command=f"/{verb} {r['id']} {said}".strip(), to=me.first)

def acts(r):
  """What he can do with a task: the words of the act, and the act."""
  over = lambda state_: {"ended": int(me.now), "state": state_, "by": me.who}
  ends = ["It is done", lambda: sends("end_task", r, **over("done"))]
  drops = ["Drop it", lambda: sends("drop_task", r, **over("dropped"))]
  title = ["Change the title", lambda: names(r)]
  if r.get("ended"): return [["Open it again", lambda: sends("add_to_task", r, "Open it again", ended=None, result="")], title]
  starts = ["Work on it now", lambda: send(say=f"Work on this task now: {r['title']}", to=me.first)]
  return [*[starts] * (how(r) != "asks" and not in_work(r)), ends, drops, title]

def names(r): own.on, own.names, own.text, own.caret = r["id"], True, r["title"], len(r["title"])
def goes(id=""): own.on, own.pick, own.lit, own.text, own.caret, own.names, cache.first = id, 0, "", "", 0, False, 0
def of_id(id): return next((r for r in those() if r["id"] == id), None)

def fits(rows):
  """Those that hold all that he typed. With nothing typed the last five that are done stand for the rest, and none that was dropped."""
  words = own.text.casefold().split()
  if words: return [r for r in rows if all(word in " ".join([r["title"], *r["words"], r["result"]]).casefold() for word in words)]
  done = [r for r in rows if how(r) == "done"]
  return [r for r in rows if how(r) not in ("done", "dropped")] + done[:5]

def quotes(r):
  """All that he said of it, then what an agent and the list say."""
  room = max(20, me.width - 2 * edge() - 8)
  said = [text((f"“{flat(one)}”", "dim"), lead="  ", most=6, measure=READS) for one in r["words"] if flat(one)]
  if len(said) > 6: said = [*said[:5], text((f"{len(said) - 5} more", "faint"), lead="  ")]
  told = [text(*inline(flat(r["result"])), lead="  ", most=4, measure=READS)] if r["result"] else []
  if got := goal_of(r): told.append(text(("Goal  ", "faint"), (r["goal"], "code"), (f"  {got}", "dim"), lead="  ", cut=True))
  if r.get("saw"): told.append(text(("Proof  ", "faint"), (short(r["proof"], room // 2), "code"), (f"  {r['saw']}", "dim"), lead="  ", cut=True))
  told += [text((flat(one), "faint"), lead="  ", cut=True) for one in r.get("notes", [])[:6]]
  end = f"{'Dropped' if how(r) == 'dropped' else 'Done'} {clock(r['ended'])} by {whose(r)}" if r.get("ended") else f"Result of {r['agent']}, {clock(r['changed'])}" if r["result"] else f"Open since {clock(r['at'])}, with {r['agent']}"
  return [*said, *[""] * bool(said and told), *told, *[""] * bool(said or told), text((end, "faint"), lead="  ")]

class Tasks(View):
  """The list, or one task of it with all that he said. What he types finds a task or adds one, and in a task it is added to it."""
  @property
  def back(self): return "all tasks" if own.on else "close"
  def rows(self):
    """What enter can take: an act of the open task, or a task and last the one that he types."""
    if own.on and (r := of_id(own.on)): return [] if own.text or own.names else acts(r)
    return [*fits(sorted_(those())), *[None] * bool(own.text.strip())]
  def lit(self, by=0):
    """The place of the chosen row, or so many rows from it. It stays the same act or task when others come or go."""
    those_ = [one if one is None else one["id"] if "id" in one else one[0] for one in self.rows()]
    own.pick = max(0, min((those_.index(own.lit) if own.lit in those_ else own.pick) + by, len(those_) - 1))
    own.lit = those_[own.pick] if those_ else ""
    return own.pick
  def sheet(self):
    rows, r, own_ = self.rows(), of_id(own.on), self.lit()
    field = lambda hint: edit(own.text, own.caret, hint=hint, lead=pieces(("› ", "accent")))
    if own.on and r:
      lit = lambda n: {"fill": "mark" if n == own_ else "", "on": f"act {n}"}
      return sheet(r["title"], *quotes(r), "", *[text((said, "bold" if n == own_ else ""), lead="  ", **lit(n)) for n, (said, _) in enumerate(rows)], field=field("Its title" if own.names else "Say what is still wrong" if how(r) == "asks" else "Add to it"))
    room, lines, group = me.width - 2 * edge() - 4, [], ""
    broad = min(max([len(one["title"]) for one in rows if one] or [0]) + 2, room * 45 // 100)
    for n, one in enumerate(rows):
      if one and not own.text and HEADS[how(one)] != group: group = HEADS[how(one)]; lines += [(None, "")] * bool(lines) + [(None, group)]
      lines.append((n, one))
    high = max(3, min(28, me.height - 14))
    here = next((k for k, (n, _) in enumerate(lines) if n == own_), 0)
    cache.first = max(0, min(max(cache.first, here - high + 1), max(0, here - 2), len(lines) - high))
    whos = max([len(one["agent"]) for one in rows if one and how(one) == "open"] or [0]) if len(living()) > 1 else 0
    days = max([len(day(one.get("ended") or one["changed"])) for one in rows if one] or [0])
    def drawn(n, one):
      if n is None: return text((one, "warn" if one == HEADS["asks"] else "dim")) if one else ""
      o = {"fill": "mark" if n == own_ else "", "on": f"task {one['id']}" if one else "adds"}
      if one is None: return text((f"Add “{short(flat(own.text), room - 12)}”", "bold" if n == own_ else ""), lead="  ", **o)
      name = shine(one["title"]) if in_work(one) else [(one["title"], "bold" if n == own_ or how(one) in ("asks", "new") else "dim" if one.get("ended") else "")]
      who = one["agent"] if whos and how(one) == "open" else ""
      ends = [*[text((f"  {who}", "faint"), w=whos + 2)] * bool(whos), text("", right=(day(one.get("ended") or one["changed"]), "faint"), w=2 * days)]  # what stands at the right gets half of its cell
      sign = text(SIGNS[how(one)] if own.text else "", w=2)  # else its head says it
      if room < 86: return row(sign, text(*name, grow=True, cut=True), *ends, **o)
      return row(sign, text(*name, w=broad, cut=True), text((about(one), "" if n == own_ else "dim"), grow=True, cut=True), *ends, **o)
    empty = [text(("What outlives a reply of an agent stands here until a proof ends it. Type what you want, and enter adds it.", "dim"), lead="  ", most=3)] * (not rows)
    return sheet("Tasks", *[drawn(*one) for one in lines[cache.first:cache.first + high]], *empty, count=f"{own_ + 1} of {len(rows)}" if len(lines) > high else sum(map(bool, rows)) or "", field=field("Find or add a task"))
  def foot(self):
    said = "save" if own.names else "add" if own.text and own.on or self.rows()[self.lit():][:1] == [None] else "select" if own.on else "open"
    return hints(*[MOVES] * (len(self.rows()) > 1), ("enter", said, "enter"), ("esc", self.back, "esc"))
  def input(self): return None
  def move(self, by): self.lit(by)
  def end(self):
    """esc goes back one step at each press. Who closes the list has seen what was new."""
    if own.names or own.text: return goes(own.on)
    if own.on: return goes()
    own.since = me.now
    goes(); super().end()
  def takes(self, n):
    rows, r = self.rows(), of_id(own.on)
    if own.on and r and (own.names or own.text.strip()):
      words = flat(own.text)
      if own.names and words: sends("rename_task", r, words, title=words)
      elif words: sends("add_to_task", r, own.text.strip(), words=[*r["words"], own.text.strip()], ended=None, result="")
      return goes(own.on)
    if not 0 <= n < len(rows): return
    if own.on and r:
      rows[n][1]()
      return None if own.names else goes()
    if rows[n]: return goes(rows[n]["id"])
    send(command=f"/task {own.text.strip()}", to=me.first)
    goes()
  def __call__(self, name, *x):
    if name in ("esc", "ctrl+c"): return self.end()
    if name == "enter": return self.takes(self.lit())
    if name in ("up", "down", "wheelup", "wheeldown", "pageup", "pagedown"): return self.move({"up": -1, "down": 1, "wheelup": -1, "wheeldown": 1, "pageup": -10, "pagedown": 10}[name])
    was = own.text
    own.text, own.caret = edit_by(was, own.caret, name, *x)
    if own.text != was: own.pick, own.lit = 0, ""

@click("task")
def opens(id): goes(id); Tasks.open()
@tip("task")
def _(id): return [(short(r["title"] if len(r["title"]) > 28 else about(r) or r["title"], 300), ""), ("   click to open it", "faint")] if (r := of_id(id)) else []
@menu("task")
def _(id): return [[said.lower(), lambda does=does: (does(), own.names and Tasks.open())] for said, does in acts(r)] if (r := of_id(id)) else []
@click("act")
def _(n): Tasks.shown() and Tasks.shown().takes(int(n))
@click("adds")
def _(_): Tasks.shown() and Tasks.shown().takes(len(Tasks.shown().rows()) - 1)

@command
def tasks():
  """See what waits for you, what is open and what is done."""
  if not Tasks.shown(): goes()
  Tasks.open()
known_as("tasks", "todo")
@click("tasks")
def _(_): tasks()
@tip("tasks")
def _(_): return [("click to open the list", "faint")]

@complete("open task")
def _(_): return [[r["id"], r["title"]] for r in sorted_(those()) if not r.get("ended")]
