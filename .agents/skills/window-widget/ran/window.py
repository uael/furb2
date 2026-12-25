"""ran in the window: /ran shows each command that the agents ran, and a press shows what it wrote."""
own = state("ran", on="", open=False, first=0, up=0)  # kept by the window under this name: a new version of this file and a restart find it again
cache = types.SimpleNamespace(key=None, rows=[])  # only for speed, so a reload may lose it

def those():
  """Each command in the order in which they began: what comes stands at the end, so nothing that he reads moves."""
  key = len(calls), len(running())
  if key != cache.key: cache.key, cache.rows = key, sorted((a for a in calls.values() if a.kind == "bash" and not show("hides", a)), key=lambda a: a.at)
  return cache.rows

def name(a): return f"{a.agent} {a.name}"
def at(rows): return next((n for n, a in enumerate(rows) if name(a) == own.on), len(rows) - 1)  # by its name, since older ones can come before it
def wrote(a):
  flow = live.get((a.agent, a.name))
  return plain(a.value[1] if a.value else str(a.error) if a.error else flow.text if flow else "").rstrip()

def one(a, on=False):
  """A command in one row: how it ended, what it is, and at the right how long it took."""
  code = a.value[0] if a.value else 0
  sign = ("● ", "accent") if a.end is None else ("✗ ", "bad") if code or a.error else ("✓ ", "dim")
  who = [(a.agent + "  ", "dim")] * (len(living()) > 1)
  return text(short(a.words[0]), lead=sign, right=["  ", *who, (f"exit {code}" if code else "", "warn"), (f"{seconds(int(a.lasted) if a.end is None else a.lasted):>8}", "faint")], cut=True, role="code", fill="mark" if on else "", on=f"ran {name(a)}")

def whole(a, high):
  """One command with the end of what it wrote."""
  rows, high = wrote(a).split("\n"), high - 2
  own.up = max(0, min(own.up, len(rows) - high))
  end = len(rows) - own.up
  if rows == [""]: said = [text(("It wrote nothing yet." if a.end is None else "It wrote nothing.", "dim"))]
  else: said = [text(r, cut=True, role="code") for r in rows[max(0, end - high):end]]
  return column(one(a), "", *said)

class Ran(View):
  """The list, or one command of it. An arrow, the wheel or a page chooses, or scrolls what one wrote. Each key stands once, in keys(): the foot tells it, and a press on it there is that key."""
  def room(self):
    rows, high = those(), max(3, me.height - (11 if state("draft").text else 9))  # what the top, the head, the foot, the least of middle("") and the row of his draft leave
    if not rows: return middle(column(text(("No command ran yet", "bold")), "", text(("Each one stands here as soon as an agent starts it.", "dim"))))
    here, runs = at(rows), sum(a.end is None for a in rows)
    if runs: again(1 - me.now % 1)  # a second passes: only while something runs
    if own.open: return column(paged(whole(rows[here], high)), middle(""))
    own.first = max(0, min(max(own.first, here - high + 1), here, len(rows) - high))  # it moves only when his row would leave the screen
    head = text(("Commands  ", "bold accent"), (str(len(rows)), "dim"), (f"  {runs} run" + "s" * (runs == 1) if runs else "", "accent"), right=(f"{here + 1} of {len(rows)}", "faint"), cut=True)
    return column(paged(column(head, "", *[one(a, n == here) for n, a in enumerate(rows[own.first:own.first + high], own.first)])), middle(""))
  def move(self, by):
    rows = those()
    if own.open: own.up = max(0, own.up - by)
    elif rows: own.on = name(rows[max(0, min(at(rows) + by, len(rows) - 1))])
  def keys(self):
    those_ = those()
    if not those_: return []
    a = those_[at(those_)]
    return [("↑ ↓", "scroll" if own.open else "choose", ""), *[("enter", "shows it", lambda: shows(name(a)))] * (not own.open), ("c", "copies it", lambda: copy(wrote(a) or a.words[0]))]
  @property
  def back(self): return "all commands" if own.open else "close"
  def end(self):
    """esc goes back one step at each press."""
    if own.open: own.open = False
    else: super().end()

@click("ran")
def shows(which): own.on, own.open, own.up = which, True, 0  # it only looks, so one press does it
@wheel("ran")
def turns(rows): Ran().move(rows)
@tip("ran")
def tells(which):
  a = calls[tuple(which.split(" "))]
  return [(time.strftime("%H:%M:%S", time.localtime(a.at + me.offset)), "dim"), ("   press shows what it wrote, the second button does more", "faint")]
@menu("ran")
def offers(which):
  a = calls[tuple(which.split(" "))]
  return [["copy the command", lambda: copy(a.words[0])], ["copy what it wrote", lambda: copy(wrote(a))]] + [["stop it", lambda: send(stop=a.name, to=a.agent)]] * (a.end is None)

@command
def ran():
  """Look at each command that ran, and at what it wrote."""
  if not Ran.shown(): own.on, own.open = "", False; Ran.open()

@click("commands")
def _(_): ran()
@wrap("top")
def door(top):
  """The way in for the mouse: how many commands run, or ran, at the end of the top row."""
  if not those() or top[0] != "t": return top  # another kit can have made it something else
  runs = sum(a.end is None for a in those())
  return ["t", {**top[1], "right": [*top[1].get("right", []), [f"  {many(runs, 'command')} run" + "s" * (runs == 1) if runs else f"  {len(those())} ran", "accent" if runs else "faint", "commands"]]}, *top[2:]]
