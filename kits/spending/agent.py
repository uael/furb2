"""spending: `await spending()` says what all cost."""

# What follows is in no text that you read at your start. await read("furb://kits/spending/agent.py", span()) shows it.
COMMANDS = {"spending": "See what all sessions cost. Today or in the last days, at list price"}
import json, shlex as _shlex

_BY = "agent", "session", "account", "model", "hour", "limit", "wish"
WORDS = {"spending": {"by": [*_BY]}}

async def spending(by="agent", days=1) -> str:
  """What the replies of all sessions of this furb cost today, or in the last days=7, at list price: in all, then by "agent", "session", "account", "model" or "hour". by="limit" says who used up each limit of an account, and by="wish" how many minutes and tokens a feature takes here, from the words of a person until it works. What a subscription covers is no bill."""
  if by not in _BY: raise Refused(f"by is {', '.join(_BY)}, and not {by!r}")
  if not 1 <= days <= 7: raise Refused(f"days is 1 to 7, and not {days}")
  return (await bash(f"python3 -B {_shlex.quote(settings['folder'] + '/look.py')}", json.dumps({"by": by, "days": days}), timeout=300)).strip()
