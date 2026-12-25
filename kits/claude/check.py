"""A person gives, takes and switches accounts, and what waits for them goes on."""
import hashlib, json

PLANTS = [
  ("a new account wakes nobody", "if not _returns() and re.match(", "if not _returns() and False and re.match("),
  ("each setting asks again", "if who in (None, me.claude): return", "if who is None: return"),
  ("a new account does not bring the model back", 'if not _returns() and', "if"),
  ("an account that opens does not bring the model back", "elif name: _returns(", "elif False: _returns("),
  ("a name that no account has passes", "if name and not first: raise", "if False: raise"),
  ("the order stays with the limits", '{"order": "list", "accounts": first', '{"order": now["order"], "accounts": first'),
  ("a free reset changes the order", "  if free:", "  if False:"),
  ("the other accounts are lost", 'first + [one for one in own if one["name"] != name]}', "first}"),
  ("a look changes the settings", "if name else now", "if True else now"),
  ("another order asks nothing again", '"credits", "order")]', '"credits")]'),
  ("a past is kept for ever", "me.renewed >= settings", "False and settings"),
  ("a past is kept beside other work", "me.asks != asks or", ""),
  ("a past that was cut is kept", "_same() == len(sent) > 0", "sent"),
  ("another model is asked to keep a past", 'if re.match(_CLAUDE, me.model) and not busy', "if not busy"),
  ("a past is lost at the end of a long reply", "if rest < -40: return", "if rest < 0: return"),
  ("a past that is gone is asked for", "if rest < -40: return", "pass"),
  ("a past is still kept while its agent asks", "one.cancel()  # the", "pass  # the"),
  ("nothing stands ready for who waits", 'if name.startswith("reply") and _awaited()', "if False"),
  ("what stood ready stays after the talk", "one.cancel()  # it was", "pass  # it was"),
  ("a Claude Code stands ready for each agent", 'return getattr(me, "awaited", False) and', "return"),
  ("one stands ready beside a reply", 'if name.startswith("reply") and _awaited()', "if _awaited()"),
  ("a sign-in leaves the question", '  _back()\n  return f"{last}', '  return f"{last}'),
  ("a sign-in elsewhere leaves the question", '  await looks\n  _back()', "  await looks"),
  ("an account that Claude shut leaves the question", '"signed out", "shut by Claude"', '"signed out",'),
  ("who failed to sign in is told that he did", "if said.code: raise", "if False: raise"),
  ("a key goes into the settings itself", 'if key.startswith("sk-"): raise', "if False: raise"),
  ("a file of a key is read as a variable", '"file" if re.search', '"env" if re.search'),
  ("a new account replaces the others", "[mine, *own]", "[mine]"),
  ("an account keeps its old token", 'known if known and not _BY & {*known}', "known if known"),
  ("the accounts of before the page come back", "  own = _own()  # as they", "  # as they"),
  ("the day of a free reset goes with the token", "if k not in _BY}, **(", "if False}, **("),
  ("a code goes to nobody", "if not waits: raise", "if False: raise"),
  ("the model that a person took is taken away again", "if n is None or me.model != gone[-1][2]", "if n is None"),
]

def joins(texts, Walk):
  """A person gives another account while a reply waits: it is asked again at once, and no other setting does that. The model that gave way comes back then too."""
  w = Walk(texts, ["claude", "agents"]); given = lambda **settings: w.step("kit", "claude", texts["claude"], settings)
  asked = lambda: [(n, a[2][0]) for n, a in w.open.items() if a[0] == "reply"]
  given(accounts=["a"]); w.step("set", "model", "opus", None, None, None); w.step("ask", "ask9", "int", "work", [])
  first = asked(); given(accounts=["a"], quiet=5)
  if asked() != first: return "another setting asked again"
  given(accounts=["a", "b"], fallback="other"); [(name, model)] = asked()
  if name == first[0][0] or model != "opus": return f"with a new account {model} is asked by {name}, after {first}"
  w.give(name, None, "limit: a is at its limit until Wed 14:00 [500 other]"); between = asked()[0][1]
  given(accounts=["a", "b", "c"], fallback="other")
  if (between, asked()[0][1]) != ("other", "opus"): return f"after the limit {between} is asked, and with a new account {asked()}"
  w.give(asked()[0][0], None, "limit: a is at its limit until Wed 14:00 [500 other]"); w.step("set", "model", "third", None, None, None); given(accounts=["a"], fallback="other")
  if asked()[0][1] != "third": return f"a person took a third model, and with another account {asked()} answers"

