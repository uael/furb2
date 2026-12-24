"""A sign-in to ChatGPT lets each agent go on that could not without it."""

PLANTS = [
  ("a sign-in wakes nobody", "await looks\n  _goes_on(_SIGN)", "await looks"),
  ("each fault begins one more look", ' or getattr(me, "awaits_codex", "") in calls', ""),
  ("any fault waits for a sign-in", " or _SIGN not in error", ""),
  ("a login from before the fault ends the wait", "{loop().time()}", "0"),
  ("another login reaches nobody", 'settings.get(k) for k in ("login", "fallback")', 'settings.get("fallback")'),
  ("another fallback reaches nobody", 'settings.get(k) for k in ("login", "fallback")', 'settings.get("login")'),
  ("each setting asks again", "if was in (None, me.codex_by)", "if was is None"),
  ("a model of another kit is asked again", 'if me.model.startswith("codex/")', "if True"),
  ("the login of before is still looked at", ": look.cancel()", ": pass"),
  ("who waits for a sign-in hears of no other login", "of before\n  _goes_on(_SIGN)", "of before"),
]

def signs(texts, Walk):
  """Who could not go on asks again once somebody signed in, with one look at the login however often it failed, and no other fault waits for that."""
  w = Walk(texts, ["codex"]); w.now = 50.0; w.step("kit", "codex", texts["codex"], {"folder": "/k", "login": {"file": "/login.json"}}); w.step("set", "model", "codex/x", None, None, None); w.step("ask", "ask99", "int", "work", [])
  all_ = lambda kind: [(n, one[2]) for n, one in w.open.items() if one[0] == kind]
  def fails(why): w.give(all_("reply")[0][0], None, f"needs a person: {why}")
  fails("OpenAI refuses the login of Codex. Sign in with the command /codex_login")
  looks = all_("bash")
  if len(looks) != 1 or len(all_("ask")) != 1 or all_("reply"): return f"with no login there are open {w.open}"
  *run, since = looks[0][1][0].split()
  if run != ["python3", "-B", "/k/codex.py", "signed", "/login.json"] or not 0 < float(since) <= w.now: return f"at {w.now} it looks by {looks[0][1][0]}"
  w.say("ask99")
  if len(all_("reply")) != 1: return f"after a word of a person there are open {w.open}"
  fails("the login of Codex has ended. Sign in with the command /codex_login")
  if len(all_("bash")) != 1: return f"after a second fault there are open {w.open}"
  w.give(all_("bash")[0][0], [0, ""])
  if all_("ask") or len(all_("reply")) != 1: return f"once somebody signed in there are open {w.open}"
  fails("the plan of this account has no model")
  if all_("bash") or len(all_("ask")) != 1: return f"after another fault there are open {w.open}"

def changes(texts, Walk):
  """Another login or another fallback asks again what waits, with a look at the new login alone, and no other setting does."""
  w = Walk(texts, ["codex"]); w.now = 50.0
  given = lambda file, **more: w.step("kit", "codex", texts["codex"], {"folder": "/k", "login": {"file": file}, **more})
  all_ = lambda kind: [(n, one[2]) for n, one in w.open.items() if one[0] == kind]
  asked = lambda: [n for n, _ in all_("reply")]
  given("/a.json"); w.step("set", "model", "codex/x", None, None, None); w.step("ask", "ask99", "int", "work", [])
  first = asked(); given("/a.json", quiet=5)
  if len(first) != 1 or asked() != first: return f"another setting asked again: {first}, then {asked()}"
  given("/a.json", quiet=5, fallback="opus"); second = asked()
  if len(second) != 1 or second == first: return f"after another fallback {second} waits, and before it {first}"
  given("/b.json", fallback="opus"); third = asked()
  if len(third) != 1 or third == second: return f"after another login {third} waits, and before it {second}"
  fails = lambda: w.give(asked()[0], None, "needs a person: the login of Codex has ended. Sign in with the command /codex_login")
  fails(); given("/c.json", fallback="opus")
  if all_("ask") or len(asked()) != 1 or all_("bash"): return f"who waited for a sign-in has after another login open {w.open}"
  fails(); looks = [one[0] for _, one in all_("bash")]
  if len(looks) != 1 or " signed /c.json " not in looks[0]: return f"after the new login failed it looks by {looks}"
  given("/d.json", fallback="opus"); w.step("set", "model", "opus", None, None, None); last = asked(); given("/d.json")
  if len(last) != 1 or asked() != last: return f"a model of another kit was asked again: {last}, then {asked()}"

SCENES = {"another login or fallback": changes, "a sign-in lets a stuck agent go on": signs}
