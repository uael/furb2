"""rewind: go back to before any moment of yours, the files too: await rewind() tells how."""

# What follows is in no text that you read at your start. await read("furb://kits/rewind/agent.py", span()) shows it.
COMMANDS = {"rewind": "Go back to an earlier moment", "unsay": "Take back your last message. As long as no reply has begun on it, nobody reads it", "revert": ""}
WORDS = {"rewind": {"to": "", "note": "", "copy": ""}}
async def rewind(to="", note="", *, files=True, talk=True, copy=""):
  """Go back to before a row or a name of yours, the files too: rewind("reply45", "that way fails, since ...").
  You are again who you were there, and note is all that you know of what came after. files=False leaves the files as they are, and talk=False takes back the files alone. copy="other" leaves you here and begins an agent of that name there. What you leave stays in the log, so going back is undone by going back."""
  if not to: return "\n".join([rewind.__doc__, *(f"{row} {who}: {text}" + (f" ({n} commands since)" if (n := _since(row)) else "") for row, who, text in me.rewind["said"])]) + "\nNobody spoke to you yet." * (not me.rewind["said"])
  return await _go(f"{to}", note, files, talk, copy)

async def revert(name, back=False):
  """Take back what one write of yours changed in its file, and nothing that came after it: revert("write12"). Several, as "write12 write14", go all or none. back=True brings the change again."""
  b, files = me.rewind.get("wrote", {}), {}  # what each file holds and shall hold, None where it is not there
  those = sorted({*f"{getattr(name, 'id', name)}".split()}, key=lambda one: int(re.sub(r"\D", "", one) or 0), reverse=not back)
  for one in those:
    if one not in b: raise Refused(f"What stood in the file before {one} is not known here. rewind(row, talk=False) takes back all files since a row")
    path, at, new, hunks, *_ = b[one]
    if hunks is None: raise Refused(f"{path} stays as it is, since what stood there before {one} is not known here")
    if (key := _place(path, at)) not in files:
      try: now = await call("read", path, at, made=_held(path, at), before_reply=True)
      except Refused:
        if not (new and back): raise
        now = None
      files[key] = [now, now, path, at, []]
    now = files[key][1]
    files[key][4].append(one)
    if new and back:
      if now is not None: raise Refused(f"{path} stands there already")
      files[key][1] = "".join(hunks[0][3])
    elif new:
      if now is not None and now.splitlines(True) != hunks[0][3]: raise Refused(f"{path} was new with {one} and changed since, so it stays: take back the later changes first")
      files[key][1] = None
    elif now is None: raise Refused(f"{path} was gone between {one} and a later change, so it stays as it is")
    else: files[key][1] = _patched(one, now, hunks, back)
  if not files: raise Refused("Name a write, such as write12")
  for was, then, path, at, ids in files.values():
    if then is not None: await call("write", path, then, at, was.base if was is not None else None, made=_held(path, at, then), before_reply=True)
    else:
      got = await call("bash", _line("gone"), path, 60, at, before_reply=True)
      if got[0]: raise Refused(f"{path} stays: {got[1].strip()[-200:]}")
      _bases.pop(_place(path, at), None)
      me.rewind["dirty"] = True
    me.rewind.setdefault("turns", []).extend([loop().row, one, back] for one in ids)
  paths, name = _few([one[2] for one in files.values()]), " ".join(those)
  return f"Brought back what {name} changed in {paths}" if back else f"Reverted {paths}: {name} had made it, so it is gone" if then is None and len(files) == 1 else f"Reverted {paths}: what {name} changed is gone, and all else stays"

