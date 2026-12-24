#!/usr/bin/env python3
"""look: how full the processors are and which commands of furb fill them, as JSON for the window. One `ps` tells it."""
import json, os, re, subprocess

KEEPS = re.compile(r" keep (.+)/([^/]+)/jobs/([^/ ]+)$")  # the program of furb that holds a command, above all that the command started

def main():
  here = os.path.realpath(os.environ.get("FURB_SESSION", "."))
  said = subprocess.run(["ps", "-axo", "pid=,ppid=,pcpu=,command="], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20).stdout.decode(errors="replace")
  rows = {pid: (over, float(share.replace(",", ".")), command) for pid, over, share, command in (one.split(None, 3) for one in said.splitlines() if len(one.split(None, 3)) == 4)}
  took = {}
  for pid, (over, share, _) in rows.items():
    holds = []
    while over in rows and over != pid: holds, over = [*holds, *filter(None, [KEEPS.search(rows[over][2])])], rows[over][0]
    if holds:  # a command can begin a furb of its own, as a check does: the outermost one of this session counts, else the outermost of all
      held = [one for one in holds if os.path.realpath(one[1]) == here] or holds
      took[held[-1].groups()] = took.get(held[-1].groups(), 0) + share / 100
  cores, used = os.cpu_count() or 1, sum(share for _, share, _ in rows.values()) / 100
  those = sorted(([agent, name, round(n, 1)] for (place, agent, name), n in took.items() if os.path.realpath(place) == here), key=lambda one: -one[2])
  others = sum(n for (place, *_), n in took.items() if os.path.realpath(place) != here)
  print(json.dumps({"cores": cores, "used": round(used, 1), "full": used >= .9 * cores, "those": those[:3], "others": round(others, 1)}))

main()
