"""memory: the AGENTS.md files of each folder that you work in. You read each one whole once, and later only what changed of it."""
import difflib, hashlib
held, been = vars(me).setdefault("held", {}), vars(me).setdefault("been", ["."])

@on("born", "prompt", "say", "compact")
async def look(*_):
  """Ask for the files of all folders where you have been. Only those that are new, changed or gone from your past come back."""
  whole = {name for name, text in turns + news if text[:15] != "now changed by\n"}
  for path in held.keys() - whole: del held[path]
  known = {path: hashlib.sha256(text.encode()).hexdigest() for path, text in held.items()}
  for path, text in await act("memory", been, known, me.cwd, first=True):
    old = held.get(path)
    if old == text: continue
    held[path] = text
    say(path, text if old is None else "now changed by\n" + "\n".join(difflib.unified_diff(old.splitlines(), text.splitlines(), lineterm="", n=1)))

@on("act")
def follow(kind, path="", *_):
  folder = str(path).rpartition("/")[0] or "."
  if kind in ("read", "write", "edit") and folder not in been:
    been.append(folder)
    return look()
