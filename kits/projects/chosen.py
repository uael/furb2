#!/usr/bin/env python3
"""chosen: what this person chose for his sessions and agents. It runs beside a window, where he sits, and all his windows share what it keeps.

It reads lines of JSON and answers each with one. {} asks alone. {"act": word, "id": id, "name": text} does one thing before that, where id is a session, or an agent as
session/name. pin, unpin, group, aside, beside, renamed, carry, order, seen and came write into chosen.json, and all others ask furb about a session: those of one session go one after the other, and none waits for
another session. The answer is {"chosen": {"pinned": [ids], "groups": {id: name}, "grouped": [ids]}}, where grouped has the ids of groups in the order in which he put them there, with why when the act failed, with begun, the id of a session that began in the folder id, or in none, and what stands in "carried" for it is the draft that goes along, and with gone, the name that came with the act, once a session is in the trash."""
import concurrent.futures, fcntl, json, os, re, shlex, subprocess, sys, threading, time


def chosen():
  try:
    with open("chosen.json") as file: return json.load(file)
  except (OSError, ValueError): return {}


def keep(act, id, name):
  """Two windows can choose at once, so each reads and writes under one lock."""
  with open("chosen.lock", "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    now = chosen()
    pinned, groups, away = now.get("pinned", []), now.get("groups", {}), now.get("aside", [])  # away: the agents that he archived
    if act in ("pin", "unpin"): pinned = [one for one in pinned if one != id] + [id] * (act == "pin")
    if act == "group": groups = {**{one: said for one, said in groups.items() if one != id}, **({id: name} if name else {})}
    if act in ("aside", "beside", "pin", "group"): away = [one for one in away if one != id] + [id] * (act == "aside")  # who gives one a place wants to see it
    if act == "order": now["order"] = [*(one for one in name if one not in now.get("order", [])), *now.get("order", [])][:1000]
    if act == "carry": now["carried"] = {**{one: said for one, said in now.get("carried", {}).items() if one != id}, **({id: name} if name else {})}
    if act == "seen": now["seen"] = dict([*((one, at) for one, at in now.get("seen", {}).items() if one != id), (id, time.time())][-1000:])
    if act == "came": now["came"] = dict([*((one, was) for one, was in now.get("came", {}).items() if one != id), (id, [name, time.time()])][-1000:])  # from which session he went there
    # Each window that is open there tells of a new name, so all but the first find nothing to do.
    if act == "renamed" and (id in pinned or id in groups or id in away): pinned, away, groups = *([name if one == id else one for one in those if one != name] for those in (pinned, away)), {name if one == id else one: said for one, said in groups.items() if one != name}
    with open("chosen.new", "w") as file: json.dump({**now, "pinned": pinned, "groups": groups, "aside": away}, file)
    os.replace("chosen.new", "chosen.json")


def furb(*words):
  """What furb says, and why when it refuses. The furb of the session of this window is the one that serves it now."""
  own = os.path.abspath(os.path.join("..", "..", "sessions", sys.argv[1], ".build", "furb"))  # a tree that plays its own texts has none there
  last = os.path.abspath(os.path.join("..", "..", "furb"))  # the link that each daemon keeps, for a window on another machine
  got = subprocess.run([own if os.path.exists(own) else os.environ.get("FURB_BIN") or (last if os.path.exists(last) else "furb"), *words], stdin=subprocess.DEVNULL, capture_output=True, text=True)
  return got.stdout, got.stderr.strip() if got.returncode else ""


# A login with no PATH of a person finds the furb that ran last there. Behind a new session it gives the list too, which knows the folder of one that began with none, so that takes one login.
THERE = """f=$(command -v furb) || f=${FURB_HOME:-$HOME/.furb}/furb; [ -x "$f" ] || { echo "no furb ran there yet: install it there and start it once" >&2; exit 127; }
case $1:${2-} in new:"~"*) d=$HOME${2#\\~}; set -- new "$d";; esac
"$f" sessions "$@" && { [ "$1" != new ] || "$f" sessions --json; }"""


def there(machine, *words):
  """An act of `furb sessions` on another machine: the lines that it said, and why when it refused. It asks no question, since nobody sees its terminal."""
  way = os.path.join("..", "..", "ways", machine)  # a program that goes there in the place of ssh
  if os.path.isfile(way): got = subprocess.run([way], input=json.dumps({"sessions": words}) + "\n", capture_output=True, text=True)
  else: got = subprocess.run(["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-o", "ClearAllForwardings=yes", "--", machine, shlex.join(["sh", "-c", THERE, "sh", *words])], stdin=subprocess.DEVNULL, capture_output=True, text=True)
  rows = [line for line in got.stdout.splitlines() if line.strip()]  # a login can say something before
  why = json.loads(rows[-1]).get("why") if rows and rows[-1][:1] == "{" else ""
  if not why and got.returncode: why = (got.stderr.strip().splitlines() or ["the link ended"])[-1].split(" port 22: ")[-1].removeprefix("furb: ")  # the notice has the name already, and one row
  return rows, why or ""


def far(machine, folder):
  """Begin a session on another machine, for all that leads there: its id, the machine and the folder."""
  rows, why = there(machine, "new", *[folder] * bool(folder))
  if not why and rows and rows[-1][:1] != "{": more, why = there(machine, "--json"); rows += more
  if why: return "", why
  one = next((one for one in json.loads(rows[-1])["sessions"] if one["id"] == rows[-2].strip()), None) if len(rows) > 1 else None
  return (f"{one['id']} {machine}:{one['folder']}", "") if one else ("", "it began and is not in the list there")


def tells(**more):
  now = chosen()
  with speaks: print(json.dumps({"chosen": {**now, "grouped": [*now.get("groups", {})]}, **more}), flush=True)


def does(act, id, name):
  at, _, away = id.partition(" ") if act in ("rename", "archive", "remove") else (id, "", "")  # one of another machine has machine:folder behind a blank
  if away:
    _, why = there(away.partition(":")[0], act, *["--json"] * (act == "remove"), at, *[name] * (act == "rename"))
    if act == "remove" and not why: return tells(gone=name)
    return tells(**({"why": f"{away.partition(':')[0]}: {why}"} if why else {}))
  at, _, agent = id.partition("/") if act != "begin" else (id, "", "")  # a talk beside others in its session
  if agent:
    _, why = furb("--in", at, "say", {"rename": f"/rename {agent} {name}", "stop": f"/stop agent={agent}"}.get(act, f"/{act} {agent}"))
    if act == "rename" and not why: keep("renamed", id, f"{at}/{name}")
  elif act == "rename": _, why = furb("sessions", "rename", id, name)
  elif act == "archive": _, why = furb("sessions", "archive", id)
  elif act == "stop": _, why = furb("--in", id, "stop")
  elif act == "begin":
    away = re.fullmatch(r"([^-/~:\s][^/:\s]*):(.*)", id)  # machine:folder, as furb takes it
    if away: id = away[2]
    said, why = far(away[1], id) if away else furb("sessions", "new", *[os.path.expanduser(id)] * bool(id))
    if not why:
      if name: keep("carry", said.split()[-1], name)  # an id, or machine:folder
      return tells(begun=said.strip())
    why = f"No session began{f' on {away[1]}' if away else ''}: " + why.removeprefix("furb: ")
  elif act == "home":  # from another machine back to the session of this one that he left, or to a new one once that is gone
    said, why = furb("sessions", "--json")
    if not why and not any(one["id"] == id and not one.get("gone") for one in json.loads(said)["sessions"]): id, why = furb("sessions", "new")
    if not why:
      if name: keep("carry", id.strip(), name)
      return tells(begun=id.strip())
  elif act == "remove":
    said, why = furb("sessions", "remove", "--json", id)
    why = why or json.loads(said).get("why", "")
    if not why: return tells(gone=name)
  else: _, why = furb("--in", id, "say", f"/{act} main")  # a word without a name goes to whom he spoke last. The first agent hears this one by each later name, and all that it began are held with it
  tells(**({"why": why} if why else {}))


WRITES = "pin", "unpin", "group", "aside", "beside", "renamed", "carry", "order", "seen", "came"
speaks, lines = threading.Lock(), {}
for line in sys.stdin:
  said = json.loads(line)
  act, id, name = (said.get(word, "") for word in ("act", "id", "name"))
  if act in WRITES: keep(act, id, name)
  if act in ("", *WRITES): tells()
  else: lines.setdefault(id, concurrent.futures.ThreadPoolExecutor(1)).submit(does, act, id, name)
