"""skills: texts for the tasks that need them. One that is on stays, also after a compaction, as its file is by then. Metadata can name code, as furb: code.py."""

async def skill(name, on=True):
  """Turn a skill of the list on: you read it and its code runs. on=False once your work needs it no more, since each reply reads it again. A message that names one, as $review, turns it on before you answer."""
  return await _turn_on(name) if on else _let_go(name)

async def skills(find=""):
  """Which skills are on, with their size, or all that is said of each one that find matches."""
  return await _told(find)

# What follows is in no text that you read at your start. await read("furb://kits/skills/agent.py", span()) shows it.
COMMANDS = {"skills": "List or search the skills. Which are on, or all that is said of those that a word finds", "skill": ""}
WORDS = {"skills": {"find": "skill"}, "skill": {"name": "skill"}}
import hashlib as _hashlib, json as _json, os as _os, shlex as _shlex
from fnmatch import fnmatchcase as _fnmatch
MOST = 10500  # characters of the list, which is about 2,600 tokens
HEAD = 1500  # so much of each file holds what is said of it
FAR = "furb://kits/*", "$FURB_HOME/kits/*", "~/.codex", "~/.claude", "~/.agents", "*/.codex", "*/.claude", "*/.agents"  # the farthest place first, since the last one that holds a name wins
UP = range(12, 0, -1)
NEAR = [f"{'../' * n}{place}" for n in UP for place in (".codex", ".claude", ".agents")] + [".furb/kits/*", ".codex", ".claude", ".agents"]
# A command of Claude Code or a prompt of Codex is one file, whose name is its own. A skill of that name goes before it.
ALONE = ["~/.codex/prompts/*.md", "~/.claude/commands/*.md", *(f"{'../' * n}.claude/commands/*.md" for n in (*UP, 0))]
HOMES = "~/.agents/", "~/.claude/", "~/.codex/"
TOPS = [f"{'../' * n}.git{head}" for n in (*UP, 0) for head in ("", "/HEAD")]  # a worktree has a file there

NEEDS = "~/.claude/plugins/installed_plugins.json", "~/.codex/config.toml", "$TMPDIR/../../.furb/kits/*/skills/*/SKILL.md"  # with none of these the machine has nothing to tell of plugins or of a kit of this session

def _files(paths, known=None, most=0): return _holds(call("files", paths, known or {}, most, ".", before_reply=True))
def _holds(a):
  """A look holds the next reply. Once this agent has its list that ends after two seconds: on a busy disk a person waited minutes for a word, and what the look finds is told with the turn after. A copy that begins before its source read the list has none. While a skill that a message names is on its way every look holds to its end, since who names one wants an answer that knows it."""
  if hasattr(me, "skills") and (in_history("skills") or not me.skills or me.given.get("bare")):
    late = loop().call_later(2, lambda: any(name in me.skills and name not in _on() for name in getattr(me, "named", ())) or (setattr(a, "before_reply", False), _offer()))
    a.add_done_callback(lambda _: late.cancel())
  return a
def _ours(paths):
  """Those of the repository of this folder, and none of the folders above it. All that is not found by going up has its place by itself."""
  tops = [path.partition(".git")[0] for path in paths if re.search(r"(^|/)\.git(/HEAD)?$", path)]
  top = "-" if "" in tops else max(tops, key=len, default="-")
  return [path for path in paths if re.search(r"/(SKILL|(commands|prompts)/[^/]+)\.md$", path) and (path[0] not in "~/" or path.startswith((top, *HOMES)))]
def _called(path):
  """The name of a skill by its path."""
  *_, folder, file = path.split("/")
  return folder if file == "SKILL.md" else file[:-3]
def _ours_here():
  """The files of the skills of this project."""
  return [path for name, (_, path, _) in getattr(me, "skills", {}).items() if ":" not in name and not path.startswith((*HOMES, "furb://", "$"))]
def _on(): return [name[6:] for name in stays if name[:6] == "skill "]
def _size(name): return len(_stood[f"skill {name}"][-1][1]) / 3.1  # as the kit of compaction counts prose
def _sizes(): return f"On: {', '.join(f'{name} {_size(name):,.0f} tokens' for name in sorted(_on(), key=_size, reverse=True))}." if _on() else "None is on."

