"""What the past taught is asked while it is whole, once for each compaction, and no fault there keeps the past from shrinking."""
PLANTS = [("a past shrinks before it is asked what it taught", '@on("compact")\n', "")]

def before(texts, Walk):
  """Past its limit an agent is asked what it learned, and then what stays, also when the first question fails, and in a copy that begins between the two."""
  for ends in [["AGENTS.md"], None], [None, "ada stopped it"], None:
    w = Walk(texts, ["compact", "learn"]); w.step("ask", "ask9", "int", "work", [])
    asked = lambda: [(name, a[2][1]) for name, a in w.open.items() if a[0] == "ask"]
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", 400_000, {"window": 1_000_000, "keeps": 300}])
    w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "x"])
    if [answer_type for _, answer_type in asked()] != ["list[str]"]: return f"at the limit there is asked {asked()}"
    if ends: w.give(asked()[0][0], *ends)
    else: w.copy(); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["pass", 400_000, {"window": 1_000_000, "keeps": 300}])
    want = "tuple[list[str], str]" if ends else "list[str]"
    if [answer_type for _, answer_type in asked()] != [want]: return f"after it learned with {ends} there is asked {asked()} and not {want}"

SCENES = {"a past that teaches": before}
