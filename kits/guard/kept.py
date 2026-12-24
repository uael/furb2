"""kept.py walls KEEP...: what macOS must refuse so that no command reads or writes what a person keeps from agents.
kept.py looks: from {"keeps": [...], "paths": [...]} on stdin, those of the paths that he keeps, as JSON.
A path that begins with ~ or / is that one place. Each other one is a name that is kept in every folder, such as .env or config/keys. * is any text in a name."""
import json, os, re, sys

def true(path):
  """The path without links and in the letters that the disk has, since Secret and secret are one file on a Mac."""
  path = os.path.realpath(path)
  if not os.path.exists(path): return path if os.path.dirname(path) == path else os.path.join(true(os.path.dirname(path)), os.path.basename(path))
  if sys.platform != "darwin": return path
  import fcntl
  try: at = os.open(path, 0x8000 | os.O_NONBLOCK)  # O_EVTONLY: it opens to ask, so a pipe holds nothing up
  except OSError: return path
  try: return os.fsdecode(fcntl.fcntl(at, 50, bytes(1024)).split(b"\0")[0]) or path  # F_GETPATH
  finally: os.close(at)

def meant(path):
  home = os.environ.get("FURB_HOME") or "~/.furb"
  return os.path.expanduser(home + path[10:] if path[:10] == "$FURB_HOME" else path)

def rule(keep):
  """The expression for one keep, in the few signs that both Python and macOS read alike."""
  keep = meant(keep.rstrip("/") or "/")
  if keep[0] == "/": first, star, rest = keep.partition("*"); held = first.rpartition("/"); keep = os.path.join(true(held[0] or "/"), held[2]) + star + rest if star else true(keep)
  return ("^" if keep[0] == "/" else "/") + "".join("[^/]*" if c == "*" else "." if c == '"' else "[" + c + "]" if c in ".+?$(){}|[" else "\\" + c if c in "]^\\" else c for c in keep) + "(/|$)"

if __name__ == "__main__":
  if sys.argv[1] == "walls": print("".join('(deny file-read-data file-write* (regex #"%s"))' % rule(k) for k in sys.argv[2:] if k.strip()))
  else:
    said = json.load(sys.stdin); rules = [rule(k) for k in said["keeps"] if k.strip()]
    print(json.dumps([p for p in said["paths"] if "://" not in p and any(re.search(r, true(meant(p))) for r in rules)]))