def switches(texts, Walk):
  """A person puts an account first while a reply waits: its limit is forgotten, the settings hold the new order, and the reply is asked again. A look changes nothing."""
  w = Walk(texts, ["claude", "agents"]); a, b, c = {"name": "a", "token": {"file": "a"}}, {"name": "b", "folder": "b"}, {"name": "c", "token": {"file": "~/c"}}
  given = lambda **settings: w.step("kit", "claude", texts["claude"], {"folder": "/k", "order": "reset", **settings})
  open_ = lambda kind: [(n, one[2]) for n, one in w.open.items() if one[0] == kind]
  def says(line, *changes, accounts, again=False):
    """The changes of the settings that a command makes, once the program of the kit gave its words."""
    before = open_("reply"); w.command(line)
    [(name, (run, stdin, *_))] = open_("bash")
    if not run.endswith(" ".join(["accounts", *line.split()[1:2]])) or [one["name"] for one in json.loads(stdin)["accounts"]] != accounts: return f"{line} runs {run} on {stdin}"
    w.give(name, [0, "b has 5 h 80% left"]); made = []
    while open_("config"): (name, words), *_ = open_("config"); made.append(words[:2]); w.give(name, "it was changed")
    if made != [*changes]: return f"{line} changes {made}"
    if changes and changes[0][0].endswith("order"): given(accounts=[b, a], order="list")
    if (open_("reply") != before) != (again or bool(changes)): return f"after {line} a reply that waited stands as {open_('reply')}, before {before}"
  given(accounts=[a, b]); w.step("set", "model", "opus", None, None, None); w.step("ask", "ask9", "int", "work", [])
  if bad := says("/claude_accounts", accounts=["a", "b"]) or says("/claude_accounts b", ["kits.claude.order", "list"], ["kits.claude.accounts", [b, a]], accounts=["b", "a"]) or says("/claude_accounts b", accounts=["b", "a"]): return bad
  given(accounts=[b, a], order="list"); first = open_("reply"); given(accounts=[b, a]); second = open_("reply")
  if first == second: return "with another order nothing is asked again"
  w.command("/claude_accounts d")
  if open_("bash") or "Here are b, a" not in str(w.furb.inbox): return f"a name that no account has gives {open_('bash')} and {w.furb.inbox}"
  given(accounts=[b, a], fallback="other", order="list"); w.give(open_("reply")[0][0], None, "limit: b is at its limit until Wed 14:00 [500 other]"); between = w.furb.me.model
  if bad := says("/claude_accounts b", accounts=["b", "a"], again=True): return bad
  if (between, w.furb.me.model) != ("other", "opus"): return f"after the limit {between} answers, and once its account is lifted {w.furb.me.model}"
  given(accounts=[], order="list"); w.command("/claude_accounts c ~/c"); w.give(open_("bash")[0][0], [0, ""])
  if [words[:2] for _, words in open_("config")] != [["kits.claude.accounts", [c, {"name": "login"}]]]: return f"an account that is added gives {open_('config')}"
  given(accounts=[a, b]); w.command("/claude_accounts b free=2026-12-31")
  if open_("config")[-1][1][:2] != ["kits.claude.accounts", [a, {**b, "free": "2026-12-31"}]]: return f"a free reset gives {open_('config')}"
  given(accounts=[a], order="list"); w.command("/claude_accounts api key=ANTHROPIC_API_KEY"); w.give(open_("bash")[-1][0], [0, ""])
  if open_("config")[-1][1][:2] != ["kits.claude.accounts", [{"name": "api", "key": {"env": "ANTHROPIC_API_KEY"}}, a]]: return f"a key of the API gives {open_('config')}"
  w.command("/claude_accounts api key=~/a.key"); w.give(open_("bash")[-1][0], [0, ""])
  if open_("config")[-1][1][1][0]["key"] != {"file": "~/a.key"}: return f"a key in a file gives {open_('config')}"
  many = len(open_("bash")); w.command("/claude_accounts api key=sk-ant-x")
  if len(open_("bash")) != many or "a key stands in no message" not in str(w.furb.inbox): return "a key that he wrote into the message is taken"
  given(accounts=[a, b]); w.command("/claude_accounts b free=soon")
  if "soon is no day" not in str(w.furb.inbox): return f"a day that is none gives {w.furb.inbox}"

