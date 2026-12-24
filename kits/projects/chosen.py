#!/usr/bin/env python3
"""chosen: what this person chose for his sessions. It runs beside a window, where he sits, and all his windows share what it keeps.

It reads lines of JSON and answers each with one. {} asks alone. {"act": word, "id": session, "name": text} does one thing before that: pin, unpin and group write into
chosen.json, and all others ask furb. The answer is {"chosen": {"pinned": [ids], "groups": {id: name}}}, with why when the act failed."""
import fcntl, json, os, subprocess, sys


def chosen():
  try:
    with open("chosen.json") as file: return json.load(file)
  except (OSError, ValueError): return {}


def keep(act, id, name):
  """Two windows can choose at once, so each reads and writes under one lock."""
  with open("chosen.lock", "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    now = chosen()
    if act in ("pin", "unpin"): now["pinned"] = [one for one in now.get("pinned", []) if one != id] + [id] * (act == "pin")
    if act == "group": now["groups"] = {**{one: said for one, said in now.get("groups", {}).items() if one != id}, **({id: name} if name else {})}
    with open("chosen.new", "w") as file: json.dump(now, file)
    os.replace("chosen.new", "chosen.json")


def furb(*words):
  """What furb says when it refuses. The furb of the session of this window is the one that serves it now."""
  own = os.path.abspath(os.path.join("..", "..", "sessions", sys.argv[1], ".build", "furb"))  # a tree that plays its own texts has none there
  got = subprocess.run([own if os.path.exists(own) else os.environ.get("FURB_BIN") or "furb", *words], stdin=subprocess.DEVNULL, capture_output=True, text=True)
  return got.stderr.strip() if got.returncode else ""


for line in sys.stdin:
  said, why = json.loads(line), ""
  act, id, name = (said.get(word, "") for word in ("act", "id", "name"))
  if act == "rename": why = furb("sessions", "rename", id, name)
  elif act == "archive": why = furb("sessions", "archive", id)
  elif act == "stop": why = furb("--in", id, "stop")
  elif act in ("pause", "resume"): why = furb("--in", id, "say", "/" + act)
  elif act: keep(act, id, name)
  print(json.dumps({"chosen": chosen(), **({"why": why} if why else {})}), flush=True)
