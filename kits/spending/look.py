#!/usr/bin/env python3
"""look: what the replies of every session of this furb cost in the last seven days, as JSON for the window and for spending(). {"since": time} on stdin says when today began.

names    each session, agent, account and model once. A row names them by their place here
rows     [hour, session, agent, account, model, replies, covered by a subscription, to pay, replies that told no price], in dollars at list price
limits   [account, limit, share used, when it ends, when it began, [[session, agent, dollars]]] of each limit that is open now
wishes   [name, words, when he asked, when a proof ended it] of what people asked for in this folder and got in these days, the slowest first
begun    what each kit cost since it began, in the agents that it began and in the services that it paid: {"rows": [kit, when it began, replies or uses, covered, to pay, those that told no price], "left", "late"}
spent    [tokens, of them from the cache, dollars] of all agents of this folder, for today and each of the six days before
here     the session that asks, by its folder. left are the logs that nobody could read, and late says of how many the time did not reach the end

With {"by": one of BY, "days": 1 to 7} beside it, it says in words what spending() tells an agent.
A reply that was stopped stands in no log, so it is not in here: 1 % of the price in a day of work.
The log of an agent is the one truth, and rows are only added to it. So the home of furb keeps what was read of each, and the next look reads what came after. What an agent cost stays in the sums when its log is deleted or moved away. The log of a copy begins with the past of its source, which counts there alone. A log is only read."""
import bisect, concurrent.futures, hashlib, json, os, pathlib, re, sqlite3, statistics, sys, time

DAYS, MOST, SIDE, LONG = 7, 5, 32, {"five_hour": 5 * 3600, "seven_day": 7 * 86400}  # the seconds that are left before the session ends this, how many logs are read side by side, and how long a limit runs, by how its name begins
LIST = ".furb/wishes/list.toml"  # of the kit wishes, in a project that has one
PAID = "state/paid"  # what a kit paid a service itself, a file for each kit
KEPT = "state/spending-1.db"  # in the home of furb. A new form of it takes a new name
TABLES = """pragma synchronous = off;
  create table if not exists seen(id integer primary key, log text not null unique, mark text not null default '', upto integer not null default 0, changed real not null default 0);
  create table if not exists reply(log integer not null, row integer not null, asked real not null, ended real not null, model text not null, who text not null, usd real, plan integer not null, read integer not null, used integer not null, primary key(log, row)) without rowid;
  create table if not exists share(log integer not null, row integer not null, kind text not null, asked real not null, who text not null, share real not null, ends real not null, primary key(log, row, kind)) without rowid;
  create table if not exists place(session text primary key, folder text not null) without rowid;
  create table if not exists begun(log text primary key, changed real not null, kit text, maker text, at real, replies integer, covered real, pays real, unknown integer) without rowid;"""
STEP = 100  # so many replies of a log at once, and a time that ends keeps each step before
ENDS = "select row from log where key >= 'done reply' and key < 'done replz' and +row > ? order by +row"  # it reads the index of the key alone, and + keeps SQLite from a walk through the whole log
ASK = """select done.row, ask.row, ask.at, done.at, ask.said, iif(done.long is null, done.said, coalesce(done.said, '') || (select said from long where digest = done.long)) from log as done join log as ask on ask.row = cast(substr(done.key, 11) as integer)
  where done.row in (select value from json_each(?)) and done.at >= ? and ask.kind = 'reply' and ask.row > ? order by done.row"""  # and no view entry, which brings all that the model read with each ask
TURNS = "select row from log where kind in ('created', 'model', 'set', 'back') order by row"  # what gives an agent another model. From one to the next each reply has the same, so one ask tells it of all whose text stands elsewhere

def logs(home):
  """The log of each agent and when it last changed, the newest first. What stands in a folder with a dot is a copy that furb makes of them."""
  found = []
  for log in home.glob("sessions/*/*/log"):
    if log.parent.name[0] == ".": continue
    try: found.append((max(one.stat().st_mtime for one in (log, log.with_name("log-wal")) if one.exists()), log))
    except (OSError, ValueError): continue  # it went meanwhile
  return sorted(found, reverse=True)

