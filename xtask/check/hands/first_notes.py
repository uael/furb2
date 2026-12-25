from hands import Hand

def first_notes(change, kits=("starters", "spending", "compact")):
  """What the work costs is told to who pays by use alone, and how full the memory is once half of it is used: one after the other, each once, and what he had is kept beside what his settings hold."""
  h = Hand(change, kits); one = lambda **how: h.line(agents={"main": {"model": "opus/high", "window": 200000, **how}})
  def works(): r = h.entry("reply", "room", "opus/high", 0, [], []); h.entry("done", f"reply{r}", ["pass", ""], None, cause=""); h.step(far=1)
  h.line(config={"keys": [{"key": "kits.starters.told", "value": ["program"]}], "wrong": []}); h.own["lives"]([{"name": "main", "ended": False, "model": "opus/high"}]); h.own["stands_whole"]()
  h.line(entry={"agent": "main", "row": 900, "cause": "", "at": h.now[0], "said": ["message", "@ada", "", "", "go"]}); h.row = 900
  one(used=1000, usd=3.0, plan=True); works(); assert "what this session cost" not in h.page, "a subscription covers it, and he reads of a price"
  one(used=1000, usd=3.0, plan=False); works(); assert "what this session cost" in h.page, "nothing tells him that the work costs money"
  one(used=150000, usd=3.0, plan=False); h.key("esc"); h.step(far=1); assert "what this session cost" not in h.page and "what fills" not in h.page, "one note follows the other at once"
  assert h.sent[-1]["command"] == '/config kits.starters.told ["program", "price"]', h.sent
  works(); assert "See what fills the context" in h.page and "what this session cost" not in h.page, "half of the memory is used, and nothing says so"

LAWS = [(first_notes, None, {"kits/starters/window.py": [('for one in agents.values() if not one.get("plan"))', "for one in agents.values())")]})]
