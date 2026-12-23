"""At the limit of every account the other model goes on, and the first one comes back after the reset, unless somebody took a third."""
PLANTS = [
  ("the model before never comes back", "elif back and now > back[1]", "elif False"),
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

SCENES = {"a limit with another model": falls}
