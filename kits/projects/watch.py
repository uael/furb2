#!/usr/bin/env python3
"""watch: the sessions of other machines, as furb lists them there. It runs beside a window, where the person sits, until what it reads ends.

Its words are names of machines. Those with a program in the folder `ways` of furb, which goes there in the place of ssh, join them by themselves, and leave with it. After each change it writes
{"sessions": [row, ..], "wrong": [[machine, why, "away", when it last answered or null], ..], "ways": [machine, ..]}: a row is one of `furb sessions --json` with its `machine`, and with all that leads
to it as its id, `<id> <machine>:<folder>`. Each machine is asked by a link of its own, so one that sleeps holds up no other."""
import datetime, json, os, subprocess, sys, tempfile, threading, time

# A login with no PATH of a person finds the furb that ran last there, by the link that each daemon keeps.
THERE = """exec sh -c 'f=$(command -v furb) || f=${FURB_HOME:-$HOME/.furb}/furb; [ -x "$f" ] || { echo "no furb ran there yet" >&2; exit 127; }; exec "$f" sessions --json --watch'"""
SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3", "-o", "ClearAllForwardings=yes", "--"]
WAYS = os.path.join("..", "..", "ways")  # it runs in state/projects of the home of furb
AGAIN = 30  # seconds until one that is away is asked again

asked = [one for one in sys.argv[1:] if one[:1] != "-"]  # a name is never an option of ssh
known, away, seen, last, speaks = {}, {}, {}, [None], threading.Lock()


def ways():
  """The machines that a program leads to. One with a dot is that of somebody else, whose list is for him alone."""
  try: return sorted(one for one in os.listdir(WAYS) if "." not in one)
  except OSError: return []


def tells(machine="", rows=(), why=""):
  with speaks:
    if machine: known[machine], away[machine] = rows, why
    if machine and not why: seen[machine] = time.time()
    led = ways(); names = [*dict.fromkeys([*asked, *led])]
    now = json.dumps({"sessions": [row for name in names for row in known.get(name) or []], "wrong": [[name, away[name], "away", seen.get(name)] for name in names if away.get(name)], "ways": led})
    if now != last[0]: print(now, flush=True)
    last[0] = now


def watches(machine):
  while machine in (led := ways()) or machine in asked:
    with tempfile.TemporaryFile("w+") as said:
      link = subprocess.Popen([os.path.join(WAYS, machine)] if machine in led else [*SSH, machine, THERE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=said, text=True, bufsize=1)  # its stdin stays open, since the list there ends with it
      if machine in led:
        try: link.stdin.write('{"sessions": true}\n')
        except OSError: pass  # it ended already, and says why
      for line in link.stdout:
        try: told = json.loads(line)
        except ValueError: continue  # what a login says before
        if not isinstance(told, dict): continue
        if told.get("seen"): seen.setdefault(machine, datetime.datetime.strptime(told["seen"][:19] + "+0000", "%Y-%m-%dT%H:%M:%S%z").timestamp())
        if "sessions" in told: tells(machine, [{**row, "id": f"{row['id']} {machine}:{row['folder']}", "machine": machine} for row in told["sessions"]], "")
      link.wait(); said.seek(0)
      tells(machine, [], (said.read().strip().splitlines() or ["the link ended"])[-1])
    time.sleep(AGAIN)
  runs.discard(machine)


runs = set()
def finds():
  while True:
    for one in {*asked, *ways()} - runs: runs.add(one); threading.Thread(target=watches, args=(one,), daemon=True).start()
    tells(); time.sleep(2)
threading.Thread(target=finds, daemon=True).start()
sys.stdin.read()