def keeps(texts, Walk):
  """An agent at rest reads its past again before Claude lets go of it, twice and no more, and never while it works, after its past was cut, or with another model."""
  def rests(model="opus", keep=2, code="answer(1)", ends=0, keeps=300):
    w = Walk(texts, ["claude"]); w.step("kit", "claude", texts["claude"], {"keep": keep}); w.step("set", "model", model, None, None, None); w.step("ask", "ask9", "int", "work", [])
    w.asked = lambda: [(n, a[2]) for n, a in w.open.items() if a[0] == "reply"]
    w.answers = lambda text, keeps=300: w.give(w.asked()[0][0], [text, 100, {"keeps": keeps}])
    w.now = ends; w.answers(code, keeps); return w
  def at(w, when):
    while w.clock is not None and w.clock <= when: w.tick()
    w.now = max(w.now, when)
    return w.asked()
  w = rests(); seen = len(w.furb.sent)
  if at(w, 250): return "a past is read again before its time"
  for when in 256, 512:
    got = at(w, when)
    if len(got) != 1 or got[0][1][1:] != [seen, [["keep", ""]]]: return f"at {when} s the past is kept by {got}"
    w.answers("")
  if got := at(w, 2000): return f"after two times it is read again by {got}"
  w.step("ask", "ask12", "int", "more", [])
  if [same for _, (_, same, _) in w.asked()] != [seen]: return f"the next ask is {w.asked()} after {seen} parts"
  w.answers("answer(2)")
  if not at(w, 2256): return "after new work the past is not kept again"
  w = rests(); [(name, _)] = at(w, 256); w.step("message", "stories", "", "", "hear this")
  if len(w.asked()) != 1 or w.asked()[0][0] == name: return f"once somebody speaks {w.asked()} are open"
  w = rests(); [(name, _)] = at(w, 256); w.step("wrote", name, 0, "await bash('x')\n"); w.give(name, ["await bash('x')\n", 100, {"keeps": 300}])
  if "bash" in [a[0] for a in w.open.values()] or w.asked(): return f"what comes in place of a first word runs: {w.open}"
  w = rests(code="await bash('x')"); w.now = 200; w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "x"]); w.answers("await bash('y')")
  if got := at(w, 300): return f"beside other work {got} came"
  if got := at(rests(code="forget([], 'short'); answer(1)"), 600): return f"a past that was cut is kept by {got}"
  if not at(rests(ends=270), 272): return "a past that a long reply left almost gone is not read again at once"
  if got := at(rests(ends=310), 900): return f"a past that is gone is asked for by {got}"
  w = rests(ends=310, keeps=550)
  if at(w, 500) or not at(w, 507): return "what was read beside a long reply does not count for its past"
  if got := at(rests("other/x"), 600) or at(rests(keep=0), 600): return f"it is kept all the same by {got}"

def stands(texts, Walk):
  """While somebody waits for each answer, a Claude Code stands ready once a reply ended with nothing to follow, and it goes with the next reply and with the talk."""
  w = Walk(texts, ["claude"]); w.step("kit", "claude", texts["claude"], {"folder": "/k"}); w.step("kit", "call", "def talks(on):\n  for f in hooks['awaited']: start(f, on)", {})
  w.step("set", "model", "opus", None, None, None); w.step("ask", "ask9", "int", "work", [])
  def after(code):
    """What stands ready once a reply gave this program."""
    [name] = [n for n, a in w.open.items() if a[0] == "reply"]; w.give(name, [code, 100]); ends = w.now + 1
    while w.clock is not None and w.clock <= ends: w.tick()
    return name, [(n, a[2][0], a[2][1]) for n, a in w.open.items() if a[0] == "bash" and "/claude.py ready" in a[2][0]]
  if got := after("answer(1)")[1]: return f"nobody waits, and {got} stands ready"
  w.step("message", "@ada", "", "", "hear this"); name, got = after("say('yes')\ntalks(True)")
  if len(got) != 1 or not got[0][1].endswith(f'/../jobs/{name}"') or got[0][2] != "say('yes')\ntalks(True)": return f"in a talk {got} stands ready after {name}"
  w.step("message", "@ada", "", "", "and this"); name, new = after("say('so')\nprint(1)")
  if new: return f"beside a reply {new} stands ready"
  _, new = after("pass")
  if len(new) != 1 or new[0][0] == got[0][0]: return f"after {got} there stand {new}"
  w.step("message", "@ada", "", "", "bye")
  if got := after("say('bye')\ntalks(False)")[1]: return f"after the talk {got} stands ready"

