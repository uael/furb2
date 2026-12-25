"""An agent reads what was spent by one command, and a person sees it by agent, session, account, model and hour, apart by who pays, and who uses up a limit. try.py holds the numbers. Past its budget an agent asks no model before a person answers, and what runs goes on."""
import json

PROGRAMS = ["print(await spending())", "print(await spending('limit', 7))", "try: await spending('week')\nexcept Refused: pass"]
COMMANDS = ["/spending", "/spending days=7 model"]
LINES = {"/spending days=7 model": {"by": "model", "days": 7}, "/spending days=7": {"days": 7}, "/budget 5": {"usd": 5}, "/budget 2.5 90000": {"usd": 2.5, "tokens": 90000}, "/budget 3 name=judge": {"usd": 3, "name": "judge"}}
WAKES = ["/budget"]  # what stood still for the bound goes on with a larger one
WORDS = {("spending", "by"): ("model", "model"), ("spending", "days"): ("7", 7), ("budget", "name"): ("agent1", "agent1")}
PLANTS = [
  ("an agent asks for the week and reads the day", '"days": days}', '"days": 1}'),
  ("a word that names nothing goes to the program", "if by not in _BY:", "if False:"),
  ("a month is promised and seven days are told", "1 <= days <= 7", "1 <= days"),
  ("the program is sought where the agent works", "settings['folder'] + '/look.py'", "'look.py'"),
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
  ("/budget alone takes the bound away", "if usd is None and tokens is None: return _stands()", "if usd is None and tokens is None: usd = tokens = 0"),
  ("its own bound holds for good", "me.bound_by_other = not own", "me.bound_by_other = True"),
]

def _runs(texts, Walk, code):
  """An agent whose first reply is this program, with the words and the stdin of the command that it began."""
  w = Walk(texts, ["spending"]); w.step("ask", "ask99", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  return w, [(n, a[2]) for n, a in w.open.items() if a[0] == "bash"]

def _reads(w): return "\n".join(text for _, text in w.furb.history + w.furb.inbox)

def told(texts, Walk):
  """spending() asks the program of the kit, wherever the agent works, and the agent reads what it says."""
  w, runs = _runs(texts, Walk, "me.cwd = '/elsewhere'\nprint('SAID', await spending('limit', days=7))")
  if len(runs) != 1: return f"it began {runs}"
  (name, words), = runs
  if "/kits/spending/look.py" not in words[0] or json.loads(words[1]) != {"by": "limit", "days": 7}: return f"it runs {words}"
  w.give(name, [0, "work, five hour: 62% used\n"])
  if "SAID work, five hour: 62% used" not in _reads(w): return f"the agent reads {_reads(w)[-300:]}"

def fails(texts, Walk):
  """A program that fails says why to the agent, and never that nothing was spent."""
  w, ((name, _),) = _runs(texts, Walk, "print('SAID', await spending())")
  w.give(name, [1, "no Python here"])
  if "no Python here" not in _reads(w) or "SAID no" in _reads(w): return f"the agent reads {_reads(w)[-300:]}"

def refuses(texts, Walk):
  """What it cannot tell raises with what it can, and nothing runs."""
  for call, why in ("'week'", "by is agent, session, account, model, hour, limit, wish, kit, and not 'week'"), ("days=30", "days is 1 to 7, and not 30"), ("days=0", "days is 1 to 7, and not 0"):
    w, runs = _runs(texts, Walk, f"await spending({call})")
    if runs or why not in _reads(w): return f"spending({call}) began {runs} and says {_reads(w)[-300:]}"

def _open(w, kind): return [n for n, a in w.open.items() if a[0] == kind and not (kind == "ask" and a[2][3])]
def _tells(w): return [a[2][3][0] for a in w.open.values() if a[0] == "ask" and a[2][3]]

def bound(texts, Walk):
  """A ceiling in tokens, one in dollars, and one in dollars with no price: each asks a person once, and his answer lets the agent go on."""
  for first, spent, answer in [("budget(tokens=1000)", {"new": 900, "out": 200}, 5000), ("budget(5.0)", {"usd": 6.0}, 5.0), ("budget(5.0)", {}, 9000)]:
    w = Walk(texts, ["spending"]); w.step("ask", "ask99", "int", "work", [])
    open_ = lambda kind: _open(w, kind)
    spends = {"window": 1_000_000, "keeps": 300, "new": 0, "out": 0, "written": 0, **spent}
    w.give(open_("reply")[0], [first + "\nprint(1)", 100, spends])
    w.give(open_("reply")[0], ["await bash('x')\nprint(2)", 100, spends])
    w.give(open_("bash")[0], [0, "x"])
    if open_("reply") or len(open_("ask")) != 1: return f"after {first} and {spent} the open calls are {w.open}"
    w.give(open_("ask")[0], answer)
    if len(open_("reply")) != 1 or open_("ask"): return f"after {first} and the answer {answer} the open calls are {w.open}"
  w = Walk(texts, ["spending"]); w.step("ask", "ask99", "int", "work", [])
  for code in "budget(tokens=1000)", "pass": w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code + "\nprint(1)", 100, {**spends, "new": 900}])
  if w.furb.me.spent != [0, 900]: return f"two replies, of which one set the ceiling, spent {w.furb.me.spent}"
  k = Walk(texts, ["spending"]); k.step("ask", "ask99", "int", "work", [])
  for code, usd in ("budget(5.0)\nprint(1)", 0.5), ("", None): k.give(_open(k, "reply")[0], [code, 100, {**spends, "out": 1, "usd": usd}])
  if _open(k, "ask"): return f"a reply with no words, as one that keeps the past in the cache, asks a person for its price: {k.open}"
  w.copy()
  if w.furb.me.may != [0, 1000] or w.furb.me.spent != [0, 0]: return f"a copy may spend {w.furb.me.may} and spent {w.furb.me.spent}"