def _torn(text, whole=True):
  """What is wrong in the head of a skill, or "". What is only the beginning of a file may lack its end."""
  if text[:3] != "---": return ""
  head, end, _ = text[3:].partition("\n---")
  row = next((f"line {n} is no `name: value`: {row[:60]}" for n, row in enumerate(head.split("\n")[1:], 2) if row.strip() and not re.match(r"[\s#\-\]}]|[\w-]+:(\s|$)", row)), "") if end or whole else ""
  return ", and ".join(filter(None, [row, "no line --- ends it" * (whole and not end)]))

async def _turn_on(name):
  found = await listed()
  if name not in found: raise Refused(f"no skill {name}" + "".join(f". {one} is one" for one in difflib.get_close_matches(name, found, 1)))
  (_, text), *code = await _files(found[name][1:])
  waits = await _waits(code)
  stand(f"skill {name}", text)
  for path, text in code:
    if path in waits: to_inbox(f"code of {name}", f"Its text holds, and its code does not run: {waits[path]}")
    else: teach(path, text)
  if (lacks := found[name][2])[-1] != "/" and not code: to_inbox(f"code of {name}", f"Its text holds, but {lacks} is not there, so none of its code runs. Once it stands, skill({name!r}) runs it")
  _shows()
  torn = _torn(text)
  wrong = [f"the head of {found[name][1]} is broken: {torn}"] * bool(torn) + [f"its code does not run: {lacks} is not there"] * (lacks[-1] != "/" and not code) + [f"its code {path} does not run: {why}" for path, why in waits.items()]
  return f"{name} is on{', but ' * bool(wrong)}{', and '.join(wrong)}. {_sizes()}"

def _his(path):
  """Whether the person put this code there himself: it stands in his home, or came with furb, a kit or a plugin. All else came with a project, which anybody can have written."""
  return path.startswith((*HOMES, "furb://", "$FURB_HOME/", *(top + "/" for top in getattr(me, "plugs", ()))))

async def _waits(codes):
  """Why the code of a project may not run, by its path. The very text that is about to run is what a person says yes to, so give it no other one after this. A furb that cannot ask him runs none."""
  asked = {path: text for path, text in codes if not _his(path)}
  if not asked: return {}
  try: got = await call("trusts", {f"the code {path}": text for path, text in asked.items()}, before_reply=True)
  except Refused as why: got = dict.fromkeys((f"the code {path}" for path in asked), f"nobody can be asked for it here, since {why}")
  return {path: why for path in asked if (why := got[f"the code {path}"])}

async def _early(paths): await _waits(await _files(paths))

async def _anew(changed=False):
  """The code of the skills that are on, by what the person allows now, and with changed also by their files of now."""
  wants = lambda: [me.skills[name][2] for name in _on() if name in getattr(me, "skills", {}) and me.skills[name][2][-1] != "/"]
  codes = await _files([*{*wants(), *(k for k in kits if "/" in k)}])
  waits = await _waits(codes)
  for path, text in codes:
    if path in waits: path in kits and (_off(path), to_inbox(f"code of {path}", f"It runs no more: {waits[path]}"))
    elif changed and path in kits or path not in kits and path in wants(): _change(path, text)

def _shows():
  """Which skills are on, each with its tokens, as one open call that each window reads for its list. It is no question, and it belongs to no ask, so none waits for it."""
  on, old = {name: round(_size(name)) for name in _on()}, getattr(me, "skills_on", None)
  open_ = old in calls.values()
  if on == (old.what[1][3][0]["on"] if open_ else {}): return
  if open_: old.cancel()
  me.skills_on = call("ask", "@people", "None", f"{me.name} has skills on", [{"state": "skills", "goes": True, "on": on}]) if on else None
  if on: me.skills_on.by = None

async def _told(find):
  found, on = await listed(), _on()
  if not find: return f"{_sizes()} {len(found) - len(on)}{' more' * bool(on)} are off. /skills and a word, such as /skills test, shows what each of these is for, and /skill and its name turns one on"
  return "\n\n".join(f"**{name}**{' (on)' * (name in on)}: {about}  \n`{path}`" for name, (about, path, _) in found.items() if re.search(find, f"{name}: {about}", re.I)) or f"no skill matches {find}"

def _let_go(name):
  """A change of the past would make a provider read all of it again, so the text waits there for the next compaction."""
  if name not in _on(): raise Refused(f"{name} is not on. {_sizes()}")
  size = _size(name)
  del stays[f"skill {name}"]
  _shows()
  if (code := getattr(me, "skills", {}).get(name, ("", "", ""))[2]) in kits: _off(code)
  return f"{name} is off, so nothing of it binds any more. The {size:,.0f} tokens of its text go at the next compaction. {_sizes()}"

