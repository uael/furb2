"""Past its ceiling an agent asks no model before a person answers, and what runs goes on. Each window reads what is used of it."""
LINES = {"/budget 5": {"usd": 5}, "/budget 2.5 90000": {"usd": 2.5, "tokens": 90000}, "/budget 3 name=judge": {"usd": 3, "name": "judge"}}
WAKES = ["/budget"]  # what stood still for the bound goes on with a larger one
WORDS = {("budget", "name"): ("agent1", "agent1")}
PLANTS = [
  ("a ceiling holds nothing", "[], made=made, before_reply=True)", "[], made=made)"),
  ("a copy begins with what its source spent", "took if now is None else 0 for", "took for"),
  ("more of one bound takes the other away", "was if now is None else now for", "now or 0 for"),
  ("the question stays though /budget gave more", "in calls.values(): held.cancel()", "in calls.values(): pass"),
  ("0 dollars more takes the bound away", "gives(more) if more > 0 else", "gives(more) if True else"),
  ("more dollars let it go on past its tokens", "  _tell()\n  _over()\n", "  _tell()\n"),
  ("no window hears what a reply spent", 'k in ("new", "written", "out"))]\n  _tell()', 'k in ("new", "written", "out"))]'),
  ("what is used stands twice", "old.cancel()", "pass"),
  ("a bound that is gone still stands", "  me.bound = None\n  if not any(me.may): return\n", ""),
  ("an ask waits for what only tells", "  me.bound.by = None\n", ""),
  ("back on, the kit tells no window", 'if any(getattr(me, "may", [])): _tell()', "pass"),
  ("it is told at each reply", "was < mark * may <= now", "now"),
  ("nobody tells it before the end", "MARKS = 0.5, 0.9", "MARKS = ()"),
  ("a bound for another agent becomes its own", 'if name not in ("", me.name): return', "if False: return"),
  ("it takes away the bound that a person gave", "if own and wider and", "if False and"),
  ("what keeps the cache warm asks for a price", " and value[0].strip()", ""),
  ("its own bound holds for good", "me.bound_by_other = not own", "me.bound_by_other = True"),
]

def _open(w, kind): return [n for n, a in w.open.items() if a[0] == kind and not (kind == "ask" and a[2][3])]
def _tells(w): return [a[2][3][0] for a in w.open.values() if a[0] == "ask" and a[2][3]]

def bound(texts, Walk):
  """A ceiling in tokens, one in dollars, and one in dollars with no price: each asks a person once, and his answer lets the agent go on."""
  for first, spent, answer in [("budget(tokens=1000)", {"new": 900, "out": 200}, 5000), ("budget(5.0)", {"usd": 6.0}, 5.0), ("budget(5.0)", {}, 9000)]:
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
  for code in "budget(tokens=1000)", "pass": w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code + "\nprint(1)", 100, {**spends, "new": 900}])
  if w.furb.me.spent != [0, 900]: return f"two replies, of which one set the ceiling, spent {w.furb.me.spent}"
  k = Walk(texts, ["ceiling"]); k.step("ask", "ask99", "int", "work", [])
  for code, usd in ("budget(5.0)\nprint(1)", 0.5), ("", None): k.give(_open(k, "reply")[0], [code, 100, {**spends, "out": 1, "usd": usd}])
  if _open(k, "ask"): return f"a reply with no words, as one that keeps the past in the cache, asks a person for its price: {k.open}"
  w.copy()
  if w.furb.me.may != [0, 1000] or w.furb.me.spent != [0, 0]: return f"a copy may spend {w.furb.me.may} and spent {w.furb.me.spent}"

