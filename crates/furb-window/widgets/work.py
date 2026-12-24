"""work: what he asked for and how far each thing is, a few rows at the top of the side. A kit that keeps such a list gives the rows, and without one nothing stands there. When no agent works, one row says why."""

list_ = types.SimpleNamespace(first=0, rested=0)  # the first row that shows, and since when no agent works
STANDS = ("asks", "look", "works", "left", "done")  # what waits for him first, and what is over last

@widget("wanted")
def wanted():
  """What he asked for, as a kit keeps it: (title, the name of its press, rows), or None. A row is (one of STANDS, his words, how far it is, the name of a press, what the pointer tells, its steps as (words, one of STANDS))."""
  return None

@once
def asked_for():
  got = show("wanted")
  return (*got[:2], sorted(got[2], key=lambda r: STANDS.index(r[0]))) if got and got[2] else None

def at_rest():
  """Whether no agent works, for two seconds at least, since nothing runs for a moment between two steps."""
  if going() or any(a.kind == "reply" for a in running()): list_.rested = 0; return False
  list_.rested = list_.rested or me.now
  if (left := list_.rested + 2 - me.now) > 0: again(left)
  return left <= 0

def why_rest():
  """Why no agent works, as pieces: whose answer is awaited, who is paused or cannot go on, that all of them rest, or that all is done. Nothing while one works, or where nobody asked for anything."""
  got = asked_for()
  if not got or not at_rest(): return []
  if n := len(questions()): return [("Waiting for your answer" + f" to {n} questions" * (n > 1), "warn")]
  open_ = any(r[0] in ("works", "left", "asks") for r in got[2])
  if open_ and (held_ := [(name, states(name)[0][0]["state"]) for name in living() if states(name)]):
    return [(f"{held_[0][0]} " + ("cannot go on" if held_[0][1] == "stuck" else f"is {held_[0][1]}") if len(held_) == 1 else f"{len(held_)} agents are held", "warn", f"agent {held_[0][0]}")]
  return [("Nobody works" if open_ else "All is done", "warn" if open_ else "dim", f"work {got[1]}")]

@widget("work")
def work(wide, most):
  """The list with its head: what waits for his look stands first, and past its height it scrolls."""
  got = asked_for()
  if not got: return None
  title, on, rows = got
  most, new = min(5, max(1, most)), [r for r in rows if r[0] == "look"]
  if len(new) > 3 and most > 3:  # many that wait for his look hide nothing that is in work
    rest = ("look", f"{len(new) - 2} more to review", "", on, [("click to open the list", "faint")], ())
    rows = [*(r for r in rows if r[0] == "asks"), *new[:2], rest, *(r for r in rows if r[0] not in ("asks", "look"))]
  list_.first = max(0, min(list_.first, len(rows) - most))
  count = lambda *those: sum(r[0] in those for r in got[2])
  told = [(f"  {n} {word}", look_) for n, word, look_ in ((count("asks"), "asks you" if count("asks") == 1 else "ask you", "warn"), (count("look"), "to review", ""), (count("works", "left"), "open", "faint")) if n][:3 if wide >= 34 else 1]
  sign = lambda how: {"asks": ("? ", "warn"), "look": ("● ", ""), "done": ("✓ ", "dim")}.get(how, ("  ", ""))
  def whole_(r):
    """His words up to the last whole one that fits: half a word at the end says nothing."""
    room = wide - 2 - (len(r[2]) + 2 if r[2] else 0)
    return r[1] if len(r[1]) <= room or not me.beside else (r[1][:room - 1].rpartition(" ")[0].rstrip(" ,;:") or r[1][:room - 2]) + " …"
  one = lambda r: text((r[1], "faint"), lead="  ", cut=True, on=f"work {on}") if r[0] == "look" and r[3] == on else text(*(shine(whole_(r), "") if r[0] == "works" else [(whole_(r), "" if r[0] in ("asks", "look") else "dim")]), lead=sign(r[0]), right=(f"  {r[2]}" if r[2] else "", "faint"), cut=True, on=f"work {r[3]}")
  under = len(rows) - list_.first - most
  head = text((title, "dim"), *told, cut=True, on=f"work {on}")
  why, shown = why_rest(), []
  room_ = 9 - min(len(rows), most) if most > 3 else 0  # the steps of what is in work stand below it while the list is short, else the one that goes on now
  for r in rows[list_.first:list_.first + most]:
    shown.append(one(r))
    steps = [s for s in r[5] if s[1] != "done" or len(r[5]) <= room_] if r[0] == "works" else []
    steps = steps if len(steps) <= room_ else steps[:min(1, room_)]
    room_ -= len(steps)
    shown += [text((words, "" if how == "works" else "dim"), lead=("  " + {"done": "✓ ", "works": "› "}.get(how, "  "), "dim"), cut=True, on=f"work {r[3]}") for words, how in steps]
  return column(head, *[text(*why, lead="  ", cut=True)] * bool(why), *shown, *[text((f"↓ {under} more", "faint") if under > 0 else "", lead="  ", cut=True)] * (len(rows) > most > 1))

@wheel("work")
def _(rows): list_.first += 1 if rows > 0 else -1
@click("work")
def _(what): over.open = False; pressed(what)
@tip("work")
def _(what):
  got = asked_for()
  return next((r[4] for r in got[2] if r[3] == what), [("click to open the list", "faint")]) if got else []