def _patched(name, now, hunks, back):
  """The text with one change taken back or made again. Each part goes only where its lines stand as the change left them."""
  path, at, *_ = me.rewind["wrote"][name]
  rows, (have, put) = now.splitlines(True), ((1, 3) if back else (3, 1))
  for one in reversed(hunks):
    lines, spot = one[have], one[have - 1]
    spots = [n for n in range(len(rows) - len(lines) + 1) if rows[n:n + len(lines)] == lines] if lines or not rows else []
    if spot not in spots and len(spots) != 1:
      others = [other for other, (p, a, *_) in me.rewind["wrote"].items() if _place(p, a) == _place(path, at) and other != name]
      later = [other for other in others if int(re.sub(r"\D", "", other)) > int(re.sub(r"\D", "", name))]
      raise Refused(f"{path} stays as it is: around line {spot + 1} its lines changed after {name}" + f", by {', '.join(later)}. Take that back first" * bool(later))
    spot = spot if spot in spots else spots[0]
    rows[spot:spot + len(lines)] = one[put]
  return "".join(rows)

def _row(id): return int(re.sub(r"\D", "", id) or 0)
def _there(id, to=float("inf")):
  """Whether a change of this agent stands in its file, now or as it was at a row. turns holds each time that one was taken back or made again."""
  return _row(id) <= to and next((back for row, one, back in reversed(me.rewind.get("turns", [])) if one == id and row <= to), True)

def _text_of(sha):
  """The text of that digest, when this agent holds it still."""
  held = (one.result() if isinstance(one, Call) and one.done() and not one.cancelled() and not one.exception() else one for one in [*names.values()])
  return next((f"{one}" for one in held if isinstance(one, Text) and one.base == sha), None)

def _writes(id, path, text, at, base):
  """A write begins. What stood there is told by its end alone, and by then a program can have let that text go."""
  small = len(text) <= 1_000_000
  me.rewind.setdefault("going", {})[id] = [path, at, f"{text}" if small else None, _text_of(base or _bases.get(_place(path, at))) if small else None]

def _wrote(id, value=None, error=None):
  """Keep what a write changed once it stands, as [first line, the lines there, first line, the lines in their place] with three lines around. The texts themselves go from the memory with a compaction.
  Only the machine knows whether a file stood there, so without its word the change is kept as one that nobody can take back: it would delete the file of somebody else."""
  if not (one := me.rewind.get("going", {}).pop(id, None)) or error: return
  path, at, text, old = one
  before = value.get("before", "unknown") if isinstance(value, dict) else "unknown"
  if before and (old is None or _hashlib.sha256(old.encode()).hexdigest() != before): old = _text_of(before)
  b = me.rewind.setdefault("wrote", {})
  b[id] = [path, at, before is None, None]
  if text is not None and (before is None or old is not None):
    was, now = [] if before is None else old.splitlines(True), text.splitlines(True)
    b[id][3] = [[i, was[i:j], k, now[k:l]] for g in _matcher(was, now).get_grouped_opcodes(3) for i, j, k, l in [(g[0][1], g[-1][2], g[0][3], g[-1][4])]] or [[0, [], 0, []]]
  for one in [*b][:-400]: del b[one]

async def unsay(row=0):
  """Take back your last words, or those at that row, while no reply has begun on them: then nobody reads them."""
  who, b, row = asking.get().who, me.rewind.setdefault("new", {}), int(row)
  row = row or max((r for r in b if b[r][0] == who), default=0)
  if row not in b or b[row][0] != who: raise Refused("Nothing that you said waits there")
  _, turn, id, text = b[row]
  read = {t[0] for t in history if t[0][:5] == "reply"} - {*me.rewind.get("failed", [])}
  asked = [a for a in _replies() if _row(a.id) > row]  # after one that failed the next is asked with nothing new, on a past that holds the words
  if any(t is turn for t in inbox): left = []
  elif any(t is turn for t in history) and not any(_row(one) > row for one in read):  # one that began to write stands in the past at once
    left = [t for a in asked for t in a.what[1][2] if t is not turn and t[0] != "turn" and t[0][:5] != "reply" and t[0] not in _older]
    since = max([n + 1 for n, t in enumerate(history) if t[0] in read] + [a.what[1][1] + len(a.what[1][2]) for a in _replies() if a not in asked], default=0)
    left += [t for t in history[since:] if t[0][0] == "@" and t is not turn and not any(t is x for x in left)]  # one that joined others was asked with the last words alone
    for a in asked: a.cancel()
    at = next(n for n, t in enumerate(history) if t is turn)
    history[at:] = [t for t in history[at:] if t[0] != "turn" and (t[0][:5] != "reply" or t[0] in read)]  # what asked for his words names them too
  else: raise Refused("Too late: a reply to it has begun, so say what is new")
  for those in history, inbox: those[:] = [t for t in those if t is not turn and t[0] != program.get()]  # that it was called back is no news either
  p, left = asks["room"], [*left, *inbox]
  p.called = p.now = any(t[0][0] == "@" for t in left)
  p.unread = bool(left)
  if text in p.words: p.words = tuple(x for n, x in enumerate(p.words) if n != p.words.index(text))
  del b[row]; me.rewind["said"] = [one for one in me.rewind["said"] if one[0] != row]
  _moved()  # what waited for the answer to it goes on
  for f in hooks["unsaid"]: start(f, row, who, text)

