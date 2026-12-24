"""signin: /login, each provider of models that he can sign in to, as one list. A kit gives its row, and nothing here knows a provider."""

@widget("logins")
def logins():
  """The providers, as kits give them by @wrap("logins"): a dict of name, state once he is signed in, run, the command that begins, about, what it takes, and while a sign-in runs page, its address, code, the beginning of the command that takes one, and stop, the name of what runs."""
  return []

@wrap("deeds")
def _(below):
  made = [deed(one["name"], lambda one=one: signs_in(one), about="   ".join(said for said in ("open the page" if one["page"] else "", one["about"], one["state"]) if said and said != "signed in"), group="Sign in", rare=True, stays=True,
    tells=("signing in" if one["stop"] else "signed in" if one["state"] else "", ""), says=("open the page" if one["page"] else "sign in", "enter a code" if one["code"] else "stop"),
    also=(lambda one=one: gives_code(one)) if one["code"] or one["stop"] else None) for one in show("logins") or []]
  return [*below, *made]

def signs_in(one):
  """The page of a sign-in that runs opens again, and else it begins."""
  if one["page"]: do("open", one["page"])
  elif not one["stop"]: order(one["run"])

def gives_code(one):
  if palette_(): palette_().end(None)
  if one["code"]:
    if draft.text: keeps(whole(draft.text)) if by.text else lays_by()  # his draft waits meanwhile
    fill(one["code"])
  else: send(command=f"/stop {one['stop']}")

@command
def login():
  """Sign in to a provider of models, or see where you are signed in"""
  lists("Sign in", "Search providers")
known_as("login", "connect")
