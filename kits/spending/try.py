#!/usr/bin/env python3
"""try.py: does look.py count each reply of every session once, and does no log hide another? Real files of SQLite, with the tables that furb makes. Each case has a planted fault."""
# /// script
# [tool.furb.spending]
# when = "change"
# reads = ["kits/spending", "crates/furb-log/src/tables.sql", "crates/furb-log/src/entry.sql"]
# ///
import hashlib, json, os, pathlib, re, shutil, sqlite3, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
TABLES = "".join((HERE.parents[1] / "crates/furb-log/src" / name).read_text() for name in ("tables.sql", "entry.sql"))

def usage(usd, who="", plan=True, **more): return dict({"read": 8, "written": 1, "new": 0, "out": 1, "usd": usd, "plan": plan, "who": who}, **more)

def log(home, session, agent, replies, folder="/work/one", born=0, keep=False):
  """The log of an agent as furb makes one, with replies as (when, model, usage). It is a copy when born says how many of them it has from its source."""
  place = home / "sessions" / session / agent
  place.mkdir(parents=True, exist_ok=True)
  (place.parent / "folder").write_text(folder)
  db = sqlite3.connect(str(place / "log"))
  db.executescript("pragma journal_mode = wal;" + TABLES)
  put = lambda row, at, kind, key, said: db.execute("insert into log(row, cause, at, kind, key, said) values(?, 1, ?, ?, ?, ?)", (row, at, kind, key, json.dumps(said)))
  rows = list(replies)
  for n, (at, model, used) in enumerate(rows):
    row = 10 * n + 10
    put(row, at, "reply", None, ["reply", "reply%d" % row, model, 0, []])
    put(row + 1, at + 1, "done", "done reply%d" % row, ["done", "reply%d" % row, ["print(1)", 9, used], None])
  put(10 * born + 5, 1, "created", "born", ["created", agent, model if rows else "opus"])
  db.execute("insert into life(one, base, chance, source, made, first) values(1, '', 1, ?, 'born', '[]')", ("main" if born else "",))
  db.commit()
  if keep: return db
  db.close()

def home_(home, now):
  """Two sessions with a main each, a copy, what a subscription covers beside what is to pay, and a model that tells no price."""
  a, b = "work (Acme)", "work"
  mine = [(now - 50, "opus/high", usage(2.5, a, limits={"five_hour": [.2, now + 3600]})), (now - 40, "opus/high", usage(1.5, b, limits={"five_hour": [.3, now + 3600]}))]
  log(home, "s1", "main", mine)
  log(home, "s1", "copy", [*mine, (now - 30, "haiku", usage(.25, b, limits={"five_hour": [.31, now + 3600]}))], born=2)
  log(home, "s2", "main", [(now - 20, "openrouter/x", usage(.75, plan=False)), (now - 10, "codex/y", usage(None, plan=False))], folder="/work/two")

def look(home, program, cwd="/", **asked):
  got = subprocess.run([sys.executable, "-B", str(program)], input=json.dumps(asked), stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, env=dict(os.environ, FURB_HOME=str(home)), cwd=cwd)
  if got.returncode: raise AssertionError("it ends with %s: %s" % (got.returncode, got.stderr[-300:]))
  return got.stdout if "by" in asked else json.loads(got.stdout)

def by(got, *places):
  """What look.py counts, by the names at these places of a row."""
  sums = {}
  for row in got["rows"]:
    one = sums.setdefault(tuple(got["names"][row[at]] for at in places), [0, 0, 0, 0])
    for n in range(4): one[n] = round(one[n] + row[5 + n], 4)
  return sums

def once(home, program, now):
  """A copy begins with the past of its source, and each reply counts once. What is covered, what is to pay and what has no price stand apart."""
  home_(home, now)
  want = {("/work/one", "main"): [2, 4, 0, 0], ("/work/one", "copy"): [1, .25, 0, 0], ("/work/two", "main"): [2, 0, .75, 1]}
  got = look(home, program, since=now - 3600)
  if by(got, 1, 2) != want: return "the agents cost %s" % by(got, 1, 2)
  if set(by(got, 3)) != {("work",), ("",)}: return "the accounts are %s" % by(got, 3)

