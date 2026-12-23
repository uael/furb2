"""memory: the AGENTS.md files of each folder that you work in, and of those above it. You read each one whole once, and later only what changed of it."""
import difflib, hashlib, posixpath
held, been = vars(me).setdefault("held", {}), vars(me).setdefault("been", ["."])

def _places():
  """Where such a file can stand, the most general first."""
  tops = ["~/.agents"]
  for folder in been:
    parts = (folder if folder[0] == "~" else posixpath.normpath(posixpath.join(me.cwd, folder))).split("/")
    tops += ["/".join(parts[:n]) for n in range(1, len(parts) + 1)]
  return [*dict.fromkeys(f"{top}/{name}" for top in tops for name in ("AGENTS.md", "AGENTS.local.md"))]

@on("born", "kit", "prompt", "say", "forget")
async def look(*words):
  """Ask for those that are new, changed or gone from your past."""
  if str(words[1:2])[2:3] == "@": return
  whole = {name for name, text in turns + news if text[:15] != "now changed by\n"}
  for path in held.keys() - whole: del held[path]
  for path, text in await files(_places(), {path: hashlib.sha256(text.encode()).hexdigest() for path, text in held.items()}, first=True):
    old = held.get(path)
    if old == text: continue
    held[path] = text
    say(path, text if old is None else "now changed by\n" + "\n".join(difflib.unified_diff(old.splitlines(), text.splitlines(), lineterm="", n=1)))

@on("act")
def follow(kind, path="", *_):
  folder = str(path).rpartition("/")[0] or "."
  if kind in ("read", "write") and folder not in been:
    been.append(folder)
    return look()
