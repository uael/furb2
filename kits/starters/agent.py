"""starters: for a person whose furb does not work as it should: say("/doctor", about="/") opens the list of what is wrong, with one press for each repair.
/import takes over what another program holds in a project."""

# What follows is in no text that you read at your start. await read("furb://kits/starters/agent.py", span()) shows it.
COMMANDS = dict.fromkeys("mend_setting take_import leave_import undo_import propose_import import_session".split(), "")
WORDS = {"mend_setting": {"key": "", "file": "file"}}
import hashlib, json, shlex, tomllib

def _path(line):
  """The names that lead to a table or to a value, as its line writes them, in quotes or not."""
  at, path = tomllib.loads(line), []
  while isinstance(at, dict) and at: name, at = next(iter(at.items())); path.append(name); at = at[0] if isinstance(at, list) and at else at
  return path

def _parts(text):
  """Each table and each value of a file as (its names, its first line, its last), as a person wrote them."""
  rows, table, n = text.split("\n"), [], 0
  while n < len(rows):
    line = rows[n].strip()
    if not line or line[0] == "#": n += 1; continue
    if line[0] == "[": table = _path(rows[n]); yield table, n, n; n += 1; continue
    for last in range(n, len(rows)):
      try: tomllib.loads("\n".join(rows[n:last + 1])); break
      except tomllib.TOMLDecodeError: continue
    name = re.match(r"""\s*(?:"(?:[^"\\]|\\.)*"|'[^']*'|[^"'=])+=""", rows[n])
    yield [*table, *_path(name[0] + " 0")], n, last
    n = last + 1

def _own(path): return path[2:] if path[:1] == ["project"] else path  # the part of a file for one folder

def _without(at, key, top=True):
  """What a file says with all that stands at a key taken away."""
  if not isinstance(at, dict): return at
  got = {name: _without(one, key[1:] if [name] == key[:1] else [], False) if name != "project" or not top else {folder: left for folder, part in one.items() if (left := _without(part, key, False)) != {}} for name, one in at.items() if [name] != key}
  return {name: one for name, one in got.items() if one != {}}

async def mend_setting(key, file):
  """Make a setting that furb does not know into a comment, so that nothing of the file is lost, as mend_setting("kits.skins", "~/.config/furb/furb.toml"). A part, such as a kit that is gone, takes all of its settings along."""
  text = await read(file)
  want = key.split(".")
  try: was, those = tomllib.loads(text), [(first, last) for path, first, last in _parts(text) if _own(path)[:len(want)] == want]
  except tomllib.TOMLDecodeError as no: raise Refused(f"{file} cannot be read at all: {no}. Mend that line first") from None
  if not those: raise Refused(f"{key} stands nowhere in {file}")
  lines = {n for first, last in those for n in range(first, last + 1)}
  new = "\n".join("# " + row if n in lines and row.strip() else row for n, row in enumerate(text.split("\n")))
  if _without(tomllib.loads(new), []) != _without(was, want): raise Refused(f"{key} stands in {file}:{those[0][0] + 1} together with other settings, so take it out by hand")
  await write(text.replace(text, new))
  await reload()
  return f"{key} is a comment in {file} now, at line {', '.join(str(first + 1) for first, _ in those)}"

# /import

_KEYS = "kits.guard.rules", "kits.guard.on", "kits.guard.keeps", "kits.guard.others", "kits.mcp.on", "kits.mcp.servers", "kits.memory.also"  # those of KEYS_ in window.py

def _sha(text): return None if text is None else hashlib.sha256(text.encode()).hexdigest()

async def _value(key):
  """What a setting holds now, and the file that gives it. One that this furb does not have is None."""
  try: said = (await config(key)).split("\n")[0]
  except Refused: return [None, ""]
  told, _, source = said.rpartition("  (")
  if not told: return [None, ""]
  value = tomllib.loads(told)
  for part in key.split("."): value = value[part]
  return [value, "" if source == "default)" else source[:-1].rpartition(":")[0]]

