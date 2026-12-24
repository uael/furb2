# What went wrong before anything could begin: one sentence, the place, and what helps.

WAYS = "In a terminal, `furb rollback` opens this session with the furb of before."

def failed_at(why):
  """The last line of a trace, which says what failed, and where that was. Any other reason is its own sentence."""
  if "Traceback (most recent call last)" not in why: return why, None
  said = next(line.strip() for line in reversed(why.splitlines()) if line.strip())
  places_ = re.findall(r'File "([^"<]+)", line (\d+)', why)
  return said, ":".join(places_[-1]).replace("furb:", "engine.py:") if places_ else None

def sentence(agent, why):
  said, at = failed_at(why)
  if said == why: return [text((f"{agent} stands still: {why}", "bad"), lead=("■ ", "bad"))]
  whole = trouble.whole == agent
  return [text((f"{agent} cannot go on: {said}", "bad"), lead=("■ ", "bad")), text((homed(at), "dim"), lead="  ") if at else None, text(*inline(WAYS), lead="  "),
    text((f"{'▾' if whole else '▸'} all of it", "dim"), lead="  ", on=f"trace {agent}"), text((why.strip(), "dim"), lead="    ") if whole else None]

trouble = types.SimpleNamespace(whole=None)
@click("trace")
def _(agent): trouble.whole = None if trouble.whole == agent else agent
@tip("trace")
def _(agent): return [("Click to fold it again" if trouble.whole == agent else "Click to read each step that led there", "dim")]

def misread():
  """Each line of the settings that cannot be, with the click that reads the files again."""
  those = me.config["wrong"]
  if not those: return []
  rows = []
  for w in those[:3]:
    file = homed(w["file"])
    rows += [text((f"Could not read {file.rpartition('/')[2]}{f', line {w["line"]}' if w['line'] else ''}: {w['key'] + ': ' if w['key'] else ''}{w['why']}", "bad"), lead=("■ ", "bad"), most=3), text((file + f":{w['line']}" * bool(w["line"]), "dim"), lead="  ", cut=True)]
  if len(those) > 3: rows.append(text((f"and {len(those) - 3} more, which /config names", "dim"), lead="  "))
  return [*rows, text(("Fix this, then click here to load it again", "accent"), lead="  ", on="reread")]
@click("reread")
def _(_name): order("/reload")
@tip("reread")
def _(_name): return [("Read the settings again. All other lines hold meanwhile", "dim")]

@wrap("requests")
def _(below):
  """The agents that stand still, and the settings that could not be read, above the input."""
  rows = [*misread(), *[line for agent, why in halted for line in sentence(agent, why)]]
  return column(*rows, below) if rows else below
