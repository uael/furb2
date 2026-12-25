"""signin: /login, each provider of models that he can sign in to, as one list. A kit gives its row, and nothing here knows a provider."""

@widget("logins")
def logins():
  """The providers, as kits give them by @wrap("logins"): a dict of name, state once he is signed in, run, the command that begins, about, what it takes, models, the word over them in /model, with a "/" when each name begins so, and while a sign-in runs page, its address, code, the beginning of the command that takes one, and stop, the name of what runs."""
  return []

@wrap("deeds")
def _(below): return [*below, *map(provider, show("logins") or [])]

def provider(one):
  has, page, code = one["state"] and not one["stop"] and one.get("models"), one["page"], one["code"]
  says = ("choose a model", "sign in again") if has else ("open the page" if page else "sign in", "enter a code" if code else "stop")
  tells, about = "signing in" if one["stop"] else "signed in" if one["state"] else "", [says[0] * bool(page), one["about"], one["state"]]
  does = lambda: its_models(one["models"]) if has else do("open", page) if page else one["stop"] or order(one["run"])
  also = (lambda: order(one["run"])) if has else (lambda: gives_code(one)) if code or one["stop"] else None
  return deed(one["name"], does, about="   ".join(said for said in about if said not in ("", "signed in", one["name"])), group="Sign in",
    rare=True, stays=True, tells=(tells, ""), says=says, also=also, thing=f"login {one['name']}")

@menu("login")
def _(name):
  return [two for d in map(provider, show("logins") or []) if d.name == name for two in [(d.name, None), *zip(d.says, (d.does, d.also))]]

def its_models(of):  # esc leads back to where he was
  p = palette_() or (do_(), palette_())[1]
  p.goes("model"); p.within, p.stem = of.strip("/"), of * (of[-1] == "/")

def gives_code(one):
  if palette_(): palette_().end(None)
  if not one["code"]: return send(command=f"/stop {one['stop']}")
  if draft.text: keeps(whole(draft.text)) if by.text else lays_by()  # his draft waits meanwhile
  fill(one["code"])

@command
def login():
  """Sign in to a provider of models, or see where you are signed in"""
  lists("Sign in", "Search providers")
known_as("login", "connect")