async def _says(program, asks, most=60):
  """What a program of this folder prints for these words, in the folder of the session."""
  got = await call("bash", f"python3 -B {shlex.quote(settings['folder'])}/{program}", json.dumps(asks), most, ".", made=lambda got: json.loads(got[1]) if not got[0] else {"why": got[1]})
  if "why" in got: raise Refused(got["why"])
  return got

async def _found(more=()):
  """What look.py tells of the folder of this session, by the settings of now."""
  keys = [*dict.fromkeys([*_KEYS, *more])]
  held = dict(zip(keys, await asyncio.gather(*map(_value, keys))))
  got = await _says("look.py", {"part": "project", "keys": held})
  got["held"] = held
  return got

async def _keep(got, record):
  text = json.dumps(record, ensure_ascii=False, indent=1)
  await call("write", got["record"], text, ".", got["base"])
  got["kept"], got["base"] = record, _sha(text)

async def _text(path): return next(iter((await call("files", [path], {}, 0, ".", made=lambda got: [text for _, text in got]))), None)

_OURS = ".furb/furb.toml"
async def _clears(got):
  """Once nothing is taken any more, a file of settings that began with the first yes goes too when it holds nothing. So the folder brings nothing again, and nobody is asked for a yes to it."""
  if got["kept"]["taken"] or not got["kept"].get("made") or (text := await _text(_OURS)) is None: return
  values = lambda one: any(map(values, one.values())) if isinstance(one, dict) else True
  if not values(tomllib.loads(text)): await _puts(_OURS, text, None)

async def _puts(path, old, new):
  """A file from one text to another, None for no file. What somebody else wrote there meanwhile stays, and that is told."""
  if (now := await _text(path)) == new: return
  if now != old: raise Refused(f"{path} was changed since")
  if new is not None: return await call("write", path, new, ".", _sha(old))
  await call("bash", f'rm -f -- {shlex.quote(path)} && at={shlex.quote(path)} && while at=$(dirname -- "$at") && [ "$at" != . ]; do rmdir -- "$at" 2>/dev/null || break; done', "", 30, ".", made=lambda got: got)

async def _sets(key, value, place):
  """A setting at its place. None takes it out there."""
  await config(key, "default" if value is None else value, place=place)

async def _waits(): return "\n.furb waits\n" in "\n" + await config("trust")

def _his(what):
  if hearer(asking.get()).who[:1] != "@": raise Refused(f"a person {what}, by /import. What you propose stands there for him: propose_import()")

async def _takes(got, one):
  """Do what one proposal says and nothing else. The record comes first, so a kill in the middle leaves what undo needs, and what fails puts back what went before it."""
  if await _waits(): raise Refused(f"{one['title']}: what stands in .furb of this folder waits for a yes first: /config trust shows it")
  first = got["kept"]["taken"].get(one["id"], {"sets": [], "files": {}})  # taken before, and its source changed since
  was = {(key, place): before for key, place, before, _ in first["sets"]}
  sets = [[key, place, was.get((key, place), got["held"].get(key, [None])[0]), value] for key, value, place in one["sets"]]
  sets = [each for each in first["sets"] if (each[0], each[1]) not in {(key, place) for key, place, *_ in sets}] + sets
  files = {**first["files"], **{path: [first["files"].get(path, [old])[0], new] for path, (old, new) in one["files"].items()}}
  record = got["kept"] if got["kept"]["taken"] else {**got["kept"], "made": await _text(_OURS) is None}
  await _keep(got, {**record, "left": [id for id in record["left"] if id != one["id"]], "taken": {**record["taken"], one["id"]: {"title": one["title"], "at": one["at"], "sets": sets, "files": files, "proposed": got["kept"]["proposed"].get(one["id"])}}})
  done = []
  try:
    for path, (old, new) in one["files"].items(): await _puts(path, old, new); done.append(lambda path=path, old=old, new=new: _puts(path, new, old))
    for key, value, place in sorted(one["sets"], key=lambda each: each[0][-3:] != ".on" or each[1] is not True if one["files"] else 0):  # a new kit that goes on takes the folder with its files as they are now, and before that no other setting goes in
      await _sets(key, value, place); done.append(lambda key=key, place=place: _sets(key, was.get((key, place)), place))
  except Refused as why:
    for back in reversed(done): await back()
    await _keep(got, record)
    raise Refused(f"{one['title']}: {why}") from None
  if one["id"] in got["kept"]["proposed"]: await _keep(got, {**got["kept"], "proposed": {id: each for id, each in got["kept"]["proposed"].items() if id != one["id"]}})

