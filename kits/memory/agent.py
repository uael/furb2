"""memory: AGENTS.md, CLAUDE.md and their .local.md of this folder and those above come by themselves, with their changes. Of a folder below, a look names them and your first change brings the nearest: a write before is refused once."""
# What follows is in no text that you read at your start. await read("furb://kits/memory/agent.py", span()) shows it.
import hashlib as _hashlib, itertools as _itertools, os as _os, pathlib as _pathlib
_FILES = "AGENTS", "CLAUDE", "AGENTS.local", "CLAUDE.local"
_AT = re.compile(r"(?:^|(?<=[\s(]))@((?:~/|\.{0,2}/)?[\w-][\w./-]*[\w-])", re.M)
# seen: the newest text of each file. homes: the files of the folders below, so that a step there is known at once. brought: each file that another one imports, with the folder of that one.
# tops: each folder whose files it was given, with why. up: it is above, or of the person. own: this agent works there. wrote: it changed something there. An empty word is one of before the last compaction.
_seen, _homes, _tops, _brought = vars(me).setdefault("rules", ({}, {}, {}, {}))
# named: the folders whose files one line named since the last compaction. roots: each folder with files of its own, and whether it is a copy of this project, or the file here that showed it.
_told_of, _roots = vars(me).setdefault("rules_named", (set(), {}))
# What changes a file in a command: the program that a part of it begins with. A file that takes an output is found by its sign.
_CHANGES = re.compile(r"\s*(?:sudo\s+)?(?:sed\s+(?:-\S+\s+)*-i|perl\s+-\S*i|tee|mv|rm|patch|git\s+(?:-C\s+\S+\s+)?(?:mv|rm|add|commit|apply))\b")
# A program that a command starts by its path. To run it is no work in its folder.
_RUNS = re.compile(r"(?<![^\s;&|(])([^\s;&|(]*\b(?:python[\d.]*|uv run|node|bun|deno run|ruby|perl|bash|zsh|sh)(?:\s+-\S+)*)\s+(?=[^\s;&|]*/)[^\s;&|-][^\s;&|]*")
# late: the files that changed since this agent read them, in folders where it works no more. One line named each, and its next change there tells how.
_late = vars(me).setdefault("rules_late", set())
# waiting: each write that waits until its agent read the rules there, as [call, their files, the reply that reads them].
_waiting = vars(me).setdefault("rules_waiting", {})
_order, _last = _itertools.count(1), {}  # two looks can run at once, so each text has the number of the look that asked for it

def _find(paths, known=None, most=0, first=True):
  """A look, whose paths count from the folder of the session, wherever this agent works. It holds the next reply. Once this agent has its files that ends after two seconds: on a busy disk a person waited minutes for a word, and what the look finds is told with the turn after."""
  a = call("files", paths, known or {}, most, ".", before_reply=first)
  if first and getattr(me, "risen", False):
    late = loop().call_later(2, lambda: (setattr(a, "before_reply", False), _offer()))
    a.add_done_callback(lambda _: late.cancel())
  return a
def _named(tops): return [path for top in tops for name in _FILES if not _left_out(path := f"{top}/{name}.md")]
def _left_out(path):
  """Whether this file speaks to somebody else: the settings say so, or it is the ledger of a folder that another agent owns."""
  return _speaks_elsewhere(path) or path.endswith(".local.md") and _tops.get(_top(path)) not in ("up", "own") and not _mine(_top(path))
def _speaks_elsewhere(path): return any(f"/{path}".endswith(f"/{one.removeprefix('./')}") for one in settings["without"])
def _mine(top):
  """Whether no other agent owns a folder, as the kit team knows it."""
  one = "team" in kits and kits["team"]._owner(top)
  return not one or one["name"] == kits["team"]._me()
def _keeps(top):
  """Whether the files of a folder outlive the next compaction."""
  return (why := _tops.get(top, "")) in ("up", "own") or why == "wrote" and _mine(top)