def signs(texts, Walk):
  """A person signs in: the question of who could not go on goes away and it asks again, also in an agent that only waited. A new account comes first, and one with a token gets a folder in its place."""
  a, b = {"name": "a", "token": {"file": "a"}}, {"name": "b", "folder": "b"}
  def out(why="a is signed out: say /claude_login a, b is signed out: say /claude_login b"):
    w = Walk(texts, ["claude"]); w.step("kit", "claude", texts["claude"], {"folder": "/k", "command": ["claude"], "order": "reset", "accounts": [a, b]}); w.step("set", "model", "opus", None, None, None); w.step("ask", "ask99", "int", "work", [])  # a question of the agent itself can be ask9
    w.all = lambda kind: [(n, one[2]) for n, one in w.open.items() if one[0] == kind]
    w.give(w.all("reply")[0][0], None, f"needs a person: {why}"); return w
  w = out(); [(looks, words)] = w.all("bash")
  if len(w.all("ask")) != 1 or w.all("reply") or not words[0].endswith("/claude.py signed"): return f"signed out, there are open {w.open}"
  w.give(looks, [0, ""])
  if w.all("ask") or len(w.all("reply")) != 1: return f"once somebody signed in elsewhere there are open {w.open}"
  w = out("a is shut by Claude: Your account is on hold"); [(looks, _)] = w.all("bash"); w.give(looks, [0, ""])
  if w.all("ask") or len(w.all("reply")) != 1: return f"once an account that was shut is tried again there are open {w.open}"
  def says(line, account, *changes, code=0, since=None):
    w = out(); w.command(line)
    [_, (name, (run, stdin, *_))] = w.all("bash")
    if f"/claude.py sign_in {account['name']} " not in run or json.loads(stdin)["account"] != account: return f"{line} runs {run} on {stdin}"
    w.command("/claude_login code=x#y"); [*_, (given, (_, stdin, *_))] = w.all("bash"); w.give(given, [0, ""])
    if stdin != "x#y": return f"the code goes out as {stdin}"
    if since: w.step("kit", "claude", texts["claude"], {"folder": "/k", "command": ["claude"], "order": "reset", "accounts": since})
    w.give(name, [code, "https://x\n" + ("the code is wrong" if code else "b is signed in")]); made = []
    while w.all("config"): (one, words), *_ = w.all("config"); made.append(words[:2]); w.give(one, "it was changed")
    if made != [*changes]: return f"{line} changes {made}"
    if bool(w.all("ask")) != bool(code) or len(w.all("reply")) != (not code) or code and "is not signed in: the code is wrong" not in str(w.furb.inbox): return f"after {line} there are open {w.open}, and it read {w.furb.inbox}"
  moved = {"name": "a", "folder": "~/.claude-a"}
  if bad := says("/claude_login b", b) or says("/claude_login b", b, code=1) or says("/claude_login", b) or says("/claude_login a", moved, ["kits.claude.accounts", [moved, b]]): return bad
  if bad := says("/claude_login c", {"name": "c", "folder": "~/.claude-c"}, ["kits.claude.order", "list"], ["kits.claude.accounts", [{"name": "c", "folder": "~/.claude-c"}, a, b]]): return bad
  c, d = {"name": "c", "folder": "~/.claude-c"}, {"name": "d", "folder": "d"}
  if bad := says("/claude_login c", c, ["kits.claude.order", "list"], ["kits.claude.accounts", [c, d, a, {**b, "free": "2026-12-31"}]], since=[d, a, {**b, "free": "2026-12-31"}]): return bad
  if bad := says("/claude_login a", moved, ["kits.claude.accounts", [{**moved, "free": "2026-12-31"}, b]], since=[{**a, "free": "2026-12-31"}, b]): return bad
  w = out(); w.command("/claude_login code=x")
  if len(w.all("bash")) != 1 or "no sign-in is waiting" not in str(w.furb.inbox): return f"a code with no sign-in gives {w.open} and {w.furb.inbox}"

LINES = {"/claude_accounts api key=ANTHROPIC_API_KEY": {"name": "api", "key": "ANTHROPIC_API_KEY"}, "/claude_login work abc#def": {"name": "work", "code": "abc#def"}, "/claude_accounts b ~/b.token": {"name": "b", "token": "~/b.token"}, "/claude_accounts b free=2026-12-31": {"name": "b", "free": "2026-12-31"}}
SCENES = {"a person signs in": signs, "a talk goes on": stands, "a past at rest is kept": keeps, "an account is put first": switches, "another account while a reply waits": joins}

