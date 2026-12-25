from hands import Hand, PREFER

def offers_models(change, kits=()):
  """A setting that takes a model offers those that fit, enter saves the lit one, and what the session refuses stands in the field again. What changed is said by the title."""
  h = Hand(change, kits); key = {"key": "cheap", "type": "list of models", "value": ["opus"], "default": [], "about": "For small work.", "title": "Models for simple tasks", "fields": [], "file": None, "from": None, "line": 1}
  h.line(config={"keys": [key], "wrong": []}); h.types("/config"); h.key("enter", "enter"); h.types("son"); h.step(far=1)
  look = next((c[1]["look"] for c in h.out if c[0] == "send" and "models" in str(c[1].get("look"))), None); assert look, "the field asks for no models"
  h.line(seen=look, models=[{"name": name, "ready": True, "why": "", "has": {}} for name in ("opus", "sonnet", "desk/song", "cheap")] + [{"name": "sona", "ready": False, "why": "no key", "has": {}}]); h.step(far=1)
  assert "sonnet" in h.page and "desk/song" in h.page, "no model is offered"
  h.key("enter"); assert h.sent[-1].get("command") == '/config cheap ["opus", "sonnet"]', h.sent
  h.key("enter"); was = len(h.sent); h.key("enter"); assert len(h.sent) == was, "enter in an empty field added a model"
  h.types("chea"); h.step(); assert "ready" not in h.page, "a list of models offers itself"; h.key(*["backspace"] * 4)
  h.types("sonar"); h.key("enter"); assert h.sent[-1].get("command") == '/config cheap ["opus", "sonar"]', h.sent
  h.furb.emit("ran", h.sent[-1]["command"], True); h.step(); assert h.own["state"]("form").edit == "sonar", "what was refused is gone from its field"
  h.furb.emit("told", "/config cheap x", 'cheap was ["opus"] and is ["opus", "sonnet"] (/a/furb.toml:4)'); h.step()
  assert "Added sonnet to Models for simple tasks" in str(h.own["notices"]), h.own["notices"]

LAWS = [(offers_models, ("preferences",), {PREFER: [("and g[0] not in there)", "and 0)")]}), (offers_models, ("preferences",), {PREFER: [("if bad and Settings.shown()", "if 0")]}),
  *[(offers_models, ("preferences",), {PREFER: [one]}) for one in [('== "not ready"', '== ""'), ('if one["type"] == k["type"]', "if 0")]]]