def _sha(text): return _hashlib.sha256(text.encode()).hexdigest()
def _top(path): return path.rpartition("/")[0]
def _folders(path, cwd="."):
  """Each folder above a path, and the path itself when it can be one."""
  path = _pathlib.PurePath(_os.path.normpath(_os.path.join(cwd, path)))
  return [f"{top}" for top in (*path.parents[::-1], *[path] * (not path.suffix))]

def _holds(path):
  """Whether the part that gave a file whole still stands."""
  return bool(_stood.get(path)) and any(t is _stood[path][0][0] for t in history + inbox)

def _copies(heads):
  """Whether a folder with these files is a copy of this project, such as one for a try: its own file begins as that of the project."""
  first = lambda text: (text or "").partition("\n")[0]
  return any(first(text) and first(text) == first(_seen.get(f"./{path.rpartition('/')[2]}")) for path, text in heads.items())

def _unread(path):
  """Whether a file binds of which this agent read nothing: nobody looked yet, or its text waits for the next turn. A change of one that it read holds no write, since it often made that change itself."""
  stands = lambda turns: any(name.removeprefix("from ") == path or f"{path}, " in text and re.search(rf"(?m)^{re.escape(path)}, (\d+) of \1 lines$", text) for name, text in turns)
  return (path in _homes or _seen.get(path)) and ((_brought.get(path) or _top(path)) not in _tops or path not in _last or stands(inbox)) and not stands(history)

def _binds(tops, there=()):
  """Of the folders that a change touches, those whose files come with it: the deepest that has some, and what this agent was given already. Those between are named. Of another project all come, since this agent knows nothing of it."""
  have = [top for top in tops if any(path in there or path in _homes or _seen.get(path) for path in _named([top]))]
  return [top for top in have if top in _tops or top[0] in "/~" or top.startswith("..") or not any(one.startswith(top + "/") for one in have)]

def _unlooked(tops):
  """Those of these folders where nobody looked for files yet. The list of the folders below ends at three levels and is a minute old, so it proves none."""
  return [top for top in tops if any(path not in _last for path in _named([top]))]

def _ours_here():
  """The files of this project that this agent read, and those of the folders below that it knows of."""
  return [path for path in dict.fromkeys([*(path for path, text in _seen.items() if text), *_homes]) if path[0] not in "/~"]

def _files(top): return _named([top]) + [path for path, by in _brought.items() if by == top]

@on("ask", "message")
async def look(*words):
  """Tell what you lack, of the folders whose files you were given."""
  if str(words[1:2])[2:3] == "@" or _bare(): return
  me.looked, me.stood = loop().time(), me.cwd
  for top in [top for top, why in _tops.items() if why == "own"]: _tops[top] = ""
  _tops.update(dict.fromkeys(await _works_in(), "own"))
  below = _below(False)
  await _tell([top for top, why in _tops.items() if why or any(map(_holds, _files(top)))], up=0 if getattr(me, "risen", False) else 12)  # while the first look runs it knows no folder above
  await _homed(await below, False)

def _bare():
  """Whether this agent answers from what it is sent alone, and took no step in a folder yet."""
  return bool(me.given.get("bare")) and not getattr(me, "worked", False)

def _below(first):
  """Look for the files of the folders below. In a folder of many repositories that takes some tenths of a second, so only the first look holds a reply."""
  return _find([f"{deep}{name}.md" for deep in ("*/", "*/*/", "*/*/*/") for name in _FILES], most=1, first=first)

async def _works_in():
  """The folders of this agent. One that works in a copy of the project works in what it is a copy of."""
  tops = _folders(me.cwd)
  root = me.cwd[:1] in "/~." and await _copy_in(tops)
  return _folders(me.cwd[len(root) + 1:] or ".") if root else tops

async def _copy_in(tops, heads=None):
  """The nearest of these folders that is a copy of this project."""
  if heads is None and tops[-1:] != ["."]: heads = dict(await _find(_named(tops), most=200))
  root = next((top for top in reversed(tops) if top != "." and _copies({path: (heads or {}).get(path) for path in _named([top])})), None)
  if root: _roots[root] = True
  return root

