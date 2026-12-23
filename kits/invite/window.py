"""invite: what a person is offered after /invite."""

@complete("/invite")
def interpreters(so):
  name, space, _ = so.partition(" ")
  return [[f"{name} github:{name}", "with the keys that GitHub knows of him"], [f"{name} ssh-ed25519 ", "with a public key that he gave you"]] if name and space else []
