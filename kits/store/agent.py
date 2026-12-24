"""store: make_kit() when a person wants furb itself to do or show more, and /install owner/repo."""

# What follows is in no text that you read at your start. await read("furb://kits/store/agent.py", span()) shows it.
COMMANDS = {"install": "Add a kit from a repository", **dict.fromkeys("make_kit upgrade uninstall".split(), "")}
WORDS = {"install": {"repository": "", "kit": "", "version": ""}}
import json, shlex

def _store(*words): return bash(shlex.join(["python3", "-B", settings["folder"] + "/store.py", *filter(None, words)]), timeout=300, show=span())

async def _here():
  """The folder of this session where furb looks first, so no other session of the project sees what this makes. An agent has a folder there by its name, which begins with no dot."""
  return f"""$FURB_HOME/sessions/{(await call("bash", 'printf %s "${TMPDIR%/*/*}"', "", 20, ".", made=lambda got: got[1])).rpartition("/")[2]}/.furb/kits"""

_PLACES = {"project": (".furb/kits", "all who work in this folder"), "mine": ("$FURB_HOME/kits", "each session of this person")}

async def make_kit(name, agent="", window="", to: list = (), about="", on=True, place="session"):
  """Give this session alone a kit of yours. agent is its code, as a text or as defs of yours: each function there is a verb of every agent, also of one that begins later, and a command of people, and @on its hooks. window is that of its window.py.
  to=["judge"] gives it to these agents alone. A later call with other code changes it wherever it runs, and on=False takes it back. Each agent runs the text in a module of its own, so what one binds there no other sees.
  Once it proved itself, make_kit("tools", place="project", about="What it gives") moves it with no code to all who work in this folder, and place="mine" to each session of the person."""
  if not re.fullmatch(r"[a-z][a-z0-9_]*", name): raise Refused(f"{name!r} is no name of a kit: take small letters and _")
  if place not in ("session", *_PLACES): raise Refused(f"a kit goes to session, project or mine, and not to {place}")
  if to and place != "session": raise Refused("to names agents of this session, so what you give to them stays in it: leave out place, or to")
  folder, key = f"{await _here()}/{name}", f"kits.{name}.on"
  look = lambda folder: call("files", [f"{folder}/{one}" for one in ("kit.toml", "agent.py", "window.py")], {}, 0, ".", made=lambda got: dict(got))  # a def, which another text of furb can take over
  goal = f"{_PLACES[place][0]}/{name}" if place in _PLACES else folder
  there = await look(folder)
  stands = await look(goal) if place in _PLACES else {}
  if not on: return await _ends(name, key, goal, stands if place in _PLACES else there, place)
  if name in kits and not there and not stands: raise Refused(f"the kit {name} runs already and is none of this session: take another name")
  code = agent if isinstance(agent, str) else "\n\n".join(map(inspect.getsource, agent if isinstance(agent, (list, tuple)) else [agent]))
  if stands and (there or code or window): raise Refused(f"a kit {name} stands in {goal} already, and nothing changed. Change its files there by write(), or make yours under another name")
  if not stands:
    had, line = there.get(f"{folder}/kit.toml"), f"about = {json.dumps(about or f'What {me.name} {_FOR}', ensure_ascii=False)}"
    toml = f"{line}\ndefault = false\n" if not had else re.sub("(?m)^about = .*$", lambda _: line, had) if about else had
    if place in _PLACES and f'{_FOR}"' in toml: raise Refused("others will read it who know neither you nor this session: say in about what it gives")
    new = {"kit.toml": toml, **({"agent.py": code} if code else {}), **({"window.py": window} if window else {})}
    if not {"agent.py", "window.py"} & {*new, *(path.rpartition("/")[2] for path in there)}: raise Refused("give it code: agent, window or both")
    for text in code, window: compile(text, name, "exec")  # a fault of form is told here, and not in each agent or window
    changed = {path: text for file, text in new.items() if there.get(path := f"{folder}/{file}") != text}
    for path, text in changed.items():
      for tries in range(4):  # another agent can change it at once, and the last one holds
        try: await call("write", path, text, ".", hashlib.sha256(old.encode()).hexdigest() if (old := there.get(path)) is not None else None); break
        except Refused:
          if tries == 3: raise
          there = await look(folder)
  if place in _PLACES: return await _moves(name, key, goal, place, not stands)
  await config(key, "default" if to else "yes", place="session")
  await reload()  # it ends once each agent of the session has the text of now
  if to: await asyncio.gather(*[kit(name) if one == me.name else ask(bool, f"{me.name} gives you the kit {name}: {about or 'its verbs are yours to call'}", one, first_programs=[f"await kit({name!r})", "answer(True)"]) for one in to])  # no model is asked for that
  return f"The kit {name} runs for {', '.join(to) or 'all of this session'}. Its text stands in {folder}, and make_kit({name!r}, on=False) takes it back."

