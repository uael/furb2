#!/usr/bin/env python3
"""hosts: the machines that the ssh of this person knows by a name, and those on which he began or opened a session, as {"hosts": [name, ..], "been": [name, ..], "ways": whether
programs of furb lead to others}.
It reads ~/.ssh/config with the files that this includes, and asks no machine. A name as its word is kept as one where he has been, and -name is forgotten.

A pattern is no machine, and neither is a host at which the user is git."""
import fcntl, glob, json, os, sys

SSH = os.path.expanduser("~/.ssh")


def rows(path, deep=0):
  try:
    with open(path, errors="replace") as file: lines = file.read().splitlines()
  except OSError: return
  for line in lines:
    word, _, rest = line.strip().replace("=", " ", 1).partition(" ")
    word, rest = word.lower(), rest.strip().replace('"', "")
    if word == "include" and deep < 4:
      for one in rest.split():
        for each in sorted(glob.glob(os.path.join(SSH, os.path.expanduser(one)))): yield from rows(each, deep + 1)
    elif word in ("host", "match", "user"): yield word, rest


hosts, last = {}, []
for word, rest in rows(os.path.join(SSH, "config")):
  if word == "user":
    if rest == "git":
      for one in last: hosts.pop(one, None)
  else:
    last = [one for one in rest.split() if not set(one) & set("*?!:/")] if word == "host" else []
    hosts.update(dict.fromkeys(last))
with open("been.lock", "w") as lock:
  fcntl.flock(lock, fcntl.LOCK_EX)
  try:
    with open("been.json") as file: been = json.load(file)
  except (OSError, ValueError): been = []
  had = [*been]
  for word in sys.argv[1:]: been = [one for one in been if one != word.lstrip("-")] + [word] * (word[:1] != "-")
  if been != had:
    with open("been.new", "w") as file: json.dump(been, file)
    os.replace("been.new", "been.json")
print(json.dumps({"hosts": [*hosts], "been": been, "ways": os.path.isdir("../../ways")}), flush=True)
