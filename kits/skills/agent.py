"""skills: texts to read when a task needs them. Metadata can name code, as furb: code.py."""

async def skill(name):
  """Read a skill of the list and run its code. A message that names one, as $review, brings it before you answer."""
  found = await listed()
  if name not in found: raise Refused(f"no skill {name}")
  (_, text), *code = await files(found[name][1:], before_reply=True)
  for one in code: teach(*one)
  in_history(f"skill {name}") or to_inbox(f"skill {name}", text)

# What follows is in no text that you read at your start. await read("furb:kits/skills/agent.py", span()) shows it.
PLACES = "furb:kits/*", "$FURB_HOME/kits/*", "~/.agents", ".furb/kits/*", ".claude", ".agents"

@on("created", "kit", "set", "forget", "back")
async def listed(*_):
  """Say what each skill is for, when that changed, and give each as (what is said of it, its path, that of its code). The last place that holds a name wins."""
  found = me.skills = {}
  on = config("kits")
  on.before_reply = True
  for path, text in await files([top + "/skills/*/SKILL.md" for top in PLACES], most=1500, before_reply=True):
    *_, kit, _, name, _ = path.split("/")
    front = defaultdict(str)  # a value goes on over the lines that stand deeper than its name
    for _, key, value in re.findall(r"(?m)^( *)([\w-]+):[ \t]*(?:[>|]\S*|(?=\S))(.*(?:\n\1[ \t]+.*|\n(?=\n))*)", text.split("\n---")[0]): front[key] = re.sub(r"""^(["'])(.*)\1$""", r"\2", " ".join(value.split()))
    if f"kits.{kit}.on = false" not in await on: found[name] = name + " (runs code)" * bool(front["furb"]) + ": " + front["description"], path, path[:-8] + front["furb"]
  if found is me.skills:  # a look that began later knows more
    about = "\n".join(a for a, *_ in found.values())
    about == dict(history + inbox).get("skills", "") or to_inbox("skills", about)
    for k in [*kits]: "/" not in k or k in str(found) or _off(k)  # the code of a skill goes with it
  return found

@on("message", "ask")
async def named(*words):
  for name in re.findall(r"\$([\w-]+)", str(words)):
    if not in_history(f"skill {name}") and name in await listed(): await skill(name)

@on("call")
async def anew(kind, *_):
  if kind == "reload":
    for one in await files([k for k in kits if "/" in k], before_reply=True): _change(*one)
    await listed()
