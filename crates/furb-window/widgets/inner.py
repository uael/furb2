"""inner: what a kit asks its own agent, as what must stay of its past, is work and no talk: one row, and a press opens it there."""

def question(i):
  """The name of the question that a row asks or answers, or a program works on, kept on the item, where a new version finds it."""
  if i.sort == "program": return i.call.by
  if hasattr(i, "of"): return i.of
  i.of, row = None, i.key.rpartition(".")[2]
  if said := calls.get((i.agent, f"answer{row}")): i.of = said.words[0]
  elif getattr(i, "who", None) == i.agent and (i.agent, f"say{row}") not in calls: i.of = next((id for (agent, id), one in asked.items() if agent == i.agent and one["at"] == i.at and one["text"] == i.text), None)
  return i.of

def inner_of(i):
  """The question of a kit to its own agent that an item belongs to. What a person asks by a command, or a program, is talk."""
  a = calls.get((i.agent, question(i)))
  if a and not hasattr(a, "inner"):
    a.inner = a.kind == "ask" and a.words[0] == a.agent and (not a.by or a.by[:7] == "command" and str(a.words[2])[:40] not in orders.get((a.agent, a.by), ""))
  return a if a and a.inner else None

def opened(a, i=None): return folds.get(f"inner {a.agent} {a.name}") or i and now.seek and (folds.get(i.key) == "whole" or (now.hit or [""])[0] == i.key)  # what is sought in it shows it

@widget("inner")
def inner(a, whole=False):
  """What a row says of such a question, in pieces, and with whole=True what stands below it once it is open. A kit wraps it for its own, and gives [] for one that ended and brought nothing."""
  if not whole: return ["Internal question  ", (short(re.split(r"(?<=[.?!:])\s", str(a.words[2]))[0], 120), "dim")]
  return column(text((str(a.words[2]), "dim"), most=12), "", markdown(told_value(a.value, 2000)) if a.value is not None else None)

@widget("parts")
def parts_(a):
  """Whether such a question parts what was before from what is new, as a context that was compacted: then its row goes across the page as a line with its hour. A kit says it."""

def nothing_(a):
  """Whether such a question ended and brought nothing, as its kit says by no words at all: then no row stands there."""
  return a.end is not None and not a.error and not opened(a) and not show("inner", a)

def asks_itself(agent): return any(b.agent == agent and getattr(b, "inner", False) for b in running())  # then two stops stand there
def asked_itself(a, i):
  if nothing_(a): return None
  runs, stopped = a.end is None, a.error == "stopped"
  if runs: again(1 - me.now % 1)
  sign = ("  ", "") if runs or opened(a, i) and not a.error else icon("stopped" if stopped else "failed" if a.error else "folded")
  now_ = [("  ", ""), *doing(a.agent)[0]] if runs and any(b.agent == a.agent for b in going()) else []
  fails = [("  stopped" if stopped else f"  {short(plain(str(a.error)), 80)}", "dim" if stopped else "bad")] if a.error else []
  name = f"{a.agent} {a.name}"
  says = [*show("inner", a), *[("  by itself", "faint")] * (runs and not a.by)]
  if runs: says[:1] = shine(says[0] if isinstance(says[0], str) else says[0][0])
  line_ = not runs and not a.error and show("parts", a)
  head = text(*[(p, "" if runs else "dim") if isinstance(p, str) else p for p in says], *now_, *fails, "  " * bool(line_), lead=sign, cut=True, on=f"inner {name}", rest=("─", "line") if line_ else None,
    right=["  ", (seconds(int(a.lasted) if runs else a.lasted) if runs or a.lasted >= 1 and not (line_ and me.width < 70) else "", "dim"), *stopping(f"end {name}", "this") * runs, *((f"  {clock(a.end)}", "faint") for _ in [0] if line_), *[icon(" open")] * bool(opened(a, i))])
  return column(None if i.key in stacked() else "", box(head, edge="none", pad=2), box(show("inner", a, True), edge="none", left=4, inset=2) if opened(a, i) else None)

@widget("talk")
def _(i):
  a = inner_of(i)
  if not a: return talked(i)
  if i.text == a.words[2]: return asked_itself(a, i)
  return box(show("inner", a, True), edge="none", left=4, inset=2) if now.seek and now.seek.lower() in i.text.lower() and not opened(a) else None  # what is sought in the answer shows it

@widget("program")
def _(i):
  a = inner_of(i)
  return program(i) if not a or opened(a, i) else None

@wrap("hides")
def _(below, a): return below or getattr(a, "inner", False)

@click("inner")
def _(which):
  folds[f"inner {which}"] = not folds.get(f"inner {which}")
  agent, id = which.split(" ")
  hold(next((i.key for i in items if i.agent == agent and getattr(i, "of", None) == id), ""))
@click("end")
def _(which): halt([calls[tuple(which.split(" "))]])
@tip("end")
def _(_): return [("click to stop it", "")]
@tip("inner")
def _(which): return [("furb asked the agent this, not you", ""), ("   click to fold" if folds.get(f"inner {which}") else "   click to see it", "faint")]