def opened(log, use):
  """What use(db) gives of a log, which is only read."""
  for how in "mode=ro", "immutable=1":  # with nobody at work there SQLite finds no file beside the log, and some refuse the first then
    try:
      db = sqlite3.connect("file:%s?%s" % (str(log).replace("%", "%25").replace("?", "%3f").replace("#", "%23"), how), uri=True, timeout=1)
      try: return use(db)
      finally: db.close()
    except sqlite3.OperationalError as no:
      if "unable to open" not in str(no) or how == "immutable=1": raise

def replies(log, had, since, until):
  """Each reply of an agent itself after what stands in had = [mark, upto, ..]: [row, when it was asked, when it ended, its model, what it told]. Then the mark of this log, the last row that was looked at, and whether that is all."""
  def use(db):
    got = []
    made, begins = db.execute("select made, coalesce((select row from log where key = made), 0) from life").fetchone() or ("", 0)
    last, mark = db.execute("select coalesce(max(row), 0) from log").fetchone()[0], "%s %d" % (made, log.stat().st_ino)
    upto = had[1] if had[0] == mark and had[1] <= last else begins  # another log can stand at the same place
    db.set_progress_handler(lambda: time.time() > until, 200)
    try:
      ends, turns, models = [row for row, in db.execute(ENDS, [upto])], [row for row, in db.execute(TURNS)], {}
      for n in range(0, len(ends), STEP):
        if time.time() > until: return got, mark, upto, False
        some = ends[n:n + STEP]
        for row, ask, asked, ended, short, said in db.execute(ASK, [json.dumps(some), since, begins]).fetchall():
          value, at = json.loads(said)[2], bisect.bisect(turns, ask)
          if not isinstance(value, list) or not isinstance((value + [0] * 3)[2], dict): continue
          if short or at not in models: models[at] = json.loads(short or db.execute("select said from entry where row = ?", [ask]).fetchone()[0])[2]
          got.append((row, asked, ended, models[at], value[2]))
        upto = some[-1]
      return got, mark, max(upto, last), True
    except sqlite3.OperationalError as no:
      if "interrupted" not in str(no): raise
      return got, mark, upto, False
  return opened(log, use)

def beginning(db):
  """Who began an agent, when, and what it cost since: [kit, the agent that began it, when, replies, covered, to pay, replies that told no price]. The log keeps a sum by model and account, also of the replies that were stopped."""
  at, said = db.execute("select at, said from entry where key = (select made from life)").fetchone() or (0, "[]")
  given = (json.loads(said) + [None] * 4)[3] or {}
  return [given.get("kit") or ("voice" if given.get("voice") else None), given.get("by"), at, *db.execute("select total(replies), total(iif(plan, usd, 0)), total(iif(plan, 0, usd)), total(replies) - total(priced) from spent").fetchone()]  # a call of before named only that it is a voice