import hashlib as _hashlib, shlex, time as _time
# marks holds a row, "ask" or "rest", and what was kept there: the tree and the commit, the top of the repository, the folder, and the time and size of each file too large to keep
vars(me).setdefault("rewind", {"said": [], "marks": [], "dirty": True, "off": {}, "since": 0, "works": 0, "ran": []})
# spans: when a command or a write of this agent ran, as [begin, end], with 0 and its name while it runs. What changed at no such time is of another hand. watch: since when they are known
def _now(): return _time.time()
if "watch" not in me.rewind: me.rewind |= {"watch": _now(), "spans": [[0, 0, id] for id, a in calls.items() if a.by and a.what[0] in ("bash", "write")]}
if "rewind" not in kits: me.rewind["since"] = getattr(asyncio._get_running_loop(), "row", 0)  # no loop runs while an agent is made

_MARK = "# furb keeps the files as they are now, in a store of its own beside that of git, and changes nothing of git"
def _line(step, *words):
  """A step of keep.sh beside this file. Its name stands in the log for each look, and not its text."""
  return f"bash -o pipefail {shlex.quote(settings['folder'] + '/keep.sh')} {shlex.join([step, _time.strftime('%G-%V', _time.gmtime(_time.time())), *words])}  {_MARK}"

def _shell(step, place, *words, stdin="", before_reply=False, most=120):
  """Run a step of keep.sh for no ask."""
  def made(got):
    if got[0]: raise Refused(got[1].strip()[-300:] or f"git ended with {got[0]}")
    return got[1]
  return call("bash", _line(step, *words), stdin, most, place, made=made, before_reply=before_reply)

def _own(kind, command="", *_): return kind == "bash" and _MARK in command

