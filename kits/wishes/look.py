#!/usr/bin/env python3
"""look: where the list of wishes of a project still stands after the project was moved, for a window that opens before any agent took it along. The folder of the project comes as JSON on stdin. It changes nothing."""
import glob, hashlib, json, os, subprocess, sys

HOME = os.path.join(os.environ.get("FURB_HOME") or os.path.expanduser("~/.furb"), "wishes/at")

def whose(folder):
  """What a project keeps through a move: on the same disk its own number there, and else the repository from which it came."""
  at, git = os.stat(folder), os.path.join(folder, ".git")
  origin = b""
  if there := os.path.exists(git):
    try: origin = subprocess.run(["git", "-C", folder, "config", "--get", "remote.origin.url"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired): pass
  return {"folder": folder, "is": f"{at.st_ino} {os.stat(git).st_ino if there else 0} {int(getattr(at, 'st_birthtime', 0))}", "from": hashlib.sha256(origin).hexdigest()[:16] if origin else ""}

def left(home):
  """Each list whose folder is gone."""
  for path in glob.glob(os.path.join(glob.escape(home), "*", "folder.json")):
    try:
      with open(path) as file: one = json.load(file)
      if os.path.exists(os.path.join(os.path.dirname(path), "list.toml")) and not os.path.isdir(one["folder"]): yield os.path.dirname(path), one
    except (OSError, ValueError, KeyError): pass  # another agent takes it at this moment

def before(own):
  """The folder of the one list that this project had at another place, with whose it is."""
  gone = [*left(HOME)]
  same = [one for one in gone if one[1]["is"] == own["is"]] or [one for one in gone if own["from"] and one[1]["from"] == own["from"]]
  return same[0] if len(same) == 1 else None

if __name__ == "__main__":
  found = before(whose(json.load(sys.stdin)))
  print(json.dumps({"list": f"$FURB_HOME/wishes/at/{os.path.basename(found[0])}/list.toml"} if found else {}))