async def _twin(heads):
  """A folder that was copied without the project, as one kit for a try: the nearest whose own file begins as that of a folder of the same name here, with that folder."""
  pairs = [(path, one) for path, text in heads.items() if text for one in {**_homes, **_seen} if one[0] not in "/~." and one.split("/")[-2:] == path.split("/")[-2:]]
  there = dict(await _find([*{one for _, one in pairs}], most=200)) if pairs else {}
  return next(((_top(path), _top(one)) for path, one in reversed(pairs) if there.get(one) and there[one][:100] == heads[path][:100]), None)

def _in_copy(path): return any(copy and path.startswith(top + "/") for top, copy in _roots.items())

async def _homed(there, first):
  """Note them, so that a step there is known at once, but none of a copy of this project, such as a build keeps."""
  names = {path for path, _ in there}
  for root, copy in [*_roots.items()]:  # while a folder moves it stands at both places, and the new one looked like a copy for good
    if copy and root[0] not in "/~" and (copy if isinstance(copy, str) else f"{root}/AGENTS.md") not in names: del _roots[root]
  twins = [(root, path, one) for path in sorted(names) for n in range(1, path.count("/")) if (one := path.split("/", n)[n]) in names and (root := path[:-len(one) - 1]) not in _roots]
  if twins:  # a build keeps some folders of the project, and not its top
    heads = dict(await _find([*dict.fromkeys(path for _, *both in twins for path in both)], most=200, first=first))
    for root, path, one in twins: _roots[root] = _roots.get(root, False) or bool(heads.get(path)) and heads[path][:100] == heads.get(one, '')[:100] and one
  if new := [top for top in sorted(set(map(_top, names))) if top not in _roots and top[0] not in "/~"]:
    heads = dict(await _find(_named(new), most=200, first=first))
    _roots.update({top: _copies({path: heads.get(path) for path in _named([top])}) for top in new})
  for path in [path for path in _seen if path[0] not in "/~." and path not in _brought and (_in_copy(path) or _top(path) not in _tops and path not in names)]:
    del _seen[path]; _last.pop(path, None); stays.pop(path, None); _tops.pop(_top(path), None)  # what a copy had, and what is gone
  _homes.clear()
  _homes.update({path: True for path in sorted(names) if not _left_out(path) and not _in_copy(path)})

@on("forget")
async def _forgot(*_):
  """Of the folders below, one that you own and where you wrote stays over one compaction. All others are let go, and your next step there names or brings their files."""
  start(_after_cut)
  _told_of.clear(); _late.intersection_update([*filter(_holds, _late)])
  for top, why in [*_tops.items()]:
    if why in ("up", "own"): continue
    _tops[top] = ""
    for path in _files(top): stays.pop(path, None)
    if not any(map(_holds, _files(top))):
      for path in _files(top): _last.pop(path, None)
      del _tops[top]
  await look_above()

@on("kit")
async def _given(name="", *_):
  """Of the kits this one alone and that which knows who owns a folder change what binds. A landing gives an agent all of them again."""
  if name not in ("memory", "team"): return
  for path in [path for path in _seen if path in stays and not _keeps(_brought.get(path) or _top(path))]: del stays[path]
  await look_above()

@on("created")
def _born(*_):
  """A copy has read nothing that is not in its past, so its first look holds the reply to the end as that of a fresh agent."""
  me.risen = getattr(me, "risen", False) and any(map(_holds, _seen))

@on("created", "back")
async def look_above(*_):
  """The folders above are looked for by their real names, and those below by a look that holds the first reply."""
  if _bare(): return
  _tops.update(({} if me.given.get("bare") else {"~/.agents": "up", "~/.claude": "up", "~/.codex": "up"}) | dict.fromkeys(await _works_in(), "own"))
  below = _below(True)
  await _tell([top for top, why in _tops.items() if why or any(map(_holds, _files(top)))], up=12)
  me.risen = True
  await _homed(await below, True)