async def _keep(kind, place="", row=0, hold=0):
  """Keep the files as they are now, when they can have changed since they were kept. No model is asked before that for so many seconds. What takes long is not tried again at once, so it takes a small part of the time: only a word of a person and a going back wait for no time."""
  b, row, place, began = me.rewind, row or loop().row, place or me.cwd, loop().time()
  off = b["off"].get(place, ["", 0])
  if off[1] > began and (kind != "ask" or off[2:] in ([], [b["works"]])): return  # a command can have begun a repository or taken files away: the next word of a person sees it, since a look after each command cost twenty programs in a folder that is never kept
  last, works = b["marks"][-1] if b["marks"] else None, b["works"]
  if last and last[2][3] == place and not b["dirty"]:
    if last[1] != kind: b["marks"].append([row, kind, last[2]])
    return
  if kind != "ask" and began < b.get("next", 0):  # who goes back to here has the changes of the agent alone taken back, as where a look came too late
    b["marks"].append([row, kind, ["", "", "", place, "furb had read them a short time before, and that took long"]])
    if kind == "rest" and b.get("base"): b["base"][2] = kind  # what somebody else changes from here on is no work of the agent
    return
  b["dirty"] = any(a.what[0] in ("bash", "write") and not _own(a.what[0], *a.what[1]) for a in calls.values())
  kept = ["", "", "", place]
  base = b.get("base") or ["", "", "rest", 0, False]  # the last tree that was read, also when that ended too late for a moment: so no change falls between two
  was = base[1] if base[0] == place and base[2] != "rest" and (base[4] or any(ran >= base[3] for ran in b.get("ran", [])[-1:])) else ""  # what changed at rest is of another hand
  works_on = b["dirty"]
  b["marks"].append([row, kind, kept])
  try:
    a = _shell("keep", place, *[was] * bool(was), before_reply=hold)
    got = (await a).split("\n")
    if len(got) < 6: raise Refused(got[0])
  except Refused as why: b["dirty"], b["off"][place], kept[4:] = True, [f"{why}", loop().time() + max(60, 20 * (loop().time() - began)), *[works] * f"{why}".startswith("no git")], [f"{why}"]
  else:
    b["off"].pop(place, None)
    b["next"] = loop().time() + 20 * took if (took := loop().time() - began) > 1 else 0  # on a busy machine fifteen agents in one folder read all of it at each reply, five at a time
    b["base"] = [place, got[-4], kind, row, works_on or works != b["works"]]
    if a.before_reply or works == b["works"]: kept[:] = [*got[-4:-1], place, got[-5]]
    else: b["dirty"], kept[4:] = True, ["work began before all of them were read", got[-4]]  # so what was read is of no moment

def _elsewhere(at):
  """Whether a file that last changed then was changed by another hand. The clock of a disk is some hundredths of a second behind, and one that tells whole seconds alone gets two."""
  b, near = me.rewind, 0.05 if at % 1 else 2
  return at >= b["watch"] and not any(begin - near <= at and (len(ends) > 1 or at <= ends[0] + (near if ends[0] % 1 else 2)) for begin, *ends in b["spans"])

@on("done")
def _ends(id, value=None, error=None, *_):
  """A command that left a part of it running goes on changing files, so its time has no end."""
  _wrote(id, value, error)
  for one in [one for one in me.rewind["spans"] if one[2:] == [id]]:
    if not (isinstance(value, list) and any("still runs" in f"{told}" for told in value[3:])): one[1:] = [_now()]

def _names(text):
  """The state of each path that differs, from what git diff-tree -z writes."""
  rows = text.split("\0")[:-1]
  return dict(zip(rows[1::2], rows[::2]))

def _open():
  """The writes that still run: whether they reach their file is not known, so nobody takes them back."""
  return {id: [*one[:2], False, None] for id, one in me.rewind.get("going", {}).items() if id in calls}

async def _unwrite(to, undo, why):
  """With no copy of all files from then each write of this agent is taken back by itself, as far as its lines still stand. What was taken back by then and stood at that row comes again, so it is undone the same way."""
  went, left, turns = {}, [], {}
  b = me.rewind["wrote"] = me.rewind.get("wrote", {}) | _open()
  for id, (path, at, *_) in b.items():
    if (now := _there(id)) != _there(id, to): turns.setdefault((not now, _place(path, at)), (path, []))[1].append(id)
  if not turns: return f"The files stay as they are, since furb has no copy of them from then{why}."
  await _keep("ask", me.cwd, undo, hold=120)  # so going back can be undone
  for (back, _), (path, ids) in sorted(turns.items(), key=lambda one: one[0][0]):
    try: await revert(" ".join(ids), back); went[path] = ids
    except Refused as x: left.append(f"{x}.")
  if went: left.insert(0, f"Files restored: {_few(went)}. furb has no copy of all files from then{why}, so only what the agent wrote went back, and what a command changed stays.")
  return "\n".join(left)