def days(home, program, now):
  """An hour is one of the clock that asks, seven days are the bound, and today begins when he says."""
  log(home, "s1", "main", [(now - 9 * 86400, "opus", usage(9)), (now - 6.5 * 86400, "opus", usage(8)), (now - 86400, "opus", usage(4)), (now - 3700, "opus", usage(2)), (now - 5, "opus", usage(1))])
  got = look(home, program, since=now - 7200)
  if sorted(row[6] for row in got["rows"]) != [1, 2, 4]: return "the hours are %s" % got["rows"]
  if any((row[0] - int(now - 7200)) % 3600 for row in got["rows"]): return "an hour begins at %s" % [row[0] - int(now - 7200) for row in got["rows"]]
  said = look(home, program, since=now - 7200, by="agent", days=1)
  if not said.startswith("Today, at list price: $3.00 on a subscription in 2 replies."): return "an agent reads %r" % said

def others(home, program, now):
  """A log that is damaged, one of an older furb, one of a newer one and one that is being written hide no other."""
  log(home, "s1", "main", [(now - 5, "opus", usage(1))])
  for name, text in ("torn", b"SQLite format 3\0" + b"x" * 5000), ("text", b"no log"), ("empty", b""): (home / "sessions/s1" / name).mkdir(); (home / "sessions/s1" / name / "log").write_bytes(text)
  (home / "sessions/s1/old").mkdir(); old = sqlite3.connect(str(home / "sessions/s1/old/log")); old.execute("create table log(row integer)"); old.commit(); old.close()
  (home / "sessions/s1/shut").mkdir(); shut = home / "sessions/s1/shut/log"; shut.touch(); shut.chmod(0)  # a folder in its place is another fault for each SQLite
  log(home, "s1", "newer", [(now - 5, "opus", usage(2))]); newer = sqlite3.connect(str(home / "sessions/s1/newer/log")); newer.execute("pragma user_version = 99"); newer.commit(); newer.close()
  busy = log(home, "s1", "busy", [(now - 5, "opus", usage(4))], keep=True); busy.execute("begin immediate"); busy.execute("update life set clock = 1")
  hidden = home / "sessions/s1/.take"; shutil.copytree(str(home / "sessions/s1/main"), str(hidden))
  try: got = look(home, program, since=now - 3600)
  finally: busy.close()
  if by(got, 2) != {("main",): [1, 1, 0, 0], ("newer",): [1, 2, 0, 0], ("busy",): [1, 4, 0, 0]}: return "they cost %s" % by(got, 2)
  if {one[1] for one in got["left"]} != {"torn", "text", "empty", "old", "shut"}: return "it could not read %s" % got["left"]

def lifted(home, program, now):
  """Who uses up a limit is told by what was spent since it began, and since a person lifted it. One that is over is told no more."""
  one = lambda ago, share, usd, ends=3600: (now - ago, "opus", usage(usd, "work", limits={"five_hour": [share, int(now) + ends], "seven_day": [.5, int(now) - 9]}))
  log(home, "s1", "main", [(now - 4.5 * 3600, "opus", usage(50, "work", limits={"five_hour": [.99, int(now) + 600]})), one(900, .7, 7), one(600, .9, 8), one(300, .02, 3)])
  log(home, "s1", "b", [one(200, .05, 1), (now - 100, "opus", usage(5, "other"))])
  got = look(home, program, since=now - 3600)
  told = [(got["names"][l[0]], l[1], l[2], l[3] - int(now), [(got["names"][a], usd) for _, a, usd in l[5]]) for l in got["limits"]]
  if told != [("work", "five_hour", .05, 3600, [("main", 3), ("b", 1)])]: return "the limits are %s" % told