@on("call")
def follow(kind, *words):
  """A look into a folder names its files in one line, and a change there brings them. What a kit does for itself is no work of yours."""
  if me.cwd != getattr(me, "stood", me.cwd) or kind == "reply" and loop().time() - getattr(me, "looked", 0) > 60: start(look)  # another folder is yours now, or others changed these files while you worked
  a = kind in ("read", "write", "bash") and next((a for a in reversed([*names.values(), *calls.values()]) if isinstance(a, Call) and a.what == (kind, words)), None)  # another kit may have put a call of its own in its place
  if kind == "reply" and _waiting and (a := next((a for a in reversed([*calls.values()]) if a.what == (kind, words)), None)):
    for one in _waiting.values():
      if a.by and hearer(one[0].by) is hearer(a.by) and one[2] not in calls and one[2] not in running: one[2] = a.id
    return
  if not a or a.kit in kits or kind == "read" and re.match(r"\w+:", words[0]): return  # agent: and furb: are no folders
  mine = kind == "write" and a.id in calls and a.by and not a.by.who and not getattr(a, "checked", False)
  bare = _bare()
  if bare: me.worked = True
  if bare and not mine: return look_above()
  at = kind != "bash" and _os.path.normpath(_os.path.join(words[1 if kind == "read" else 2], words[0]))
  if at and (root := next((top for top, copy in _roots.items() if copy and at.startswith(top + "/")), None)): at = at[len(root) + 1:]  # a step in a copy is one in the folder that it is a copy of
  if bare: return _hold(a, _begins(at))
  if at and at.startswith(("/", "~", "..")): return _hold(a, _far(at, True)) if mine and _unlooked(_folders(at)) else _far(at, kind == "write")
  note = at and _os.path.basename(at).removesuffix(".md") in _FILES
  asked = note and kind == "read" and any(name == "rules" and at in text for name, text in history)  # who read the line that names it asks for it. A program that goes over many files reads none by that
  if note and kind == "read" and a.show:
    if not asked or len({*a.show([""] * 99)}) < 99: return
    a.show = None  # all of it comes under its own name, so no change there brings it again
  if note and mine and _holds(path := f"{_top(at) or '.'}/{_os.path.basename(at)}") and words[3] == _sha(_stood[path][-1][1]): a.made = _noted(a.made, path, words[1])
  new = _mentions(words[0], words[3]) if kind == "bash" else [_top(at) or "."] if asked else _folders(at)
  into = _mentions(_writes_in(words[0]), words[3], False) if kind == "bash" else new if kind == "write" or asked else []
  touched, into = into, _binds(into)
  if kind != "read" and (_unlooked(touched) or mine and any(map(_unread, _named(into)))): return _hold(a, _bring(touched)) if mine else _bring(touched)
  fresh = [top for top in into if top not in _tops]
  for top in into:
    if kind != "read" and _tops.get(top) not in ("up", "own"): _tops[top] = "wrote"
    _tops.setdefault(top, "")
  for path in [path for top in into if _keeps(top) for path in _files(top) if _holds(path)]: stand(path, _stood[path][-1][1])
  for path in [path for top in into for path in _files(top) if path in _late and _holds(path)]:
    stand(path, _seen[path]); _late.discard(path)
    if not _keeps(_brought.get(path) or _top(path)): stays.pop(path, None)
  if looked := [top for top in new if top not in _tops and top not in _told_of]: _names(looked, [path for path in _named(looked) if path in _homes])
  if fresh: return _tell(fresh)

def _noted(made, path, text):
  """The result of a write, which notes it once it went out."""
  def ends(got): made_ = made(got); _wrote(path, text); return made_
  return ends

