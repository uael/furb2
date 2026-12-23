"""skills: texts to read when a task needs them. Metadata can name code, as furb: code.py."""

async def skill(name):
  """Read a skill of the list and run its code. A message that names one, as $review, brings it before you answer."""
  found = await listed()
  if name not in found: raise Refused(f"no skill {name}")
  (_, text), *code = await files(found[name][1:], first=True)
  for one in code: teach(*one)
  holds(f"skill {name}") or say(f"skill {name}", text)

# What follows is in no text that you read at your start. await read("furb:kits/skills/mind.py", span()) shows it.
PLACES = "~/.agents", ".furb/kits/*", ".claude", ".agents"

@on("born", "kit", "set", "forget")
async def listed(*_):
  """Say what each skill is for, when that changed, and give each as (what is said of it, its path, that of its code). The last place that holds a name wins."""
  found = me.skills = {}
  home, on = bash("echo -n ${FURB_HOME:-~/.furb}"), config("kits")
  home.first = on.first = True
  for path, text in await files([top + "/skills/*/SKILL.md" for top in ("furb:kits/*", await home + "/kits/*", *PLACES)], most=1500, first=True):
    *_, kit, _, name, _ = path.split("/")
    front = defaultdict(str, re.findall(r"(?m)^ *(\w+): *(.*\S)", text.split("\n---")[0]))
    if f"kits.{kit}.on = false" not in await on: found[name] = name + " (runs code)" * bool(front["furb"]) + ": " + front["description"], path, path[:-8] + front["furb"]
  if found is me.skills:  # a look that began later knows more
    about = "\n".join(a for a, *_ in found.values())
    about == dict(turns + news).get("skills", "") or say("skills", about)
    for k in [*kits]: "/" not in k or k in str(found) or _off(k)  # the code of a skill goes with it
  return found

@on("say", "prompt")
async def named(*words):
  for name in re.findall(r"\$([\w-]+)", str(words)):
    if not holds(f"skill {name}") and name in await listed(): await skill(name)

@on("act")
async def anew(kind, *_):
  if kind == "reload":
    for one in await files([k for k in kits if "/" in k], first=True): _change(*one)
    await listed()