def told(texts, Walk):
  """Each window reads the bound and what is used of it: once, after each reply, for a copy from zero, also when the kit was off, and no more once the bound is gone."""
  spends = {"window": 1_000_000, "keeps": 300, "new": 100, "out": 20, "written": 0, "usd": 0.5}
  w = Walk(texts, ["ceiling"]); w.command("/budget 5"); w.step("ask", "ask99", "int", "work", [])
  stands = lambda usd, may=(5.0, 0): [(one["state"], one["goes"], one["may"], one["spent"][0]) for one in _tells(w)] == [("ceiling", True, [*may], usd)]
  if not stands(0): return f"after /budget 5 a window reads {_tells(w)}"
  w.give(_open(w, "reply")[0], ["left = await bash('x')", 100, spends])
  if not stands(0.5): return f"after a reply of $0.5 a window reads {_tells(w)}"
  w.on.remove("ceiling"); w.step("kit", "ceiling", None)
  if _tells(w): return f"with the kit off a window reads {_tells(w)}"
  w.on.add("ceiling"); w.step("kit", *w.kits["ceiling"])
  if not stands(0.5): return f"back on, a window reads {_tells(w)}"
  w.copy()
  if not stands(0): return f"of a copy a window reads {_tells(w)}"
  w.command("/budget 0")
  if _tells(w): return f"with no bound a window reads {_tells(w)}"
  one = Walk(texts, ["ceiling"]); one.step("ask", "ask99", "int", "work", []); one.give(_open(one, "reply")[0], ["budget(5.0)", 100, spends])
  if not _open(one, "reply"): return f"an agent that bound itself is asked no more, and open is {one.open}"

def warned(texts, Walk):
  """It reads what is used at half and at nine tenths, once each, and at no other reply."""
  w = Walk(texts, ["ceiling"]); w.command("/budget 5 1000000"); w.step("ask", "ask99", "int", "work", [])
  said = lambda: [t[1] for t in w.furb.history + w.furb.inbox if t[0] == "ceiling"]
  for usd, want in (2.0, 0), (0.6, 1), (1.0, 1), (0.95, 2), (0.1, 2):
    w.give(_open(w, "reply")[0], [f"print({usd})", 100, {"window": 1_000_000, "keeps": 300, "new": 100, "out": 20, "written": 0, "usd": usd}])
    if len(said()) != want: return f"after another ${usd} it read {said()}"
  if "$2.60 of the $5.00 and 240 of the 1,000,000 tokens" not in said()[0] or "$4.55 of the $5.00" not in said()[1]: return f"it read {said()}"

def given(texts, Walk):
  """A bound goes to another agent by its name, and the one that has it from another can make it smaller alone. One that it gave itself is its own."""
  spends = {"window": 1_000_000, "keeps": 300, "new": 100, "out": 20, "written": 0, "usd": 0.5}
  def play(code): w.give(_open(w, "reply")[0], [code + "\nprint(1)", 100, spends]); return w.furb.me.may
  w = Walk(texts, ["ceiling"]); w.step("ask", "ask99", "int", "work", [])
  play("budget(3, name='judge')")
  sent = [a for a in w.open.values() if a[0] == "talk"]
  if len(sent) != 1 or "judge" not in str(sent[0]) or ".budget(3, None)" not in str(sent[0]) or any(getattr(w.furb.me, "may", [])): return f"budget(3, name='judge') sent {sent}, and its own bound is {w.furb.me.may}"
  w = Walk(texts, ["ceiling"]); w.step("ask", "ask99", "int", "work", [])
  if play("budget(5.0)") != [5.0, 0] or play("budget(9.0)") != [9.0, 0] or play("budget()") != [0, 0]: return f"of its own bound is left {w.furb.me.may}"
  w.command("/budget 5")
  if (got := play("budget(9.0)")) != [5.0, 0] or play("budget()") != [5.0, 0]: return f"a person gave 5, and it took {got}, then {w.furb.me.may}"
  if play("budget(2.0)") != [2.0, 0] or play("budget(5.0)") != [2.0, 0]: return f"it made the bound smaller, and has {w.furb.me.may}"
  w.command("/budget 7")
  if w.furb.me.may != [7.0, 0]: return f"a person gave 7, and it has {w.furb.me.may}"

