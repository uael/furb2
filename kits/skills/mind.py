"""skills: a skill is a text that you read when a task needs it."""
SKILLS = ".agents/skills", ".claude/skills", ".furb/kits/*/skills", "~/.agents/skills", "~/.furb/kits/*/skills"

@on("born", "forget")
async def listed(*_):
  """Say what each skill is for. The first place that holds a name wins."""
  if holds("skills"): return
  found, skills, about = await files([f"{place}/*/SKILL.md" for place in SKILLS], most=1500, first=True), {}, []
  for path, text in found:
    name, use = path.split("/")[-2], re.search(r"^description: *(.+)", text, re.M)
    if skills.setdefault(name, path) == path: about.append(f"{name}: {use[1] if use else ''}")
  me.skills = skills
  if about and not holds("skills"): say("skills", "\n".join(about))

async def skill(name):
  """Read a skill, by its name in the list."""
  if name not in me.skills: raise Refused(f"no skill {name}")
  text = await read(me.skills[name])
  if not holds(f"skill {name}"): say(f"skill {name}", text)
