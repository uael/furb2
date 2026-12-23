"""learn: what your past taught is written where the next agent reads it, and what cost you the most is made cheaper."""

def learn():
  """Ask yourself what the work taught that stands in no text yet, and write it there. It starts by itself before your past shrinks."""
  return ask(list[str], "What did your past teach that stands in no text yet? A rule, a wish or a correction that a person gave, in his words. A cause that was hard to find. A way that failed, and why. "
    "Read first what the texts say already: a line that is wrong is changed, and no second one joins it. Then write each where who needs it will read it: the AGENTS.md of the folder that it is about, or a skill when only some tasks need it. "
    f"{'Do it as $' + settings['skill'] + ' says. ' if settings['skill'] else ''}Answer with the paths that you changed, or with none when it taught nothing new.")

async def step_back():
  """Ask yourself which step cost the most since the last time, and change what makes it cheaper. It starts by itself after each 15 minutes of work, or as settings say."""
  try: return await ask(list[str], _question())
  finally: me.steps = {}  # what this took is no part of the next one

# What follows is in no text that you read at your start. await read("furb:kits/learn/agent.py", span()) shows it.
FEW = 5  # replies that show no cost which comes again, and in which a person has his answer

def _steps():
  """What this agent did since it last stepped back. A copy begins its own, since its source is asked about what they share."""
  if getattr(me, "steps", {}).get("of") != me.name: me.steps = {"of": me.name, "at": loop().time(), "replies": 0, "spoke": 0, "took": {}}
  return me.steps

def _question():
  now, most = _steps(), sorted(_steps()["took"].items(), key=lambda one: -sum(one[1]))[:6]
  told = "; ".join(f"{len(took)} times {what}, {sum(took):.0f} s in all" for what, took in most)
  return (f"Step back. In the last {(loop().time() - now['at']) / 60:.0f} minutes these took the longest: {told or 'nothing was counted'}. "
    "Which step cost you the most, in seconds, tokens or tries, by what your past shows? Change now what makes it cheaper from here on: a def, a tool, a kit, a skill or a text that you may change. "
    "Look first whether it is there already or another agent just made it. Make one change, small enough for a few replies, and let one run show that it helps. Write no report and no plan. "
    "Answer with the paths or names that you changed, or at once with [] when no change would pay for itself.")

@on("compact")
def _before(): return learn()

@on("call")
def _counts(kind, *_): _steps()["replies"] += kind == "reply"

@on("message")
def _spoke(who, to, *_):
  if who[0] == "@" and to != "@people": _steps()["spoke"] = _steps()["replies"]

@on("done", "rest")
async def _due(id="", value=None, error=None):
  """No timer runs: only work that ends brings the question, so an agent at rest, or off for a night, is asked nothing. While it works, a person who just spoke comes first. At rest he has his answer."""
  now, a = _steps(), names.get(id)  # the end of a question is no work, and _steps() still holds what came before it
  if isinstance(a, Call) and a.what[0] in ("bash", "reply"):
    now["took"].setdefault(a.what[0] if a.what[0] == "reply" else f"`{' '.join(a.what[1][0].split())[:80]}`", []).append(loop().time() - a.since)
  if error or id.startswith("ask") or not settings["minutes"] or loop().time() - now["at"] < 60 * settings["minutes"] or now["replies"] - (now["spoke"] if id else 0) < FEW: return
  if any(a.what[0] == "ask" and a.what[1][0] == me.name and a.kit in kits for a in calls.values()): return  # one question of a kit at a time, also of the one that shrinks the past
  try: await step_back()
  except Refused: pass  # who stopped it knows
