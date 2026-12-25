"""store: make_kit() when a person wants a /command, which no def is, or more of furb."""

# What follows is in no text that you read at your start. await read("furb://kits/store/agent.py", span()) shows it.
COMMANDS = {"install": "Add a kit from a repository. By owner/repo or any address of git, and it is on at once", "publish": "Give a kit to others. It becomes a repository at GitHub, after a look for keys and private paths", **dict.fromkeys("make_kit upgrade uninstall".split(), "")}
WORDS = {"install": {"repository": "", "kit": "", "version": "", "place": "", "seen": ""}, "publish": {"name": "", "license": ["MIT", "Apache-2.0", "none"]}}
import ast, json, shlex, sys, typing

def _store(*words, program="store"): return bash(shlex.join(["python3", "-B", f"{settings['folder']}/{program}.py", *filter(None, words)]), timeout=300)

async def _here():
  """The folder of this session where furb looks first, so no other session of the project sees what this makes. An agent has a folder there by its name, which begins with no dot."""
  return f"""$FURB_HOME/sessions/{(await call("bash", 'printf %s "${TMPDIR%/*/*}"', "", 20, ".", made=lambda got: got[1])).rpartition("/")[2]}/.furb/kits"""

_PLACES = {"project": (".furb/kits", "all who work in this folder"), "mine": ("$FURB_HOME/kits", "each session of this person")}

async def make_kit(name, agent="", window="", to: list = (), about="", on=True, place="session", files: dict = {}):
  """Give this session alone a kit of yours. agent is its code, as a text or as defs of yours: each function there is a verb of every agent, also of one that begins later, and a command of people, and @on its hooks. window is that of its window.py.
  to=["judge"] gives it to these agents alone. A later call with other code changes it wherever it runs, and on=False takes it back. Each agent runs the text in a module of its own, so what one binds there no other sees.
  Once it proved itself, make_kit("tools", place="project", about="What it gives") moves it with no code to all who work in this folder, and place="mine" to each session of the person.
  files={"count.py": text, "skills/count/SKILL.md": text} stand beside the code, so a script or a skill goes along with it: bash(f"python3 {settings['folder']}/count.py") runs one from its verb."""
  async with _turns[name]: return await _make(name, agent, window, to, about, on, place, files)

