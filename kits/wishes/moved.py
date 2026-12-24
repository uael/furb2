"""moved.py FOLDER HERE: the list of wishes of a project that was moved or renamed goes along to HERE, and its folder of before is printed. Beside each list stands whose it is."""
import glob, hashlib, json, os, subprocess, sys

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

def main(folder, here):
  here = os.path.join(os.environ.get("FURB_HOME") or os.path.expanduser("~/.furb"), "wishes/at", here)
  own, mark = whose(folder), os.path.join(here, "folder.json")
  if not os.path.exists(os.path.join(here, "list.toml")):
    gone = [*left(os.path.dirname(here))]
    same = [one for one in gone if one[1]["is"] == own["is"]] or [one for one in gone if own["from"] and one[1]["from"] == own["from"]]
    if len(same) != 1: return
    try: os.rename(same[0][0], here)
    except OSError: return  # words of his stand here already, or another agent took it
    print(same[0][1]["folder"])
  elif os.path.exists(mark): return
  with open(mark + ".part", "w") as file: json.dump(own, file)
  os.replace(mark + ".part", mark)

main(*sys.argv[1:])
