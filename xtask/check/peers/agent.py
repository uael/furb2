"""peers: a team in which nobody leads. Each peer is a session of its own, with its past and its Python, and owns one part."""

async def join(name, part, model=""):
  """Bring a peer in who owns a part of the work, for its name. It stays until leave()."""
  if name in await peers(): raise Refused(f"{name} is here already: ask it by ask(str, work, {name!r})")
  return await talk(name, begin={"model": model, "given": {"part": part, "by": me.name}})

async def peers():
  """Who is here, as {name: the part that it owns}."""
  here = [one["name"] for one in await talk("", look="", agents=True) if not one.get("ended")]
  return {name: _parts.get(name, "") for name in here}

async def everyone(question, answer_type=str):
  """Ask each other peer at once, as {name: its answer, or why there is none}."""
  names = [name for name in await peers() if name != me.name]
  return dict(zip(names, await asyncio.gather(*[ask(answer_type, question, name) for name in names], return_exceptions=True)))

async def settle(question, options):
  """Decide with all peers by the most votes, and tell each one what was taken."""
  votes = await everyone(f"{question} Take one.", typing.Literal[*options])
  best = max(options, key=[*votes.values()].count)
  await asyncio.gather(*[talk(name, say=f"Decided: {best}") for name in votes])
  return best

def leave(name):
  """Let a peer go. Its past stays, and a word to it brings it back."""
  _parts.pop(name, None)
  return talk(name, end="keep")

_parts = {}  # what each peer told me that it owns

@on("created")
def _here(*_):
  """A peer reads its part first, and tells whoever brought it in."""
  if part := me.given.get("part"):
    to_inbox("your part", f"You own {part}. Nobody leads: take its next step yourself, and ask a peer by its name.")
    say(f"PART {part}", me.given["by"])

@on("message")
def _told(who, to, about, text):
  if text.startswith("PART "): _parts[who] = text[5:]
