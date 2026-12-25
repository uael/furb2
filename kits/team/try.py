#!/usr/bin/env python3
"""try.py [CASE..]: do heavy commands of several agents take turns, and is what costs the most told? Real processes, no model. Each case has a planted fault.

Each case names what must hold. With a planted fault in a copy of team.py the same case must break, or it proves nothing.
Linux is played in a container with git and procps, since the ps of BusyBox knows no -a, below a program that takes orphans by prctl(36, 1) and is not the first process: so a runner of checks stands. While the machines of GitHub are full, `python:3.10-slim` with git and procps plays it whole in a minute.
A case that wants a place held computes until then, since one that sleeps gives its place back, on a quiet Linux at once. Each step waits by until() for the file that the step before leaves: after a fixed time two programs began in any order."""
# /// script
# [tool.furb.team]
# when = "after"
# reads = ["kits/team"]
# ///
import concurrent.futures, json, os, pathlib, re, signal, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
ENV = {name: value for name, value in os.environ.items() if name[:4] != "GIT_"}

class Room:
  """A repository with a folder for each of its owners, and the program."""
  def __init__(self, at, text, owners=4):
    self.runs, self.bin = [], pathlib.Path(at) / "bin"
    self.env = {"PATH": f"{self.bin}:{ENV['PATH']}", "XDG_STATE_HOME": str(pathlib.Path(at) / "state")}
    self.bin.mkdir(); self.idle(0)
    self.at, self.program = pathlib.Path(at) / "work", pathlib.Path(at) / "team.py"
    self.program.write_text(text)
    self.at.mkdir()
    for n in range(owners): (self.at / f"p{n}").mkdir(); (self.at / f"p{n}/a").write_text("good\n")
    self.git("init", "-q", "-b", "main"); self.git("config", "user.email", "a@b"); self.git("config", "user.name", "a")
    self.git("add", "-A"); self.git("commit", "-q", "-m", "begin")
  def says(self, name, words):
    """A program of the system that says this."""
    (stand := self.bin / name).write_text(f"#!/bin/sh\nprintf '{words}\\n'\n"); stand.chmod(0o755)
  def idle(self, share): [self.says(name, f"us sy id 1m\\n9 9 0 1\\n9 9 {share} 1") for name in ("iostat", "vmstat")]
  def git(self, *words): return subprocess.run(["git", *words], cwd=self.at, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True).stdout.strip()
  def begin(self, *words, **given):
    run = subprocess.Popen([sys.executable, "-B", str(self.program), *map(str, words)], cwd=self.at, env={**ENV, **self.env, "TEAM_WHO": given.get("who", "")}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    run.stdin.write(json.dumps({k: v for k, v in given.items() if k != "who" or words[0] != "heavy"})); run.stdin.close(); run.stdin = None
    self.runs.append(run)
    return run

def until(so):
  """Wait for what a case rests on, 30 s at most: a fixed time is too short on a busy machine, and two that began at once then came in any order."""
  for _ in range(300):
    if so(): return
    time.sleep(.1)

def gone(room):
  """Another machine that gives no answer holds up one command, and not each: the next ones run here at once, and after a while one alone tries it again."""
  room.program.write_text(room.program.read_text().replace("SLOW, GONE = 20, 5 * 60", "SLOW, GONE = .5, 5 * 60"))
  log, there = room.at / "../log", room.bin / "away"; asked = lambda: log.read_text().count("asked")
  there.write_text(f"#!/bin/sh\necho asked >> {log}\n[ -e {log}.back ] || {{ sleep 1; exit 69; }}\n[ -e {log}.slow ] && sleep 4; sleep 1; bash -c \"$1\"\n"); there.chmod(0o755)
  begin = lambda: room.begin("heavy", 60, 4, command="echo ran", there=str(there)); ends = lambda run: run.communicate(timeout=30)[0][:4]  # it can say that it waited
  if (said := [ends(begin()) for _ in range(3)]) != ["ran\n"] * 3 or asked() != 1: return f"three commands say {said}, and it was asked {asked()} times"
  [pathlib.Path(f"{log}.{one}").touch() for one in ("back", "slow")]; long = lambda: (room.at / ".git/team/elsewhere.json").write_text('{"gone": 1}')
  long(); first = begin(); next((1 for _ in range(200) if asked() == 2 or time.sleep(.1)), 0); long(); second = begin()  # the first one still tries it, however long ago that began
  if (said := [ends(second), ends(first)]) != ["ran\n"] * 2 or asked() != 2: return f"two that come after a while say {said}, and it was asked {asked()} times"
  last = [begin(), begin()]
  if (said := [ends(one) for one in last]) != ["ran\n"] * 2 or asked() != 4: return f"once it answers again two at once say {said}, and it was asked {asked()} times"

def away(room):
  """What another machine takes waits for no place here and holds none, and gives its words, its code and its end. What it does not take runs here once, and what broke on the way runs no more."""
  log, there = room.at / "../log", room.bin / "away"
  there.write_text(f"#!/bin/sh\n[ \"$1\" = --only ] || exit 9\n[ -e {log}.full ] && {{ echo 'away: all is taken'; exit 69; }}\necho there >> {log}\nbash -c \"$2\"\n"); there.chmod(0o755)
  one = lambda most, command: room.begin("heavy", most, 1, command=command, there=f"{there} --only").communicate(timeout=30)[0]
  holds = room.begin("heavy", 60, 1, command=f"for n in $(seq 200); do [ -e {log}.free ] && break; sleep .3; done"); time.sleep(.4)
  if (said := one(60, "echo 'it''s \"done\"'")) != 'its "done"\n': return f"one that ran there says {said!r}"
  run = room.begin("heavy", 60, 1, command="echo bad; exit 3", there=f"{there} --only"); said = run.communicate(timeout=30)[0]
  if run.returncode != 3 or not said.startswith("bad\n[it ran on another machine"): return f"one that failed there ends with {run.returncode} and {said!r}"
  if (said := one(60, f"echo half >> {log}; exit 75")).count("the link") != 1 or log.read_text().count("half") != 1: return f"a link that broke says {said!r}, and the log holds {log.read_text()!r}"
  if (said := room.begin("heavy", 90, 1, command="cargo test", there="echo {seconds}").communicate(timeout=30)[0]) != "90 cargo test\n": return f"one that ends commands itself is given {said!r}"
  one(1, f"(sleep 2.5; echo late >> {log}) & sleep 9"); time.sleep(2.2)
  if "late" in log.read_text(): return "what its limit ended runs on"
  pathlib.Path(f"{log}.full").touch(); pathlib.Path(f"{log}.free").touch(); holds.wait(timeout=20); before = log.read_text().count("there")
  said = one(60, f"echo here | tee -a {log}")
  if "all is taken" not in said or "here\n" not in said or log.read_text().count("there") != before or log.read_text().splitlines().count("here") != 1: return f"one that it does not take says {said!r}, and the log holds {log.read_text()!r}"

def got(run):
  out, err = run.communicate(timeout=20)
  return json.loads(out) if out[:1] == "{" and not run.returncode else {"state": "failed", "said": err or out}

def walled(room):
  """A command of an agent that changes no file runs with no place, and says nothing else."""
  (own := room.at / ".git/team").mkdir(exist_ok=True); own.chmod(0o555)
  try: run = room.begin("heavy", 60, 1, command="echo ran; exit 3"); out, err = run.communicate(timeout=30)
  finally: own.chmod(0o755)
  if (out, run.returncode) != ("ran\n", 3): return f"it ends with {run.returncode} and {out + err[-300:]!r}"

def places(room):
  """Two places for five commands: two at once at most, a short one before the long ones that wait, and the wait is told."""
  log = room.at / "../log"
  holds = "since=0; until [ $SECONDS -ge 40 ]; do set -- .git/team/*.waits; [ $# -ge 3 ] || since=$SECONDS; [ $((SECONDS - since)) -ge 3 ] && break; done"  # until three have waited for a while. It computes all the time, since one that sleeps gives its place back
  last = f"until [ $SECONDS -ge 40 ]; do n=0; while read -r row; do case $row in +*) n=$((n + 1));; esac; done < {log}; [ $n -ge 5 ] && break; done"  # it keeps its place until all others began: two places that came free at once let two begin in any order
  one = lambda name, most, body=":": room.begin("heavy", most, 2, who=name, command=f"echo +{name} >> {log}; {body}; echo -{name} >> {log}")
  waits = lambda many: until(lambda: len([*(room.at / ".git/team").glob("*.waits")]) >= many)
  runs = [one("a", 600, holds), one("b", 600, last)]; until(lambda: log.exists() and len(log.read_text().split()) == 2)
  runs += [one("c", 600), one("d", 600)]; waits(2); runs += [one("short", 60)]
  [run.communicate(timeout=60) for run in runs]
  now, most, order = 0, 0, []
  for row in log.read_text().split():
    now += 1 if row[0] == "+" else -1; most = max(most, now); order += [row[1:]] * (row[0] == "+")
  if most > 2: return f"{most} ran at once"
  if order.index("short") > 2: return f"they ran as {order}"

def aged(room):
  """A short one goes before a long one that came shortly before it, and behind one that has waited its time."""
  text, log = room.program.read_text(), room.at / "../log"
  room.program.write_text(text.replace("AGAIN, LATE = 10, 30 * 60", "AGAIN, LATE = .01, 1.2"))
  one = lambda name, most: room.begin("heavy", most, 1, command=f"echo {name} >> {log}; [ {name} != first ] || until [ -e {log}.free ]; do sleep .1; done")
  waits = lambda many: until(lambda: len([*(room.at / ".git/team").glob("*.waits")]) == many)
  runs = [one("first", 60)]; until(log.exists); runs += [one("long", 600)]; waits(1); time.sleep(1.5)
  runs += [one("short", 60)]; waits(2); time.sleep(1); pathlib.Path(f"{log}.free").touch()
  [run.communicate(timeout=30) for run in runs]
  if (order := log.read_text().split()) != ["first", "long", "short"]: return f"they ran as {order}"

def known(room):
  """Of two that were given the same time the one that took less the last times goes first, and one that held its place for long while others waited says so."""
  room.program.write_text(room.program.read_text().replace("LONG = 5 * 60", "LONG = 1")); log = room.at / "../log"
  says = lambda name: f"echo {name} >> {log}"
  (own := room.at / ".git/team").mkdir(exist_ok=True)
  (own / "lines.jsonl").write_text("".join(json.dumps({"kind": "heavy", "at": 1, "who": "", "what": "", "like": f"echo {name} >> log", "seconds": took, "held": took, "code": 0}) + "\n" for name, took in (("slow", 90), ("quick", 2))))
  waits = lambda many: until(lambda: len([*own.glob("*.waits")]) == many)
  runs = [room.begin("heavy", 60, 1, command=f"touch {log}.on; until [ -e {log}.free ]; do sleep .1; done; sleep 1.5")]; until(pathlib.Path(f"{log}.on").exists)
  runs += [room.begin("heavy", 60, 1, command="cd . && A='b c' " + says("slow"))]; waits(1); runs += [room.begin("heavy", 60, 1, command=says("quick"))]; waits(2); pathlib.Path(f"{log}.free").touch()
  said = [run.communicate(timeout=30)[0] for run in runs]
  if (order := log.read_text().split()) != ["quick", "slow"]: return f"they ran as {order}"
  if "and 2 wait: play it as several" not in said[0]: return f"the long one says {said[0]!r}"

def fair(room):
  """Who holds both places with parts of one work lets the command of another go before his next part, also one that came later."""
  log = room.at / "../log"
  one = lambda who, name, end=":": room.begin("heavy", 60, 2, who=who, command=f"echo {name} >> {log}; until {end}; do sleep .1; done")
  wait = lambda many, those: next((1 for _ in range(200) if len(those()) >= many or time.sleep(.1)), 0)  # each step waits for the one before, so a busy machine changes no order
  waits = lambda: [*(room.at / ".git/team").glob("*.waits")]
  runs = [one("many", "part1", "[ $(ls .git/team/*.waits | wc -l) -ge 3 ]")]; wait(1, lambda: log.exists() and [1] or [])
  runs += [one("many", "part2", f"grep -q part3 {log} && grep -q other {log}")]; wait(2, lambda: log.read_text().split())
  runs += [one("many", "part3"), one("many", "part4")]; wait(2, waits); runs += [one("other", "other")]
  [run.communicate(timeout=30) for run in runs]
  if (order := log.read_text().split())[2:3] != ["other"] or len(order) != 5: return f"they ran as {order}"

def wide(room):
  """While the processor has room, two places become four and never five. The first four each wait until all four run."""
  room.idle(90); log = room.at / "../log"
  runs = [room.begin("heavy", 600, 2, command=f"echo + >> {log}; for n in $(seq 200); do [ $(grep -c + {log}) -ge 4 ] && break; sleep .3; done; sleep 3; echo - >> {log}") for _ in range(6)]
  [run.communicate(timeout=20) for run in runs]
  now = most = 0
  for row in log.read_text().split(): now += 1 if row == "+" else -1; most = max(most, now)
  if most != 4: return f"{most} ran at once"

def single(room):
  """One place stays one, also while the processor has room: some work must never meet another one."""
  room.idle(90); log = room.at / "../log"
  for run in [room.begin("heavy", 600, 1, command=f"echo + >> {log}; sleep 2; echo - >> {log}") for _ in range(3)]: run.communicate(timeout=20)
  if (said := log.read_text().split()) != ["+", "-"] * 3: return f"they ran as {said}"

def short(room):
  """While memory is short, two places take one command at a time, and all of them still run."""
  room.says("sysctl", "2 24"); room.idle(90)
  log = room.at / "../log"
  for run in [room.begin("heavy", 600, 2, command=f"echo + >> {log}; sleep 1.5; echo - >> {log}") for _ in range(3)]: run.communicate(timeout=90)
  if (said := log.read_text().split() if log.exists() else []) != ["+", "-"] * 3: return f"they ran as {said}"

def roomy(room):
  """macOS says that memory is short while more than half of it is free: three commands go side by side, and never four."""
  room.says("sysctl", "2 53"); room.idle(90)
  log, now, most = room.at / "../log", 0, 0
  for run in [room.begin("heavy", 600, 4, command=f"echo + >> {log}; sleep 1.5; echo - >> {log}") for _ in range(6)]: run.communicate(timeout=90)
  for row in log.read_text().split(): now += 1 if row == "+" else -1; most = max(most, now)
  if most != 3: return f"{most} ran at once"

def reserve(room):
  """While the kit headroom says that memory is short, one goes at a time, on each system. A word of a guard that is gone counts for nothing."""
  room.says("sysctl", "1 90"); room.idle(90)
  (state := room.at / "../state/furb/headroom").mkdir(parents=True); log = room.at / "../log"
  for since, most in (0, 1), (60, 2):
    (state / "now.json").write_text(json.dumps({"at": time.time() - since + 10 * (not since), "low": True})); log.write_text("")
    for run in [room.begin("heavy", 600, 2, command=f"echo + >> {log}; sleep 2; echo - >> {log}") for _ in range(3)]: run.communicate(timeout=90)
    now, top = 0, 0
    for row in log.read_text().split(): now += 1 if row == "+" else -1; top = max(top, now)
    if (top == 1) != (most == 1): return f"{top} ran at once, {since} s after the guard spoke"

def stood(room):
  """A command that stood still while memory was short is not cut for that time."""
  run = room.begin("heavy", 6, 1, command="echo began; for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do sleep .1; done; echo whole"); time.sleep(1.5)
  def tree(): return subprocess.run(["pgrep", "-P", str(run.pid)], stdout=subprocess.PIPE, universal_newlines=True).stdout.split()
  until(tree); those = [run.pid, *map(int, tree())]
  for one in those: os.kill(one, signal.SIGSTOP)
  time.sleep(10)
  for one in reversed(those): os.kill(one, signal.SIGCONT)
  out = run.communicate(timeout=90)[0]
  if run.returncode or "whole" not in out: return f"exit {run.returncode}, {out!r}"

def crowd(room):
  """Many that come at once all run, also while each looks at who waits before it."""
  runs = [room.begin("heavy", 60, 4, command="sleep .2; echo ran") for _ in range(24)]  # so some always wait for a place
  if lost := [err or out for out, err in (run.communicate(timeout=60) for run in runs) if "ran" not in out]: return f"{len(lost)} of 24 did not run: {lost[0][-120:]!r}"

def bound(room):
  """The bound counts from the start of the command, ends all that it began, and says so."""
  _hold = [room.begin("heavy", 600, 1, command="sleep 2")]; time.sleep(.4)
  long = f"sleep 77.{os.getpid()}"
  run = room.begin("heavy", 1.5, 1, command=f"sleep .4; echo began; {long} & {long}")
  try: out = run.communicate(timeout=30)[0]
  finally:
    left = subprocess.run(["pgrep", "-f", f"^{long}$"], stdout=subprocess.PIPE).stdout.split()
    [subprocess.run(["kill", pid]) for pid in left]
  if run.returncode != 124 or "began\n\n[ended after 1.5 s, its timeout]\n" not in out or left: return f"exit {run.returncode}, {out!r}, {len(left)} left"

def loudest(room):
  """One cause that took 15 minutes is told once, to who adds to it, and again only once it took twice as much or after its repair failed."""
  slow = lambda seconds: got(room.begin("slow", who="p0", what="the build", seconds=seconds))["loud"]
  told = [bool(slow(600)), bool(slow(400)), bool(slow(100)), bool(slow(900)), bool(slow(900))]
  subprocess.run([sys.executable, str(room.program), "pace", "the build"], cwd=room.at, env=ENV, stdout=subprocess.DEVNULL)
  told += [bool(slow(100)), bool(slow(850))]
  if told != [False, True, False, True, False, False, True]: return f"it is told {told}"

def slows(room):
  """What costs much more in this hour than in the day before is told once. What always cost so much is not, nor anything while there is no day before."""
  file = room.at / ".git/team/lines.jsonl"; file.parent.mkdir(exist_ok=True)
  row = lambda what, seconds, hours: json.dumps({"kind": "lost", "at": time.time() - 3600 * hours, "who": "p0", "what": what, "seconds": seconds}) + "\n"
  slow = lambda what, seconds: got(room.begin("slow", who="p0", what=what, seconds=seconds))["slower"]
  if said := slow("the build", 1800): return f"with no day before it tells {said!r}"
  file.write_text("".join(row("the queue", 1500, n + 1.5) for n in range(20)) + row("the build", 600, 5))
  if said := slow("the queue", 1600): return f"of what always costs as much it tells {said!r}"
  if said := slow("the build", 600): return f"of ten minutes it tells {said!r}"
  if (said := slow("the build", 600)) != "the build: 20 minutes in the last hour, and 1 in an hour of the day before": return f"of what is new it tells {said!r}"
  if said := slow("the build", 600): return f"it tells a second time {said!r}"

def quality(room):
  """A repair of what landed a day ago counts as work done again. A repair of an old part, and a new thing, do not."""
  day = 86400
  rows = [("feat: one", "a", 4 * day), ("feat: two", "b", day), ("fix: of two", "b", 60), ("fix: of one", "a", 50), ("feat: more of two", "b", 40)]
  (room.at / ".git/team").mkdir(exist_ok=True)
  (room.at / ".git/team/lines.jsonl").write_text("".join(json.dumps({"kind": "landed", "at": time.time() - ago, "who": "x", "title": title, "paths": [path], "first": 60, "seconds": 5, "ok": True}) + "\n" for title, path, ago in rows))
  said = room.begin("pace").communicate(timeout=20)[0]
  if "and 1 repaired" not in said: return f"it says {said!r}"

def edits(room):
  """Who begins to change a file hears who else has an edit there, only while git shows one, and a landing says whose it took along."""
  edit = lambda who, path="p0/a": got(room.begin("edit", who=who, path=path)).get("others")
  land = lambda who, ok: got(room.begin("landed", who=who, title="t", paths=["p0"], first=1, seconds=1, ok=ok)).get("took")
  if (said := edit("ada")) != {}: return f"the first one hears {said}"
  (room.at / "p0/a").write_text("ada was here\n")
  if [*(said := edit("bob"))] != ["ada"] or not said["ada"][2:3] == ":": return f"the second one hears {said}"
  if (said := edit("bob", "p1/a")) != {}: return f"at another file he hears {said}"
  room.begin("named", old="ada", new="eve").communicate(timeout=20); room.begin("named", old="eve", new="fay").communicate(timeout=20)
  if [*(said := edit("bob"))] != ["fay"] or edit("fay") and "fay" in edit("fay"): return f"after two new names of the first one he hears {said}"
  if (said := land("bob", False)) != {}: return f"a landing that was refused took {said}"
  if (said := land("bob", True)) != {"fay": ["p0/a"]}: return f"the landing took {said}"
  if (said := edit("cem")) != {}: return f"after the landing he hears {said}"
  room.git("checkout", "p0/a")
  if (said := edit("dan")) != {}: return f"of an edit that was taken back he hears {said}"
  if (said := edit("dan", "/etc/hosts")) not in ({}, None): return f"outside of the repository he hears {said}"

def lone(room):
  """One step alone at a time: a second one hears whose stands, until that one ends it or its time is over. Who begins an edit there reads it, and the open edits are told by who made them."""
  begins = lambda who, minutes=5: got(room.begin("alone", who=who, paths=["p0"], why="new names", minutes=minutes))
  edit = lambda who, path: got(room.begin("edit", who=who, path=path)).get("alone")
  edit("ada", "p0/a"); edit("bob", "p1/a"); edit("cem", "p2/a")
  for n in 0, 1: (room.at / f"p{n}/a").write_text("new\n")
  if (said := got(room.begin("open", who="dan", paths=["p0", "p2"]))) != {"open": {"ada": ["p0/a"]}}: return f"open there is {said}"
  if (said := got(room.begin("open", who="ada", paths=["."]))) != {"open": {"bob": ["p1/a"]}}: return f"open for one of them is {said}"
  if begins("dan") != {}: return "the first one is refused"
  if "dan works alone at p0" not in (said := begins("eve").get("busy", "")): return f"a second one hears {said!r}"
  if "dan works alone at p0" not in (edit("fay", "p0/a") or "") or edit("fay", "p1/a") or edit("dan", "p0/a"): return "who begins an edit there does not read it, or another one does"
  got(room.begin("alone", who="eve", done=True))
  if not begins("eve").get("busy"): return "who was refused ended the step of the other"
  got(room.begin("alone", who="dan", done=True))
  if begins("eve", 0) != {} or begins("dan") != {}: return "it stands after its end, or after its time"

BURN = "import time; t = time.time()\nwhile time.time() < t + 5: pass"
def third(room, one):
  """Two of these hold both places, one more comes, and how many of the two had ended when it ran."""
  room.program.write_text(room.program.read_text().replace("LOOK, LOOKS = 2, 10", "LOOK, LOOKS = .1, 4")); log = room.at / "../log"
  runs = [room.begin("heavy", 600, 2, command=f"echo >> {log}.on; {one}; echo ended >> {log}") for _ in range(2)]; until(lambda: (on := pathlib.Path(f"{log}.on")).exists() and len(on.read_text()) == 2)
  room.begin("heavy", 600, 2, command=f"echo third >> {log}").communicate(timeout=60)
  said = log.read_text().split(); [run.kill() for run in runs if run.poll() is None]
  return said.index("third")

def waits(room):
  """One that only waits, as for a model, gives its place back and goes on to its end."""
  if ended := third(room, "sleep 20"): return f"another one began after {ended} of two that waited had ended"

def computes(room):
  """One that computes keeps its place, also while so many compute that it gets little of the processor."""
  if not third(room, f"python3 -c '{BURN}'"): return "another one began beside two that computed"

def leaves(room):
  """What a command left on its own and still waits for, as a daemon, counts as its own. The daemon computes until after its end: half a second of rest before that gave the place back, where a look takes no time."""
  daemon = f"import os, sys, time\nif os.fork(): time.sleep(4.5); sys.exit()\nos.setsid()\nif os.fork(): os._exit(0)\n{BURN}"
  if not third(room, f"python3 -c '{daemon}'"): return "another one began beside two whose daemons computed"

def filled(room):
  """While the disk has too little room none begins and who waits reads why, also one that waited for a place first. He that holds a place goes on."""
  free, log = room.at / "../free", room.at / "../log"
  room.program.write_text(room.program.read_text().replace("shutil.disk_usage(OWN).free", f"int(open({str(free)!r}).read()) * 1e9"))
  begin = lambda body: room.begin("heavy", 60, 1, command=body, disk=15)
  free.write_text("20"); first = begin(f"echo a >> {log}; until [ -e {log}.go ]; do sleep .1; done; echo b >> {log}"); until(log.exists)
  second = begin(f"echo c >> {log}"); until(lambda: [*(room.at / ".git/team").glob("*.waits")]); time.sleep(1)
  free.write_text("12"); time.sleep(1); pathlib.Path(f"{log}.go").touch(); first.communicate(timeout=30); time.sleep(1.5)
  if (said := log.read_text().split()) != ["a", "b"]: return f"with 12 GB free they ran as {said}"
  free.write_text("16"); out = second.communicate(timeout=30)[0].splitlines()
  if out[1:3] != ["[waits for a place: 12 GB free on the disk, 15 needed]", "[has its place]"] or log.read_text().split() != ["a", "b", "c"]: return f"who waited reads {out}"

def tells(room):
  """Who waits reads how many places there are and who holds them, and looks at the machine once in two seconds."""
  looks = ("sysctl", "iostat") if sys.platform == "darwin" else ("vmstat",)
  room.says("sysctl", f"1 90\\n'; echo >> {room.at.parent}/$(basename $0) #"); room.says(looks[-1], f"us sy id 1m\\n9 9 0 1\\n9 9 0 1\\n'; echo >> {room.at.parent}/$(basename $0) #")
  for name in "ada", "bo": room.begin("heavy", 600, 2, who=name, command="sleep 6")
  for _ in range(100):
    if sorted(path.read_text() for path in room.at.glob(".git/team/place*")) == ["ada", "bo"]: break
    time.sleep(.1)
  for name in looks: (room.at.parent / name).write_text("")
  out = room.begin("heavy", 600, 2, who="cy", command="echo ran").communicate(timeout=30)[0]
  if out.split("\n")[0] not in ("[waits for a place: 2 places, held by ada, bo]", "[waits for a place: 2 places, held by bo, ada]"): return f"who waits reads {out!r}"
  if max(looks := [len((room.at.parent / name).read_text()) for name in looks]) > int(re.search(r"waited (\d+) s", out)[1]) / 2 + 1.5: return f"it looked at the machine {looks} times: {out}"

def left(room):
  """A command is over once it ended, though what it left behind still holds its output open."""
  began = time.time(); run = room.begin("heavy", 600, 1, command="sleep 6 & echo wrote"); run.wait(timeout=20)
  if (took := time.time() - began) > 4: return f"it held its place for {took:.0f} s"
  if (out := run.communicate(timeout=20)[0]) != "wrote\n": return f"it wrote {out!r}"

def cut(room):
  """A row that a full disk left half stops no command, and takes no other row along."""
  file = room.at / ".git/team/lines.jsonl"; file.parent.mkdir(exist_ok=True); half = '{"kind": "heavy", "at": 1, "wh'
  file.write_text(json.dumps({"kind": "lost", "at": 1, "who": "p0", "what": "the build", "seconds": 60}) + "\n" + half)
  if (said := room.begin("heavy", 60, 1, command="echo ran").communicate(timeout=30)[0])[:4] != "ran\n": return f"a heavy command says {said!r}"
  if "loud" not in (said := got(room.begin("slow", who="p0", what="the build", seconds=60))): return f"a cause that is told says {said}"
  run = room.begin("pace"); said = run.communicate(timeout=20)
  if run.returncode or "the build" not in said[0]: return f"the pace says {said}"
  rows = file.read_text().splitlines(); whole = [row for row in rows if row[-1:] == "}" and json.loads(row)]
  if len(rows) != len(whole) + 1 or half not in rows or len(whole) < 3: return f"it holds {rows}"

PLANTS = [  # the case that must see it, what is wrong, the text and what stands in its place
  (places, "a place more than there are", "seat.takes(range(places))", "seat.takes(range(places + 1))"),
  (reserve, "the word of the kit headroom counts for nothing", "  if reserved(): beside = 1\n  elif", "  if"),
  (reserve, "the word of a guard that is gone counts for ever", ' and time.time() - now["at"] < FRESH', ""),
  (stood, "the time for which it was held counts", "until += late", "pass"),
  (away, "what the other machine does not take runs nowhere", "    return None\n  if gone:", "    return 69\n  if gone:"),
  (gone, "each command waits for a machine that gives no answer", "> SLOW: kept(", "> 9e9: kept("),
  (gone, "all try it again at once", "if gone and not (_tries := held(OWN / \"elsewhere.tries\"))", "if 0"),
  (gone, "a machine that answers again is asked by one alone", "  if gone: kept(\"elsewhere\", {})\n", ""),
  (away, "what the other machine takes waits for a place here", "if there and (code := elsewhere(there, command, most)) is not None: return code", "pass"),
  (away, "who ends commands itself hears no time", "program.replace('{seconds}', f'{most:g}')", "program"),
  (away, "a link that broke says nothing", "if code == 75: print", "if code == 75: str"),
  (places, "the short one waits behind", "min(LATE, AGAIN * lasts(what, most))", "0"),
  (walled, "a folder that it may not write stops it", "if not writable(): return", "if False: return"),
  (cut, "a half row stops each heavy command", "with contextlib.suppress(ValueError): yield json", "yield json"),
  (cut, "the next row joins the half one", 'b"\\n" * bool(cut) + ', ""),
  (known, "a command is judged by the time that it was given alone", "if took else", "if 0 else"),
  (known, "one that held a place for long hears nothing", "if seat and seat.held > LONG", "if 0"),
  (fair, "one with many parts keeps all places", "LATER * (holds[now(who)] if who else 0)", "0"),
  (aged, "short ones hold a long one for ever", "min(LATE, AGAIN * lasts(what, most))", "9e9 * (most > 120)"),
  (places, "more begin while the processor is busy", "idle() >= FREE", "idle() >= 0"),
  (wide, "no more begin while the processor is free", "idle() >= FREE", "idle() > 1"),
  (wide, "no bound on how many begin while it is free", "seat.takes(range(places, most))", "seat.takes(range(places, most + places))"),
  (single, "one place becomes two while the processor is free", "places * 2 if places > 1 else 1", "places * 2"),
  (short, "a second one begins while memory is short", "int(said[1]) >= ROOM", "True"),
  (short, "none begins while memory is short", "return spots.count(None) >= beside", "return True"),
  (roomy, "one alone goes while half of the memory is free", "int(said[1]) >= ROOM", "False"),
  (roomy, "no bound while macOS says that memory is short", "return spots.count(None) >= beside", "return False"),
  (crowd, "one that takes its place ends the look of another", "with contextlib.suppress(FileNotFoundError):", "with contextlib.nullcontext(path.unlink()):"),
  (bound, "the bound counts the wait", "ran(command, most, stdin, seat)", "ran(command, max(.01, most - waited), stdin, seat)"),
  (bound, "what the command began lives on", "for pid in reversed(below(run.pid, processes()))", "for pid in [run.pid]"),
  (waits, "one that waits keeps its place", "if self.most > 1 and self.spot and not computes: self.gives()", "pass"),
  (computes, "one that computes gives its place back", "seat.turns(sum(looks) >= LOOKS / 2)", "seat.turns(False)"),
  (leaves, "what left its parent counts for nothing", "for one in lost if known[one]", "for one in lost if False"),
  (filled, "one begins on a full disk", "if not (few := full(disk)) and", "if not (few := '') and"),
  (filled, "who waited for a place reads nothing of the disk", "if few and not low or not told", "if not told"),
  (tells, "who waits reads of no holder", "who = collections.Counter(filter(None,", "who = collections.Counter(filter(lambda one: 0,"),
  (tells, "one that waits looks at the machine all the time", "EACH = 2 ", "EACH = 0 "),
  (left, "the end of what it left behind is waited for", "return run.wait(max(0, min(LOOK, until - time.time())))", "run.wait(max(0, min(LOOK, until - time.time()))); time.sleep(5); return 0"),
  (quality, "no landing counts as work done again", "sum(map(bool, map(mends, held)))", "0"),
  (quality, "each repair counts", "< 3 * 86400", "< 9e9"),
  (edits, "an edit that was taken back is told", "if open_.stdout.strip() else {}", "if full else {}"),
  (edits, "an edit under an old name is of somebody else", "return kept(\"names\").get(who, who)", "return who"),
  (edits, "a second new name loses the first", "new if to == old else to for one", "to for one"),
  (edits, "what landed is told as open", "map(now, all_.pop(full))", "map(now, all_[full])"),
  (edits, "a landing that was refused takes edits", "if not ok: return {}", "if ok is None: return {}"),
  (lone, "two do a step alone at once", 'if one and one["who"] != who and time.time() < one["until"]: return {}', "if False: return {}"),
  (lone, "a step whose program died holds the folder", 'one["who"] != who and time.time() < one["until"]: return {}', 'one["who"] != who: return {}'),
  (lone, "an edit that was taken back holds the step", "if full in changed:", "if full:"),
  (lone, "who begins an edit reads no word of the step", '"alone": told_of(one) if meets else ""', '"alone": ""'),
  (slows, "what always cost as much is told as new", "seconds < 3 * day[what] / hours", "False"),
  (slows, "something new is told each time", "now_ - told_.get(what, 0) < 86400", "False"),
  (slows, "it is told with nothing to compare with", "if hours < 3: return None", "hours = max(hours, 1)"),
  (loudest, "it is told each time", "max(LOUD, 2 * told_.get(what, 0))", "LOUD"),
]

def play(case, text):
  with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as at:
    room = Room(os.path.realpath(at), text, 8)
    try: return case(room)
    except Exception as why: return f"{type(why).__name__}: {why}"
    finally: [run.kill() for run in room.runs if run.poll() is None]

def main():
  text, bad = (HERE / "team.py").read_text(), 0
  every = places, cut, walled, away, gone, aged, known, fair, wide, single, short, roomy, reserve, stood, crowd, bound, waits, computes, leaves, left, filled, tells, loudest, slows, quality, edits, lone
  if sys.platform != "darwin": every = [one for one in every if one not in (short, roomy)]; print("left out: short and roomy, since macOS alone says that memory is short")
  elif apart := {one[0].__name__ for one in PLANTS if one[0] not in every}: sys.exit(f"these cases stand in no list, so nobody plays them: {', '.join(apart)}")
  if os.geteuid() == 0: every = [one for one in every if one is not walled]; print("left out: walled, since root writes in each folder")
  cases = [one for one in every if not sys.argv[1:] or one.__name__ in sys.argv[1:]]
  holds, pool = [], concurrent.futures.ThreadPoolExecutor(10)  # each has a room of its own, and waits most of the time
  for case, why in zip(cases, pool.map(lambda case: play(case, text), cases)):
    bad += bool(why); holds += [case] * (not why)
    print(f"{case.__name__}: {f'FAULT {why}' if why else 'holds'}", flush=True)
  said = pool.map(lambda plant: play(plant[0], text.replace(*plant[2:])) if plant[0] in holds and text.count(plant[2]) == 1 else "", PLANTS)
  for (case, fault, old, _), why in zip(PLANTS, said):
    if case not in holds: continue  # a case that breaks on the right text proves no planted fault
    if text.count(old) != 1: bad += 1; print(f"FAULT the place of {fault!r} stands {text.count(old)} times"); continue
    bad += not why
    print(f"  {'seen' if why else 'NOT SEEN'}: {fault}" + (f" ({why[:110]})" if why else ""), flush=True)
  return bool(bad)

if __name__ == "__main__": sys.exit(main())