_turns = defaultdict(asyncio.Lock)  # by kit: a person who turns one off and on at once gets what he asked for last
async def _make(name, agent, window, to, about, on, place, files):
  if not re.fullmatch(r"[a-z][a-z0-9_]*", name): raise Refused(f"{name!r} is no name of a kit: take small letters and _")
  if place not in ("session", *_PLACES): raise Refused(f"a kit goes to session, project or mine, and not to {place}")
  if bad := [one for one in files if one in _OWN or one[:1] in "/~" or ".." in one.split("/")] if isinstance(files, dict) else [str(files)]: raise Refused(f"files names what stands in the folder of the kit beside {', '.join(_OWN)}, and not {', '.join(bad)}")
  if to and place != "session": raise Refused("to names agents of this session, so what you give to them stays in it: leave out place, or to")
  folder, key = f"{await _here()}/{name}", f"kits.{name}.on"
  look = lambda folder: call("files", [f"{folder}/{one}" for one in (*_OWN, *files)], {}, 0, ".", made=lambda got: dict(got))  # a def, which another text of furb can take over
  goal = f"{_PLACES[place][0]}/{name}" if place in _PLACES else folder
  there = await look(folder)
  stands = await look(goal) if place in _PLACES else {}
  if not on: return await _ends(name, key, goal, stands if place in _PLACES else there, place)
  if name in kits and not there and not stands: raise Refused(f"the kit {name} runs already and is none of this session: take another name")
  code = agent if isinstance(agent, str) else "\n\n".join(map(inspect.getsource, agent if isinstance(agent, (list, tuple)) else [agent]))
  code = _with_imports(code)
  if stands and (there or code or window or files): raise Refused(f"a kit {name} stands in {goal} already, and nothing changed. Change its files there by write(), or make yours under another name")
  if not stands:
    had, line = there.get(f"{folder}/kit.toml"), f"about = {json.dumps(about or f'What {me.name} {_FOR}', ensure_ascii=False)}"
    toml = f"{line}\ndefault = false\n" if not had else re.sub("(?m)^about = .*$", lambda _: line, had) if about else had
    if place in _PLACES and f'{_FOR}"' in toml: raise Refused("others will read it who know neither you nor this session: say in about what it gives")
    if place in _PLACES and (bare := [one.name for one in ast.parse(code or there.get(f"{folder}/agent.py", "")).body if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef)) and one.name[0] != "_" and not one.decorator_list and not ast.get_docstring(one)]): raise Refused(f"people choose a command by what stands beside it, and {', '.join(bare)} says nothing: give it a docstring whose first line says in a few words what it does")
    new = {**files, **({"agent.py": code} if code else {}), **({"window.py": window} if window else {}), "kit.toml": toml}  # it is a kit once its kit.toml stands, so that comes last: with nothing beside it each window told a fault
    if not {"agent.py", "window.py"} & {*new, *(path.rpartition("/")[2] for path in there)}: raise Refused("give it code: agent, window or both")
    for text in code, window: compile(text, name, "exec")  # a fault of form is told here, and not in each agent or window
    changed = {path: text for file, text in new.items() if there.get(path := f"{folder}/{file}") != text}
    for path, text in changed.items():
      for tries in range(4):  # another agent can change it at once, and the last one holds
        try: await call("write", path, text, ".", hashlib.sha256(old.encode()).hexdigest() if (old := there.get(path)) is not None else None); break
        except Refused:
          if tries == 3: raise
          there = await look(folder)
  if place == "session" or not stands and any(path[-9:] != "/kit.toml" for path in changed):
    await config(key, "default" if to else "yes", place="session")
    if why := await _refused(name): raise Refused(f"The kit {name} does not run, and it stands in this session alone, in {folder}: {why}")  # nobody else gets what does not run here
  if place in _PLACES: return await _moves(name, key, goal, place, not stands)
  if to: await asyncio.gather(*[kit(name) if one == me.name else ask(bool, f"{me.name} gives you the kit {name}: {about or 'its verbs are yours to call'}", one, first_programs=[f"await kit({name!r})", "answer(True)"]) for one in to])  # no model is asked for that
  if not (to or had): to_inbox("make_kit", f"/{name} is of this session alone. Once the person wants it for others who work in this folder: await make_kit({name!r}, place='project', about='What it gives'). For each session of his: place='mine'.")  # a program that made it seldom prints what it got
  return f"The kit {name} runs for {', '.join(to) or 'all of this session'}. Its text stands in {folder}, and make_kit({name!r}, on=False) takes it back."