async def take_import(which, at=""):
  """Take what /import showed, each as id:sha with the digest of what was shown, so nothing is written that he did not see."""
  _his("takes it")
  got, said, some = await _found(), [], False
  if new := {key for one in got["kept"]["proposed"].values() for key, *_ in one["sets"]} - {*_KEYS}: got = await _found(new)
  for id, _, sha in (word.partition(":") for word in which.split()):
    one = next((one for one in [*got["found"], *got["left"]] if one["id"] == id), None)
    if not one: said.append(f"{id} is no longer proposed"); continue
    if sha != one["sha"]: said.append(f"{one['title']}: it changed since you saw it, so look at it again"); continue
    try: await _takes(got, {**one, "at": at}); said.append(f"{one['title']}: taken"); some = True
    except Refused as why: said.append(str(why))
  if not some: raise Refused(".\n".join(said))
  return ".\n".join(said) + ". /import undo takes it back"

async def leave_import(id, on=True):
  """Leave a proposal of /import out. on=False brings it back."""
  _his("leaves it")
  got = await _found()
  await _keep(got, {**got["kept"], "left": [one for one in got["kept"]["left"] if one != id] + [id] * on})
  return f"{id} is {'left out' if on else 'proposed again'}"

async def undo_import(id=""):
  """Take back what /import wrote, one by its id or all of it, the last first. What somebody changed since stays as it is, and is named."""
  _his("takes it back")
  got = await _found()
  taken = got["kept"]["taken"]
  if id and id not in taken: raise Refused(f"{id} was not taken here. Taken: {', '.join(taken) or 'nothing'}")
  if not taken: raise Refused("nothing of this folder was taken over yet: /import shows what can be")
  if await _waits(): raise Refused("what stands in .furb of this folder waits for a yes first, and till then none of its settings holds: /config trust shows it")
  stays, those = [], [id] if id else [*reversed(taken)]
  for key, place, before, after in [each for one in those for each in reversed(taken[one]["sets"])]:  # every setting goes before the first file: with a file less .furb waits for a yes, and then no setting can be read or changed
    now = (await _value(key))[0]
    if now == before: continue
    if now != after: stays.append(key); continue
    await _sets(key, None, place)
    if before is not None and (await _value(key))[0] != before: await _sets(key, before, place)
  files = [each for one in those for each in taken[one]["files"].items()]
  gone = {m[1] for path, (before, _) in files if before is None and (m := re.fullmatch(r"\.furb/kits/([^/]+)/kit\.toml", path))}
  if gone and (text := await _text(_OURS)): await _puts(_OURS, text, re.sub(rf"(?m)^\[kits\.({'|'.join(gone)})\]\n+(?=\[|\Z)", "", text))  # its empty part would name a kit that is no more
  for path, (before, after) in files:
    try: await _puts(path, after, before)
    except Refused: stays.append(path)
  again = {one: taken[one]["proposed"] for one in those if taken[one].get("proposed")}  # what an agent proposed stands there again, as what the folder gives does
  await _keep(got, {**got["kept"], "proposed": {**again, **got["kept"]["proposed"]}, "taken": {name: each for name, each in taken.items() if name not in those}})
  await _clears(got)
  said = f"{taken[id]['title'] if id else 'All that was taken over'} is taken back"
  return said + (f". Somebody changed this since, so it stays: {'; '.join(stays)}" if stays else "") + (". .furb is another one now, so furb asks for your yes to it once more" if await _waits() else "")

