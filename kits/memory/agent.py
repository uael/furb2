"""memory: the AGENTS.md, else CLAUDE.md, of each folder that you work in and of those above. You read each whole once, then what changed of it."""
# What follows is in no text that you read at your start. await read("furb:kits/memory/agent.py", span()) shows it.
import hashlib, itertools, pathlib
held, seen, tops = vars(me).setdefault("rules", ({}, {}, {}))
order, last, fresh = itertools.count(1), {}, []  # two looks can run at once, so each text has the number of the look that asked for it

@on("created", "kit", "ask", "message", "forget", "back")
async def look(*words):
  """Tell what you lack, of all folders."""
  if str(words[1:2])[2:3] == "@": return
  follow("", "_")
  await _tell(["~/.agents", "~/.claude", *tops])

@on("call")
def follow(kind, path="", *_):
  """The folders that a step brings are looked at together, and no other."""
  if kind not in ("", "read", "write"): return
  new = [top for top in map(str, pathlib.PurePath(me.cwd * (path[:1] != "~"), path).parents[::-1]) if top not in tops]
  tops.update(dict.fromkeys(new))
  if kind and new: fresh.extend(new); return _tell(fresh)

async def _tell(folders):
  places = [f"{top}/{name}.md" for top in folders for name in ("CLAUDE", "AGENTS", "CLAUDE.local", "AGENTS.local")]
  fresh.clear()
  if not places: return
  there = dict(await files([path + "*" for path in places], most=1, before_reply=True))  # a star minds the case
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
