#!/usr/bin/env python3
"""places: where each session works, and what this person chose for his sessions. It runs beside a window, where he sits, and all his windows share what it keeps.

It reads lines of JSON and answers each with one. {"folders": [paths]} asks for all. {"act": word, "id": session, "name": text} does one thing before that: archive, restore, pin,
unpin and group write into chosen.json, and rename and stop ask furb. The answer is {"folders": {path: {"project": name, "branch": name}}, "chosen": {"archived": [ids],
"pinned": [ids], "groups": {id: name}}}, with why when the act failed. All worktrees of a repository have one project, and a folder outside of git is one with no branch."""
import fcntl, json, os, subprocess, sys


def first(path):
  try:
    with open(path) as file: return file.readline().strip()
  except (OSError, UnicodeDecodeError): return ""


def about(folder):
  at, home = folder, os.path.expanduser("~")
  while not os.path.exists(os.path.join(at, ".git")):
    at = os.path.dirname(at)
    if at in (home, os.path.dirname(at)): return {"project": os.path.basename(folder) or folder, "branch": ""}
  git = os.path.join(at, ".git")
  if os.path.isfile(git): git = os.path.join(at, first(git)[len("gitdir: "):])
  common, head = first(os.path.join(git, "commondir")), first(os.path.join(git, "HEAD"))
  root = os.path.dirname(os.path.realpath(os.path.join(git, common))) if common else at
  return {"project": os.path.basename(root), "branch": head[len("ref: refs/heads/"):] if head.startswith("ref: ") else head[:9]}


def chosen():
  try:
    with open("chosen.json") as file: return json.load(file)
  except (OSError, ValueError): return {}


def keep(act, id, name):
  """Two windows can choose at once, so each reads and writes under one lock."""
  with open("chosen.lock", "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    now = chosen()
    for word, on, off in (("archived", "archive", "restore"), ("pinned", "pin", "unpin")):
      if act in (on, off): now[word] = [one for one in now.get(word, []) if one != id] + [id] * (act == on)
    if act == "group": now["groups"] = {**{one: said for one, said in now.get("groups", {}).items() if one != id}, **({id: name} if name else {})}
    with open("chosen.new", "w") as file: json.dump(now, file)
    os.replace("chosen.new", "chosen.json")


def furb(*words):
  """What furb says when it refuses. The furb of the session of this window is the one that serves it now."""
  own = os.path.abspath(os.path.join("..", "..", "sessions", sys.argv[1], ".build", "furb"))  # a tree that plays its own texts has none there
  got = subprocess.run([own if os.path.exists(own) else os.environ.get("FURB_BIN") or "furb", *words], stdin=subprocess.DEVNULL, capture_output=True, text=True)
  return got.stderr.strip() if got.returncode else ""


folders = []
for line in sys.stdin:
  said, why = json.loads(line), ""
  folders = said.get("folders", folders)
  act, id, name = (said.get(word, "") for word in ("act", "id", "name"))
  if act == "rename": why = furb("sessions", "rename", id, name)
  elif act == "stop": why = furb("--in", id, "stop")
  elif act: keep(act, id, name)
  print(json.dumps({"folders": {one: about(one) for one in folders}, "chosen": chosen(), **({"why": why} if why else {})}), flush=True)
