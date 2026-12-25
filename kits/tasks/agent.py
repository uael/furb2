"""tasks: a short list of what people want, which outlives you."""

async def task(title: str, words="", proof="", result=""):
  """List what a person wants and this reply cannot end, by a title of 2 to 7 plain words, with his words. proof, a command that shows it done, ends it with result, what he can try now. A result alone asks him."""
  return await _task(title, words, proof, result)

async def goal(command: str, title=""):
  """Work until a command ends well, such as /goal cargo test: it runs each time you rest, and wakes you with what it wrote."""
  return await _goal(command, title)

# What follows is in no text that you read at your start. await read("furb://kits/tasks/agent.py", span()) shows it.
COMMANDS = {"task": "Put a task on the list", "goal": "Work until a command ends well. Each time the agent comes to rest the command runs, until it succeeds", "tasks": "See the tasks. What waits for you, what is open and what is done", **dict.fromkeys("end_task drop_task add_to_task rename_task move_wishes".split(), "")}
WORDS = {"task": dict.fromkeys(("title", "words", "proof", "result"), ""), "goal": {"command": "", "title": ""}, **{verb: {"id": "open task"} for verb in ("end_task", "drop_task", "add_to_task", "rename_task")}}
import difflib as _difflib, hashlib as _hashlib, json as _json, posixpath as _posix, tomllib as _tomllib
_own = vars(me).setdefault("tasks", {"mine": [], "told": [], "rests": None, "goals": {}, "text": "", "list": ""})  # mine: the ids that this agent took. told: the state of them for which it was woken. rests: the turn after which nothing was left to do
_HERE = ".furb/tasks.jsonl"  # where the list of a folder with no git stands, and of who wants it there
_GITS = [up + name for up in ("../" * n for n in range(7)) for name in (".git", ".git/HEAD")]
_ROUND = {"at": None, "ran": 0, "last": "", "rounds": 0, "said": "", "same": 0, "asks": ""}  # after which turn and when it ran last, its last line, how often it failed, what it said without its numbers, how often it said that, and what a person is asked

def _flat(text): return " ".join(str(text).split())
def _cut(text, most=60):
  text = _flat(text)
  return text if len(text) <= most else (text[:most].rpartition(" ")[0] or text[:most]).rstrip(" ,;:") + " …"
def _now(): return int(loop().time())

# The list is a file with one task in each line, so it outlives a session, and two agents who change two tasks do not meet. It is data, and nothing in it ever runs.

def _where(got):
  """The place of the list, out of what stands in the folder and above: in the folder of git, which all worktrees share, no commit holds and no clone brings. window.py finds it the same way."""
  if _HERE in got: return _HERE
  for path, text in got.items():  # the nearest first, as asked. One above the folder comes by its whole path
    if path[-4:] == "HEAD": return f"{path[:-5]}/furb/tasks.jsonl"
    if link := re.match(r"gitdir: (.+)", text):
      folder = link[1].strip().partition("/worktrees/")[0]
      return (folder if folder[0] == "/" else _posix.normpath(path[:-4] + folder)) + "/furb/tasks.jsonl"
  return _HERE

def _rows(text):
  """The tasks of a file. One that somebody broke by hand is never written over, since the next write would lose what is not read."""
  rows = []
  for n, line in enumerate(text.splitlines(), 1):
    if not line.strip(): continue
    try: rows.append(r := _json.loads(line)); r["id"], r["title"], r["words"]
    except (ValueError, KeyError, TypeError): raise Refused(f"line {n} of {_own['list']} is no task, so nothing is changed there: {line[:200]}")
  return rows

def _files(paths, most, before_reply): return call("files", paths, {}, most, ".", made=lambda got: dict(got), before_reply=before_reply)
async def _load(before_reply=False):
  if _own["list"] in ("", _HERE): _own["list"] = _where(await _files([*_GITS, _HERE], 300, before_reply))
  _own["text"] = "".join((await _files([_own["list"]], 0, before_reply)).values())
  return _rows(_own["text"])

