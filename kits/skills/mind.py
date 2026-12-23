"""skills: texts to read when a task needs them. Metadata can name code, as furb: code.py."""

@on("born", "kit", "set", "forget")
async def listed(*_):
  """List them. The last place wins."""
  found = me.skills = {}
  home, on = bash("echo -n ${FURB_HOME:-~/.furb}"), config("kits")
  home.first = on.first = True
  for path, text in await files([top + "/skills/*/SKILL.md" for top in ("furb:kits/*", await home + "/kits/*", "~/.agents", ".furb/kits/*", ".claude", ".agents")], most=1500, first=True):
    *_, kit, _, name, _ = path.split("/")
    front = defaultdict(str, re.findall(r"(?m)^ *(\w+): *(.*\S)", text.split("\n---")[0]))
    if f"kits.{kit}.on = false" not in await on: found[name] = name + " (runs code)" * bool(front["furb"]) + ": " + front["description"], path, path[:-8] + front["furb"]
  if found is me.skills:
    about = "\n".join(a for a, *_ in found.values())
    about == dict(turns + news).get("skills", "") or say("skills", about)
    for k in [*kits]: "/" not in k or k in str(found) or _off(k)
  _offer()
  return found

async def skill(name):
  """Read a skill and run its code."""
  found = await listed()
  if name not in found: raise Refused(f"no skill {name}")
  (_, text), *code = await files(found[name][1:], first=True)
  for one in code: teach(*one)
  _offer()
  holds(f"skill {name}") or say(f"skill {name}", text)

@on("say", "prompt")
async def named(*words):
  """$review in a message brings that skill."""
  for name in re.findall(r"\$([\w-]+)", str(words)):
    if not holds(f"skill {name}") and name in await listed(): await skill(name)

@on("act")
async def anew(kind, *_):
  if kind == "reload":
    if code := [k for k in kits if "/" in k]: [_change(*one) for one in await files(code, first=True)]
    await listed()