def _with_imports(code):
  """A def that was given bears no import of the program around it, and in that program json and the like were bound already. So each module of Python that the code names and does not bind is imported in it."""
  try: tree = ast.parse(code)
  except SyntaxError: return code  # what is wrong is told where all of it is compiled
  every = [*ast.walk(tree)]
  bound = {one.id for one in every if isinstance(one, ast.Name) and not isinstance(one.ctx, ast.Load)} | {one.arg for one in every if isinstance(one, ast.arg)} | {(one.asname or one.name).split(".")[0] for one in every if isinstance(one, ast.alias)} | {one.name for one in every if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
  lacks = sorted({one.id for one in every if isinstance(one, ast.Name) and one.id in sys.stdlib_module_names} - bound)
  if not lacks: return code
  first = [one.end_lineno for n, one in enumerate(tree.body) if not n and ast.get_docstring(tree) is not None or isinstance(one, ast.ImportFrom) and one.module == "__future__"]
  rows, at = code.split("\n"), max(first, default=0)
  return "\n".join([*rows[:at], f"import {', '.join(lacks)}", *rows[at:]])

_FOR = "made for this session"
_OWN = "kit.toml", "agent.py", "window.py"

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

async def _agrees(said, act, final=""):
  """Whether a person lets it happen. What he presses says what it does. final says why nobody can undo it, and then no answer is chosen before he does."""
  return await ask(typing.Literal[act, "Not now"], f"{said.strip()}\n\n{final}".strip(), "@people", [{"final": final}] * bool(final)) == act

async def install(repository, kit="", version="", place="mine", seen=""):
  """Bring a kit from a repository, as owner/repo or any address of git, and turn it on. kit names one of several there, and version a branch, a tag or a commit. place="session" tries it here alone.
  A person is asked before the first kit of somebody comes. seen is the commit whose page he read before he said so himself."""
  if place not in ("mine", "session"): raise Refused(f"a kit of a repository is on in each session, place='mine', or in this one, place='session', and not in {place}")
  if not (seen and hearer(asking.get()).who[:1] == "@"):
    why = (await bash(shlex.join(["python3", "-B", settings["folder"] + "/store.py", "asks", repository, *[f"--kit={kit}"] * bool(kit)]), timeout=60)).strip()
    if why and not await _agrees(why, "Install it"): raise Refused(f"{repository} is not installed, since a person said no")
  *notes, last = (await _store("install", repository, kit and "--kit=" + kit, version and "--version=" + version, seen and "--seen=" + seen)).strip().split("\n")
  one = json.loads(last); name = one["name"]
  if place == "session": await config(f"kits.{name}.on", "no", place="mine")  # its own kit.toml can turn it on for all
  await config(f"kits.{name}.on", "yes", place=place)
  if why := await _refused(name): raise Refused(f"The kit {name} is there and does not run: {why}\n/upgrade {name} takes a repaired one, and /uninstall {name} takes it away.")
  return " ".join([f"{one['title']} is on{' in this session' * (place == 'session')}, at {one['sha']} of {one['date']}.", *[f"It adds {', '.join(one['does'])}."] * bool(one["does"]), *notes, f"/uninstall {name} takes it away."])

async def upgrade(name=""):
  """Take the newest commit of an installed kit, or of each, once a person has read what changes in it and said yes. What you changed in it stays on top."""
  new, _, said = (await _store("news", name)).partition("\n")
  if not new: return said.strip()
  if not await _agrees(said, "Take it"): return _says_no("Nothing was taken, and what runs here stays as it is")
  took = (await _store("upgrade", name, "--seen=" + new)).strip()
  if why := await _refused(name): raise Refused(f"{took}\nWhat is new does not run, so the text before it runs on: {why}")
  return f"{took}\nWhat is new runs from now on."

def _says_no(what):
  """A person who said no to his own command reads what stands, and an agent that the work ends here."""
  if hearer(asking.get()).who[:1] == "@": return f"{what}."
  raise Refused(f"{what}, since a person said no")

async def publish(name, license="MIT"):
  """Make a kit that this person keeps for all his sessions a public repository of his account at GitHub, furb-NAME, which /kits then shows to everyone. He reads what goes out and says yes first. What it lacks is made: a README, the license that he names, a test at each push.
  A key, a private path or a name of a person stops it, with its place. Repair that and call it again. A later call brings what changed since."""
  words = name, f"--license={license}"
  new, _, said = (await _store("looks", *words, program="publish")).partition("\n")
  if not new: return said.strip()
  if not await _agrees(said, "Publish it", "What was public once nobody takes back."): return _says_no(f"{name} stays here alone")
  done = (await _store("goes", *words, "--seen=" + new, program="publish")).strip()
  if why := await _refused(name): raise Refused(f"{done}\nIt does not run here any more: {why}")
  return done

async def uninstall(name):
  """Turn an installed kit off and take it away, with what its settings hold."""
  await _store("holds", name)
  await config(f"kits.{name}.on", "no")
  for key in re.findall(rf"(?m)^(kits\.{re.escape(name)}\.\S+) = .*  \((?!default\))", await config(f"kits.{name}")):  # a line for a kit that is gone is a fault of the file
    for place in "session", "mine": await config(key, "default", place=place)
  return f"The kit {(await _store('uninstall', name)).strip()}\nIts settings went with it."