def _wrote(path, text):
  """Its own change of a file that it held at the newest text: it read that as it wrote it, so nothing tells it again. The whole comes back after a compaction."""
  _stood[path].append((_stood[path][-1][0], text))
  _seen[path], _last[path] = text, next(_order)
  if path in stays: stays[path] = None

def _names(tops, paths):
  """Say once which files hold in these folders, also when many steps there looked at one moment."""
  new = {*tops} - _told_of
  _told_of.update(new)
  if paths := [path for path in paths if _top(path) in new and not _holds(path)]: to_inbox("rules", f"{', '.join(paths)} say{'s' * (len(paths) == 1)} how to work there and below. Before you judge something there or begin a larger change, await read(path). The first change in a folder brings the nearest alone.")

async def _far(at, changes):
  """A step outside of this folder, for the folders that a change binds. What stands in a copy of this project is that of the project, and of another one its files are named or brought."""
  tops = [top for top in _folders(at) if top not in _tops and (changes or top not in _told_of)]
  heads = dict(await _find(_named(tops), most=200)) if tops else {}
  known = {path: text for path, text in _seen.items() if _top(path) in _folders(at)}  # what was read there as of another project can be a copy by now
  root, to = await _copy_in(_folders(at), known | heads), "."
  if not root: root, to = await _twin(known | heads) or ("", ".")
  if root:
    tops = _folders(at[len(root) + 1:] or ".", to)
    heads = {path: "" for path in _named(tops) if path in _homes}
  if not changes: return _names([top for top in tops if top not in _tops], [path for path in heads if _top(path) not in _tops])
  return await _bring(tops)

def _writes_in(command):
  """Of a command the parts that change a file, with each cd before them."""
  kept = []
  for part in re.split(r"[;&|\n]+", command):
    if re.match(r"[\s(]*cd\s", part) or _CHANGES.match(part): kept.append(part)
    kept += [f"x {to}" for to in re.findall(r">\s*([^\s<>()]+)", part)]
    if re.match(r"\s*cp\s", part): kept.append(f"x {part.split()[-1]}")
  return ";".join(kept)

async def _bring(tops):
  """Give the files of these folders, where something changes."""
  new = _named(_unlooked(tops))
  there = {path for path, _ in await _find(new, most=1)} if new else set()
  for path in new:
    if path in there: _homes[path] = True
    else: _seen[path], _last[path] = "", next(_order)
  touched, tops = tops, _binds(tops, there)
  _last.update({path: next(_order) for path in there if _top(path) not in tops})  # only named, so its first change still brings it, and no later step here looks for it again
  tell = [top for top in tops if top not in _tops or top in _unlooked(tops) or any(map(_unread, _named([top])))]
  _tops.update({top: "wrote" for top in tops if _tops.get(top) not in ("up", "own")})
  _names([top for top in touched if top not in _tops], [path for path in _named(touched) if path in _homes and _top(path) not in _tops])
  if tell: await _tell(tell)
  return tell

async def _begins(at):
  """The first step of a bare agent is a write."""
  await look_above()
  return [*await (_far(at, True) if at.startswith(("/", "~", "..")) else _bring(_folders(at))), *(top for top, why in _tops.items() if why in ("up", "own"))]

def _hold(a, told):
  """Let a write wait until what binds there was looked for, and refuse it when its agent reads any of that only now: it was decided with no knowledge of it."""
  del calls[a.id]  # a call that is stopped in the step that made it never began
  send("stop", a.id)
  return _judge(a, told)

async def _judge(a, told):
  tops = await told
  if a.done(): return
  if names := [path for path in dict.fromkeys(path for top in tops for path in _files(top)) if _unread(path)]: return _asks_first(a, names)
  _sends(a)

