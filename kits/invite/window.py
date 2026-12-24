"""invite: what a person is offered after /invite."""

@complete("/invite")
def guests(so):
  name, space, _ = so.partition(" ")
  return [[f"{name} github:{name}", "with the public keys of a GitHub user"], [f"{name} ssh-ed25519 ", "with a public key"]] if name and space else []
