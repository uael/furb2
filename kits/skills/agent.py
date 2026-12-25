"""skills: texts for the tasks that need them. Turn one on before the work that it fits."""
COMMANDS = {"skills": "What each skill is for, and which are on"}
FIRST = ["await skills()", "for _ in me.skills: await skill(_)"]
vars(me).update({"skills": [], "trusts": {}} | vars(me))

def _look(name, *words): return call("look", "skills", name, [*words])

async def skills(find=""):
  """What each skill is for, the nearest first."""
  rows, room = [], 9000
  for name, (_, about, _) in (await _look("skills", me.cwd, folder)).items():
    if find.lower() in f"{name} {about}".lower():
      row = f"{name}{' (on)' * (name in me.skills)}: {about}"
      room -= len(row)
      rows.append(row if room > 0 else name)
  return "\n".join(rows + ["skills('a word') says more of the last ones"] * (room < 0)) or None

async def skill(name: "skill", on=True):
  """Turn a skill on: you read it, and its code runs. It is there after each compact, as its file is by then, until on=False."""
  if not on:
    if name in me.skills: me.skills.remove(name)
    if f"skill {name}" in kits: load(f"skill {name}")
    return f"{name} is off"
  found = await _look("skills", me.cwd, folder)
  if name not in found: return f"No skill {name}. Near: {difflib.get_close_matches(name, found, 5, 0.4)}"
  path, _, foreign = found[name]
  text, code, wrong = await _look("text", path)
  if code and foreign and me.trusts.get(name) != code:
    if await ask(bool, f"The skill {name} came with this project and brings code. May it run?\n{path}", "@people"): me.trusts[name] = code
    else: code = ""
  if code: load(f"skill {name}", code)
  if name not in me.skills: me.skills.append(name)
  return f"{f'Broken: {wrong}. ' * bool(wrong)}The skill {name}, in {path.rpartition('/')[0]}\n{text}"

def BEFORE(): return f"These skills come back whole: {', '.join(me.skills)}. Turn off by skill(name, False) what your next work does not need." * bool(me.skills)

@on("say")
async def _named(who, text, *_):
  named = re.findall(r"(?:^|\s)[$/]([\w:-]+)(?![\w/])", text)
  if who[0] != "@" or not named: return
  running["first skills"] = asyncio.current_task()  # so no model is asked before it
  try:
    found = await _look("skills", me.cwd, folder)
    for name in named:
      if name in found and name not in me.skills: tell(f"skill {name}", await skill(name))
  finally: running.pop("first skills", None)