def kits(home, program, now):
  """What a kit cost since it began, also before the seven days: each agent that it began, those that such an agent began, and what it paid a service. An agent of a person, one whose log is gone and one read twice change nothing."""
  def made(session, agent, usd, given, plan=True, replies=2, ago=20):
    db = log(home, session, agent, [], keep=True)
    db.execute("update log set said = ?, at = ? where key = 'born'", (json.dumps(["created", agent, "opus", given]), now - ago * 86400))
    db.execute("insert into spent(model, replies, read, written, new, out, usd, priced, plan) values('opus', ?, 0, 0, 0, 0, ?, ?, ?)", (replies, usd or 0, 0 if usd is None else replies, replies if plan else 0)); db.commit(); db.close()
    for file in (home / "sessions" / session / agent).glob("log*"): os.utime(str(file), (now - ago * 86400,) * 2)
  made("s1", "main", 90, {}); made("s1", "voice", 4, {"by": "main", "voice": True}); made("s1", "hands", 2, {"by": "voice", "kit": "voice"}, ago=30)
  made("s1", "own", 1, {"by": "hands"}); made("s1", "mine", 50, {"by": "main"}); made("s2", "judge", None, {"by": "main", "kit": "learn"}, plan=False); made("s2", "hands", 70, {"by": "hands"})
  (home / "state/paid").mkdir(parents=True)
  (home / "state/paid/voice.jsonl").write_text('{"at": %d, "model": "x", "usd": 0.5}\n{"at": %d, "model": "x", "usd": null}\n{"at": 9, "us' % (now - 9, now - 9))
  want = [["voice", 30, 8, 7, .5, 1], ["learn", 20, 2, 0, 0, 2]]
  for when in "first", "again", "with a session gone":
    if when == "with a session gone": shutil.rmtree(str(home / "sessions/s2"))
    got = [[kit, round((now - at) / 86400), *more] for kit, at, *more in look(home, program, since=now - 3600)["begun"]["rows"]]
    if got != want: return "%s the kits cost %s" % (when, got)
  said = look(home, program, by="kit")
  if "voice, since " not in said or "$7.00 on a subscription, $0.50 to pay, 1 with no known price in 8 uses" not in said: return "an agent reads %r" % said

def features(home, program, now):
  """What a person got here since he asked is told with how long he waited, and with what all agents of the folder took. A worktree has the list of its main folder, and what is open, dropped or of another folder is not in it."""
  main, tree = pathlib.Path(os.path.realpath(str(home.parent)), "shop"), pathlib.Path(os.path.realpath(str(home.parent)), "tree")
  (main / ".furb/wishes").mkdir(parents=True); tree.mkdir(); (tree / ".git").write_text("gitdir: %s/.git/worktrees/tree\n" % main)
  one = lambda name, state, took, ago=9, end="ended": '\n[[wish]]\nid = "%s"\nstate = "%s"\nwords = "do %s"\nby hand\nat = %d\n%s = %d\n' % (name, state, name, now - ago - took, end, now - ago)
  (main / ".furb/wishes/list.toml").write_text("# a head\n" + one("wish1", "done", 600) + one("wish2", "done", 7200, end="changed") + one("wish3", "dropped", 60) + one("wish4", "open", 60) + one("wish5", "done", 60, ago=2 * 86400) + one("wish6", "done", 60, ago=9 * 86400))
  log(home, "s1", "main", [(now - 86400 * 2, "opus", usage(1, read=2999999)), (now - 5, "opus", usage(4, read=1500000, new=499998))], folder=str(main))
  log(home, "s2", "main", [(now - 5, "opus", usage(50, read=9000000))])
  name = "shop-" + hashlib.sha256(str(main).encode()).hexdigest()[:8]
  for place in main, tree, "at home":
    if place == "at home":  # the list of a project that keeps none stands in the home of furb
      (home / "wishes/at" / name).mkdir(parents=True); (main / ".furb/wishes/list.toml").rename(home / "wishes/at" / name / "list.toml"); place = main
    said = look(home, program, cwd=str(place), since=now - 3600, by="wish", days=1).split("\n")
    if said[2:-1] != ["wish2, 2 h 0 min: do wish2", "wish1, 10 min: do wish1"] or "1 h 5 min in the middle, 10 min the fastest, 2 h 0 min the slowest" not in said[0]: return "of today it says %s" % said
    if "took 2.0M tokens in that time, 75% of them from the cache, and $4.00" not in said[1] or "1.0M tokens and $2.00 for each" not in said[1]: return "the work of today is %s" % said[1]
  told = [one[0] for one in look(home, program, cwd=str(main), since=now - 3600)["wishes"]]
  if told != ["wish2", "wish1", "wish5"]: return "the window gets %s" % told
  said = look(home, program, cwd=str(main), since=now - 3600, by="wish", days=7)
  if "3 things" not in said or "took 5.0M tokens" not in said: return "of the week it says %s" % said
  said = look(home, program, since=now - 3600, by="wish", days=1)
  if not said.startswith("Today nothing that a person asked for in this folder was finished."): return "a folder with no list says %s" % said

