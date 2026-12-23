"""memory: the AGENTS.md, CLAUDE.md and their .local.md of each folder where you work and of those above come by themselves, and what changes in them. A write in a folder whose file you have not read is refused once."""
# What follows is in no text that you read at your start. await read("furb:kits/memory/agent.py", span()) shows it.
import hashlib as _hashlib, itertools as _itertools, os as _os, pathlib as _pathlib
_FILES = "AGENTS", "CLAUDE", "AGENTS.local", "CLAUDE.local"
_AT = re.compile(r"(?:^|(?<=[\s(]))@((?:~/|\.{0,2}/)?[\w-][\w./-]*[\w-])", re.M)
# seen: the newest text of each file. homes: the files of the folders below, so that a step there is known at once. brought: each file that another one imports, with the folder of that one.
# tops: each folder, with why its files outlive a compaction. up: it is above, or of the person. own: this agent works there. wrote: it changed something there. An empty word is a folder where it only looked.
_seen, _homes, _tops, _brought = vars(me).setdefault("rules", ({}, {}, {}, {}))
# A program that a command starts by its path. To run it is no work in its folder.
_RUNS = re.compile(r"(?<![^\s;&|(])([^\s;&|(]*\b(?:python[\d.]*|uv run|node|bun|deno run|ruby|perl|bash|zsh|sh)(?:\s+-\S+)*)\s+(?=[^\s;&|]*/)[^\s;&|-][^\s;&|]*")
_order, _last = _itertools.count(1), {}  # two looks can run at once, so each text has the number of the look that asked for it

def _find(paths, known=None, most=0, first=True): return call("files", paths, known or {}, most, ".", before_reply=first)  # each path counts from the folder of the session, wherever this agent works
def _named(tops): return [path for top in tops for name in _FILES if not _left_out(path := f"{top}/{name}.md")]
def _left_out(path):
  """Whether the settings say that this file speaks to somebody else."""
  return any(f"/{path}".endswith(f"/{one.removeprefix('./')}") for one in settings["without"])
def _top(path): return path.rpartition("/")[0]
def _folders(path, cwd="."):
  """Each folder above a path, and the path itself when it can be one."""
  path = _pathlib.PurePath(_os.path.normpath(_os.path.join(cwd, path)))
  return [f"{top}" for top in (*path.parents[::-1], *[path] * (not path.suffix))]

def _holds(path):
  """Whether the part that gave a file whole still stands."""
  return bool(_stood.get(path)) and any(t is _stood[path][0][0] for t in history + inbox)

def _copied(path, text):
  """Whether this is a file that the agent holds, in a copy of its folder that it made for a try, in the folder of its own for such things. Another project there is none."""
  own = re.search(rf"/sessions/[^/]+/{re.escape(me.name)}/tmp(/.*)", path)
  return bool(own) and any(own[1].endswith(f"/{one.removeprefix('./')}") and text.partition("\n")[0] == held.partition("\n")[0] and _holds(one) for one, held in _seen.items() if one != path)

def _unread(path):
  """Whether a file binds of which this agent read nothing: nobody looked yet, or its text waits for the next turn. A change of one that it read holds no write, since it often made that change itself."""
  stands = lambda turns: any(name.removeprefix("from ") == path for name, _ in turns)
  return path in _homes and (_top(path) not in _tops or path not in _last or stands(inbox)) and not stands(history)

def _ours_here():
  """The files of this project that this agent read, and those of the folders below that it knows of."""
  return [path for path in dict.fromkeys([*(path for path, text in _seen.items() if text), *_homes]) if not path.startswith(("~/.agents/", "~/.claude/"))]

def _files(top): return _named([top]) + [path for path, by in _brought.items() if by == top]

@on("ask", "message")
async def look(*words):
  """Tell what you lack, of all folders."""
  if str(words[1:2])[2:3] == "@": return
  me.looked, me.stood = loop().time(), me.cwd
  for top in [top for top, why in _tops.items() if why == "own"]: _tops[top] = ""
  _tops.update(dict.fromkeys(_folders(me.cwd), "own"))
  below = _below(False)
  await _tell([*_tops])
  await below

def _below(first):
  """Note the files of the folders below, so that a step there is known at once. A look into a folder of many repositories takes some tenths of a second, so only the first one holds a reply."""
  a = _find([f"{deep}{name}.md" for deep in ("*/", "*/*/", "*/*/*/") for name in _FILES], most=1, first=first)
  a.add_done_callback(lambda _: a.cancelled() or a.exception() or (_homes.clear(), _homes.update({path: True for path, _ in a.result() if not _left_out(path)})))
  return a

@on("forget")
async def _forgot(*_):
  """A folder where you only looked is let go, and comes again with your next step there. One where you wrote stays over one compaction."""
  for top, why in [*_tops.items()]:
    if why in ("up", "own"): continue
    _tops[top] = ""
    for path in _files(top): stays.pop(path, None)
    if not any(map(_holds, _files(top))):
      for path in _files(top): _last.pop(path, None)
      del _tops[top]
  await look_above()

@on("created", "kit", "back")
async def look_above(*_):
  """The folders above are looked for by their real names, and those below by a look that holds the first reply."""
  _tops.update({"~/.agents": "up", "~/.claude": "up", **dict.fromkeys(_folders(me.cwd), "own")})
  below = _below(True)
  await _tell([*_tops], up=12)
  await below

