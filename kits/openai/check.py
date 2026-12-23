"""What waits for a service is asked again once that service changed, and nothing else is."""
PLANTS = [
  ("each setting asks again", "was not in (None, me.openai)", "was is not None"),
  ("a model of another kit is asked again", 'me.model.split("/")[0] in (', "me.model in (me.model, "),
  ("a new service wakes nobody", ": _again()", ": pass"),
]

def changes(texts, Walk):
  w = Walk(texts, ["openai"]); given = lambda **settings: w.step("kit", "openai", texts["openai"], settings)
  asked = lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  given(services=[]); w.step("set", "model", "desk/x", None, None, None); w.step("prompt", "prompt9", "int", "work", [])
  first = asked(); given(services=[{"name": "desk"}]); second = asked()
  if len(second) != 1 or second == first: return f"after a change of its service {second} waits, and before it {first}"
  given(services=[{"name": "desk"}], quiet=5)
  if asked() != second: return "another setting asked again"
  w.step("set", "model", "opus", None, None, None); third = asked(); given(services=[])
  if asked() != third: return "a model of another kit was asked again"

SCENES = {"a service that changed": changes}
