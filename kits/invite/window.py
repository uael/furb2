"""invite in the window: who takes part, what each may do, and what a person is offered after /invite and /allow."""

@complete("/invite")
def guests(so):
  name, space, _ = so.partition(" ")
  return [[f"{name} github:{name}", "with the public keys of a GitHub user"], [f"{name} tailnet:", "with the login of a Tailscale user"], [f"{name} ssh-ed25519 ", "with a public key"]] if name and space else []

RIGHTS = {"read": "can read", "speak": "can write messages", "command": "can run commands"}

@command
def members():
  """Say who takes part, who is here, since when each other one is gone, and what each may do."""
  gone = lambda p: "is here" if p["here"] else f"is gone for {seconds(me.now - p['gone'])}" if p["gone"] else "has not joined yet"
  put("talk", me.now, who="furb", mine=False, to="", about="", text="\n".join(f"- **{p['name']}** {gone(p)}, {RIGHTS[p['may']]}" + ", owner" * p["owner"] for p in me.people))

@complete("/allow")
def rights(so):
  name, space, _ = so.partition(" ")
  if space: return [[f"{name} {r}", about] for r, about in {**RIGHTS, "nothing": "ends the invitation and closes their windows"}.items()]
  return [[p["name"][1:], RIGHTS[p["may"]]] for p in others() if not p["owner"]]
