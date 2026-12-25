#!/usr/bin/env python3
"""What a person sent in the other sessions of a project, for the arrow up and the grey rest in a new one, and whether an agent there has read a message. It only reads.

stdin: {"marks": [folders], "cell": [9, 18]} for the logos of projects in cells of so many pixels, as logos.py makes them, or {"who": "@ann", "but": a pattern of what stays out, such as a key}. It prints {"said": [[text, id of the session], ..]}, the newest first and each text once. {"read": [session, agent, who wrote, when]} gives {"read": "read"}, "queued" while no reply of that agent began behind the message, "" before it came, and null where nothing tells it. It runs on the python3 of the machine, 3.9 on macOS."""
import json, os, pathlib, re, sqlite3, sys, time

MANY, MOST = 500, 200_000  # texts, and letters of all of them
LAST = 5  # seconds: of a project with many long logs come those of the sessions that moved last

def project(folder):
  """The one folder of all worktrees of a repository, and outside of git the folder itself, as `furb sessions` tells it."""
  folder, home = pathlib.Path(os.path.realpath(folder)), pathlib.Path(os.path.realpath(pathlib.Path.home()))
  for root in (folder, *folder.parents):
    if root == home: break
    git = root / ".git"
    if not git.exists(): continue
    if git.is_file(): git = root / git.read_text().partition("gitdir:")[2].strip()
    try: shared = git / (git / "commondir").read_text().strip()
    except OSError: shared = git
    shared = pathlib.Path(os.path.realpath(shared))
    return shared.parent if shared.name == ".git" else shared
  return folder

def moved(log): return max(one.stat().st_mtime for one in (log, log.with_name("log-wal")) if one.exists())

def sent(log, who):
  """What he typed into the input for one agent, and the Python that he ran there, each with its time. What a kit brought from elsewhere, as words at a line or from a phone, says about what it is. The past that a copy has from its source is left out."""
  db = sqlite3.connect("file:%s?mode=ro" % str(log).replace("%", "%25").replace("?", "%3f").replace("#", "%23"), uri=True, timeout=1)
  born = (db.execute("select row from log where key = (select made from life)").fetchone() or (0,))[0]
  for at, said in db.execute("select at, said from entry where kind in ('message', 'command') and row > ? and undone is null and json_extract(said, '$[1]') = ? order by row desc limit ?", (born, who, MANY)):
    kind, _, *words = json.loads(said)
    if kind == "message" and not words[1] and words[2].strip(): yield at, words[2].strip()
    if kind == "command" and words[0].startswith("/run "): yield at, words[0].strip()

def elsewhere(own, who, but, until):
  """All of it, the newest first. What stays out is sought here and not in the window: over all these letters that takes longer than a key may wait."""
  here, got = project((own / "folder").read_text().strip()), []
  rooms = [room for room in own.parent.glob("[!.]*") if room != own and (room / "folder").is_file() and (said := (room / "folder").read_text().strip()) and project(said) == here]
  for log in sorted((log for room in rooms for log in room.glob("[!.]*/log")), key=moved, reverse=True):
    if time.monotonic() > until: break
    try: got += [(at, text, log.parent.parent.name) for at, text in sent(log, who)]
    except (OSError, ValueError, IndexError, sqlite3.Error): pass  # one that cannot be read brings nothing
  once, left = {}, MOST
  for _, text, id in sorted(got, reverse=True):
    if text in once or re.search(but, text): continue
    if (left := left - len(text)) < 0 or len(once) == MANY: break
    once[text] = id
  return [[text, id] for text, id in once.items()]

def read(own, id, agent, who, at):
  """How far a message to an agent of another session of this machine came."""
  log = next((log for room in own.parent.glob("[!.]*") if room.name.startswith(id) and (log := room / agent / "log").is_file()), None)
  if not log: return None
  db = sqlite3.connect("file:%s?mode=ro" % str(log).replace("%", "%25").replace("?", "%3f").replace("#", "%23"), uri=True, timeout=1)
  came = db.execute("select row from entry where kind = 'message' and at >= ? and json_extract(said, '$[1]') = ? order by row limit 1", (at - 1, who)).fetchone()
  return "" if not came else "read" if db.execute("select 1 from entry where kind = 'reply' and row > ? limit 1", came).fetchone() else "queued"

if __name__ == "__main__":
  asked = json.load(sys.stdin)
  if "read" in asked: sys.exit(print(json.dumps({"read": read(pathlib.Path(os.path.realpath(os.environ["FURB_SESSION"])), *asked["read"])})))
  if "marks" in asked: import logos; sys.exit(print(json.dumps({"marks": logos.logos(asked["marks"], asked["cell"])})))
  print(json.dumps({"said": elsewhere(pathlib.Path(os.path.realpath(os.environ["FURB_SESSION"])), asked["who"], asked["but"], time.monotonic() + LAST)}))
