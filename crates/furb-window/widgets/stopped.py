"""stopped: whose work a stop ends, said before it, and the one quiet row that says after it what ended. A press on that row shows each."""
halts = types.SimpleNamespace(those=[], until=0.0, open=False)

def his_work():
  """What a stop ends. What a kit does for itself belongs to no request, such as its copy of the files, and goes on."""
  return [a for a in going(True) if a.by]
def own_work(agent): return [a for a in his_work() if a.agent == agent]
def helpers_of(those):
  """The agents that work for what these calls asked them, and nobody else."""
  return [*dict.fromkeys(str(a.words[0]) for a in those if a.kind == "ask" and a.words[0] in agents and str(a.words[0]) != a.agent and any(b.agent == a.words[0] for b in going()))]
def stops_what(agent): return agent + (f", with what {helps[0] if len(helps) == 1 else many(len(helps), 'agent')} {'does' if len(helps) == 1 else 'do'} for it" if (helps := helpers_of(own_work(agent))) else "")
def all_work():
  those = his_work()
  return f"{many(len({a.agent for a in those}), 'agent')}, with {many(sum(a.kind == 'bash' for a in those), 'command')}"

async def stop_all():
  """Stop each agent, once he has read how much that ends."""
  got = await choose(f"Stop {all_work()}?", ["Stop all of them", "Let them work"])
  if got == "Stop all of them": halt(his_work())

def tells_stop(those):
  """One row for a stop. The next one takes its place."""
  halts.those = [(a.agent, a.kind, short("".join(s for s, *_ in pieces(label(a))), 200), a.lasted) for a in those if a.kind != "ask" or a.words[0] in agents]
  halts.until, halts.open = me.now + 30, False
  if not halts.those: notice("stopped the question")

def row_of_stop():
  ran, whose = [one for one in halts.those if one[1] == "bash"], [*dict.fromkeys(one[0] for one in halts.those)]
  of = whose[0] if len(whose) == 1 else many(len(whose), "agent")
  if len(ran) == 1: return f"Stopped {short(ran[0][2], max(16, me.width - 50))} after {seconds(ran[0][3])}"
  return f"Stopped {many(len(ran), 'command')} of {of}" if ran else f"Stopped {of}"

@wrap("notices")
def _(below):
  if not halts.those or not halts.open and halts.until <= me.now: return below
  if not halts.open: again(halts.until - me.now)
  head = text((row_of_stop(), "dim"), ("   ", ""), ("/resume", "accent", "resumes"), (" goes on with it" if len(halts.those) == 1 else " goes on with them", "faint"), lead="  ", cut=True, on="halts")
  if not halts.open: return column(below, head)
  many_, most = len({one[0] for one in halts.those}) > 1, max(3, me.height // 3)
  rows = [text(*[(f"{agent}  ", "")] * many_, (said, "dim"), lead="    ", right=[("  ", ""), (seconds(lasted) + "  ", "faint")], cut=True, on="halts") for agent, _, said, lasted in halts.those[:most]]
  return column(below, head, *rows, *[text((f"and {len(halts.those) - most} more", "faint"), lead="    ")] * (len(halts.those) > most))
@click("halts")
def _(_): halts.open = not halts.open; halts.until = me.now + 30
@tip("halts")
def _(_): return [("click to fold it" if halts.open else "click to see what was stopped", "faint")]
@click("resumes")
def _(_): resume()