async def _told_by(program):
  """What the machine says that no file may tell a log: the plugins of Claude Code that are on, whose settings can hold a key, and the repository, whose address can."""
  runs = next((one for one in calls.values() if one.what[0] == "bash" and one.what[1][:4] == (program, "", 20, me.cwd)), None)  # a kit that goes on at the start begins a second look
  try: return dict(_json.loads(await (runs or call("bash", program, "", 20, me.cwd, before_reply=True, made=lambda got: got[1]))))
  except (Refused, ValueError, TypeError): return {}
async def _machine():
  """It takes a Python and two git, 3 s on a busy machine, and each first reply waits for it: so it runs only where something needs it."""
  if not hasattr(me, "about"): me.about = await _told_by(f"python3 -B {_shlex.quote(settings['folder'] + '/about.py')}")
  return me.about

@on("kit")
async def _given(name="", *_):
  """A landing gives an agent all its kits again, one after the other, so what the others bring is looked for once, a second after the last of them: sixteen looks for sixteen kits kept a disk busy for ten minutes."""
  if name == "skills" or not hasattr(me, "skills"): return await listed()
  me.kits_given = mine = getattr(me, "kits_given", 0) + 1
  loop().call_later(1, lambda: mine == me.kits_given and start(listed))

@on("created", "forget", "back")
async def listed(*event):
  """Say what each skill is for, when that changed, and give each as (what is said of it, its path, that of its code). The last place that holds a name wins, and what is on is read again."""
  kit_on = config("kits")
  kit_on.before_reply = True
  _holds(kit_on)
  me.glances = mine = getattr(me, "glances", 0) + 1
  me.listed = me.cwd
  here = lambda path: path if path[0] in "/~$" or path[:7] == "furb://" else _os.path.normpath(f"{me.cwd}/{path}")
  there = call("files", ALONE + [f"{top}/skills/*/SKILL.md" for top in (*FAR, *NEAR)] + TOPS, {}, 1, me.cwd, before_reply=True)
  _holds(there)
  machine = await _machine() if hasattr(me, "about") or await _files(NEEDS, most=1) else {}  # held here, since a reload takes it from me while this look waits
  tops = {top: name for name, top in machine.get("plugins", {}).items()}
  me.plugs = [*tops]
  made = f"{machine['session']}/.furb/kits/" if machine.get("session") else ""  # the kits of this session alone, which no pattern of furb:// reaches
  more = [path for path, _ in await _files([f"{top}/{one}.md" for one in ("commands/*", "skills/*/SKILL") for top in tops] + [f"{made}*/skills/*/SKILL.md"] * bool(made), most=1)] if tops or made else []
  paths = {f"{tops[re.sub(r'/(skills/[^/]+|commands)/[^/]+$', '', path)]}:{_called(path)}": path for path in more if not made or not path.startswith(made)} | {_called(path): here(path) for path in _ours([path for path, _ in await there])} | {_called(path): path for path in more if made and path.startswith(made)}
  found, ranks, those = {}, {}, {path: name for name, path in paths.items()}
  order, had = [*those], getattr(me, "heads", {})
  is_on = await kit_on
  known = {path: _hashlib.sha256(had[path].encode()).hexdigest() for path in order if path in had}
  now = dict(await _files(order, known, HEAD))
  me.heads = heads = {path: now.get(path, had.get(path)) for path in order if path in now or path in known}  # what did not change is left out of the answer
  if not machine and any("github:" in (text or "") for text in heads.values()): machine = await _machine()
  for path, text in heads.items():
    front = defaultdict(str)  # a value goes on over the lines that stand deeper than its name
    for _, key, value in re.findall(r"(?m)^( *)([\w-]+):[ \t]*(?:[>|]\S*|(?=\S))(.*(?:\n\1[ \t]+.*|\n(?=\n))*)", text.split("\n---")[0] if text[:3] == "---" else ""): front[key] = re.sub(r"""^(["'])(.*)\1$""", r"\2", " ".join(value.split()))
    kit, name = path.split("/")[-4:][0], those[path]
    if any(_fnmatch(name, one) for one in settings.get("without", ())): continue
    if f"kits.{kit}.on = false" in is_on: continue
    about = front["description"] or next((row.strip() for row in re.sub(r"(?s)^---.*?\n---", "", text).split("\n") if row.strip() and row[0] != "#"), "")  # a command may say nothing of itself
    if torn := _torn(text, len(text) < HEAD): about = f"(its head is broken: {torn}) {front['description']}".strip()
    found[name] = about, path, path.rpartition("/")[0] + "/" + front["furb"]
    own = any(f"{machine.get('here', '')}/".startswith(one.rstrip("/") + "/") for one in front["github"].split())
    ranks[name] = 0 if own else 4 if ":" in name else 3 if "/kits/" in path and path[:7] != "furb://" and not (made and path.startswith(made)) else 2 if path.startswith(HOMES) else 1  # what comes with furb is cut as late as those of this project
  if mine < me.glances: return found  # a look that began later knows more
  me.skills = found
  if not me.given.get("bare"): stand("skills", _list(found, ranks))  # one that answers from what it is sent alone gets a skill by its name
  for name in _on():
    if name not in found: _let_go(name), to_inbox(f"skill {name}", "It was on and its file is gone, so nothing of it binds any more")
  for k in [*kits]: "/" not in k or k in str(found) or _off(k)  # the code of a skill goes with it
  await _renew()
  if "by" not in me.given and (new := [code for _, _, code in found.values() if code[-1] != "/" and not _his(code) and code not in getattr(me, "early", ())]):
    me.early = [*getattr(me, "early", ()), *new]
    start(_early, new)  # so a person is asked once for all that came with this project, and not in the middle of the work
  return found

