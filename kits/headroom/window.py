"""headroom in the window: a command that stands still or runs slowly for the sake of the machine says so where it runs, with the reason."""
NOW = "~/.local/state/furb/headroom/now.json"  # what headroom.py writes at each look

def guarded():
  """What the guard of this machine says now, or nothing when it is gone."""
  try: now = json.loads((look(files=[NOW], most=200_000) or [["", "{}"]])[0][1])
  except ValueError: return {}
  return now if me.now - me.offset - now.get("at", 0) < 60 else {}

@wrap("queued")
def _stands(below, b):
  if below or b.end is not None: return below
  mine = lambda folder: folder.endswith(f"/jobs/{b.name}") and f"/{me.session}/" in folder and (folder.split("/")[-3] == b.agent or folder.split("/")[-3] not in agents)
  now = guarded()
  held = next((how["why"] for folder, how in now.get("held", {}).items() if mine(folder)), "")
  return {"memory is short": "standing still while memory is short"}.get(held, "waiting for another large command") if held else "making room for another project" if any(map(mine, now.get("slowed", ()))) else below

@wrap("hides")
def housekeeping(below, a):
  """The program that guards the machine runs as long as the session, for nobody in particular: an agent at rest read as working for hours."""
  return below or not a.by and a.kind == "bash" and str(a.words[0]).startswith("args=$(ps -o args= -p $PPID); session=")