async def propose_import(id, title, why, files: dict = {}, sets: dict = {}):
  """Lay one change before the person in /import, with its difference: he takes it, has it changed or leaves it, and until then nothing is written. The same id replaces it.
  files is {path: its whole new text}, below .furb/kits/ or in the folder of a skill that stands. sets is {key: value}, such as {"kits.prettier.on": True}, which each new kit in .furb/kits needs. The skill import-project says what is worth it."""
  if not re.fullmatch(r"[a-z][a-z0-9_-]*", id) or id in ("rules", "servers", "instructions"): raise Refused(f"{id!r} is no id for it: take small letters, and none of rules, servers and instructions")
  if not files and not sets: raise Refused("it changes nothing: give files, sets or both")
  if bad := [path for path in files if ".." in path.split("/") or not (path.startswith(".furb/kits/") or path[:1] not in "/~" and (m := re.match(r"(.*?/skills/[^/]+)/.", path)) and await _text(m[1] + "/SKILL.md") is not None)]: raise Refused(f"/import writes below .furb/kits/ or beside a SKILL.md that stands, and not {', '.join(bad)}. A setting goes into sets")
  for path, text in files.items():
    if path[-3:] == ".py": compile(text, path, "exec")
  new = {path.split("/")[2] for path in files if path.startswith(".furb/kits/")}
  if lacks := [name for name in new if f"kits.{name}.on" not in sets and (await _value(f"kits.{name}.on"))[0] is None]: raise Refused(f"the kit {lacks[0]} would stay off: give sets={{'kits.{lacks[0]}.on': True}} with it")
  if wrong := [key for key in sets if key[5:-3] not in new and (await _value(key))[0] is None]: raise Refused(f"furb has no setting {wrong[0]}")
  got = await _found()
  await _keep(got, {**got["kept"], "left": [one for one in got["kept"]["left"] if one != id], "proposed": {**got["kept"]["proposed"], id: {"title": title, "why": why, "files": files, "sets": [[key, value, "project"] for key, value in sets.items()]}}})
  return f"{title} stands in /import, and nothing is written before he takes it."

async def import_session(id=""):
  """Go on with a session that somebody had in this folder with Claude Code, as if it had been yours: in your next turn you read what the person said there, what was answered, which files changed and what is left open. All of it stands in files that you can search. id is how its id begins, and with none you read which there are. A second time brings what is new since."""
  me.imported = held = getattr(me, "imported", {})  # the last row that was read of each
  since = next((last for one, last in held.items() if id and one.startswith(id)), "")
  got = await _says("session.py", {"id": id, "to": "$TMPDIR/../../.furb/from", "since": since}, 600)
  if "sessions" in got: return "\n".join(f"{one['id'][:8]}  {one['title']}: {one['last'][:100]}" for one in got["sessions"]) or "No session of Claude Code stands for this folder."
  p = hearer(asking.get()); mine = bool(p) and p.who[:1] == "@"
  him = p.who if mine else next((name.split()[0] for name, _ in reversed(history) if name[:1] == "@"), "@person")
  for name, text in got["parts"]: to_inbox(him if name == "@" else name, text, 1 << 30)
  held[got["id"]] = got["last"]
  said = f"“{got['title']}” of {got['program']} goes on here{' with what is new since' * got['again']}: {got['his']} message{'s' * (got['his'] != 1)} of {'yours' if mine else 'a person'} from {got['began']} to {got['ended']}, and {got['files'] or 'no'} changed file{'s' * (got['files'] != 1)}. All that was said and done stands in " + (f"[talk.md]({got['talk']})" if mine else got["talk"])
  if not mine: return said
  return said + "." + "\n\nYour last message there has no answer yet: say “go on”, and it gets one." * got["waits"] + (f"\n\nIts last answer there:\n\n{shorten(got['said'], 3000)}" if got["said"] and not got["waits"] else "")