def _list(found, ranks):
  """Each skill with when to use it, those of this repository first. Past the bound what is said of the farthest ones is cut, the longest first, and each name stands."""
  most, names = dict.fromkeys(range(5), HEAD), sorted(found, key=ranks.get)
  def text():
    rows, bare = [], defaultdict(list)
    for name in names:
      about, room = found[name][0], most[ranks[name]]
      if room: rows.append(f"{name}{' (for this repository)' * (not ranks[name])}{' (runs code)' * (found[name][2][-1] != '/')}: {about if len(about) <= room else about[:room].rstrip() + '…'}")
      else: bare[name.rpartition(":")[0]].append(name.rpartition(":")[2])
    return "\n".join(rows + [f"{top + ': ' * bool(top)}{', '.join(those)}" for top, those in bare.items()])
  for rank in 4, 3, 2, 1, 0:
    for most[rank] in HEAD, 400, 240, 160, 110, 70, 40, 0:
      if len(text()) <= MOST: break
    else: continue
    break
  short = "\nThis list was cut to stay short. print(await skills(\"a word\")) tells all that is said of the skills that it matches." * any(len(found[name][0]) > most[ranks[name]] for name in names)
  return shorten(text(), MOST) + short

async def _renew():
  """What changed in the file of a skill that is on, whoever changed it."""
  on = {me.skills[name][1]: f"skill {name}" for name in _on() if name in me.skills}
  if not on: return _shows()
  for path, text in await _files([*on], {path: _hashlib.sha256(_stood[name][-1][1].encode()).hexdigest() for path, name in on.items()}):
    if on[path] in stays: stand(on[path], text)
  _shows()

@on("message", "ask")
async def named(*words):
  """What a person names comes by itself. An agent that quotes him to another one means no skill: it gives those of the work by first_programs or by their names."""
  who = words[0] if len(words) == 4 else words[-1]  # of an ask it stands last
  me.named = [*getattr(me, "named", ()), *(re.findall if str(who)[:1] == "@" else lambda *_: ())(r"(?:\$|(?<!\S)/)([\w-]+(?::[\w-]+)?)(?![\w/-])", "\n".join(map(str, words)))]  # the slash of a path has a sign before or behind
  if hasattr(me, "skills"): await _renew()
  await _bring()

@on("set")
async def _switched(key, *_):
  """A kit that goes on or off brings or takes its skills, and the code of a project goes by the yes of the person. Of all else only the names that nobody shall read change the list."""
  if key == "trust": await _anew()
  elif key.endswith((".on", "kits.skills.without")): await listed()

@on("back")
async def _bring(*_):
  """Going back takes the looks that were under way, so what a message named is looked for again."""
  for name in [*getattr(me, "named", ())]:
    if name not in _on() and name in await listed(): await skill(name)
    if name in me.named: me.named.remove(name)

@on("call")
async def anew(kind, *_):
  if kind == "reload":
    vars(me).pop("about", None)
    await _anew(True)
    await listed()
  elif me.cwd != getattr(me, "listed", me.cwd): await listed()  # another folder has others

@on("compact")
def _asks():
  """What the kit of compaction asks beside what stays: the past is whole, so you know what the work ahead needs."""
  if _on(): return "skills_off", list[str], f"skills_off: those of your skills that the work ahead does not need. {_sizes()} The others stay whole", lambda names: [_let_go(name) for name in names if name in _on()]
