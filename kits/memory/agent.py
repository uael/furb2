"""memory: the AGENTS.md and CLAUDE.md of your folder and those above, and what others change in the files that you read."""
import hashlib, posixpath
FIRST = ["await rules()"]
vars(me).update({"rules": {}, "had": {}, "wrote": [], "below": [], "last": 1e12} | vars(me))

async def rules():
  """The rules that hold in me.cwd. Those of a folder below come with your first write there, which is refused once."""
  me.rules = await _new({})
  for path, text in me.rules.items(): print(f"{path}\n{text}")
  return f"Folders below have rules too: {', '.join(dict.fromkeys(posixpath.dirname(one).removeprefix(me.cwd + '/') for one in me.below))}" if me.below else None

async def _new(known):
  new, me.below = await call("look", "memory", "now", [me.cwd, me.wrote, settings["files"], {path: hashlib.sha256(text.encode()).hexdigest() for path, text in known.items()}])
  return new

def _whole(path): return path if path[:1] == "~" else posixpath.normpath(posixpath.join(me.cwd, path))

def write(path, text=None):
  at, whole = posixpath.dirname, _whole(getattr(path, "path", path))
  near = [one for one in me.below + me.wrote if whole.startswith(at(one) + "/")]
  last = [one for one in near if one in me.below and at(one) == max(map(at, near), key=len)]
  if not last: return below["write"](path, text)
  me.wrote = [*me.wrote, *last][-6:]
  start(_changed)
  raise Refused(f"Nothing is written: {', '.join(last)} says how to work there, and you read it now. Then write again")

@on("done")
def _reads(id, value, *_):
  if value and getattr(calls.get(id), "made", 0) is Text and calls[id].show:
    me.had = dict([*me.had.items(), (_whole(value[0]), value[-1])][-50:])
    if value[2:]: start(_changed)  # somebody else wrote there too

@on("say")
async def _changed(*_):
  if "first" in running: return
  running["first memory"] = asyncio.current_task()
  away, me.last = loop.time() - me.last, loop.time()
  if away > 3600: tell("away", f"{away / 3600:.0f} h went by since somebody spoke")
  try:
    known = me.had | me.rules
    for path, new in (await _new(known)).items():
      old = known.get(path)
      (me.had if path in me.had and path not in me.rules else me.rules)[path] = new
      if old is not None:
        rows = [*difflib.unified_diff(old.split("\n"), new.split("\n"), lineterm="", n=0)][2:]
        mine = [text.split("\n") for one, text in me.had.items() if path in me.rules and one.endswith(path.lstrip("~"))]
        if mine and all(row[0] == "@" or (row[1:] in mine[0]) == (row[0] == "+") for row in rows): continue  # its own change
        new = "It changed:\n" + "\n".join(rows)
      tell(path, shorten(new, 4000 if old else 40000), "reply" if path in me.wrote and old is None else "")
  finally: running.pop("first memory", None)
