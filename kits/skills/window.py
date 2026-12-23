"""skills in the window: $ completes each one, with what it is for."""
SKILLS = ".agents/skills", ".claude/skills", ".furb/kits/*/skills", "~/.agents/skills", "~/.furb/kits/*/skills"  # as in agent.py

@complete("$")
def skills(_):
  about = {}
  for path, text in look(files=[f"{place}/*/SKILL.md" for place in SKILLS], most=1500):
    found = re.search(r"^ *description: *(.+)", text, re.M)
    about.setdefault(path.split("/")[-2], found[1].strip() if found else "")
  return sorted(map(list, about.items()))