def stands(texts, Walk):
  """Each window reads the bound and what is used of it: once, after each reply, for a copy from zero, also when the kit was off, and no more once the bound is gone."""
  spends = {"window": 1_000_000, "keeps": 300, "new": 100, "out": 20, "written": 0, "usd": 0.5}
  w = Walk(texts, ["spending"]); w.command("/budget 5"); w.step("ask", "ask99", "int", "work", [])
  reads = lambda usd, may=(5.0, 0): [(one["state"], one["goes"], one["may"], one["spent"][0]) for one in _tells(w)] == [("budget", True, [*may], usd)]
  if not reads(0): return f"after /budget 5 a window reads {_tells(w)}"
  w.give(_open(w, "reply")[0], ["left = await bash('x')", 100, spends])
  if not reads(0.5): return f"after a reply of $0.5 a window reads {_tells(w)}"
  w.on.remove("spending"); w.step("kit", "spending", None)
  if _tells(w): return f"with the kit off a window reads {_tells(w)}"
  w.on.add("spending"); w.step("kit", *w.kits["spending"])
  if not reads(0.5): return f"back on, a window reads {_tells(w)}"
  w.copy()
  if not reads(0): return f"of a copy a window reads {_tells(w)}"
  w.command("/budget 0")
  if _tells(w): return f"with no bound a window reads {_tells(w)}"
  one = Walk(texts, ["spending"]); one.step("ask", "ask99", "int", "work", []); one.give(_open(one, "reply")[0], ["budget(5.0)", 100, spends])
  if not _open(one, "reply"): return f"an agent that bound itself is asked no more, and open is {one.open}"

def looks(texts, Walk):
  """/budget alone says what stands, what is used of it and how it ends, and takes nothing away."""
  spends = {"window": 1_000_000, "keeps": 300, "new": 100, "out": 20, "written": 0, "usd": 0.5}
  w = Walk(texts, ["spending"]); w.step("ask", "ask99", "int", "work", [])
  play = lambda: w.give(_open(w, "reply")[0], [f"print({len(w.furb.history)}, budget())", 100, spends])
  for given, may, want in ("/budget 0", [0, 0], "may spend without a bound. /budget 5 stops it at $5"), ("/budget usd=5", [5.0, 0], "spent $0.00 of $5.00. /budget 10 sets another bound and counts from zero, and /budget 0 ends it"), ("/budget tokens=1000", [5.0, 1000], "spent $0.50 of $5.00 and 0 of 1,000 tokens. /budget 10 sets another bound and counts from zero, and /budget 0 0 ends it"), ("/budget 0", [0, 1000], "spent 120 of 1,000 tokens. /budget tokens=100000 sets another bound and counts from zero, and /budget tokens=0 ends it"):
    w.command(given)
    before = w.furb.me.may, w.furb.me.spent
    w.command("/budget")
    if (w.furb.me.may, w.furb.me.spent) != before or before[0] != may: return f"{given} and /budget alone leave {w.furb.me.may} and {w.furb.me.spent} of {before}"
    play()
    if want not in _reads(w): return f"after {given} it reads {_reads(w)[-300:]} and not {want}"

