"""Past its ceiling an agent asks no model before a person answers, and what runs goes on. Each window reads what is used of it."""
LINES = {"/ceiling 5": {"usd": 5}, "/ceiling 2.5 90000": {"usd": 2.5, "tokens": 90000}}
PLANTS = [
  ("a ceiling holds nothing", "[], made=made, before_reply=True)", "[], made=made)"),
  ("a copy begins with what its source spent", "[usd, tokens], [0, 0], loop()", "[usd, tokens], getattr(me, 'spent', [0, 0]), loop()"),
  ("no window hears what a reply spent", 'k in ("new", "written", "out"))]\n  _tell()', 'k in ("new", "written", "out"))]'),
  ("what is used stands twice", "old.cancel()", "pass"),
  ("a bound that is gone still stands", "  me.bound = None\n  if not any(me.may): return\n", ""),
  ("an ask waits for what only tells", "  me.bound.by = None\n", ""),
  ("back on, the kit tells no window", 'if any(getattr(me, "may", [])): _tell()', "pass"),
]

def _open(w, kind): return [n for n, a in w.open.items() if a[0] == kind and not (kind == "ask" and a[2][3])]
def _tells(w): return [a[2][3][0] for a in w.open.values() if a[0] == "ask" and a[2][3]]

def bound(texts, Walk):
  """A ceiling in tokens, one in dollars, and one in dollars with no price: each asks a person once, and his answer lets the agent go on."""
  for first, spent, answer in [("ceiling(tokens=1000)", {"new": 900, "out": 200}, 5000), ("ceiling(5.0)", {"usd": 6.0}, 5.0), ("ceiling(5.0)", {}, 9000)]:
    w = Walk(texts, ["ceiling"]); w.step("ask", "ask99", "int", "work", [])
    open_ = lambda kind: _open(w, kind)
    spends = {"window": 1_000_000, "keeps": 300, "new": 0, "out": 0, "written": 0, **spent}
    w.give(open_("reply")[0], [first + "\nprint(1)", 100, spends])
    w.give(open_("reply")[0], ["await bash('x')\nprint(2)", 100, spends])
    w.give(open_("bash")[0], [0, "x"])
    if open_("reply") or len(open_("ask")) != 1: return f"after {first} and {spent} the open calls are {w.open}"
    w.give(open_("ask")[0], answer)
    if len(open_("reply")) != 1 or open_("ask"): return f"after {first} and the answer {answer} the open calls are {w.open}"
  w = Walk(texts, ["ceiling"]); w.step("ask", "ask99", "int", "work", [])
  for code in "ceiling(tokens=1000)", "pass": w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code + "\nprint(1)", 100, {**spends, "new": 900}])
  if w.furb.me.spent != [0, 900]: return f"two replies, of which one set the ceiling, spent {w.furb.me.spent}"
  w.copy()
  if w.furb.me.may != [0, 1000] or w.furb.me.spent != [0, 0]: return f"a copy may spend {w.furb.me.may} and spent {w.furb.me.spent}"

def told(texts, Walk):
  """Each window reads the bound and what is used of it: once, after each reply, for a copy from zero, also when the kit was off, and no more once the bound is gone."""
  spends = {"window": 1_000_000, "keeps": 300, "new": 100, "out": 20, "written": 0, "usd": 0.5}
  w = Walk(texts, ["ceiling"]); w.command("/ceiling 5"); w.step("ask", "ask99", "int", "work", [])
  stands = lambda usd, may=(5.0, 0): [(one["state"], one["goes"], one["may"], one["spent"][0]) for one in _tells(w)] == [("ceiling", True, [*may], usd)]
  if not stands(0): return f"after /ceiling 5 a window reads {_tells(w)}"
  w.give(_open(w, "reply")[0], ["left = await bash('x')", 100, spends])
  if not stands(0.5): return f"after a reply of $0.5 a window reads {_tells(w)}"
  w.on.remove("ceiling"); w.step("kit", "ceiling", None)
  if _tells(w): return f"with the kit off a window reads {_tells(w)}"
  w.on.add("ceiling"); w.step("kit", *w.kits["ceiling"])
  if not stands(0.5): return f"back on, a window reads {_tells(w)}"
  w.copy()
  if not stands(0): return f"of a copy a window reads {_tells(w)}"
  w.command("/ceiling 0")
  if _tells(w): return f"with no bound a window reads {_tells(w)}"
  one = Walk(texts, ["ceiling"]); one.step("ask", "ask99", "int", "work", []); one.give(_open(one, "reply")[0], ["ceiling(5.0)", 100, spends])
  if not _open(one, "reply"): return f"an agent that bound itself is asked no more, and open is {one.open}"

SCENES = {"an agent has a ceiling": bound, "each window reads what is used of it": told}

def bounded(w):
  """Beside the model stands what is used of the bound, after each reply and a restart. A press gives another one, and what is no number is told."""
  script, settings = w.base / "home/kits/script/script.py", w.base / "home/furb.toml"
  said = script.read_text(); assert said.count('"used": 1000') == 1, "the script tells its price at another place"
  script.write_text(said.replace('"used": 1000', '"used": 1000, "usd": 2.25'))
  w.until("to main +script"); w.kill(); settings.write_text(settings.read_text() + "kits.ceiling.on = true\n"); w.open()
  w.until("to main +script"); w.type("/ceiling 5\r"); w.until(r"to main +script.* \$0\.00 of \$5\.00")
  w.type("Go\r"); w.until(r"to main +script.* \$2\.25 of \$5\.00")
  w.rest(1.5); w.kill(); w.open(); w.until(r"to main +script.* \$2\.25 of \$5\.00")
  w.press(*w.find(r"\$2\.25 of")); w.until("How many dollars may main spend"); w.type("much\r"); w.until("much is no number of dollars")
  w.press(*w.find(r"\$2\.25 of")); w.until("How many dollars may main spend"); w.type("4\r"); w.until(r"to main +script.* \$0\.00 of \$4\.00")
  w.type("More\r"); w.until(r"to main +script.* \$2\.25 of \$4\.00"); w.type("More\r"); w.until(r"main spent \$4\.50 of the \$4")

WINDOWS = {"bounded": ('say("heard")', bounded)}
WINDOW_PLANTS = {"bounded": ('how["may"], how["spent"]', 'how["may"], (0, 0)')}
