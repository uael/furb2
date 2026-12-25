"""afar in the window: the sessions of the machines that kits.afar.machines holds and those that a program in the folder ways of furb leads to stand among those of this one, and a press goes on there. watch.py of this kit asks each, beside this window."""
import types

its = types.SimpleNamespace(names=([], False), ways=[], runs=None, rows=[], lost=[], seeks=None, at=0.0)
own = state("afar", hosts=[], been=[], ways=False)  # the machines that his ssh knows by a name, those where he has been, and whether programs can lead to more

def heard(line, run=None):
  """What watch.py tells, or None at its end. Then none of theirs stands in the list any more."""
  if run is not its.runs: return  # the one before, for other names
  if line is None and its.runs and its.runs.why: notice(f"Your other machines are not in the list: {its.runs.why}", "bad")
  if line is None: its.runs = None
  its.rows, its.lost, its.ways = (line["sessions"], line["wrong"], line["ways"]) if line else ([], [], [])
  show("told_sessions", {"far": its.rows, "lost": its.lost})

@on("line")
def _(*_):
  """The names can change while the window is open."""
  if not me.linked or me.far: return
  watches()
def watches():
  names = [*dict.fromkeys([*(named() or []), *own.been])]
  if (names, own.ways) == its.names: return
  if its.runs: its.runs.end()
  its.names, its.runs = (names, own.ways), None
  if names or own.ways: its.runs = run = Program("watch.py", lambda line: heard(line, run), *names)
  else: heard(None)

# Before the first words he chooses the machine, as he chooses the project and the model.

def here_(): return me.folder.partition(":")[0] if me.far else ""
def machines(): return [*dict.fromkeys([*[here_()] * bool(me.far), *(named() or []), *its.ways, *own.been, *own.hosts])]
def named(): return next((one["value"] for one in me.config["keys"] if one["key"] == "kits.afar.machines"), None)

@on("drawn")
def _(*_):
  """The names that ssh knows are read where he sits, as the window begins and once an hour. A window that reached another machine keeps the name of that one, so its sessions stand in his list from then on."""
  if me.whole and me.linked and not its.seeks and me.now - its.at >= 3600: seeks(*[here_()] * bool(me.far))
def seeks(*words): its.seeks = Program("hosts.py", found, *words)
def found(line):
  if line is None: its.seeks, its.at = None, me.now
  elif (line["hosts"], line["been"], line["ways"]) != (own.hosts, own.been, own.ways):
    own.hosts, own.been, own.ways, me.dirty = line["hosts"], line["been"], line["ways"], True
    if not me.far: watches()

def list_(): return next((one for one in dialogs if getattr(one, "only", "") == "Machines"), None)
def begins(to):
  """A new session there, by the kit of the projects, which takes what he wrote along. : leads back to where he sits."""
  order(f"/new {to}")

@wrap("deeds")
def _(below):
  if not (p := list_()): return below
  said, away = p.value.strip(), {one[0]: one[1] for one in its.lost}
  def one(name, to, about, tells=""): return deed(name, lambda: begins(to) if to else p.end(), about=about, group="Machines", rare=True, tells=(tells, "", "warn" if tells == "away" else ""), says=("stay" if not to else "go back" if to == ":" else "begin there", ""))
  rows = [one("this machine", ":" * bool(me.far), "Where you sit", "" if me.far else "you are here")]
  for machine in machines():
    if machine == here_(): rows.append(one(machine, "", "No folder" if homeless(me.folder, "") else me.folder.partition(":")[2], "you are here")); continue
    rows.append(one(machine, f"{machine}:", away.get(machine) or "A session with no folder there", "away" if machine in away else ""))
    if machine in own.been and machine not in [*(named() or []), *its.ways]: rows[-1].also, rows[-1].says = lambda machine=machine: seeks(f"-{machine}"), ("begin there", "leave it out of your list")
    places = {}
    for each in its.rows:
      if each["machine"] == machine and each["project"] and not each.get("gone"): places.setdefault(each["project"], []).append(each)
    for project, those in places.items(): folder = project if project[:1] == "/" else those[0]["folder"]; rows.append(one(f"{project.rstrip('/').rpartition('/')[2]} on {machine}", f"{machine}:{folder}", folder, f"{len(those)} session{'s' * (len(those) != 1)}"))
  if re.fullmatch(r"([^-/~:\s][^/:\s]*):(\S*)", said): rows.insert(0, one(said, said, "Begin there, as furb MACHINE:FOLDER does"))
  return [*(below or []), *rows]

@command
def machines_():
  """Choose another machine, on which a new session begins, or go back to this one"""
  if not its.seeks: seeks()
  show("lists", "Machines", "Search your machines, or type one with its folder, as mini:~/shop")

@wrap("steers")
def _(below, agent, person):
  """Before the first words the row of the input says on which machine they go to work. It stands there with no other one known too, or the row would move under the pointer once they are."""
  if person or not show("blank") or me.width < 76: return below
  return [*(below or []), ("   ", ""), (here_() or "here", "" if me.far else "dim", "machines")]
@click("machines")
def _(_): machines_()
@tip("machines")
def _(_): return [("click to go back, or to another machine" if me.far else "click to begin on another machine", "faint")]