async def _restore(to, undo, put=True):
  """Put each file back that changed since a row while this agent worked, and say what came of it. What changed while it was at rest is of another hand, and stays. With put=False it only names what changed."""
  b = me.rewind
  then = [kept for row, _, kept in b["marks"] if row <= to][-1:]
  if to <= b["since"] or then and not then[0][0]:
    why = "" if to <= b["since"] else f": {''.join(then[0][4:5]) or 'it went back before all of them were read'}"
    return await _unwrite(to, undo, why) if put else f"The files stay as they are, since furb has no copy of them from then{why}."
  b["off"].clear(); b["dirty"] = True
  unread = {}  # why the files of a place could not be read now: what stands there has no copy, so nothing goes over it
  for place in dict.fromkeys([me.cwd, *(kept[3] for *_, kept in b["marks"])]):
    b["dirty"] = True; await _keep("ask", place, undo, hold=120)
    if not (now := b["marks"][-1][2])[0]: unread[place] = now[4]
  told, stay, marks = [], [], [m for m in b["marks"] if m[2][0]]
  for top in dict.fromkeys(m[2][2] for m in marks):
    here = [m for m in marks if m[2][2] == top]
    at = max((i for i, m in enumerate(here) if m[0] <= to), default=0)
    was, now, places, pairs = here[at][2], here[-1][2], {m[2][3] for m in here}, []
    if why := next((unread[place] for place in unread if place in places), ""): told.append(f"The files in {top} stay as they are, since furb cannot copy them as they are now, and going back would lose that: {why}."); continue
    for a, z in zip(here[at:], here[at + 1:]):
      if a[1] == "rest" and a[2][0] != z[2][0]: pairs += a[2][0], z[2][0]  # where the files of a rest could not be read, the time of each change tells whose it is
    then, here_now = ({*"".join(kept[4:]).split("\t")} - {""} for kept in (was, now))
    apart = [one.split(" ")[1] for one in here_now if one.endswith(" /")]
    if apart and put: told.append(f"Folders in {top} that are repositories of their own, {apart[0]} of them, stay as they are: furb keeps the files of the repository that an agent works in.")
    large = {one.split(" ", 2)[2] for one in then ^ here_now if not one.endswith(" /")}
    if not put:
      change = _names(await _shell("differs", top, was[0], now[0], before_reply=True)) if was[0] != now[0] else {}
      if change or large: told.append(f"Changed in {top} since then: {_few([*(path + {'A': ' (new)', 'D': ' (deleted)'}.get(how, '') for path, how in change.items()), *sorted(large)])}.")
      if was[1] != now[1]: told.append(f"HEAD was {was[1][:10] or 'none'} then and is {now[1][:10] or 'none'}.")
      continue
    if large: told.append(f"These are new to git and over 20 MB, so furb keeps no copy of them, and they stay as they are: {_few(sorted(large))}.")
    if was[0] == now[0]: continue
    others = _names(await _shell("differs", top, *pairs, before_reply=True)) if pairs else {}
    change = _names(await _shell("differs", top, now[0], was[0], before_reply=True))
    mine = {path: how for path, how in change.items() if path not in others}
    there = [path for path, how in mine.items() if how != "A"]  # one that is gone has no time
    times = (await _shell("times", top, top, stdin="".join(path + "\0" for path in there), before_reply=True)).split() if there else []
    away = [path for path, at in zip(there, times) if _elsewhere(float(at))]
    for path in away: del mine[path]
    listed = lambda how: "".join(path + "\0" for path, one in mine.items() if (one == "D") == how)
    if gone := listed(True): await _shell("drop", me.cwd, top, stdin=gone, before_reply=True)
    if there := listed(False): await _shell("put", top, was[0], stdin=there, before_reply=True)
    if mine: told.append(f"Files restored in {top}: {_few(mine)}.")
    if left := [path for path in change if path in others]: told.append(f"These stay as they are, since they also changed while you were at rest: {_few(left)}.")
    if away: told.append(f"These stay as they are, since no command or write of yours ran when they last changed: {_few(away)}.")
    if was[1] != now[1]: told.append(f"Commits stay in git: HEAD was {was[1][:10] or 'none'} then and is {now[1][:10] or 'none'}.")
    stay += [f"/{top}/{path}" for path in [*away, *(path for path in change if path in others)]]
  if not put: return "\n".join([*told, DONE]) if told else "The files stay as they are, and none changed since then."
  if not unread: b.setdefault("turns", []).extend([[loop().row, id, _there(id, to)] for id, (path, at, *_) in b.get("wrote", {}).items() if _there(id) != _there(id, to) and not any(one.endswith("/" + _place(path, at).lstrip("./~")) for one in stay)])
  b["dirty"] = True
  await _keep("ask", hold=120)
  if not told and b["off"].get(me.cwd): return f"The files stay as they are, since furb has no copy of them: {b['off'][me.cwd][0]}."
  return "\n".join(told) or "No file had changed."