def begun(db, home, until):
  """What each kit cost since it began: all of an agent that it began, and of each one that such an agent began. What was read once stays, so a session that is deleted takes nothing away. A kit that pays a service itself writes a line for each use into state/paid/<kit>.jsonl of the home of furb."""
  known, left, late, sums = dict(db.execute("select log, changed from begun")), [], 0, {}
  new, read = [(changed, log) for changed, log in logs(home) if known.get(str(log)) != changed], []
  def reads(one):
    if time.time() > until: return None
    try: return opened(one[1], beginning)
    except (OSError, ValueError, sqlite3.Error) as no: return no
  pool = concurrent.futures.ThreadPoolExecutor(SIDE)
  for (changed, log), job in [(one, pool.submit(reads, one)) for one in new]:
    try: got = job.result(max(0, until - time.time()) + .1)
    except concurrent.futures.TimeoutError: got = None
    if got is None: late += 1
    elif isinstance(got, Exception): left.append([folder(log.parent.parent), log.parent.name, str(got)])
    else: read.append((str(log), changed, *got))
  every_ = {log: (kit, maker, more) for log, _, kit, maker, *more in [*db.execute("select * from begun"), *read]}
  try:
    with db: db.executemany("insert or replace into begun values(?, ?, ?, ?, ?, ?, ?, ?, ?)", read)
  except sqlite3.Error: pass  # another look writes for long: the next one reads them again
  def adds(kit, at, *more):
    one = sums.setdefault(kit, [at, 0, 0, 0, 0])
    one[:] = [min(one[0], at), *(a + b for a, b in zip(one[1:], more))]
  for log, (kit, maker, more) in every_.items():
    met = set()
    while not kit and maker and maker not in met:  # up to the first one that a kit began
      met.add(maker)
      kit, maker, _ = every_.get(str(pathlib.Path(log).parent.parent / maker / "log"), (None, None, None))
    if kit and more[1]: adds(kit, *more)
  for file in sorted((home / PAID).glob("*.jsonl")):
    for line in file.read_text(errors="replace").split("\n"):
      try: one = json.loads(line); adds(file.stem, float(one["at"]), 1, 0, one.get("usd") or 0, one.get("usd") is None)
      except (ValueError, TypeError, KeyError): continue  # the last line can be half written
  return {"rows": sorted(([kit, at, int(uses), round(covered, 4), round(pays, 4), int(unknown)] for kit, (at, uses, covered, pays, unknown) in sums.items()), key=lambda one: (-one[3] - one[4], -one[2])), "left": left, "late": late}