def _asks_first(a, names):
  """The program stands at this write until its agent read what binds there and says that it goes. One reply decides: what it did not let go is refused at its end."""
  p, late = hearer(a.by), loop().call_later(900, lambda: _drops(a.id))  # with no timer furb takes its program for one that nothing can wake
  _waiting[a.id] = [a, names, "", late]
  open_ = [one for one in _waiting.values() if not one[2]]
  told = f"{', '.join(f'{one[0].id} ({one[0].what[1][0]})' for one in open_)} not written yet: {', '.join(dict.fromkeys(name for one in open_ for name in one[1]))} says how to work there, and you had not read it. You read it now. When the change fits it, run kits['memory']._goes(): it is written as it stands and its program goes on, so send neither again. Else write it anew. After your reply it is refused."
  if any(t is getattr(me, "rules_note", None) for t in inbox): me.rules_note[1] = told
  else: to_inbox("rules", told); me.rules_note = inbox[-1]
  p.unread = p.now = True

def _goes(*ids):
  """Write what waited for its rules, or these alone, and let its program go on."""
  for id in ids or [*_waiting]:
    if (one := _waiting.pop(getattr(id, "id", id), None)) and not one[0].done(): one[3].cancel(); _sends(one[0])

@on("done")
async def _refuses(id, value=None, error=None, *_):
  """After the reply that read the rules, what it did not let go is refused."""
  if not any(one[2] == id for one in _waiting.values()): return
  if own := running.get(id): await asyncio.wait([own])
  elif error: return  # no model answered, so the next reply decides
  for name, one in [*_waiting.items()]:
    if one[2] == id: _drops(name)

def _drops(id):
  if not (one := _waiting.pop(id, None)): return
  a, names, _, late = one
  late.cancel()
  if not a.done(): finish(a, None, f"{a.what[1][0]} is not written: you read {', '.join(names)} since and did not let it go")

def _sends(a):
  b = a.space.run(call, "write", *a.what[1])  # what was noted there is gone, or stands already under another name
  b.kit, b.checked = a.kit, True
  _ends_late.append(a)  # its end is no event of its own
  a.cancel = lambda msg=None: (b.cancel(msg), Call.cancel(a, msg))[1]
  b.add_done_callback(lambda _: a.done() or (a.cancel() if b.cancelled() else finish(a, None, f"{b.exception()}") if b.exception() else finish(a, b.result())))

def _mentions(command, cwd, goes=True):
  """The folders with files of their own that a command names, by a path or as a package. All else that looks like a path is none of them. goes says whether to go there is enough."""
  tops, found, command = dict.fromkeys(map(_top, _homes)), {}, _RUNS.sub(r"\1", re.sub(r"['\"]", "", command))
  for name in re.findall(r"\s(?:-p|--package|--filter|--workspace)[ =]+([^\s;&|]+)", command): found |= dict.fromkeys(top for top in tops if _top(top) and top.rpartition("/")[2] == name)
  for begins, to, word in re.findall(r"([;&|(]\s*)?(?:(?<![^\s;&|(])(cd|-C)\s+)?([^\s;&|<>()=]+)", ";" + command):
    if not to and (begins or "/" not in word and word not in tops) or "://" in word: continue  # the first word is a program, also when it is a path or a folder has its name
    path = _os.path.normpath(_os.path.join(cwd, word))
    if to == "cd": cwd = path
    if to and not goes: continue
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
  gone = [path for path, top in _brought.items() if top in {*folders, *above} and path not in known]
  _let_go([path for path in _seen if _left_out(path) and _holds(path)])
  _brought.update(by)
  for path in [*places, *by, *gone]:
    if mine > _last.get(path, 0): _seen[path], _last[path] = known.get(path, ""), mine  # "" when it is not there
  keeps, late = lambda path: _keeps(_brought.get(path) or _top(path)), []
  for path in [path for path in [*places, *by, *gone] if (_brought.get(path) or _top(path)) in _tops]:  # a compaction let go of a folder while this look was under way
    text, held = _seen[path], _holds(path)
    others = _itertools.takewhile(lambda one: one != path, [*_stood]) if held else _stood  # of two that stand there the first stays
    twin = text and any(other != path and text == _seen.get(other) and _holds(other) and (keeps(other) or not held and text == _stood[other][-1][1]) for other in others)
    if text and not held and (part := _read_whole(text)): _stood[path] = [(part, text)]
    if text and _holds(path) and not keeps(path):
      if text == _stood[path][-1][1]: _late.discard(path)
      elif path not in _late: _late.add(path); late.append(path)
    elif not twin and (_holds(path) or text and _AT.sub("", text).strip()): stand(path, text)  # one text under two names is told once, and a file that only names others says nothing itself
    else: stays.pop(path, None)  # a copy that lost it reads it under the other name, so no compaction tells it again
    if not keeps(path): stays.pop(path, None)
  if late: to_inbox("rules", f"{', '.join(late)} changed since you read {'it' if len(late) == 1 else 'them'}. Your next change there tells how, or await read(path) now.")
  for path in gone: _brought.pop(path, None)

