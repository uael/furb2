"""afar in the window: the sessions of the machines that kits.afar.machines holds stand among those of this one, and a press goes on there. watch.py of this kit asks each by ssh, beside this window."""
import types

its = types.SimpleNamespace(names=[], runs=None)

def heard(line):
  """What watch.py tells, or None at its end. Then none of theirs stands in the list any more."""
  if line is None and its.runs and its.runs.why: notice(f"Your other machines are not in the list: {its.runs.why}", "bad")
  if line is None: its.runs = None
  show("told_sessions", {"far": line["sessions"] if line else [], "lost": line["wrong"] if line else []})

@on("line")
def _(*_):
  """The names can change while the window is open."""
  if not me.linked or me.far: return
  names = next((one["value"] for one in me.config["keys"] if one["key"] == "kits.afar.machines"), None) or []
  if names == its.names: return
  if its.runs: its.runs.end()
  its.names, its.runs = names, Program("watch.py", heard, *names) if names else None
  if not names: heard(None)
