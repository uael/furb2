"""memory: the AGENTS.md and CLAUDE.md of your folder and those above, and what others change in the files that you read."""
import hashlib, posixpath
FIRST = ["await rules()"]
vars(me).update({"rules": {}, "files": {}, "wrote": [], "below": [], "waits": {}, "places": ["~", "."], "checked": 0, "last": 1e12} | vars(me))
_one, _count = asyncio.Lock(), itertools.count()

async def rules():
  """The rules that hold in me.cwd. Those of a folder below come with your first write there, which waits until you read them."""
  me.rules = {path: text for path, (text, _) in (await _look({}))[0].items()}
  for path, text in me.rules.items(): print(f"{_short(path)}\n{text}")
  return f"Folders below have rules too: {', '.join(dict.fromkeys(posixpath.dirname(one).removeprefix(_full('.') + '/') for one in me.below))}" if me.below else None

async def _look(rules):
  digests = lambda those: {path: hashlib.sha256(text.encode()).hexdigest() for path, text in those.items()}
  new, changed, me.below, *me.places = await call("look", "memory", "now", [me.cwd, me.wrote, settings["files"], digests(rules), digests({path: text for path, (text, _) in me.files.items()})])
  me.checked = loop.time()
  return new, changed

def _full(path): return posixpath.normpath(posixpath.join(me.places[1], me.cwd, re.sub("^~(?=/)", me.places[0], path)))
def _short(path): return path.replace(_full(".") + "/", "./", 1).replace(me.places[0] + "/", "~/", 1)
def _rows(old, new): return "It changed:\n" + "\n".join([*difflib.unified_diff(old.split("\n"), new.split("\n"), lineterm="", n=0)][2:])

def write(path, text=None):
  at, whole = posixpath.dirname, _full(getattr(path, "path", path))
  near = [one for one in me.below + me.wrote if whole.startswith(at(one) + "/")]
  last = [one for one in near if one in me.below and at(one) == max(map(at, near), key=len)]
  a = below["write"](path, text)
  if last and program.get()[:5] == "reply":
    me.wrote = [*me.wrote, *last][-6:]
    pause(a.id)
    start(_after, a.id, last)
  return a

async def _after(id, last):
  await _changed()
  known = all(any(me.rules.get(one, "") in text for _, text in history[:me.sent]) for one in last)
  me.waits[id] = 0 if known else loop.row
  if not known: tell("memory", f"{id} waits for the rules of its folder. It goes by itself once your next reply has run, unless that says stop({id!r})", "reply")
  _goes(0)

def _goes(row):
  for id in [id for id, told in me.waits.items() if told <= row]:
    del me.waits[id]
    if id in held: resume(id)

@on("done")
async def _ended(id, value, error, *_):
  a = calls.get(id)
  if value and getattr(a, "made", 0) is Text and a.show:
    me.files.pop(path := _full(value[0]), None)
    me.files = dict([*me.files.items(), (path, (value[-1], a.program or id))][-50:])
    if value[2:]: start(_changed)  # somebody else wrote there too
  if loop.time() - me.checked > 60:
    me.checked = loop.time()
    start(_tells)
  if id[:5] == "reply" and not error and me.waits:
    if id in running: await asyncio.wait([running[id]], timeout=5)
    _goes(int(id[5:]))

@on("say")
async def _said(*_):
  away, me.last = loop.time() - me.last, loop.time()
  if away > 3600: tell("away", f"{away / 3600:.0f} h went by since somebody spoke")
  await _changed()

async def _changed():
  """No model is asked before what is new stands there."""
  running[own := f"first memory{next(_count)}"] = asyncio.current_task()
  try: await _tells()
  finally: running.pop(own, None)

async def _tells():
  if "first" in running: return  # that one reads all rules
  async with _one:  # of two looks at once the older one would have the last word
    there = {who.split()[-1] for who, _ in history}
    me.files = {path: one for path, one in me.files.items() if one[1] in there}  # what a cut took away is no news
    had = {**me.files}
    new, changed = await _look(me.rules)
    for path, (text, own) in new.items():
      old, me.rules[path] = me.rules.get(path), text
      if not own: tell(_short(path), _rows(old, text) if old and text else text or "It is gone, and what it said holds no more", "reply" if path in me.wrote and not old else "")
    me.rules = {path: text for path, text in me.rules.items() if text}
    rest, room = [], 4000 - sum(len(text) for _, text in history[me.sent:] if text[:11] == "It changed:")  # letters for one turn
    for rows, path in sorted(((_rows(had[path][0], text), path) for path, text in changed.items() if me.files.get(path) is had[path]), key=lambda one: len(one[0])):
      room -= len(rows)
      if room < 0: rest.append(_short(path))
      else: tell(_short(path), rows)
      me.files[path] = changed[path], had[path][1]
    if rest: tell("memory", f"Changed too, so read one again before you build on it: {', '.join(rest)}")