def keeps(texts, Walk):
  """A bound in dollars and one in tokens hold side by side: who changes one leaves the other with what was spent of it. /budget ends the question that stands, and 0 lets the agent stand still."""
  spends = {"window": 1_000_000, "keeps": 300, "new": 100, "out": 0, "written": 0, "usd": 0.5}
  w = Walk(texts, ["ceiling"]); w.command("/budget 5 1000"); w.step("ask", "ask99", "int", "work", [])
  spend = lambda **more: w.give(_open(w, "reply")[0], ["await bash('x')" if more.get("runs") else f"print({len(w.furb.history)})", 100, {**spends, **more}])
  stands = lambda: (w.furb.me.may, w.furb.me.spent, len(_open(w, "reply")), len(_open(w, "ask")))
  spend(new=2000); w.give(_open(w, "ask")[0], 100_000)
  if stands() != ([5.0, 100_000], [0.5, 0], 1, 0): return f"after more tokens the bound, what is spent, and the open replies and questions are {stands()}"
  spend(usd=100.0)
  if stands()[2:] != (0, 1): return f"past the dollars, with tokens left, stand {stands()}"
  w.command("/budget usd=50")
  if stands() != ([50, 100_000], [0, 100], 1, 0): return f"after /budget usd=50 stand {stands()}"
  spend(usd=60.0); w.give(_open(w, "ask")[0], 0)
  if stands()[2:] != (0, 1) or stands()[0] != [50, 100_000]: return f"he gave 0 dollars more, and there stand {stands()}"
  w.give(_open(w, "ask")[0], 3.0)
  if stands() != ([3.0, 100_000], [0, 200], 1, 0): return f"he gave 3 dollars after 0, and there stand {stands()}"
  spend(usd=4.0, new=200_000); w.command("/budget 9")
  if stands()[2:] != (0, 1) or "tokens" not in str(w.open[_open(w, "ask")[0]]): return f"more dollars let it go on past its tokens: {stands()}"

SCENES = {"one bound leaves the other": keeps, "an agent has a ceiling": bound, "each window reads what is used of it": told, "it reads how much is left": warned, "a bound for another agent": given}

def bounded(w):
  """Beside the model stands what is used of the bound, after each reply and a restart. A press gives another one, also before the window knows the session, and what is no number is told."""
  import subprocess
  script, settings = w.base / "home/kits/script/script.py", w.base / "home/furb.toml"
  said = script.read_text(); assert said.count('"used": 1000') == 1, "the script tells its price at another place"
  script.write_text(said.replace('"used": 1000', '"used": 1000, "usd": 2.25'))
  w.until("to main +script"); w.kill(); settings.write_text(settings.read_text() + "kits.ceiling.on = true\n"); w.open()
  w.until("to main +script"); w.type("/budget 5\r"); w.until(r"to main +script.* \$0\.00 of \$5\.00")
  w.type("Go\r"); w.until(r"to main +script.* \$2\.25 of \$5\.00")
  w.rest(1.5); w.kill(); subprocess.run(["pkill", "-STOP", "-f", f"serve {w.room}"])  # the page of the window before stands, and the session says nothing yet
  try: w.open(); w.until(r"to main +script.* \$2\.25 of \$5\.00"); w.press(*w.find(r"\$2\.25 of")); w.rest(0.5)
  finally: subprocess.run(["pkill", "-CONT", "-f", f"serve {w.room}"])
  w.until("How many dollars may main spend"); w.type("much\r"); w.until("much is no number of dollars")
  w.press(*w.find(r"\$2\.25 of")); w.until("How many dollars may main spend"); w.type("4\r"); w.until(r"to main +script.* \$0\.00 of \$4\.00")
  w.type("More\r"); w.until(r"to main +script.* \$2\.25 of \$4\.00"); w.type("More\r"); w.until(r"main spent \$4\.50 of the \$4")

def bounds(w):
  """/budget with the name of an agent binds that one, which did not have the kit."""
  w.until("to main +script"); w.type("/kit ceiling\r"); w.type("/start_agent judge\r"); w.type("/budget 3 "); w.until("How much may be spent"); w.type("name=judge"); w.until("judge +(idle|running)"); w.type("\r")  # until the kit is on, nobody knows the command
  w.type("Go\r"); w.until(r"it may \[3(\.0)?, 0\]")

WINDOWS = {"bounded": ('say("heard")', bounded), "bounds": ("""if me.name == "main": say("it may " + await ask(str, "What may you spend?", "judge"))
else:
  while not any(getattr(me, "may", [])): await asyncio.sleep(0.1)
  answer(str(me.may))""", bounds)}
WINDOW_PLANTS = {"bounded": ('how["may"], how["spent"]', 'how["may"], (0, 0)')}
