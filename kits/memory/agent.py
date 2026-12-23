"""memory: the AGENTS.md, else CLAUDE.md, of each folder that you work in and of those above. You read each whole once, then what changed of it."""
# What follows is in no text that you read at your start. await read("furb:kits/memory/agent.py", span()) shows it.
import hashlib, itertools, pathlib
held, seen, tops = vars(me).setdefault("memory", ({}, {}, {}))
unread = vars(me).setdefault("memory_unread", {})  # of each path the first part that stood in no turn yet, and the text before it
order, last = itertools.count(1), {}  # two looks can run at once, so each text has the number of the look that asked for it

@on("created", "kit", "ask", "message", "forget")
async def look(*words):
  """Tell what is new, changed or forgotten."""
  if words[1:2] == ("@people",): return
  follow("", "_")
  places = [f"{top}/{name}.md" for top in ("~/.agents", "~/.claude", *tops) for name in ("CLAUDE", "AGENTS", "CLAUDE.local", "AGENTS.local")]
  there = dict(await files([path + "*" for path in places], most=1, before_reply=True))  # a star minds the case
  paths = [*{path.replace("CLAUDE.", "AGENTS."): path for path in places if path in there}.values()]
  mine, known = next(order), {**seen}
  known.update(await files(paths, {path: hashlib.sha256(text.encode()).hexdigest() for path, text in known.items()}, before_reply=True))
  for path in paths:
    if path in known and mine > last.get(path, 0): seen[path], last[path] = known[path], mine
  for path, (part, old) in [*unread.items()]:
    if any(part is t for t in inbox): continue
    del unread[path]
    if not any(part is t for t in history): held[path] = old  # a copy leaves to its source what was not read
  for path in [*held]:
    if not in_history(path): del held[path]
  for path in [*held, *paths]:
    old, new = held.get(path), seen.get(path)
    if new != old and (old or new not in held.values()):
      held[path] = new
      to_inbox("from " * bool(old) + path, "\n".join(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=1)) if old else new)
      unread.setdefault(path, (inbox[-1], old))

@on("call")
def follow(kind, path="", *_):
  was = len(tops)
  if kind in ("", "read", "write"): tops.update(dict.fromkeys(pathlib.PurePath(me.cwd * (path[:1] != "~"), path).parents[::-1]))
  if kind and len(tops) > was: return look()
