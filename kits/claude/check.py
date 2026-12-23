"""At the limit of every account the other model goes on, and the first one comes back after the reset, unless somebody took a third."""
PLANTS = [
  ("the model before never comes back", "elif back and now > back[1]", "elif False"),
  ("a new account wakes nobody", "elif re.match(", "elif False and re.match("),
  ("each setting asks again", "if who in (None, me.claude): return", "if who is None: return"),
  ("a new account does not bring the model back", '(back := getattr(me, "back", None)) and me.model == who[0]', "(back := None)"),
  ("the model that a person took is taken away again", 'if back and me.model != settings.get("fallback")', "if False"),
]

def falls(texts, Walk):
  w = Walk(texts, ["claude"]); w.furb.kits["claude"].settings = {"fallback": "other"}
  w.step("prompt", "prompt9", "int", "work", [])
  reply = lambda: next((n, a[2][0]) for n, a in w.open.items() if a[0] == "reply")
  seen = []
  def give(*x): name, model = reply(); seen.append(model); w.give(name, *x)
  give(None, "limit: no account of Claude can answer: a is at its limit until Wed 14:00 [500]"); give(["print('a')", 100])
  w.now = 501; give(["print('b')", 100]); give(["print('c')", 100])
  give(None, "limit: again [900]"); w.step("set", "model", "third", None, None, None); w.now = 901; give(["print('d')", 100]); give(["print('e')", 100])
  if seen != ["script", "other", "other", "script", "script", "third", "third"]: return f"the models that were asked are {seen}"

def joins(texts, Walk):
  """A person gives another account while a reply waits: it is asked again at once, and no other setting does that. The model that gave way comes back then too."""
  w = Walk(texts, ["claude"]); given = lambda **settings: w.step("kit", "claude", texts["claude"], settings)
  asked = lambda: [(n, a[2][0]) for n, a in w.open.items() if a[0] == "reply"]
  given(accounts=["a"]); w.step("set", "model", "opus", None, None, None); w.step("prompt", "prompt9", "int", "work", [])
  first = asked(); given(accounts=["a"], quiet=5)
  if asked() != first: return "another setting asked again"
  given(accounts=["a", "b"], fallback="other"); [(name, model)] = asked()
  if name == first[0][0] or model != "opus": return f"with a new account {model} is asked by {name}, after {first}"
  w.give(name, None, "limit: a is at its limit until Wed 14:00 [500]"); between = asked()[0][1]
  given(accounts=["a", "b", "c"], fallback="other")
  if (between, asked()[0][1]) != ("other", "opus"): return f"after the limit {between} is asked, and with a new account {asked()}"

SCENES = {"a limit with another model": falls, "another account while a reply waits": joins}
