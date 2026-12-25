#!/usr/bin/env python3
"""watch: the sessions of other machines, as furb lists them there. It runs beside a window, where the person sits, until what it reads ends.

Its words are names of machines. After each change it writes {"sessions": [row, ..], "wrong": [[machine, why, "away", when it last answered or null], ..]}: a row is one of `furb sessions --json`
with its `machine`, and with all that leads to it as its id, `<id> <machine>:<folder>`. Each machine is asked by a link of its own, so one that sleeps holds up no other."""
import json, subprocess, sys, tempfile, threading, time

# A login with no PATH of a person finds the furb that ran last there, by the link that each daemon keeps.
THERE = """exec sh -c 'f=$(command -v furb) || f=${FURB_HOME:-$HOME/.furb}/furb; [ -x "$f" ] || { echo "no furb ran there yet" >&2; exit 127; }; exec "$f" sessions --json --watch'"""
SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3", "-o", "ClearAllForwardings=yes", "--"]
AGAIN = 30  # seconds until one that is away is asked again

known, away, seen, last, speaks = {}, {}, {}, [None], threading.Lock()


def tells(machine, rows, why):
  with speaks:
    known[machine], away[machine] = rows, why
    if not why: seen[machine] = time.time()
    now = json.dumps({"sessions": [row for name in sys.argv[1:] for row in known.get(name) or []], "wrong": [[name, away[name], "away", seen.get(name)] for name in sys.argv[1:] if away.get(name)]})
    if now != last[0]: print(now, flush=True)
    last[0] = now


def watches(machine):
  while True:
    with tempfile.TemporaryFile("w+") as said:
      ssh = subprocess.Popen([*SSH, machine, THERE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=said, text=True)  # its stdin stays open, since the list there ends with it
      for line in ssh.stdout:
        try: rows = json.loads(line)["sessions"]
        except (ValueError, KeyError, TypeError): continue  # what a login says before
        tells(machine, [{**row, "id": f"{row['id']} {machine}:{row['folder']}", "machine": machine} for row in rows], "")
      ssh.wait(); said.seek(0)
      tells(machine, [], (said.read().strip().splitlines() or ["the link ended"])[-1])
    time.sleep(AGAIN)


for one in dict.fromkeys(sys.argv[1:]):
  if one[:1] != "-": threading.Thread(target=watches, args=(one,), daemon=True).start()  # a name is never an option of ssh
sys.stdin.read()