_FOR = "made for this session"

async def _moves(name, key, goal, place, here):
  """Bring the folder of a kit out of this session. It goes in one step, so a kill leaves it whole in one of the two places, where the setting of the session still turns it on, and the same call goes on from there."""
  if here:
    got = await call("bash", f'FURB_HOME="${{TMPDIR%/*/*/*/*}}"; mkdir -p "{goal.rpartition("/")[0]}" && [ ! -e "{goal}" ] && mv "${{TMPDIR%/*/*}}/.furb/kits/{name}" "{goal}"', "", 60, ".", made=lambda got: got)
    if got[0]: raise Refused(f"the kit {name} stays in this session, since it could not go to {goal}: {got[1].strip() or 'something of that name stands there'}")
  await config(key, "yes", place=place)
  if here: await config(key, "default", place="session")
  if why := await _refused(name): raise Refused(f"The kit {name} stands in {goal} and does not run: {why}")
  return f"The kit {name} runs for {_PLACES[place][1]}. It stands in {goal}, and make_kit({name!r}, on=False, place={place!r}) turns it off."

async def _ends(name, key, folder, there, place):
  if not there: raise Refused(f"no kit {name} stands in {folder.rpartition('/')[0]}")
  await config(key, "no", place=place)
  await reload()
  return f"The kit {name} is off. Its text stays in {folder}, and make_kit({name!r}{', place=' + repr(place) if place in _PLACES else ''}){'' if place in _PLACES else ' with its code'} brings it back."

async def _refused(name):
  """Why this kit, or one of all, does not run, once each agent of the session tried it."""
  return "\n".join(one for one in (await reload()).split("\nnot taken: ")[1:] if one.startswith(f"the kit {name}:" if name else "the kit "))

async def install(repository, kit="", version=""):
  """Bring a kit from a repository, as owner/repo or any address of git, and turn it on. kit names one of several there, and version a branch, a tag or a commit."""
  name = (await _store("install", repository, kit and "--kit=" + kit, version and "--version=" + version)).lines[-1].split()[0]
  await config(f"kits.{name}.on", "yes")
  if why := await _refused(name): raise Refused(f"The kit {name} is there and does not run: {why}\n/upgrade {name} takes a repaired one, and /uninstall {name} takes it away.")
  return f"The kit {name} runs from now on. /uninstall {name} takes it away."

async def upgrade(name=""):
  """Take the newest commit of an installed kit, or of each, and tell what changed. What you changed in it stays on top."""
  said = await _store("upgrade", name)
  if why := await _refused(name): raise Refused(f"{said.strip()}\nWhat is new does not run, so the text before it runs on: {why}")
  return f"{said.strip()}\nWhat is new runs from now on."

async def uninstall(name):
  """Turn an installed kit off and take it away. Its settings stay in furb.toml."""
  await _store("holds", name)
  await config(f"kits.{name}.on", "no")
  await _store("uninstall", name)
  return f"The kit {name} is gone."
