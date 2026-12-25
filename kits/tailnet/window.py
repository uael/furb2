"""tailnet in the window: in its last week the sign-in of this machine says so above the input, since his phone finds nothing once it ended, and a press signs it in anew."""
KEY = json.dumps({"kit": "tailnet", "said": {}})
its = types.SimpleNamespace(got={}, done=None)  # what the last look found, and the one that he pressed

@on("drawn")
def _(*_):
  look(kit="tailnet", said={})
  if (one := seen.get(KEY)) and one["at"] == me.now: one["at"] += 3590  # once an hour

@wrap("notices")
def _(below):
  its.got = got = (seen.get(KEY) or {}).get("got") or its.got
  days = got.get("days")
  if days is None or got is its.done: return below
  said = f"Your phone no longer reaches {got['name']}" if days < 0 else f"Your phone reaches {got['name']} for {f'{days} more day' + 's' * (days != 1) if days else 'less than a day'}"
  row = text((said, "bold"), (": its sign-in at Tailscale has ended" if days < 0 else ", then its sign-in at Tailscale ends", "dim"), lead=icon("asks"), right=["  ", ("sign in anew", "accent")], cut=True, on="tailnet")
  return column(below, row) if below else row

@click("tailnet")
def _(_): its.done = its.got; send(command="/tailnet on", to=me.first)
@tip("tailnet")
def _(_): return [("click for the page of Tailscale on which you sign it in", "faint")]
