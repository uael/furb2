"""skills: a skill is a text that you read when a task needs it. It can bring code, which its frontmatter names under metadata, as furb: code.py."""
SKILLS = ".agents/skills", ".claude/skills", ".furb/kits/*/skills", "~/.agents/skills", "~/.furb/kits/*/skills"

async def skill(name):
  """Read a skill, by its name in the list. Its code, if any, runs under you from now on, and you read what each verb does. A message that names one, as $review, brings it before you answer."""
  await _read(name)

# What follows is in no text that you read at your start. await read("furb:kits/skills/agent.py", span()) shows it.
def _front(text, key):
  """The value of a key in the frontmatter of a skill."""
  return (re.findall(rf"^ *{key}: *(.+)", text.split("\n---", 1)[0], re.M) or [""])[0].strip()

async def _read(name):
  path = getattr(me, "skills", {}).get(name)
  if not path: raise Refused(f"no skill {name}")
  [[_, text]] = await files([path], before_reply=True)
  if code := _front(text, "furb"): teach(f"{name} of the skill", (await files([path.removesuffix("SKILL.md") + code], before_reply=True))[0][1])
  if not in_history(f"skill {name}"): to_inbox(f"skill {name}", text)

@on("created", "kit", "forget")
async def listed(*_):
  """Say what each skill is for. The first place that holds a name wins."""
  if in_history("skills"): return
  skills, about = {}, []
  for path, text in await files([f"{place}/*/SKILL.md" for place in SKILLS], most=1500, before_reply=True):
    name = path.split("/")[-2]
    if skills.setdefault(name, path) == path: about.append(f"{name}{' (runs code)' * bool(_front(text, 'furb'))}: {_front(text, 'description')}")
  me.skills = skills
  if about and not in_history("skills"): to_inbox("skills", "\n".join(about))

@on("message", "ask")
async def named(*words):
  found = re.findall(r"\$([\w-]+)", " ".join(map(str, words)))
  if found and not hasattr(me, "skills"): await listed()
  for name in found:
    if name in me.skills and not in_history(f"skill {name}"): await _read(name)