def _since(row, ran=None):
  """How many commands of this agent ran since a row, those that it went back from too: what they did is done."""
  return sum(one >= row for one in (me.rewind.get("ran", []) if ran is None else ran))

def _stays(n): return f"{n} command{'s' * (n != 1)} ran since. What {'they' if n != 1 else 'it'} changed elsewhere stays.\n" if n else ""

def _few(paths): return ", ".join([*paths][:12]) + f" and {len(paths) - 12} more" * (len(paths) > 12)

DONE = "The files stay so: this work is done, though you know nothing of it. Look at these files before you go on, and do none of it again."
_coming = asyncio.Lock()  # held while files come back, and one that the source of a copy holds is let go by nobody
@on("created")
def _anew(*_):
  global _coming
  _coming = asyncio.Lock()
async def _restored(to, undo, put=True):
  try:
    async with _coming:
      me.rewind["spans"].append(own := [_now(), _now()])  # what it puts back is no change of another hand
      try: return await _restore(to, undo, put)
      finally: own[1] = _now()
  except Refused as why: return f"Not each file is as it was then: {why}"

async def _go(to, note, files, past, copy):  # talk is a verb of the engine
  row, undo, own = re.search(r"\d+$", to), loop().row, program.get()
  if not row or not 0 < int(row[0]) <= undo: raise Refused(f"{to} names no moment of yours. rewind() lists those at which someone spoke to you")
  row = int(row[0])
  if copy: return await talk(copy, begin={"model": me.model, "given": {"by": me.name}, "source": me.name, "before": row})
  if not (files or past): raise Refused("nothing is left to take back: files and talk are both off")
  if not past: await asyncio.gather(*[a for a in calls.values() if _own(a.what[0], *a.what[1])], return_exceptions=True)
  # With the talk nothing is waited for before the call: what a person sends meanwhile would stand in the way that is left, and nobody would answer it. A look that this cuts was of work that is looked at again
  if not past: return f"{(told := await _restored(row, undo))}\n{_stays(_since(row))}{f'rewind({undo}, talk=False) undoes it.' * ('Files restored' in told)}".strip()
  await call("back", row, me.model, {"to": row, "undo": undo, "note": note, "files": files, "marks": me.rewind["marks"], "wrote": {id: one for id, one in (me.rewind.get("wrote", {}) | _open()).items() if _row(id) > row}, "turns": me.rewind.get("turns", []), "ran": me.rewind.get("ran", []), "spans": me.rewind["spans"], "watch": me.rewind["watch"], "who": asking.get().who, "said": next((said for at, _, said in me.rewind["said"] if at == row), ""), "again": row == me.rewind.get("undo"), "undos": [*me.rewind.get("undos", []), undo], "about": own, "by": asking.get().id,
    "stays": {name: next((f() for f in hooks["leaves"] if f.__module__ == name), None) for name in kits}})

def _stood_at(to, given):
  """Where the agent stands again, in words of a person."""
  said = given.get("said")
  return "Restored what was rewound" if to in given.get("undos", ()) else f"Rewound to before {'“' + said[:60] + '…' * (len(said) > 60) + '”' if said else f'row {to}'}"

async def _switched(stays):
  """What a person set stays as he set it, since it is no part of the talk: the kits that are on, and what each of them gave at "leaves". Those that are here come first, so none of it is late for a reply."""
  for name, was in sorted(stays.items(), key=lambda one: one[0] not in kits):
    try: name in kits or await call("kit", name, before_reply=True)
    except Refused as why: to_inbox("back", f"The kit {name} is off now: {why}"); continue
    for f in [f for f in hooks["leaves"] if f.__module__ == name and was is not None]: f(was)