def every(home, since, until, some=True):
  """What is known of all logs, as the tables of KEPT, and {its number there: (log, whole)} of each agent. whole is False when the time did not reach its end, and a fault of SQLite when nobody can read it. The next look reads only the rows after what is kept."""
  those, file = [(changed, log) for changed, log in logs(home) if some and changed >= since], home / KEPT
  for place in str(file), ":memory:":  # a disk that is full or shut costs the next look its time, and no number
    try:
      if place == str(file): file.parent.mkdir(parents=True, exist_ok=True)
      db = sqlite3.connect(place, timeout=3)
      db.executescript(TABLES)
      with db:
        for old in "reply", "share": db.execute("delete from %s where asked < ?" % old, [since - 86400])
        db.executemany("insert or ignore into seen(log) values(?)", [(str(log),) for _, log in those])
        db.executemany("insert or replace into place values(?, ?)", [(str(place), folder(place)) for place in {log.parent.parent for _, log in those}])
      seen = {log: had for log, *had in db.execute("select log, mark, upto, changed, id from seen")}
      break
    except (OSError, sqlite3.Error) as no:
      if type(no) is sqlite3.DatabaseError and place == str(file): file.unlink()  # it is torn, and all in it stands in the logs
  def reads(one):
    changed, log = one
    if seen[str(log)][2] == changed: return True
    if time.time() > until: return False
    try: return replies(log, seen[str(log)], since, until)
    except (OSError, sqlite3.Error) as no: return no
  found = {had[3]: (pathlib.Path(log), True) for log, had in seen.items()}  # a log that was deleted or moved away since cost what it cost
  pool = concurrent.futures.ThreadPoolExecutor(SIDE)
  for (changed, log), job in [(one, pool.submit(reads, one)) for one in those]:
    mark, upto, _, id = seen[str(log)]
    try: got = job.result(max(0, until + 1 - time.time()))
    except concurrent.futures.TimeoutError: got = False  # a disk that gives one log late keeps back no other
    found[id] = log, got[3] if isinstance(got, tuple) else got
    if not isinstance(got, tuple): continue
    new, now, last, whole = got
    try:
      with db:
        if now != mark or last < upto:  # its first rows are no longer those that are kept
          for old in "reply", "share": db.execute("delete from %s where log = ?" % old, [id])
        before = {kind: known for kind, *known in db.execute("select kind, share, ends from share where log = ? order by row", [id])}
        for row, asked, ended, model, said in new:
          if said.get("usd") is None and not said.get("read") and not said.get("out") and not said.get("new"): continue  # nobody was asked
          who = (said.get("who") or "").split(" (")[0]  # the name of an organization is told only when the login names it
          db.execute("insert or replace into reply values(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (id, row, asked, ended, model or "", who, said.get("usd"), bool(said.get("plan")), said.get("read") or 0, sum(said.get(part) or 0 for part in ("read", "written", "new", "out"))))
          for kind, known in (said.get("limits") or {}).items():
            if not isinstance(known, list) or len(known) != 2 or not known[1] or before.get(kind) == known: continue  # most replies tell the same again, 48,000 of them in a week in place of 3,600
            before[kind] = known
            db.execute("insert or replace into share values(?, ?, ?, ?, ?, ?, ?)", (id, row, kind, asked, who, *known))
        db.execute("update seen set mark = ?, upto = ?, changed = ? where id = ?", (now, last, changed if whole else 0, id))
    except sqlite3.Error: found[id] = log, False  # another look writes for long: the next one reads these rows again
  return db, found

def folder(place):
  try: return (place / "folder").read_text().strip()
  except (OSError, ValueError): return place.name

def limits(db, now):
  """Each limit that is open, and who used it. A share that fell was lifted by a person, so what was spent before that counts no more."""
  open_ = {}
  for at, account, kind, share, ends in db.execute("select asked, who, kind, share, ends from share where ends > ? order by asked", [now]):
    one = open_.get((account, kind))
    if not one or ends != one[1]:
      long = next((long for name, long in LONG.items() if kind.startswith(name)), 0)
      if long: open_[account, kind] = [share, ends, ends - long]
      continue
    if share < one[0] - .05: one[2] = at
    one[0] = share
  return [[account, kind, *one, db.execute("select log, sum(usd) from reply where who = ? and asked >= ? group by log having sum(usd) > 0 order by 2 desc", [account, one[2]]).fetchall()] for (account, kind), one in open_.items()]

def listed(place):
  """The list of a project: its own, or that in the home of furb, as _find() of kits/wishes/agent.py names it."""
  if (place / LIST).is_file(): return place / LIST
  name = re.sub(r"[^A-Za-z0-9.-]", "-", place.name)[:40] + "-" + hashlib.sha256(str(place).encode()).hexdigest()[:8]
  return pathlib.Path(os.environ.get("FURB_HOME") or os.path.expanduser("~/.furb")) / "wishes/at" / name / "list.toml"

def project(here):
  """The folder that has the list of the kit wishes: this one or one above, and for a worktree the main folder."""
  for place in (here, *here.parents):
    try: link = re.match(r"gitdir: (/.+)/\.git/worktrees/", (place / ".git").read_text())
    except (OSError, ValueError): link = None
    if link: return pathlib.Path(link[1])
    if listed(place).is_file(): return place
  return here

def wishes(top, first):
  """What people asked for here and got since then. The kit wishes writes each value of its list as JSON, and the Python of a machine can be too old to read TOML."""
  try: text = listed(top).read_text()
  except (OSError, ValueError): return []
  found = []
  for part in ("\n" + text).split("\n[[wish]]\n")[1:]:
    one = {}
    for line in part.split("\n"):
      key, _, said = line.partition(" = ")
      try: one[key] = json.loads(said)
      except ValueError: continue  # a person wrote it by hand
    at, ended = one.get("at"), one.get("ended", one.get("changed"))
    if one.get("state") == "done" and isinstance(at, int) and isinstance(ended, int) and ended >= max(first, at): found.append([str(one.get("id")), str(one.get("words")), at, ended])
  return sorted(found, key=lambda one: one[2] - one[3])

BY = "hour", "session", "agent", "account", "model", "limit", "wish", "kit"  # the first five in the order of a row

def money(usd): return "${:,.2f}".format(usd)

def lasted(seconds):
  minutes = round(seconds / 60)
  return "%d min" % minutes if minutes < 60 else "%d h %d min" % divmod(minutes, 60) if minutes < 1440 else "%d d %d h" % divmod(minutes // 60, 24)

def tokens(n): return "%.0fM" % (n / 1e6) if n >= 1e7 else "%.1fM" % (n / 1e6) if n >= 1e6 else "%.0fk" % (n / 1e3)

def came_true(got, today, days):
  """How long people waited for what they asked for, and what the agents of the folder took meanwhile."""
  when, first = "Today" if days == 1 else "In the last %d days" % days, today - 86400 * (days - 1)
  done = [one for one in got["wishes"] if one[3] >= first]
  if not done: return "%s nothing that a person asked for in this folder was finished. The kit wishes keeps that list, and prove() ends one." % when
  took, (used, cached, usd) = [one[3] - one[2] for one in done], [sum(day[n] for day in got["spent"][:days]) for n in range(3)]
  lines = ["%s %d thing%s that people asked for in this folder %s finished. From the words until a proof: %s in the middle, %s the fastest, %s the slowest." % (when, len(done), "s" * (len(done) > 1), "were" if len(done) > 1 else "was", lasted(statistics.median(took)), lasted(min(took)), lasted(max(took)))]
  lines.append("All agents of this folder took %s tokens in that time, %.0f%% of them from the cache, and %s at list price. That is %s tokens and %s for each, with the work on what is still open in it." % (tokens(used), 100 * cached / (used or 1), money(usd), tokens(used / len(done)), money(usd / len(done))))
  return "\n".join(lines + ["%s, %s: %s" % (name, lasted(ended - at), " ".join(said.split())[:120]) for name, said, at, ended in done[:30]])

def paid(rows):
  """What each kit cost, one in a line."""
  day = lambda at: time.strftime("%d %b", time.localtime(at))
  return "\n".join(["Each kit since it began, at list price. What a kit asks the agent itself counts as that agent's." if rows else "No kit has cost anything yet, in an agent that it began or a service that it paid."] + ["%s, since %s: %s" % (kit, day(at), priced(uses, *more, "use")) for kit, at, uses, *more in rows])

def priced(count, covered, pays, unknown, what="repl"):
  parts = ["%s on a subscription" % money(covered)] * bool(covered) + ["%s to pay" % money(pays)] * bool(pays) + ["%d with no known price" % unknown] * bool(unknown)
  return "%s in %d %s" % (", ".join(parts) or "nothing", count, what + {"repl": ("y", "ies"), "use": ("", "s")}[what][count != 1])

def words(got, today, by, days):
  """The same in lines, the largest first, after what is missing in it."""
  few = lambda n: "%d agent%s" % (n, "s" * (n != 1))
  if by == "kit": got = dict(got, left=got["begun"]["left"], late=got["begun"]["late"])
  short = ["Each sum here is too low: the time did not reach %s. Ask again when the machine is less busy." % few(got["late"])] * bool(got["late"])
  short += ["Each sum here is too low: the log of %s cannot be read: %s" % (few(len(got["left"])), ", ".join("%s in %s, %s" % tuple(one[n] for n in (1, 0, 2)) for one in got["left"][:9]))] * bool(got["left"])
  return "\n".join([*short, told_in(got, today, by, days)])

def told_in(got, today, by, days):
  names, rows, lines, sums = got["names"], [row for row in got["rows"] if row[0] >= today - (days - 1) * 86400], [], {}
  hour = lambda at: time.strftime("%a %d %b %H:%M", time.localtime(at))
  whose = lambda session, agent: names[agent] if names[session] == got["here"] else "%s in %s" % (names[agent], names[session])
  if by == "wish": return came_true(got, today, days)
  if by == "kit": return paid(got["begun"]["rows"])
  if by == "limit":
    for account, kind, share, ends, began, who in got["limits"]:
      whole = sum(one[2] for one in who) or 1
      lines.append("%s, %s: %.0f%% used, until %s. Of what furb spent there since %s: %s" % (names[account], kind.replace("_", " "), share * 100, hour(ends), hour(began), ", ".join("%s %.0f%%" % (whose(*one[:2]), 100 * one[2] / whole) for one in who[:12]) or "nothing"))
    return "\n".join(lines) or "No account told a limit that is open now."
  for row in rows:
    one = sums.setdefault((row[1], row[2]) if by == "agent" else row[BY.index(by)], [0, 0, 0, 0])
    for n in range(4): one[n] += row[5 + n]
  says = lambda one: priced(*one)
  name = {"agent": lambda key: whose(*key), "hour": hour}.get(by, lambda key: names[key] or "no account told, as by a reply that was stopped")
  lines.append("%s, at list price: %s." % ("Today" if days == 1 else "The last %d days" % days, says([sum(one[n] for one in sums.values()) for n in range(4)])))
  every = sorted(sums.items(), key=(lambda one: one[0]) if by == "hour" else lambda one: (-one[1][1] - one[1][2], -one[1][0]))
  lines += ["%s: %s" % (name(key), says(one)) for key, one in every[:30]]
  if len(every) > 30: lines.append("%d more" % (len(every) - 30))
  return "\n".join(lines)

def main():
  began, asked = time.time(), json.load(sys.stdin)
  now, home = time.time(), pathlib.Path(os.environ.get("FURB_HOME") or os.path.expanduser("~/.furb"))
  today = int(asked.get("since") or time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1)))
  first = today - 6 * 86400
  old, until = min(first, now - 7 * 86400), began + (25 if "by" in asked else MOST)  # an agent waits 30 s for it
  names, rows, left, late, whose = {}, [], [], 0, {}
  known = lambda name: names.setdefault(name, len(names))
  top, spent = project(pathlib.Path.cwd()), [[0, 0, 0] for _ in range(DAYS)]
  kits, others = asked.get("by", "kit") == "kit", asked.get("by") != "kit"  # what each kit cost stands in other tables, and only who asks for both shares the time
  db, found = every(home, old, until - (kits and others), others)
  folders = dict(db.execute("select session, folder from place"))
  for id, (log, whole) in found.items():
    late += whole is False
    session = folders.get(str(log.parent.parent), log.parent.parent.name)
    if isinstance(whole, Exception): left.append([session, log.parent.name, str(whole)])
    else: whose[id] = session, log.parent.name
  for id, hour, account, model, count, covered, pays, unknown, used, read in db.execute("""select log, cast((ended - ?) / 3600 as integer), who, model, count(*), total(iif(plan, usd, 0)), total(iif(plan, 0, usd)), count(*) - count(usd), sum(used), sum(read)
      from reply where ended >= ? group by 1, 2, 3, 4""", [first, first]):
    if id not in whose: continue
    session, agent = whose[id]
    rows.append([first + hour * 3600, known(session), known(agent), known(account), known(model), count, round(covered, 4), round(pays, 4), unknown])
    if session == str(top) or session.startswith("%s/" % top):
      for n, more in enumerate((used, read, covered + pays)): spent[max(0, DAYS - 1 - hour // 24)][n] += more
  told = [[known(account), kind, share, ends, began, [[*map(known, whose[id]), round(usd, 4)] for id, usd in who if id in whose]] for account, kind, share, ends, began, who in limits(db, now)]
  got = {"rows": rows, "begun": begun(db, home, until) if kits else {"rows": [], "left": [], "late": 0}, "limits": told, "names": list(names), "here": os.getcwd(), "wishes": wishes(top, first), "spent": spent, "left": left, "late": late}
  print(words(got, today, asked["by"], asked.get("days", 1)) if "by" in asked else json.dumps(got))

if __name__ == "__main__":
  main()
  sys.stdout.flush()
  os._exit(0)  # and no wait for a log that a disk still holds