def warned(texts, Walk):
  """It reads what is used at half and at nine tenths, once each, and at no other reply."""
  w = Walk(texts, ["spending"]); w.command("/budget 5 1000000"); w.step("ask", "ask99", "int", "work", [])
  said = lambda: [t[1] for t in w.furb.history + w.furb.inbox if t[0] == "spending"]
  for usd, want in (2.0, 0), (0.6, 1), (1.0, 1), (0.95, 2), (0.1, 2):
    w.give(_open(w, "reply")[0], [f"print({usd})", 100, {"window": 1_000_000, "keeps": 300, "new": 100, "out": 20, "written": 0, "usd": usd}])
    if len(said()) != want: return f"after another ${usd} it read {said()}"
  if "$2.60 of the $5.00 and 240 of the 1,000,000 tokens" not in said()[0] or "$4.55 of the $5.00" not in said()[1]: return f"it read {said()}"

def given(texts, Walk):
  """A bound goes to another agent by its name, and the one that has it from another can make it smaller alone. One that it gave itself is its own."""
  spends = {"window": 1_000_000, "keeps": 300, "new": 100, "out": 20, "written": 0, "usd": 0.5}
  def play(code): w.give(_open(w, "reply")[0], [code + "\nprint(1)", 100, spends]); return w.furb.me.may
  w = Walk(texts, ["spending"]); w.step("ask", "ask99", "int", "work", [])
  play("budget(3, name='judge')")
  sent = [a for a in w.open.values() if a[0] == "talk"]
  if len(sent) != 1 or "judge" not in str(sent[0]) or ".budget(3, None)" not in str(sent[0]) or any(getattr(w.furb.me, "may", [])): return f"budget(3, name='judge') sent {sent}, and its own bound is {w.furb.me.may}"
  w = Walk(texts, ["spending"]); w.step("ask", "ask99", "int", "work", [])
  if play("budget(5.0)") != [5.0, 0] or play("budget(9.0)") != [9.0, 0] or play("print(budget())") != [9.0, 0] or play("budget(0)") != [0, 0]: return f"of its own bound is left {w.furb.me.may}"
  w.command("/budget 5")
  if (got := play("budget(9.0)")) != [5.0, 0] or play("print(budget())") != [5.0, 0]: return f"a person gave 5, and it took {got}, then {w.furb.me.may}"
  if play("budget(2.0)") != [2.0, 0] or play("budget(5.0)") != [2.0, 0]: return f"it made the bound smaller, and has {w.furb.me.may}"
  w.command("/budget 7")
  if w.furb.me.may != [7.0, 0]: return f"a person gave 7, and it has {w.furb.me.may}"

def keeps(texts, Walk):
  """A bound in dollars and one in tokens hold side by side: who changes one leaves the other with what was spent of it. /budget ends the question that stands, and 0 lets the agent stand still."""
  spends = {"window": 1_000_000, "keeps": 300, "new": 100, "out": 0, "written": 0, "usd": 0.5}
  w = Walk(texts, ["spending"]); w.command("/budget 5 1000"); w.step("ask", "ask99", "int", "work", [])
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

SCENES = {"spending() asks its own program": told, "a program that fails": fails, "what it cannot tell": refuses, "one bound leaves the other": keeps, "an agent has a ceiling": bound, "each window reads what is used of it": stands, "it reads how much is left": warned, "/budget alone changes nothing": looks, "a bound for another agent": given}