def _read_whole(text):
  """The part of the past in which this agent read this very text by itself, before a line named it: it is told no second time."""
  whole = f", {(n := len(Text('', text).lines))} of {n} lines\n" + text.rstrip("\n")
  return next((t for t in history if whole in t[1]), None)

def _let_go(paths):
  """Files that still say what they said, and are for this agent no more. That they are gone would read as lost work of somebody else."""
  for path in paths: _stood.pop(path, None); stays.pop(path, None)
  owners = {path: kits["team"]._owner(_top(path))["name"] for path in paths if not _speaks_elsewhere(path)}
  told = [f"{path} is the ledger of {one}, who alone reads its changes from now on" for path, one in owners.items()] + [f"{path} speaks to somebody else, as kits.memory.without says, so it binds you no more" for path in paths if path not in owners]
  if told: to_inbox("rules", ". ".join(told) + ". It stands there as before.")

async def _newest(paths):
  """The text of each path as it is now."""
  known = {path: _seen[path] for path in paths if _seen.get(path)}
  return known | dict(await _find(paths, {path: _sha(text) for path, text in known.items()})) if paths else {}

def _imports(at, text):
  """The files that a text names as @path, but not in code, each by its path from the folder of the session."""
  return [name if name[0] in "~/" else (f"{_top(at)}/{name}" if at[0] in "~/" else _os.path.normpath(f"{_top(at)}/{name}")) for name in _AT.findall(re.sub(r"(?s)```.*?```|`[^`\n]*`", "", text))]

_AWAY = 1800  # seconds without a turn, from where on also the end of a command looks for what others changed
_NEWS = 4000  # characters of changed lines in one turn. Of what is more, the names
# held: by its place each file that this agent read or wrote, with the program that did, whether it wrote it, the text of then and what was told since: the text, and the digest of the newest one that was named.
_files_held, _ends_late = vars(me).setdefault("files_held", {}), []

@on("done")
def _notes(id, *_):
  """The text of a file as this agent has it, since a compaction takes what its calls gave."""
  a = names.get(id)
  if isinstance(a, Call) and a.what[0] == "write" and not a.done(): _ends_late.append(a)  # furb joins it with the change of another first
  if not isinstance(a, Call) or a.what[0] not in ("read", "write") or a.kit in kits or not a.done() or a.cancelled() or a.exception() or not isinstance(text := a.result(), Text): return
  if _os.path.basename(text.path).removesuffix(".md") in _FILES or re.match(r"\w+:", text.path): return  # what changes in the rules is told by itself
  if (at := _place(text.path, text.at)) in _files_held and getattr(_files_held[at], "row", 0) > a.row: return
  _files_held[at] = types.SimpleNamespace(path=text.path, row=a.row, by=a.program, wrote=a.what[0] == "write", text=(plain := f"{text}"), told=plain, sha=_sha(text))

