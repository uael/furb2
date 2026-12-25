from hands import Hand
import json

def orphans(change):
  """The row of an agent that waits for a provider bears its new name, and goes once the agent ended, also in a window that opens later."""
  def waits(h):
    h.line(agents={"probe": {"model": "codex/x", "used": 0, "window": 200000}})
    h.line(entry={"agent": "probe", "row": 1, "cause": "room", "at": h.now[0], "said": ["reply", "ask1", "codex/x", 0, []]})
    h.line(flow=["probe", "reply1", json.dumps({"waits": "limit: The usage limit has been reached.", "down": h.now[0], "until": h.now[0] + 9000, "tries": 1}) + "\n"]); h.step(far=1)
  h = Hand(change); waits(h); assert "probe" in h.page and "The usage limit" in h.page, "nothing says that the agent waits"
  h.line(named={"was": "probe", "is": "other"}); h.step(far=1); assert "other" in h.page and "The usage limit" in h.page, "the row is lost with the older name"
  h.line(agents={"other": None}); h.step(far=1); assert "The usage limit" not in h.page, "an agent that ended still waits"
  h = Hand(change); waits(h); one = {"model": "opus/high", "used": 0, "window": 200000, "was": []}
  h.furb.seen["all"] = {"at": 0, "got": []}; h.line(seen="all", agents=[{**one, "name": "main", "ended": False}, {**one, "name": "probe", "ended": True}]); h.step(far=1); assert "The usage limit" not in h.page, "an agent that ended before the link came back still waits"

LAWS = [(orphans, None, {"crates/furb-client/widgets/trouble.py": [("a.agent in living() and (flow", "(flow")]})]
