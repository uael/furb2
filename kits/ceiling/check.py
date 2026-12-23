"""Past its ceiling, or held, an agent asks no model before a person answers, and what runs goes on."""
LINES = {"/ceiling 5": {"usd": 5}, "/ceiling 2.5 90000": {"usd": 2.5, "tokens": 90000}}
PLANTS = [
  ("a ceiling holds nothing", "[], made=made, before_reply=True)", "[], made=made)"),
  ("a copy begins with what its source spent", "[usd, tokens], [0, 0], loop()", "[usd, tokens], getattr(me, 'spent', [0, 0]), loop()"),
]

def bound(texts, Walk):
  """A ceiling in tokens, one in dollars, one in dollars with no price, and a hold: each asks a person once, and his answer lets the agent go on."""
  for first, spent, answer in [("ceiling(tokens=1000)", {"new": 900, "out": 200}, 5000), ("ceiling(5.0)", {"usd": 6.0}, 5.0), ("ceiling(5.0)", {}, 9000), ("pause('it is late')", {}, "go on")]:
    w = Walk(texts, ["ceiling"]); w.step("ask", "ask99", "int", "work", [])
    open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
    spends = {"window": 1_000_000, "keeps": 300, "new": 0, "out": 0, "written": 0, **spent}
    if first[0] == "c": w.give(open_("reply")[0], [first + "\nprint(1)", 100, spends])
    w.give(open_("reply")[0], [(first + "\n") * (first[0] == "p") + "await bash('x')\nprint(2)", 100, spends])
    w.give(open_("bash")[0], [0, "x"])
    if open_("reply") or len(open_("ask")) != 1: return f"after {first} and {spent} the open calls are {w.open}"
    w.give(open_("ask")[0], answer)
    if len(open_("reply")) != 1 or open_("ask"): return f"after {first} and the answer {answer} the open calls are {w.open}"
  w = Walk(texts, ["ceiling"]); w.step("ask", "ask99", "int", "work", [])
  for code in "ceiling(tokens=1000)", "pass": w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code + "\nprint(1)", 100, {**spends, "new": 900}])
  if w.furb.me.spent != [0, 900]: return f"two replies, of which one set the ceiling, spent {w.furb.me.spent}"
  w.copy()
  if w.furb.me.may != [0, 1000] or w.furb.me.spent != [0, 0]: return f"a copy may spend {w.furb.me.may} and spent {w.furb.me.spent}"

SCENES = {"an agent has a ceiling": bound}