@on("back")
async def _came(to, given):
  """Here again: the files follow, and then who asked for it hears."""
  if not given: return
  ran = given.get("ran", [])
  me.rewind |= {"marks": given["marks"], "wrote": me.rewind.get("wrote", {}) | given.get("wrote", {}), "turns": [*given.get("turns", [])], "ran": ran, "spans": given.get("spans", []), "watch": given.get("watch", _now()), "dirty": True, "undo": given["undo"], "undos": given.get("undos", [])}  # undos: each row that brings back a way, also one left long ago
  for one in me.rewind["spans"]:
    if one[2:] and int(re.sub(r"\D", "", one[2])) >= to: one[1:] = [_now()]  # what ran since then is stopped by now
  await _switched(given.get("stays", {}))
  hears = lambda told: given["who"] and send("say", given["who"], given["about"], f"{_stood_at(to, given)}. {told}", False)  # how to undo it stands in the window, where he presses it
  told, again = "The files stay as they are.", given.get("again")
  if not given["files"]: hears(told)  # he chose that, and the names are for the agent, which no longer knows its work
  if given["files"] or not again: told = await _restored(given["to"], given["undo"], given["files"])
  if not again: told = f"{told}\n{_stays(_since(given['to'], ran))}".strip()
  to_inbox("back", f"{told}\nrewind({given['undo']}) undoes it.\n{given['note']}".strip())
  if given["files"]: hears(told)
  if given["note"] or not given["who"]:
    asks["room"].unread, asks["room"].idle = True, 0

@on("message", "ask")
async def _said(who, to, about, *text):
  """Each message is a moment of its own. A person can have changed files before it."""
  if to == "@people": return
  b = me.rewind
  if who[0] == "@":
    new = b.setdefault("new", {})
    if turn := next((t for t in reversed(inbox) if t[0].startswith(who)), None): new[loop().row] = [who, turn, to, text[0]]
    for old in [*new][:-9]: del new[old]
  b["said"].append([loop().row, who, " ".join((text[0] if text and isinstance(text[0], str) else about).split())[:200]])
  b["dirty"] = True
  by = who if len(text) == 1 else text[-1]  # an ask names itself first and who asks last
  await _keep("ask" if by[:1] == "@" else "reply", hold=int(len(b["off"].get(me.cwd, "yes")) > 2))  # a repository that takes longer is read beside the reply, and counts when that is done before the first work

@on("done")
def _failed(id, value=None, error=None):
  """A reply of which no program came: its reason stands in the past under its name, and nobody read what it was asked."""
  if error and id[:5] == "reply" and not getattr(names.get(id), "parts", True): me.rewind["failed"] = [*me.rewind.get("failed", [])[-20:], id]

@on("call")
async def _did(kind, *words):
  if kind in ("bash", "write") and not _own(kind, *words):
    me.rewind["dirty"] = True
    if one := next((a for a in reversed([*calls.values()]) if a.by and a.what == (kind, words)), None):  # what a kit runs for itself is no work of the agent
      if kind == "write" and one.kit not in kits: _writes(one.id, *words)
      me.rewind["works"] += 1
      me.rewind["spans"].append([_now(), 0, one.id])
      if len(me.rewind["spans"]) > 3000: del me.rewind["spans"][:1000]; me.rewind["watch"] = me.rewind["spans"][0][0]
      if kind == "bash": me.rewind.setdefault("ran", []).append(loop().row)
  if kind == "reply" or kind == "first_programs" and words[0] not in (*_START, "answer()"): await _keep("reply")  # those with which furb begins an agent only look

@on("rest")
async def _rests():
  """A rest that falls while files come back is one only after that: what came back would be the change of another hand, and no more go back again."""
  works = me.rewind["works"]
  async with _coming:
    if works == me.rewind["works"]: await _keep("rest")