def many(home, program, now):
  """Logs are read side by side, since a busy disk lets each one wait. When the time ends before the last, the first line says that the sum is too low."""
  for n in range(40): log(home, "s1", "a%d" % n, [(now - 5, "opus", usage(1))])
  code = program.read_text()
  slow = lambda most: program.write_text(code.replace('      db = sqlite3.connect("file', '      time.sleep(.2); db = sqlite3.connect("file').replace("(25 if", "(%s if" % most))
  slow(4)
  said = look(home, program, since=now - 3600, by="model")
  if not said.startswith("Today, at list price: $40.00 on a subscription in 40 replies."): return "forty slow logs give %r" % said[:200]
  slow(.3); shutil.rmtree(str(home / "state"))
  said = look(home, program, since=now - 3600, by="model")
  if not re.match(r"Each sum here is too low: the time did not reach \d+ agents\..*\nToday", said): return "with no time left it says %r" % said[:200]

def grows(home, program, now):
  """What a look read of a log is kept, so the next one reads only what came after. Another log at its place is read anew, and what is kept can be torn or refused and changes no number."""
  place, file = home / "sessions/s1/main/log", home / "state/spending-1.db"
  def sums(want, when):
    got = [by(look(home, program, since=now - 3600), 2) for _ in range(2)]
    if got != [{("main",): want}] * 2: return "%s it counts %s and not %s" % (when, got, want)
  log(home, "s1", "main", [(now - 50 + n, "opus", usage(1)) for n in range(4)])
  if bad := sums([4, 4, 0, 0], "at first"): return bad
  db = sqlite3.connect(str(place)); db.execute("delete from log where row between 10 and 31")
  for row, kind, key, said in (45, "reply", None, ["reply", "reply45", "opus", 0, []]), (46, "done", "done reply45", ["done", "reply45", ["print(1)", 9, usage(2)], None]): db.execute("insert into log(row, cause, at, kind, key, said) values(?, 1, ?, ?, ?, ?)", (row, now - 9, kind, key, json.dumps(said)))
  db.commit(); db.close()
  if bad := sums([5, 6, 0, 0], "with one more, and the first three gone from the log,"): return bad
  log(home, "s1", "other", [(now - 5, "opus", usage(3))] * 6); os.replace(str(home / "sessions/s1/other/log"), str(place))
  if bad := sums([6, 18, 0, 0], "with another log at its place"): return bad
  file.write_text("torn" * 2000)
  if bad := sums([6, 18, 0, 0], "with a torn file"): return bad
  if file.read_bytes()[:6] != b"SQLite": return "a torn file is not made anew"
  shutil.rmtree(str(file.parent)); file.parent.write_text("")
  if bad := sums([6, 18, 0, 0], "with no place to keep it"): return bad

def gone(home, program, now):
  """What was spent stays spent: an agent that was moved away or a session that was deleted after a look changes no sum of these days, also under the name of its folder."""
  home_(home, now)
  want = by(look(home, program, since=now - 3600), 1, 2)
  shutil.move(str(home / "sessions/s1/copy"), str(home.parent / "copy")); shutil.rmtree(str(home / "sessions/s2"))
  for _ in range(2):
    got = look(home, program, since=now - 3600)
    if by(got, 1, 2) != want or got["left"] or got["late"]: return "with two agents gone they cost %s and not %s, and it says %s" % (by(got, 1, 2), want, got["left"])
  said = look(home, program, since=now - 3600, by="agent")
  if not said.startswith("Today, at list price: $4.25 on a subscription, $0.75 to pay, 1 with no known price in 5 replies."): return "an agent reads %r" % said[:200]

def further(home, program, now):
  """A log too long for one look: each look gets further and says that it is not at the end, until one has all."""
  log(home, "s1", "main", [(now - 5, "opus", usage(1))] * 1500)
  program.write_text(program.read_text().replace("        some = ends[", "        time.sleep(.4); some = ends[").replace("(25 if", "(1 if"))
  for n in range(30):
    said = look(home, program, since=now - 3600, by="model")
    if not said.startswith("Each sum here is too low: the time did not reach 1 agent."): break
  if not n or not said.startswith("Today, at list price: $1,500.00 on a subscription in 1500 replies."): return "look %d says %r" % (n + 1, said[:200])

