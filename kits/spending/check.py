"""An agent reads what was spent by one command, and a person sees it by agent, session, account, model and hour, apart by who pays, and who uses up a limit. try.py holds the numbers."""
import json

PROGRAMS = ["print(await spending())", "print(await spending('limit', 7))", "try: await spending('week')\nexcept Refused: pass"]
COMMANDS = ["/spending", "/spending days=7 model"]
LINES = {"/spending days=7 model": {"by": "model", "days": 7}, "/spending days=7": {"days": 7}}
WORDS = {("spending", "by"): ("model", "model"), ("spending", "days"): ("7", 7)}
PLANTS = [
  ("an agent asks for the week and reads the day", '"days": days}', '"days": 1}'),
  ("a word that names nothing goes to the program", "if by not in _BY:", "if False:"),
  ("a month is promised and seven days are told", "1 <= days <= 7", "1 <= days"),
  ("the program is sought where the agent works", "settings['folder'] + '/look.py'", "'look.py'"),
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
  for call, why in ("'week'", "by is agent, session, account, model, hour, limit, wish, and not 'week'"), ("days=30", "days is 1 to 7, and not 30"), ("days=0", "days is 1 to 7, and not 0"):
    w, runs = _runs(texts, Walk, f"await spending({call})")
    if runs or why not in _reads(w): return f"spending({call}) began {runs} and says {_reads(w)[-300:]}"

SCENES = {"spending() asks its own program": told, "a program that fails": fails, "what it cannot tell": refuses}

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

WINDOWS = {"alike": ('say("heard")', alike), "features": ('say("heard")', features), "spends": ('say("heard")', spends), "uses_up": ('say("heard")', uses_up)}
WINDOW_PLANTS = {
  "alike": ('if own.by == "wish" else 44', 'if own.by == "wish" else 30'),
  "features": ("lasted((took[(len(took) - 1) // 2] + took[len(took) // 2]) / 2)", "lasted(sum(took))"),
  "spends": ("row[0] < midnight() and not own.week or ", ""),
  "uses_up": ("for session, agent, usd in one[5]:", "for session, agent, usd in one[5][:1]:"),
}
