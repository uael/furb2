"""moved.py FOLDER HERE: the list of wishes of a project that was moved or renamed goes along to HERE, and its folder of before is printed. Beside each list stands whose it is."""
import json, os, sys
from look import HOME, before, whose

def main(folder, here):
  here = os.path.join(HOME, here)
  own, mark = whose(folder), os.path.join(here, "folder.json")
  if not os.path.exists(os.path.join(here, "list.toml")):
    found = before(own)
    if not found: return
    try: os.rename(found[0], here)
    except OSError: return  # words of his stand here already, or another agent took it
    print(found[1]["folder"])
  elif os.path.exists(mark): return
  with open(mark + ".part", "w") as file: json.dump(own, file)
  os.replace(mark + ".part", mark)

main(*sys.argv[1:])
