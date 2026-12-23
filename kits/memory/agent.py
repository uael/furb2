"""memory: the AGENTS.md, else CLAUDE.md, of each folder that you work in and of those above. You read each whole once, then what changed of it."""
# What follows is in no text that you read at your start. await read("furb:kits/memory/agent.py", span()) shows it.
import hashlib, itertools, pathlib
held, seen, tops = vars(me).setdefault("rules", ({}, {}, {}))
order, last = itertools.count(1), {}  # two looks can run at once, so each text has the number of the look that asked for it

@on("created", "kit", "ask", "message", "forget")
async def look(*words):
  """Tell what you lack."""
  if str(words[1:2])[2:3] == "@": return
  follow("", "_")
  places = [f"{top}/{name}.md" for top in ("~/.agents", "~/.claude", *tops) for name in ("CLAUDE", "AGENTS", "CLAUDE.local", "AGENTS.local")]
  there = dict(await files([path + "*" for path in places], most=1, before_reply=True))  # a star minds the case
  paths = [*{path.replace("CLAUDE.", "AGENTS."): path for path in places if path in there}.values()]
  mine, known = next(order), {**seen}
  known.update(await files(paths, {path: hashlib.sha256(text.encode()).hexdigest() for path, text in known.items()}, before_reply=True))
  for path in paths:
    if path in known and mine > last.get(path, 0): seen[path], last[path] = known[path], mine
  for told in held.values():
    while any(all(t is not part for t in history + inbox) for part, _ in told): told.pop()
  for path in paths:
    told, new = held.setdefault(path, []), seen.get(path)
    *_, (_, old) = (0, None), *told
    if new != old and (old or new not in [seen[p] for p in held if held[p]]):
      to_inbox("from " * bool(old) + path, "\n".join(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=1)) if old else new)
      told.append((inbox[-1], new))

@on("call")
def follow(kind, path="", *_):
  was = len(tops)
  if kind in ("", "read", "write"): tops.update(dict.fromkeys(pathlib.PurePath(me.cwd * (path[:1] != "~"), path).parents[::-1]))
  if kind and len(tops) > was: return look()