def lists(w):
  """/claude_accounts in the window shows each account by the name that its person gave, with a bar for each limit, and a press puts one first."""
  toml = w.base / "home/furb.toml"
  toml.write_text(toml.read_text() + 'kits.claude.order = "list"\nkits.claude.accounts = [{ name = "work", token = { file = "~/work" } }, { name = "spare", token = { file = "~/spare" } }]\n')
  w.until("to main +script"); w.type("/claude_accounts\r")
  w.until(r"1  work  Acme .*limit reached, resets"); w.until("━ 100% used"); w.until(r"2  spare .*next"); w.until("━  12% used")
  w.press(*w.find("2  spare")); w.until(r"1  spare .*next"); w.until(r"2  work ")
  assert 'order = "list"' in (said := toml.read_text()) and said.index('"spare"') < said.index('"work"'), said
  assert "organization" not in w.text() and "n1" not in w.text(), w.text()
  w.type("\x1b"); w.until("What shall we do|is used first now"); w.rest(1); assert "work 100%" not in w.text(), w.text()  # the foot tells of the account that answers, and it has room
  w.resize(130, 34); w.type("go\r"); w.until("Accounts +used"); w.until(r"spare .*\d\d \w{3} .*85%.*\n.*work .*\d\d \w{3} .*100%"); assert "spare 85%  resets" not in w.text(), w.text()  # the side tells them once it stands, and the foot no more
  w.point(*w.find("work .*100%")); w.until("5 h 100%, resets .* week 12%, resets "); w.shown("limits_tip")  # the row has room for one limit, and the other can stop it sooner

def signs_in(w):
  """He signs in from the window: a wrong code says why, and after the page of his browser what he said is answered with nothing more to press."""
  from kills import ROOT
  w.until("to main +script"); w.kill()
  toml = w.base / "home/furb.toml"
  toml.write_text(toml.read_text().replace('"script"', '"opus"') + f'kits.claude.command = ["python3", "-B", "{ROOT}/kits/claude/try.py", "play", "signs"]\n')
  w.open(); w.until("opus answers once you are signed in to Claude"); w.type("are you there?\r"); w.until("are you there")
  w.type("/login\r"); w.until("Search providers"); w.type("claude\r"); w.until("1  Claude .*signing in"); w.until("Sign in on the page")
  w.press(*w.find("enter the code")); w.until("Enter the code that the page shows"); w.type("wrong\r")
  w.until("Sign-in failed: That code wasn't accepted"); w.type("\r"); w.until("Sign in on the page")
  (w.base / "person/.claude/browser").touch(); w.until("1  Claude +ada@x.org"); w.shown("account"); w.type("\x1b"); w.until("I am back")
  w.type("/login\r"); w.until("Search providers"); w.type("claude"); w.until("enter choose a model +tab sign in again"); w.shown("signed")
  w.until("(?s)^(?!.*● Claude is signed in)"); w.rest(0.5); w.press(*w.find("Claude +signed in"), 2); w.until("Choose a model"); w.until("Sign in again"); w.shown("login_menu"); assert "Find in this session" not in w.text(), w.text()
  w.type("\x1b"); w.until("(?s)^(?!.*Choose a model)")
  w.type("\r"); w.until("Change the model +claude"); w.until("opus .*current"); w.shown("models"); assert "codex/" not in w.text() and "More models" not in w.text(), w.text()
  w.type("\x1b"); w.until("enter choose a model"); w.until("Claude +signed in"); w.type("\x1b"); w.until("(?s)^(?!.*choose a model)")

kept = lambda name, used, org, why="": {f".local/state/furb/claude/accounts/{name}/limits.json": json.dumps({"resets": 4e9, "until": {"all": 4e9} if why else {}, "why": why, "windows": {"five_hour": [used, 4e9], "seven_day": [0.12, 4e9]}}),
  f".local/state/furb/claude/accounts/{name}/payer.json": json.dumps({"org": org, "at": 4e9, "mark": hashlib.sha256(name.encode()).hexdigest()[:16]}), name: name}
WINDOWS = {"signs_in": ('say("heard")', signs_in, {".claude/.keep": ""}), "accounts": ('say("heard")', lists, {**kept("work", 1, "Acme", "at its 5-hour limit until Thu 14:00"), **kept("spare", 0.85, "")})}
WINDOW_PLANTS = {"signs_in": ('"models": "claude"', '"models": "codex/"'), "accounts": ("if dialogs or me.beside or not (those", "if dialogs or not (those")}