@on("call")
def follow(kind, *words):
  """A step brings the files of the folder where it works. What a kit does for itself is no work of yours."""
  if me.cwd != getattr(me, "stood", me.cwd) or kind == "reply" and loop().time() - getattr(me, "looked", 0) > 60: start(look)  # another folder is yours now, or others changed these files while you worked
  a = kind in ("read", "write", "bash") and next((a for a in reversed([*names.values(), *calls.values()]) if isinstance(a, Call) and a.what == (kind, words)), None)  # another kit may have put a call of its own in its place
  if not a or a.kit in kits or kind == "read" and re.match(r"\w+:", words[0]): return  # agent: and furb: are no folders
  new = _mentions(words[0], words[3]) if kind == "bash" else _folders(words[0], words[1 if kind == "read" else 2])
  unread = [path for path in _named(new) if _unread(path)]
  fresh = [top for top in new if top not in _tops]
  for top in new:
    if kind == "write" and _tops.get(top) not in ("up", "own"): _tops[top] = "wrote"
    _tops.setdefault(top, "")
  if kind == "write" and unread and a.id in calls and a.by and not a.by.who:  # it was decided with no knowledge of them. A call that is stopped in the step that made it never began
    del calls[a.id]
    send("stop", a.id)
    return _refuse(a, new, unread)
  for path in [path for top in new if _tops[top] for path in _files(top) if _holds(path)]: stand(path, _stood[path][-1][1])
  if fresh: return _tell(fresh)

async def _refuse(a, new, unread):
  await _tell(new)
  if a.done(): return
  if names := [path for path in unread if _unread(path)]:
    return finish(a, None, f"{a.what[1][0]} is not written: {', '.join(names)} says how to work there, and you had not read it. You read it now. See whether this fits it, then write again")
  b = a.space.run(call, "write", *a.what[1])  # what was noted there is gone, or stands already under another name
  b.kit = a.kit
  a.cancel = lambda msg=None: (b.cancel(msg), Call.cancel(a, msg))[1]
  b.add_done_callback(lambda _: a.done() or (a.cancel() if b.cancelled() else finish(a, None, f"{b.exception()}") if b.exception() else finish(a, b.result())))

def _mentions(command, cwd):
  """The folders with files of their own that a command names, by a path or as a package. All else that looks like a path is none of them."""
  tops, found, command = dict.fromkeys(map(_top, _homes)), {}, _RUNS.sub(r"\1", re.sub(r"['\"]", "", command))
  for name in re.findall(r"\s(?:-p|--package|--filter|--workspace)[ =]+([^\s;&|]+)", command): found |= dict.fromkeys(top for top in tops if _top(top) and top.rpartition("/")[2] == name)
  for begins, to, word in re.findall(r"([;&|(]\s*)?(?:(?<![^\s;&|(])(cd|-C)\s+)?([^\s;&|<>()=]+)", ";" + command):
    if not to and (begins or "/" not in word and word not in tops) or "://" in word: continue  # the first word is a program, also when it is a path or a folder has its name
    path = _os.path.normpath(_os.path.join(cwd, word))
    if to == "cd": cwd = path
    found |= dict.fromkeys(top for top in tops if f"/{top}/" in f"/{path}/")
  return [*found]

async def _tell(folders, up=0):
  """Read the files of these folders and what they import, and tell what is new in them."""
  mine = next(_order)
  there = dict(await _find([path + "*" for path in _named(folders + ["/".join([".."] * n) for n in range(up, 0, -1)])], most=1))  # a star minds the case
  above = [top for top in dict.fromkeys(map(_top, there)) if top not in folders]
  _tops.update(dict.fromkeys(above, "up"))
  places, by = _named(folders[:2] + above + folders[2:]), {}
  known = await _newest([path for path in places if path in there])
  for _ in range(4):  # so deep an import goes, as in Claude Code
    more = {path: by.get(at, _top(at)) for at in known for path in _imports(at, known[at]) if path not in known and not _left_out(path)}
    if not more: break
    more = {path: more.get(path, _top(path)) for path, _ in await _find([*more], most=1)}
    by |= more; known |= await _newest([*more])
  gone = [path for path, top in _brought.items() if top in {*folders, *above} and path not in known] + [path for path in _seen if _left_out(path) and _holds(path)]
  _brought.update(by)
  for path in [*places, *by, *gone]:
    if mine > _last.get(path, 0): _seen[path], _last[path] = known.get(path, ""), mine  # "" when it is not there
  for path in [*places, *by, *gone]:
    text = _seen[path]
    twin = any(other != path and text == _seen.get(other) and _holds(other) for other in _stood)
    if _holds(path) or text and not twin and not _copied(path, text) and _AT.sub("", text).strip(): stand(path, text)  # one text under two names is told once, and a file that only names others says nothing itself
    else: stays.pop(path, None)  # a copy that lost it reads it under the other name, so no compaction tells it again
    if not _tops.get(_brought.get(path) or _top(path), "up"): stays.pop(path, None)
  for path in gone: _brought.pop(path, None)

async def _newest(paths):
  """The text of each path as it is now."""
  known = {path: _seen[path] for path in paths if _seen.get(path)}
  return known | dict(await _find(paths, {path: _hashlib.sha256(text.encode()).hexdigest() for path, text in known.items()})) if paths else {}

def _imports(at, text):
  """The files that a text names as @path, but not in code, each by its path from the folder of the session."""
  return [name if name[0] in "~/" else (f"{_top(at)}/{name}" if at[0] in "~/" else _os.path.normpath(f"{_top(at)}/{name}")) for name in _AT.findall(re.sub(r"(?s)```.*?```|`[^`\n]*`", "", text))]