def _in_sight():
  """The files of which this agent read lines, or that it wrote, as far as its past still holds that."""
  for a in [a for a in _ends_late if a.done()]: _ends_late.remove(a); _notes(a.id)
  heads = {path for _, text in history + inbox for path in re.findall(r"(?m)^(?:A PART of )?([^,\n]{1,300}), \d+ (?:of \d+ )?lines\b", text)}
  stood = {text for told in _stood.values() for _, text in told}  # a skill that is on tells its changes itself
  return {at: one for at, one in _files_held.items() if (one.path in heads or one.wrote and in_history(one.by)) and one.text not in stood}

async def _news_of_files():
  """Tell the lines that others changed in the files that this agent has before it, each once, so that it reads none of them again and builds on no old line."""
  if _bare() or not (knew := _in_sight()): return
  was = {at: one.sha for at, one in knew.items()}
  changed, there = await asyncio.gather(_find([*was], was), _find([*was], most=1))
  gone = {*was} - {at for at, _ in there}
  gone -= {at for at in gone if all(name[-1] == "/" for name in knew[at].text.split("\n") if name)}  # the list of a folder that holds folders alone, where the next look finds no file
  if gone: gone -= {_top(at) for at, _ in await _find([f"{at}/*" for at in gone], most=1)}  # a folder is none
  mine = lambda at: at in was and _files_held.get(at) is knew[at] and knew[at].sha == was[at]  # nobody wrote or told it meanwhile
  past, new = {line for _, part in history + inbox for line in part.split("\n")} if changed else (), []
  for at, text in changed:
    if not mine(at): continue
    if _reviewed(knew[at].told, text, past): knew[at].told, knew[at].sha = text, _sha(text)
    else: new.append((_changed_lines(knew[at].told, text), at, text))
  news = sorted(new, key=lambda one: len(one[0]))
  shown, named, size = [], [f"{knew[at].path} (gone)" for at in was if at in gone and mine(at)], 0
  for lines, at, text in news:
    knew[at].sha, size = _sha(text), size + len(lines)
    if size > _NEWS: named.append(f"{knew[at].path} ({len({*text.splitlines()} ^ {*knew[at].told.splitlines()})} lines{', in their spaces alone' * (text.split() == knew[at].told.split())})")
    else: shown.append(f"{knew[at].path}\n{lines}"); knew[at].told = text
  for at in gone: _files_held.pop(at, None)
  if shown: to_inbox("files", "These changed since you last read or wrote them, by a command of yours, such as a formatter, or by somebody else. This is all that changed, so read none of them again for it:\n" + "\n".join(shown))
  if named: to_inbox("files", f"Changed too, so read one again before you build on it: {', '.join(named[:20])}{f' and {len(named) - 20} more' * (len(named) > 20)}.")

def _reviewed(old, text, past):
  """Whether each changed line stands in the past as a line of a diff: who reviewed a change, as before a commit, knows it."""
  was, now = {*old.splitlines()}, {*text.splitlines()}
  return was != now and all("-" + line in past for line in was - now) and all("+" + line in past for line in now - was)

def _changed_lines(old, text):
  """What a comparison costs grows with the square of a text, so a very long one is named alone."""
  return _changed(old, text) if len(old) + len(text) < 400_000 else " " * _NEWS

@on("ask", "message")
async def _returned(id, to="", *_):
  if str(to)[:1] != "@": await _news_of_files()

@on("done")
async def _ended(id, *_):
  """The end of a command brings one back too, once for each absence."""
  was = getattr(me, "turned", None)
  if id not in names or was is None or loop().time() - was < _AWAY or getattr(me, "files_since", None) == was: return
  me.files_since = was
  await _news_of_files()

async def _after_cut():
  """What was told of a file since this agent read it went with the compaction, so that is told again for each one that stayed."""
  for one in _files_held.values(): one.told, one.sha = one.text, _sha(one.text)
  stay = _in_sight()
  for at in [at for at in _files_held if at not in stay]: del _files_held[at]
  await _news_of_files()

@on("back")
def _went_back(*_):
  """What a later program read or wrote is known to nobody any more."""
  for at in [at for at, one in _files_held.items() if not in_history(one.by) and not in_history(f"from {one.by}")]: del _files_held[at]