def _fill(w, *agents):
  """Other sessions of this home, as furb makes them: (session, agent, dollars, model, account or None for what is to pay, days ago). They end two minutes from now, so no midnight comes between."""
  import importlib.util, pathlib, time
  spec = importlib.util.spec_from_file_location("spending_try", pathlib.Path(_fill.__code__.co_filename).with_name("try.py"))
  made = importlib.util.module_from_spec(spec); spec.loader.exec_module(made)
  now, those = time.time() + 120, {}
  for session, agent, usd, model, who, ago in agents: those.setdefault((session, agent), []).append((now - 86400 * ago, model, made.usage(usd, who or "", plan=who is not None, limits={"five_hour": [.62, now + 5400]} if who and not ago else {})))
  for (session, agent), replies in those.items(): made.log(w.base / "home", session, agent, sorted(replies), folder=f"/work/{session}")

DAY = r"\$5\.50 covered by subscriptions, at list price"
def _gone(*words): return r"\A" + "".join(rf"(?![\s\S]*{word})" for word in words)

def spends(w):
  """What a subscription covers, what is to pay and what told no price stand apart. A press goes into a row, esc comes back to it, and the week is one key away."""
  _fill(w, ("shop", "main", 4, "opus", "work", 0), ("shop", "main", 2, "opus", "work", 2), ("shop", "writer", 1.5, "sonnet", "work", 0), ("garden", "main", .75, "router/x", None, 0), ("garden", "main", None, "codex/y", None, 0))
  w.until("to main +script"); w.type("a draft"); w.until("a draft"); w.type("\x15/spending\r"); w.until(r"Spending +esc[\s\S]*?\$0\.75 to pay"); w.until(DAY); w.until("No price is known for 1 reply")
  rows = w.text().split("\n"); places = [next(n for n, row in enumerate(rows) if all(one in row for one in each)) for each in (("main", "in shop", "$4.00"), ("writer", "in shop", "$1.50"), ("main", "in garden", "$0.75", "1 reply"))]
  assert places == sorted(places), f"the largest does not stand first: {places}\n{w.brief()}"
  w.press(*w.find("writer +in shop")); w.until(r"Spending  writer in shop +esc[\s\S]*?nothing to pay"); w.until(r"sonnet .*\$1\.50"); assert "opus" not in w.text(), w.brief()
  w.type("\x1b"); w.until(DAY)
  x, y = w.find("writer +in shop"); _, other = w.find("main +in shop"); w.point(1, 1); w.rest(0.2)
  assert w.fills(y)[x] != w.fills(other)[x], "esc does not come back to the row"
  w.type("t"); w.until(r"\$7\.50 covered by"); w.type("t"); w.until(DAY)
  w.press(*w.find("Sessions")); w.until(r"shop .*\$5\.50")
  w.press(*w.find("Accounts")); w.until(r"unknown account .*\$0\.75"); w.point(1, 1); w.rest(0.2)
  (x, first), (_, second) = w.find(r"work .*\$5\.50"), w.find("unknown account")
  assert w.fills(first)[x] != w.fills(second)[x] == w.fills(second + 1)[x], "the first row of a list is not the chosen one"
  w.press(*w.find("unknown account")); w.until(r"Spending  unknown account +esc[\s\S]*?\$0\.75 to pay"); w.until("garden|router/x"); w.type("\x1b"); w.until(DAY)
  w.type("\x1b"); w.until(_gone("Spending  "))

def alike(w):
  """In a narrow window two agents whose names differ at their end alone show whole, and the bar gives them its place."""
  _fill(w, ("greenhouse", "recipes-qa-images", 4, "opus", "work", 0), ("greenhouse", "recipes-qa-imports", 2, "opus", "work", 0))
  w.until("to main +script"); w.resize(66, 40); w.rest(1); w.type("/spending\r")
  w.until(r"recipes-qa-images +in greenhouse .*\$4\.00"); w.until(r"recipes-qa-imports +in greenhouse .*\$2\.00"); w.shown("alike")
  w.resize(150, 40); w.until(r"recipes-qa-images +in greenhouse +━+ .*\$4\.00"); w.shown("alikewide")

