"""skills: a skill is a text that you read when a task needs it. A kit is code that runs under you and stays."""
import inspect

@on("born", "compact")
async def listed(*_):
  if not holds("skills"): say("skills", await act("skill", "", me.cwd, first=True))

async def skill(name):
  """Read a skill, by its name in the list."""
  text = await act("skill", name, me.cwd)
  if not holds(f"skill {name}"): say(f"skill {name}", text)

async def kit(name):
  """Load a kit, by its name in the list. You read what each of its verbs does."""
  new = load(name, await act("kit", name, me.cwd))
  say(f"kit {name}", "\n".join(f"{k}{inspect.signature(v)}: {inspect.getdoc(v)}" for k, v in new.items() if isinstance(v, types.FunctionType)))