def stands(home, program, now):
  """A disk that gives one log only after 15 s keeps back no other, and neither the look."""
  for name in "main", "stuck": log(home, "s1", name, [(now - 5, "opus", usage(1))])
  program.write_text(program.read_text().replace("    changed, log = one\n", "    changed, log = one\n    if log.parent.name == 'stuck': time.sleep(15)\n").replace("(25 if", "(1 if"))
  began = time.time()
  said = look(home, program, since=now - 3600, by="model")
  if time.time() - began > 12: return "it took %.0f s" % (time.time() - began)
  if not re.match(r"Each sum here is too low: the time did not reach 1 agent\..*\nToday, at list price: \$1\.00 on", said): return "it says %r" % said[:200]

CASES = {
  kits: [('given.get("kit") or ("voice" if given.get("voice") else None)', 'given.get("kit")'), ("while not kit and maker and maker not in met", "while False"), ("one.get(\"usd\") is None)", "0)"), ("total(replies) - total(priced)", "0"), ("[*db.execute(\"select * from begun\"), *read]", "read"), ("(ValueError, TypeError, KeyError)", "KeyError")],
  stands: [("job.result(max(0, until + 1 - time.time()))", "job.result()"), ("os._exit(0)", "pass")],
  grows: [("had[0] == mark and ", ""), ("if now != mark or last < upto:", "if False:"), ("file.unlink()", "pass"), ('in str(file), ":memory:":', "in [str(file)]:")],
  gone: [("found = {had[3]: (pathlib.Path(log), True) for log, had in seen.items()}", "found = {}"), ("folders.get(str(log.parent.parent), log.parent.parent.name)", "folder(log.parent.parent)")],
  further: [("upto = some[-1]", "pass"), ("late += whole is False", "pass")],
  many: [("SIDE, LONG = 7, 5, 32,", "SIDE, LONG = 7, 5, 1,"), ("late += whole is False", "late += 0")],
  features: [('/ "wishes/at" / name', '/ "wishes" / name'), ('one.get("state") == "done" and ', ""), ("ended >= max(first, at)", "True"), ("if one[3] >= first]", "]"), ("if link: return pathlib.Path(link[1])", "pass"), ('one.get("ended", one.get("changed"))', 'one.get("ended")'), ('if session == str(top) or session.startswith("%s/" % top):', "if True:"), ('got["spent"][:days]', 'got["spent"]')],
  once: [("coalesce((select row from log where key = made), 0)", "0"), ('.split(" (")[0]', ""), ('bool(said.get("plan"))', "True"), ("count(*) - count(usd)", "0")],
  days: [("where ended >= ? group", "where ? > 0 group"), ("first = today - 6", "first = today - 20"), ("first + hour * 3600", "first + hour * 3599"), ("today - (days - 1) * 86400", "0")],
  others: [(' or how == "immutable=1"', ""), ("except (OSError, sqlite3.Error) as no: return no", "except ZeroDivisionError as no: return no"), ("left.append([session, log.parent.name, str(whole)])", "pass"), ('if log.parent.name[0] == ".": continue', "pass")],
  lifted: [("if share < one[0] - .05: one[2] = at", ""), ("where ends > ? order", "where ? > 0 order"), ("or ends != one[1]", ""), ("where who = ? and asked", "where ? != '' and asked")],
}

def main():
  code = (HERE / "look.py").read_text()
  def play(one):
    case, (old, new) = one
    if old and code.count(old) != 1: return "%s: the place of %r is there %d times" % (case.__name__, old, code.count(old))
    with tempfile.TemporaryDirectory() as folder:
      program = pathlib.Path(folder, "look.py"); program.write_text(code.replace(old, new) if old else code)
      try: bad = case(pathlib.Path(folder, "home"), program, time.time())
      except AssertionError as no: bad = str(no)
    if bool(bad) != bool(old): return "%s: %s" % (case.__name__, bad or "the planted fault %r was not seen" % old)
  plays = [(case, fault) for case, faults in CASES.items() for fault in [("", ""), *faults]]
  with ThreadPoolExecutor(8) as pool: failed = [no for no in pool.map(play, plays) if no]  # each one waits for the disk and for its program, and uses little of the processor
  print("%d cases, %d planted faults, %d do not hold" % (len(CASES), len(plays) - len(CASES), len(failed)), *failed, sep="\n")
  return bool(failed)

if __name__ == "__main__": sys.exit(main())