def kits_cost(w):
  """What each kit cost since it began stands in a tab of its own: a kit whose service told no price for one use says so, and while all agents that kits began cost nothing a line says so."""
  import json, sqlite3, time
  _fill(w, ("shop", "voice", 4, "opus", "work", 0), ("shop", "judge", 1, "opus", "work", 0))
  def logs(does):
    for agent, kit, usd in ("voice", "voice", 4), ("judge", "learn", 1): db = sqlite3.connect(str(w.base / "home/sessions/shop" / agent / "log")); does(db, agent, kit, usd); db.commit(); db.close()
  logs(lambda db, agent, kit, usd: db.execute("update log set at = ?, said = ? where key = 'born'", (time.time(), json.dumps(["created", agent, "opus", {"by": "main", "kit": kit}]))))
  w.until("to main +script"); w.type("/spending kit\r"); w.until("No kit has cost anything yet"); w.shown("kits_none"); w.type("\x1b"); w.until(_gone("Spending  "))
  logs(lambda db, agent, kit, usd: db.execute("insert into spent(model, replies, read, written, new, out, usd, priced, plan) values('opus', 3, 0, 0, 0, 0, ?, 3, 3)", [usd]))
  (w.base / "home/state/paid").mkdir(parents=True, exist_ok=True)
  (w.base / "home/state/paid/dictation.jsonl").write_text("".join(json.dumps({"at": time.time(), "model": "x", "usd": usd}) + "\n" for usd in (.25, None)))
  w.kill(); w.open(); w.until("to main +script"); w.type("/spending\r"); w.until(r"\$5\.00 covered by"); w.press(*w.find("Kits"))
  w.until(r"\$0\.25 to pay"); w.until("No price is known for 1 use"); w.until("Each kit since it began")
  w.until(r"voice +since .*\$4\.00[\s\S]*learn +since .*\$1\.00[\s\S]*dictation +since .*\$0\.25"); w.shown("kits_wide")
  for wide, name in (60, "kits_60"), (150, "kits_150"): w.resize(wide, 40); w.until(r"voice.*\$4\.00"); w.until("Features"); w.rest(1); w.shown(name)
  w.type("\x1b"); w.until(_gone("Spending  "))

def uses_up(w):
  """Each limit with how much of it is used, and by whom of what furb spent there. A press on a price opens it."""
  script = w.base / "home/kits/script/script.py"
  said = script.read_text(); assert said.count('"used": 1000') == 1, "the script tells its price at another place"
  script.write_text(said.replace('"used": 1000', '"used": 1000, "usd": 2.5, "plan": True, "who": "spare (Acme)"'))
  _fill(w, ("shop", "main", 3, "opus", "work", 0), ("shop", "writer", 1, "opus", "work", 0))
  w.until("to main +script"); w.type("Go\r"); w.until("heard"); w.until(r"\$2\.50")
  w.press(*w.find(r"\$2\.50")); w.until(r"Spending +esc[\s\S]*?nothing to pay +\$6\.50 covered by"); w.until(r"main  in this session .*\$2\.50")
  w.type("\x1b[D\x1b[D"); w.until(r"work  5 h.*62%"); assert "Acme" not in w.text(), "an organization is named"
  w.type("\r"); w.until("62% used, resets"); w.until(r"main  in shop.*75%"); w.until(r"writer  in shop.*25%")
  w.type("\x1b"); w.until(r"work  5 h.*62%"); w.type("\x1b"); w.until(_gone("5 h"))

