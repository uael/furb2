"""sleeps: a kit that is off, found behind a slash by its name. Enter turns it on here, and its command then stands in the input."""
turning = types.SimpleNamespace(name="", until=0.0)  # the kit that he turned on a moment ago

def sleeping():
  """Each kit that is off, with its title and what it is for."""
  here = usage()
  those = {k["key"][5:-3]: k for k in me.config["keys"] if re.fullmatch(r"kits\.[^.]+\.on", k["key"]) and k["value"] is False}
  return {name: (k.get("title") or name, k["about"].split("\n")[0]) for name, k in those.items() if name not in here and not any(of == name for _, _, of, _ in here.values())}

def turns_on(name):
  turning.name, turning.until = name, me.now + 20
  notice(f"{sleeping()[name][0]}: turning it on", stay=4)
  send(command=f"/kit {name}", to=view.agent)

@on("drawn")
def _(_):
  if not turning.name: return
  if turning.until < me.now: turning.name = ""; return
  if not command_of(turning.name): return again(0.3)
  if not draft.text: fill(f"/{turning.name}")
  turning.name = ""
