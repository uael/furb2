"""rex in the window: ctrl+o, /beside and the menu of an agent open it in a pane of Rex beside this window, as one more view of the session. The setting
kits.rex.agents names those whose pane opens by itself. panes.py of this kit asks Rex and knows which panes stand."""
import re, types

its = types.SimpleNamespace(panes=None, told=[], soon=False)

def tell(names, **said):
  """Give a wish to panes.py, with the words that open each of these agents."""
  words = {name: opens(name) for name in names}
  if not all(words.values()): return notice("This window is too old to open an agent in a pane: close it and open it again", "bad", 20)
  if not its.panes: its.panes = Program("panes.py", heard)
  its.panes.say(session=words[names[0]][-3], words=words, cells=[me.wide, me.height], folder=me.folder, **said)  # the third last word names the session, at home and far

def heard(line):
  """A line of panes.py, or None when it ended."""
  if line is None: its.panes = None
  elif not isinstance(line, dict): return
  elif "unnamed" in line: notice(f"The session does not take the name of this pane: {line['unnamed']}", "bad", 30)
  elif "stays" in line: notice(f"This pane stays open: {line['stays']}", "bad", 30)
  elif "fault" in line: notice(f"Rex could not open a pane: {line['fault']}. Click an agent in the list to see it here", "bad", 30)
  elif line.get("tab"): notice(f"{line['opened']} opened in its own tab, since a pane here would be too small", stay=12)
  elif line.get("here"): notice(f"you are already in the pane of {line['there']}")

def pane(agent):
  if agent not in living(): return notice(f"there is no agent {agent}. Agents here: {', '.join(living())}", "bad", 12)
  notice(f"{agent} opens in a pane", stay=2)
  tell([agent], open=agent)

@command
async def beside(agent=""):
  """Open an agent in a pane of Rex beside this window, or go to the pane that it has. With no name it is the one of this view."""
  if not agent and view.agent == me.first:
    others = [name for name in living() if name != me.first]
    if not others: return notice(f"{me.first} is the only agent here, and this window shows it. /beside {me.first} opens one more view of it", stay=12)
    agent = await choose("Open an agent in a pane", [*others, me.first])
  if agent or view.agent != me.first: pane(agent or view.agent)

@command
def close_pane(goes_on_in=""):
  """Close this pane of Rex. The session goes on, and so does all that runs in it."""
  if state("draft").text: return notice(f"{'All work goes on in ' + goes_on_in + '. ' if goes_on_in else ''}Your draft stands here, so this pane stays open", stay=60)
  if not its.panes: its.panes = Program("panes.py", heard)
  its.panes.say(leave=goes_on_in)

@key("ctrl+o")
def _():
  """Show this agent in a pane"""
  return beside()
@complete("/beside")
def agent(_):
  """The agents that live."""
  return [[name, one.get("model") or ""] for name, one in living().items()]
@menu("agent")
def _(name): return [["open it in a pane" + "  ctrl+o" * (name == view.agent), lambda: pane(name)]] * (name in living())
@wrap("offers")
def _(those):
  if me.width < 80 or len(living()) < 2 or me.opened == view.agent: return those
  at = 1 if view.agent != me.first else len(those)
  return [*those[:at], ("ctrl+o", "in a pane", "ctrl+o"), *those[at:]]

# The panes that open by themselves. A window that is a pane opens none, and only says which agent it shows.

@on("line")
def _(said):
  if me.opened or its.soon or not ("agents" in said or "config" in said): return
  its.soon = True
  loop.call_later(0.2, chosen)  # a window that opens hears of one agent after the other, and the setting gives their order

def chosen():
  its.soon = False
  named = next((k["value"] for k in me.config["keys"] if k["key"] == "kits.rex.agents"), None) or []
  wants = [name for one in named for name in living() if re.fullmatch(re.escape(one) + r"-?\d*", name)] if me.linked else its.told  # one that begins anew has a number behind its name
  if wants == its.told: return
  its.told = wants
  if wants: tell(wants, auto=wants)

@on("linked")
def _():
  if me.opened: tell([view.agent], shows=view.agent)
  elif me.words: tell([view.agent], named=True)  # the pane of an agent has the name of that one
@on("shows")
def _(name):
  if me.opened: tell([name], shows=name)