async def _change(how):
  """Change the list. When somebody else changed it meanwhile, the change is made again on his."""
  while True:
    rows = await _load()
    old, got = _own["text"], how(rows)
    new = "".join(_json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    if new == old: return got
    try: await call("write", _own["list"], new, ".", _hashlib.sha256(old.encode()).hexdigest() if old else None)
    except Refused:
      await _load()
      if _own["text"] == old: raise
      continue
    _own["text"] = new
    return got

def _open(r): return not r.get("ended")
def _asks(r): return _open(r) and bool(r.get("result"))
def _named(rows, name):
  """The task that this names, by its id or its title. Of two with one title it is the open one, else the newest."""
  name = _flat(name)
  those = [r for r in rows if name == r["id"] or name.casefold() == r["title"].casefold()]
  if those: return next((r for r in those if _open(r)), those[-1])
  near = _difflib.get_close_matches(name, [r["title"] for r in rows if _open(r)], 3, 0.5)
  raise Refused(f"no task is called {name!r}. " + (f"Near it: {', '.join(near)}" if near else "print(await tasks()) shows all"))

def _person():
  """Who gave the command that runs now, or nobody when an agent calls."""
  who = getattr(asking.get(), "who", "")
  return who if who[:1] == "@" and who != "@furb" else ""

def _put(rows, title, words="", **more):
  """The task of this title, made when none has it. Words said of it later open it again."""
  r = next((r for r in reversed(rows) if title.casefold() in (r["title"].casefold(), r["id"])), None)
  if not r:
    r = {"id": f"t{1 + max((int(re.sub(r'\D', '', r['id']) or 0) for r in rows), default=0)}", "title": title, "words": [], "at": _now(), "agent": me.name, "rounds": 1}
    rows.append(r)
  new = words.strip() if words.strip() not in r["words"] else ""
  if "rounds" in r:  # for the numbers of the kit learn: the rounds until he takes a thing, and how often he came back to it with more words. What he adds at once belongs to the first time
    r["rounds"] += r.get("state") == "done" or bool(r.get("result")) and not r.get("ended")
    if new and _now() - r["at"] > 600: r["again"] = r.get("again", 0) + 1
  if new: r["words"].append(new)
  for key in ("goal",) * bool(r.get("ended")) + ("ended", "state", "result", "proof", "saw", "by", "why"): r.pop(key, None)
  r.update(changed=_now(), agent=r["agent"] if _person() else me.name, **more)
  return r

def _takes(r):
  """What an agent took itself it goes on with. What a person put there waits for a word."""
  if r["id"] not in _own["mine"] and not _person(): _own["mine"].append(r["id"])

def _ends(r, state, **more):
  r.update(ended=_now(), state=state, changed=_now(), by=_person() or me.name, **{k: v for k, v in more.items() if v})
  if state == "done" and not _person(): r["agent"] = me.name
  return r

async def _task(title, words, proof, result):
  title, who = _flat(title).rstrip("."), _person()
  if not title: raise Refused("a task needs a title")
  if len(title) > 60:
    if not who: raise Refused("a title is 2 to 7 plain words that a person reads at a glance. Give his own as words=")
    title, words = _cut(title), words or title
  if not proof and not result:
    r = await _change(lambda rows: _put(rows, title, words))
    _takes(r)
    return f"Open: {r['title']}"
  _named(await _load(), title)  # what is not on the list has no end
  if proof:
    try: saw = _last(await _proof(proof, me.cwd))
    except Refused as why: raise Refused(f"{title} stays open, since its proof does not end well: {why}")
    r = await _change(lambda rows: _ends(_named(rows, title), "done", result=_flat(result), proof=proof, saw=saw))
  else:
    def put(rows):
      r = _named(rows, title)
      r.update(result=_flat(result), changed=_now(), agent=me.name)
      for key in ("ended", "state", "by"): r.pop(key, None)
      return r
    r = await _change(put)
  return f"Done: {r['title']}" if r.get("ended") else f"{r['title']}: people see your result on the list and say whether it is done. Do not wait for it"

async def _proof(command, cwd):
  """What a command writes that ends well. Its exit code is the verdict, also where bash() raises nothing, as for a search that finds nothing."""
  def made(got):
    if got[0] in (0, 141): return got[1]
    why = Refused(f"exit {got[0]}: {command[:200]}\n{shorten(got[1], 8000)}")
    why.code = got[0]
    raise why
  return await call("bash", command, "", 600, cwd, made=made)

async def end_task(id: str) -> str:
  """A person says that a task is done."""
  if not _person(): raise Refused("only a person ends a task by his word. task(title, proof=, result=) ends it by a command")
  r = await _change(lambda rows: _ends(_named(rows, id), "done"))
  return f"Done: {r['title']}"

async def drop_task(id: str, why="") -> str:
  """Take a task back that a person wants no more, by its title or id."""
  r = await _change(lambda rows: _ends(_named(rows, id), "dropped", why=_flat(why)))
  return f"Dropped: {r['title']}"

async def add_to_task(id: str, words: str) -> str:
  """Add what a person says of a task, which opens it again when it is over."""
  r = await _change(lambda rows: _put(rows, _named(rows, id)["id"], words))
  _takes(r)
  return f"Open: {r['title']}"

async def rename_task(id: str, title: str) -> str:
  """Give a task a title of 2 to 7 plain words."""
  title = _flat(title).rstrip(".")
  if not 0 < len(title) <= 60: raise Refused("a title has 1 to 60 letters")
  def put(rows): r = _named(rows, id); r.update(title=title, changed=_now())
  await _change(put)
  return title

async def tasks(every=False) -> str:
  """The open tasks with the words of people, or with every=True also those that are over."""
  those = [r for r in await _load() if every or _open(r)]
  def said(r):
    how = "waits for the word of a person" if _asks(r) else "open" if _open(r) else r["state"]
    return "\n".join([f"- {r['title']} [{r['id']}, {how}, {r['agent']}]", *(f"  > {_flat(one)}" for one in r["words"]), *(f"  {_flat(one)}" for one in [*r.get("notes", []), r.get("result", ""), r.get("why", "")] if one)])
  return "\n".join(map(said, those)) or "No task is open."

# A goal is a task whose command furb runs each time its agent comes to rest. The command stands with the agent alone, so one that a stranger wrote into the list never runs.

async def _goal(command, title):
  command = command.strip()
  try: await _proof(command, me.cwd)
  except Refused as x:
    why = str(x)
    if getattr(x, "code", 1) in (126, 127): raise Refused(f"it cannot run, so nothing would ever reach it: {why}")
  else: raise Refused(f"`{command}` ends well already, so it shows nothing. Name one that fails while the work is not done")
  who = _person()
  r = await _change(lambda rows: _put(rows, _cut(title or command), title if len(title) > 60 else "", goal=command))
  if r["id"] not in _own["mine"]: _own["mine"].append(r["id"])
  _own["goals"][r["id"]] = {**_ROUND, "command": command, "cwd": me.cwd, "at": getattr(me, "turned", None) if who else None, "ran": loop().time(), "last": _last(why)}
  _shows()
  if who: _goes(command, f"{who} gave you a goal. Now it fails:\n{shorten(why, 3000)}")
  return f"Goal: {command}"

def _last(why): return ([row.strip()[:200] for row in str(why).splitlines() if row.strip()] or [""])[-1]

def _shows():
  """How far each goal is, as one open call that each window reads: its rounds, how long before this call the last one ran, and what it wrote last. It is no question and belongs to no ask, so none waits for it."""
  now = {id: [one["rounds"], one["ran"], one["last"]] for id, one in _own["goals"].items()}
  old = getattr(me, "goal_told", None)
  if old not in calls.values(): old = None
  if now == (old.of if old else {}): return
  if old: old.cancel()
  if not now: return
  me.goal_told = call("ask", "@people", "None", f"{me.name} works on a goal", [{"state": "goal", "goes": True, "goals": {id: [rounds, round(loop().time() - ran), last] for id, (rounds, ran, last) in now.items()}}])
  me.goal_told.by, me.goal_told.of = None, now

def _goes(command, text):
  to_inbox("tasks", f"{text}\nGo on with it, and end your reply to have `{command}` run again. Change neither that command nor what it tests to reach it. What only a person can decide: await ask(str, question, '@people').")
  asks["room"].unread = True

def _rested(room): return not (room.unread or len(asks) > 1 or any(x.by and not x.by.who for x in [*running.values(), *calls.values()]) or any(a.before_reply for a in calls.values()))  # what a command of a person runs is his, and keeps no agent from its rest

async def _goals(room, rows):
  """Run the command of each goal once after each turn of the agent. When five rounds change nothing of what it says, a person is asked, since each round is paid."""
  open_ = {r["id"]: r for r in rows if _open(r) and r.get("goal")}
  for id, one in [*_own["goals"].items()]:
    if id not in open_: del _own["goals"][id]; continue  # it was dropped, or a person said that it is done
    command, turned = one["command"], getattr(me, "turned", None)
    if one["at"] == turned or one["asks"] in calls: continue
    one["at"] = turned
    try: saw = _last(await _proof(command, one["cwd"]))
    except Refused as x: why = shorten(str(x), 3000)
    else:
      await _change(lambda rows: _ends(_named(rows, id), "done", result=f"`{command}` ends well now", proof=command, saw=saw))
      _own["goals"].pop(id, None)
      to_inbox("tasks", f"The goal is reached: `{command}` ends well")
      continue
    if not _rested(room): break  # somebody spoke meanwhile, so it runs again at the next rest
    said = re.sub(r"[\d.]+", "", why)
    one.update(rounds=one["rounds"] + 1, same=one["same"] + 1 if said == one["said"] else 1, said=said, ran=loop().time(), last=_last(why))
    _shows()
    if one["same"] > 4:
      a = ask('typing.Literal["go on"] | str', f"The goal is not reached. After {one['rounds']} rounds, and five with no change, `{command}` ends so:\n{shorten(why, 1500)}\nWhat now?", "@people")
      one.update(asks=a.id, same=0)
      try: why = f"{why}\nPeople were asked, and say: {await a}"
      except Refused: return
    _goes(command, f"The goal is not reached, in round {one['rounds']}:\n{why}")
  _shows()

@on("stop")
def _halts(*_):
  """Who stops the work wants no next round: the goal waits for a word."""
  for one in _own["goals"].values(): one["at"] = getattr(me, "turned", None)

# What is open is told once at a start and after a compaction. An agent that rests with a task of its own is woken once for each state of them.

def _given(): return getattr(me, "given", {})

async def _tells():
  if _given().get("bare"): return
  try: rows = await _load(True)
  except Refused as why: return to_inbox("tasks", str(why))
  rows = [r for r in rows if _open(r) and not _asks(r)]
  mine = [r for r in rows if r["id"] in _own["mine"]]
  others = [] if "by" in _given() else sorted((r for r in rows if r not in mine), key=lambda r: -r["changed"])
  if not mine + others or in_history("tasks"): return
  to_inbox("tasks", "\n".join([*[f"You work on: {'; '.join(r['title'] for r in mine)}."] * bool(mine), *[f"Open from before, each waits for a word of people: {'; '.join(r['title'] for r in others[:12])}{f'; and {len(others) - 12} more' * (len(others) > 12)}."] * bool(others), "print(await tasks()) gives their words. await drop_task(title) takes back what they want no more."]))

@on("created")
async def _created(*_):
  """A copy has taken nothing yet: what its source works on stays with it."""
  _own.update(mine=[], told=[], rests=None, goals={}, looks=False)
  await _tells()
@on("kit")
async def _came(name, *_):
  if name == __name__: await _tells()
@on("forget")
async def _after(*_): await _tells()

@on("done", "stop", "tick")
async def _rests(id="", *_):
  kind, words = getattr(names.get(id), "what", None) or ("", ())
  if not _own["mine"] and not _own["goals"] and not (kind == "write" and words[0] == _own["list"]): return  # another kit waits here too, and each would see the other as ready for all 200 rounds
  for _ in range(200):
    if not loop().ready: break
    await asyncio.sleep(0)  # the programs of this step go first
  if not _own["mine"] and not _own["goals"]: return
  room = asks["room"]
  if not _rested(room) or _own.get("looks"): return
  goes = any(one["at"] != getattr(me, "turned", None) and one["asks"] not in calls for one in _own["goals"].values())
  if not goes and _own["rests"] == getattr(me, "turned", None): return  # nothing came since
  _own["looks"] = True
  try: rows = await _load()
  except Refused: return  # a broken file is told where somebody changes it
  finally: _own["looks"] = False
  if not _rested(room): return
  _own["mine"] = [r["id"] for r in rows if r["id"] in _own["mine"] and _open(r) and not _asks(r)]  # a person can have ended one meanwhile
  state = [[r["id"], len(r["words"])] for r in rows if r["id"] in _own["mine"] and r["id"] not in _own["goals"]]
  if state and state != _own["told"]:
    _own["told"] = state
    to_inbox("tasks", f"You rest, and these are open: {'; '.join(r['title'] for r in rows if [r['id'], len(r['words'])] in state)}. Go on with them, or say() what keeps you from it. When you just said that, rest: this comes once.")
    room.unread = True
    return
  _own["rests"] = getattr(me, "turned", None)
  await _goals(room, rows)

# The older list of the kit wishes comes over once, by one command. It stays as it was, so nothing can be lost.

async def move_wishes(path="") -> str:
  """Take over each open wish of the older list, with all of its texts. It tells which ones need a title."""
  path = path or (kits["wishes"]._path() if "wishes" in kits else ".furb/wishes/list.toml")
  got = await _files([path], 0, False)
  if path not in got: raise Refused(f"no wish list stands at {path}")
  olds = [r for r in _tomllib.loads(got[path]).get("wish", [])]
  wants = [r for r in olds if r.get("state", "open") == "open"]
  def texts(r):
    """His words apart from what else the row says, each value of it in words, so none is left behind."""
    said = [r["words"], *r.get("also", [])]
    steps, reached = r.get("steps", []), r.get("reached", 0)
    notes = [f"{'Done' if n < reached else 'To do'}: {step}" for n, step in enumerate(steps)]
    told = {"id", "state", "words", "also", "steps", "reached", "title", "at", "agent", "changed", "paced", "rounds", "again"}
    return said, notes + [f"{key}: {value if isinstance(value, (str, int, float)) else _json.dumps(value, ensure_ascii=False)}" for key, value in r.items() if key not in told and value not in ("", [], None)]
  bare = []
  def put(rows):
    bare.clear()
    had = {r.get("from") for r in rows}
    for old in wants:
      if old["id"] in had: continue
      said, notes = texts(old)
      title, n = _cut(old.get("title") or old["words"]), 1
      while any(title.casefold() == r["title"].casefold() for r in rows): n += 1; title = f"{_cut(old.get('title') or old['words'], 56)} {n}"
      r = _put(rows, title)
      r.update(words=said, notes=notes, at=int(old.get("at") or _now()), changed=int(old.get("changed") or old.get("at") or _now()), agent=old.get("agent") or me.name, **{"from": old["id"]}, **{k: old[k] for k in ("rounds", "again") if k in old})
      if "rounds" not in old: del r["rounds"]
      if not old.get("title"): bare.append(r)
  await _change(put)
  now = {r["from"]: r for r in await _load() if r.get("from")}
  lost = [old["id"] for old in wants if old["id"] not in now or any(one not in now[old["id"]]["words"] + now[old["id"]].get("notes", []) for those in texts(old) for one in those)]
  if lost: raise Refused(f"these did not come over whole, and the older list still holds them: {', '.join(lost)}")
  rules = [r["words"] for r in olds if r.get("state") == "rule"]
  return "\n".join([f"{len(wants)} open wishes are tasks, with each of their texts. {path} stands as it was.",
    *["These have no title yet. Read their words by print(await tasks()), and give each 2 to 7 plain words by rename_task(id, title): " + ", ".join(r["id"] for r in bare)] * bool(bare),
    *["These hold always, and a list of tasks has no place for them. Put them into the AGENTS.md of the project, or its AGENTS.local.md where strangers read the first:\n" + "\n".join(f"- {_flat(one)}" for one in rules)] * bool(rules)])