def features(w):
  """How long what people asked for here took, and what all work here took for each. What is open or older is not in it."""
  import json, time
  folder, now = w.base / ".furb/wishes", int(time.time())
  folder.mkdir(parents=True, exist_ok=True)
  made = lambda **one: "\n[[wish]]\n" + "".join(f"{k} = {json.dumps(v)}\n" for k, v in {"who": "@people", "agent": "main", **one}.items())
  (folder / "list.toml").write_text(made(id="wish1", state="done", words="A list of birds", at=now - 2400, ended=now) + made(id="wish2", state="done", words="A map of the garden", at=now - 7200, ended=now) + made(id="wish3", state="open", words="A boat", at=now - 60) + made(id="wish4", state="done", words="An old barn", at=now - 9 * 86400, ended=now - 8 * 86400))
  script = w.base / "home/kits/script/script.py"
  said = script.read_text(); assert said.count('"used": 1000') == 1, "the script tells its price at another place"
  script.write_text(said.replace('"used": 1000', '"used": 1000, "new": 4000'))
  w.until("to main +script"); w.type("Go\r"); w.until("heard")
  w.type("/spending wish\r"); w.until(r"Spending +esc[\s\S]*?1 h 20 min from wish to done"); w.until("2 things asked for here are finished, half of them sooner"); w.until(r"took\s+2k\s+tokens")
  w.until(r"A map of the garden .*2 h 0 min"); w.until(r"A list of birds .*40 min")
  assert "boat" not in w.text() and "barn" not in w.text(), w.brief()
  w.type("t"); w.until("1 h 20 min from"); assert "barn" not in w.text(), w.brief()
  w.type("\x1b"); w.until(_gone("Spending  "))

def bounded(w):
  """Beside the model stands what is used of the bound, after each reply and a restart. A press gives another one, also before the window knows the session, and what is no number is told."""
  import subprocess
  script = w.base / "home/kits/script/script.py"
  said = script.read_text(); assert said.count('"used": 1000') == 1, "the script tells its price at another place"
  script.write_text(said.replace('"used": 1000', '"used": 1000, "usd": 2.25'))
  w.until("to main +script"); w.type("/budget 5\r"); w.until(r"to main +script.* \$0\.00 of \$5\.00")
  w.type("Go\r"); w.until(r"to main +script.* \$2\.25 of \$5\.00")
  w.rest(1.5); w.kill(); subprocess.run(["pkill", "-STOP", "-f", f"serve {w.room}"])  # the page of the window before stands, and the session says nothing yet
  try: w.open(); w.until(r"to main +script.* \$2\.25 of \$5\.00"); w.press(*w.find(r"\$2\.25 of")); w.rest(0.5)
  finally: subprocess.run(["pkill", "-CONT", "-f", f"serve {w.room}"])
  w.until("How many dollars may main spend"); w.type("much\r"); w.until("much is no number of dollars")
  w.press(*w.find(r"\$2\.25 of")); w.until("How many dollars may main spend"); w.type("4\r"); w.until(r"to main +script.* \$0\.00 of \$4\.00")
  w.type("More\r"); w.until(r"to main +script.* \$2\.25 of \$4\.00"); w.type("More\r"); w.until(r"main spent \$4\.50 of the \$4")

def bounds(w):
  """/budget with the name of an agent binds that one."""
  w.until("to main +script"); w.type("/start_agent judge\r"); w.type("/budget 3 "); w.until("How much may be spent"); w.type("name=judge"); w.until("judge +(idle|running)"); w.type("\r")
  w.type("Go\r"); w.until(r"it may \[3(\.0)?, 0\]")

WINDOWS = {"alike": ('say("heard")', alike), "features": ('say("heard")', features), "spends": ('say("heard")', spends), "kits_cost": ('say("heard")', kits_cost), "uses_up": ('say("heard")', uses_up), "bounded": ('say("heard")', bounded), "bounds": ("""if me.name == "main": say("it may " + await ask(str, "What may you spend?", "judge"))
else:
  while not any(getattr(me, "may", [])): await asyncio.sleep(0.1)
  answer(str(me.may))""", bounds)}
WINDOW_PLANTS = {
  "alike": ('if own.by == "wish" else 44', 'if own.by == "wish" else 30'),
  "features": ("lasted((took[(len(took) - 1) // 2] + took[len(took) // 2]) / 2)", "lasted(sum(took))"),
  "spends": ("row[0] < midnight() and not own.week or ", ""),
  "uses_up": ("for session, agent, usd in one[5]:", "for session, agent, usd in one[5][:1]:"),
  "kits_cost": ('kits_(got) if own.by == "kit" else sums(got)\n', 'sums(got)\n'),
  "bounded": ('how["may"], how["spent"]', 'how["may"], (0, 0)'),
}
