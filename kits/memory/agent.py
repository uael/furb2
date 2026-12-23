"""memory: the AGENTS.md, else CLAUDE.md, of each folder that you work in and of those above. You read each whole once, then what changed of it."""
# What follows is in no text that you read at your start. await read("furb:kits/memory/agent.py", span()) shows it.
import hashlib, itertools, pathlib
held, seen, tops = vars(me).setdefault("rules", ({}, {}, {}))
order, last, fresh = itertools.count(1), {}, []  # two looks can run at once, so each text has the number of the look that asked for it

@on("ask", "message")
async def look(*words, up=0):
  """Tell what you lack, of all folders."""
  if str(words[1:2])[2:3] == "@": return
  follow("", "_")
  await _tell(["~/.agents", "~/.claude", *tops], up)

@on("created", "kit", "forget", "back")
async def look_above(*_): await look(up=12)  # so many folders above are looked for, and the disk gives their real names

@on("call")
def follow(kind, path="", *_):
  """The folders that a step brings are looked at together, and no other."""
  if kind not in ("", "read", "write"): return
  new = [top for top in map(str, pathlib.PurePath(me.cwd * (path[:1] != "~"), path).parents[::-1]) if top not in tops]
  tops.update(dict.fromkeys(new))
  if kind and new: fresh.extend(new); return _tell(fresh)

def _named(tops): return [f"{top}/{name}.md" for top in tops for name in ("CLAUDE", "AGENTS", "CLAUDE.local", "AGENTS.local")]

async def _tell(folders, up=0):
  folders = [*folders]; fresh.clear()
  if not folders: return
  there = dict(await files([path + "*" for path in _named(folders + ["/".join([".."] * n) for n in range(up, 0, -1)])], most=1, before_reply=True))  # a star minds the case
  above = [top for top in dict.fromkeys(path.rpartition("/")[0] for path in there) if top not in folders]
  tops.update(dict.fromkeys(above))
  places = _named(folders[:2] + above + folders[2:])
  paths = [*{path.replace("CLAUDE.", "AGENTS."): path for path in places if path in there}.values()]
  mine, known = next(order), {path: seen[path] for path in paths if path in seen}
  if paths: known.update(await files(paths, {path: hashlib.sha256(text.encode()).hexdigest() for path, text in known.items()}, before_reply=True))
  for path in places:
    if (path in known or path not in paths) and mine > last.get(path, 0): seen[path], last[path] = known.get(path, ""), mine  # "" when it is not there, or when another one stands before it
  for told in held.values():
    while any(all(t is not part for t in history + inbox) for part, _ in told): told.pop()
  for path in places:
    told, new = held.setdefault(path, []), seen.get(path, "")
    *_, (_, old) = (0, ""), *told
    if new != old and (old or new not in [seen[p] for p in held if held[p] and held[p][-1][1]]):
      to_inbox("from " * bool(old) + path, "\n".join(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=1)) if old and new else new or "It is gone, so what it said holds no more.")
      told.append((inbox[-1], new))
