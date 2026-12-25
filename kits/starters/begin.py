#!/usr/bin/env python3
"""begin: a session of its own, in a new folder, in which the kept run plays. It runs beside a window, in the folder that this kit keeps for the person, and gets the session of that window.
It tells its steps as {"now": words}, then {"begun": id}, or {"why": words} when it could not."""
import json, os, subprocess, sys, time
import shop

def tells(**words): print(json.dumps(words), flush=True)

def furb(*words):
  furb_ = os.path.abspath(os.path.join("..", "..", "sessions", sys.argv[1], ".build", "furb"))  # a tree that plays its own texts has none there
  got = subprocess.run([furb_ if os.path.exists(furb_) else os.environ.get("FURB_BIN") or "furb", *words], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
  if got.returncode: raise OSError(got.stderr.strip()[-400:] or "furb " + " ".join(words)[:80] + " failed")
  return got.stdout.strip()

try:
  folder = os.path.abspath(os.path.join(time.strftime("%Y-%m-%d-%H%M%S"), "shop"))
  os.makedirs(folder)
  tells(now="Making a small project with four bugs")
  try: shop.made(folder)
  except FileNotFoundError: raise OSError("it needs git, which is not on this machine")
  except subprocess.CalledProcessError as x: raise OSError("git said: " + x.stderr.decode(errors="replace").strip()[-300:])
  tells(now="Opening its session")
  id = furb("sessions", "new", folder)
  sets = lambda key, value: furb("--in", id, "config", "--session", key, value)
  for key in ("learn.on", "wishes.on", "projects.names"): sets("kits." + key, "false")  # each asks a model of its own accord, and the kept run holds no answer for it
  sets("kits.starters.runs", '[{"name": "demo", "back": ' + json.dumps(sys.argv[1]) + "}]")
  sets("model", "demo/sonnet")
  furb("sessions", "rename", id, "Demo")
  furb("--in", id, "say", shop.SAYS)
  tells(begun=id)
except OSError as x: tells(why=str(x))
