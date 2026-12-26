"""ran in the window: /ran shows each command of this session, and enter shows what it wrote."""
own = state("ran", of="")  # kept by the daemon under this name: a new version of this file and a restart find it again

@still
def those():
  """Each command in the order in which they began: what comes stands at the end, so nothing that he reads moves."""
  return sorted((a for a in view.talk.acts.values() if a.kind == "bash" and a.by), key=lambda a: a.row)

def wrote(a): return plain(str(a.value or "") or a.out or a.error).rstrip()
def sign(a): return (f"{spin()} ", "accent aside") if a.end is None else icon("failed" if a.exit or a.error else "done")

class Ran(Sheet):
  """The list. Arrows, a search by typing and esc are there already. Each key stands once, beside its row: the foot tells it, and a press on it there is that key."""
  empty, opens = "No command ran yet. Each one stands here as soon as an agent starts it", -1
  def rows(self):
    if any(a.end is None for a in those()): again(1 - me.now % 1)  # a second passes: only while something runs
    return [item(a.name, [sign(a), (short(a.words[0]), "")], [(f"exit {a.exit}  " if a.exit else "", "warn"), (seconds(a.lasted), "faint")], self.does(a), lambda a=a: tail(a, 4)) for a in those()]
  def does(self, a):
    return [("enter", "all it wrote", lambda: shows(a.name)), ("ctrl+y", "copy that", lambda: copy(wrote(a) or a.words[0])), *[("ctrl+k", "stop", lambda: run("stop({name})", name=a.name))] * (a.end is None)]

def tail(a, most):
  """The end of what it wrote."""
  rows = wrote(a).split("\n")
  if rows == [""]: return [text(("It wrote nothing yet" if a.end is None else "It wrote nothing", "dim"))]
  return [text(r, cut=True, role="code") for r in rows[-most:]]

class Wrote(Page):
  """One command with all that it wrote. The arrows, the wheel and the page keys scroll."""
  def head(self): return text(("Ran", "bold"), left=2)
  def body(self):
    if not (a := view.talk.acts.get(own.of)): return [text(("This command is not here any more", "dim"))]
    return [text(short(a.words[0]), lead=sign(a), cut=True), "", *tail(a, 2000)]
  def ends(self): keys.on = "Ran"  # esc goes back one step at each press

def shows(name):
  own.of = name  # in state(), since the attributes of a view do not outlive a restart
  show_view("Wrote")

@command
def ran():
  """Look at each command that ran, and at what it wrote."""
  show_view("Ran")
press("ran", tip="click to see each command")(lambda _: ran())
menu("ran")(lambda _: [("copy the last command", lambda: copy(those()[-1].words[0]))])

@draws("top")
def top(below):
  """The way in for the mouse: how many commands run, or ran, at the end of the top row."""
  if not those() or me.width < 70: return below()
  runs = sum(a.end is None for a in those())
  said = f"  {many(runs, 'command')} run" + "s" * (runs == 1) if runs else f"  {len(those())} ran"
  return row(column(below(), grow=True), text((said, "accent" if runs else "faint"), w=len(said), on="ran"))
