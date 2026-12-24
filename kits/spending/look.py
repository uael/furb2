#!/usr/bin/env python3
"""look: what the replies of every session of this furb cost in the last seven days, as JSON for the window and for spending(). {"since": time} on stdin says when today began.

names    each session, agent, account and model once. A row names them by their place here
rows     [hour, session, agent, account, model, replies, covered by a subscription, to pay, replies that told no price], in dollars at list price
limits   [account, limit, share used, when it ends, when it began, [[session, agent, dollars]]] of each limit that is open now
wishes   [name, words, when he asked, when a proof ended it] of what people asked for in this folder and got in these days, the slowest first
spent    [tokens, of them from the cache, dollars] of all agents of this folder, for today and each of the six days before
here     the session that asks, by its folder. left are the logs that nobody could read, and late says how many the time did not reach

With {"by": one of BY, "days": 1 to 7} beside it, it says in words what spending() tells an agent.
A reply that was stopped stands in no log, so it is not in here: 1 % of the price in a day of work.
The log of an agent is the one truth, so this keeps nothing. The log of a copy begins with the past of its source, which counts there alone. A log is only read."""
import collections, concurrent.futures, hashlib, json, os, pathlib, re, sqlite3, statistics, sys, time

DAYS, MOST, SIDE, LONG = 7, 7, 8, {"five_hour": 5 * 3600, "seven_day": 7 * 86400}  # the seconds that are left before the session ends this, how many logs are read side by side, and how long a limit runs, by how its name begins
LIST = ".furb/wishes/list.toml"  # of the kit wishes, in a project that has one
ASK = """select ask.at, done.at, json_extract(ask.said, '$[2]'), json_extract(done.said, '$[2][2]') from entry as done join entry as ask on ask.row = cast(substr(done.key, 11) as integer)
  where done.row in (select row from log where kind = 'done' and at >= ? and key glob 'done reply*') and ask.kind = 'reply'
  and ask.row > coalesce((select row from log where key = (select made from life)), 0) and json_type(done.said, '$[2][2]') = 'object' order by ask.row"""

def logs(home):
  """The log of each agent and when it last changed, the newest first. What stands in a folder with a dot is a copy that furb makes of them."""
  found = []
  for log in home.glob("sessions/*/*/log"):
    if log.parent.name[0] == ".": continue
    try: found.append((max(one.stat().st_mtime for one in (log, log.with_name("log-wal")) if one.exists()), log))
    except (OSError, ValueError): continue  # it went meanwhile
  return sorted(found, reverse=True)

def replies(log, since):
  """Each reply of an agent itself: when it was asked and ended, its model, and what it told."""
  for how in "mode=ro", "immutable=1":  # with nobody at work there SQLite finds no file beside the log, and some refuse the first then
    try:
      db = sqlite3.connect("file:%s?%s" % (str(log).replace("%", "%25").replace("?", "%3f").replace("#", "%23"), how), uri=True, timeout=1)
      try: return db.execute(ASK, [since]).fetchall()
      finally: db.close()
    except sqlite3.OperationalError as no:
      if "unable to open" not in str(no) or how == "immutable=1": raise

def folder(place):
  try: return (place / "folder").read_text().strip()
  except (OSError, ValueError): return place.name

def limits(told, now):
  """Each limit that is open, and who used it. A share that fell was lifted by a person, so what was spent before that counts no more."""
  open_ = {}
  for at, account, _, _, _, windows in told:
    for kind, known in windows.items():
      long = next((long for name, long in LONG.items() if kind.startswith(name)), 0)
      if not long or not isinstance(known, list) or len(known) != 2 or not known[1] > now: continue
      one = open_.setdefault((account, kind), [0, known[1], 0])
      if known[1] != one[1]: one[:] = [0, known[1], known[1] - long]
      elif known[0] < one[0] - .05: one[2] = at
      one[0], one[2] = known[0], one[2] or known[1] - long
  made = []
  for (account, kind), (share, ends, began) in open_.items():
    who = collections.Counter()
    for at, name, session, agent, usd, _ in told:
      if name == account and at >= began: who[session, agent] += usd
    made.append([account, kind, share, ends, began, [[*one, round(usd, 4)] for one, usd in who.most_common() if usd]])
  return made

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

BY = "hour", "session", "agent", "account", "model", "limit", "wish"  # the first five in the order of a row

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

def words(got, today, by, days):
  """The same in lines, the largest first, after what is missing in it."""
  few = lambda n: "%d agent%s" % (n, "s" * (n != 1))
  short = ["Each sum here is too low: the time did not reach %s. Ask again when the machine is less busy." % few(got["late"])] * bool(got["late"])
  short += ["Each sum here is too low: the log of %s cannot be read: %s" % (few(len(got["left"])), ", ".join("%s in %s, %s" % tuple(one[n] for n in (1, 0, 2)) for one in got["left"][:9]))] * bool(got["left"])
  return "\n".join([*short, told_in(got, today, by, days)])

def told_in(got, today, by, days):
  names, rows, lines, sums = got["names"], [row for row in got["rows"] if row[0] >= today - (days - 1) * 86400], [], {}
  hour = lambda at: time.strftime("%a %d %b %H:%M", time.localtime(at))
  whose = lambda session, agent: names[agent] if names[session] == got["here"] else "%s in %s" % (names[agent], names[session])
  if by == "wish": return came_true(got, today, days)
  if by == "limit":
    for account, kind, share, ends, began, who in got["limits"]:
      whole = sum(one[2] for one in who) or 1
      lines.append("%s, %s: %.0f%% used, until %s. Of what furb spent there since %s: %s" % (names[account], kind.replace("_", " "), share * 100, hour(ends), hour(began), ", ".join("%s %.0f%%" % (whose(*one[:2]), 100 * one[2] / whole) for one in who[:12]) or "nothing"))
    return "\n".join(lines) or "No account told a limit that is open now."
  for row in rows:
    one = sums.setdefault((row[1], row[2]) if by == "agent" else row[BY.index(by)], [0, 0, 0, 0])
    for n in range(4): one[n] += row[5 + n]
  def says(one):
    count, covered, pays, unknown = one
    parts = ["%s on a subscription" % money(covered)] * bool(covered) + ["%s to pay" % money(pays)] * bool(pays) + ["%d with no known price" % unknown] * bool(unknown)
    return "%s in %d repl%s" % (", ".join(parts) or "nothing", count, "y" if count == 1 else "ies")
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
  names, rows, told, left, late, folders = {}, {}, [], [], 0, {}
  top, spent = project(pathlib.Path.cwd()), [[0, 0, 0] for _ in range(DAYS)]
  known = lambda name: names.setdefault(name, len(names))
  def reads(log):
    if time.time() > until: return None
    try: return replies(log, old)
    except sqlite3.Error as no: return no
  those = [log for changed, log in logs(home) if changed >= old]
  with concurrent.futures.ThreadPoolExecutor(SIDE) as pool: each = list(pool.map(reads, those))
  for log, got in zip(those, each):
    if got is None: late += 1; continue
    place = log.parent.parent
    session = folders.get(place) or folders.setdefault(place, folder(place))
    if isinstance(got, sqlite3.Error): left.append([session, log.parent.name, str(got)]); continue
    for at, ended, model, said in got:
      said = json.loads(said)
      usd, account = said.get("usd"), (said.get("who") or "").split(" (")[0]  # the name of an organization is told only when the login names it
      if usd is None and not said.get("read") and not said.get("out") and not said.get("new"): continue  # nobody was asked
      told.append((at, known(account), known(session), known(log.parent.name), usd or 0, said.get("limits") or {}))
      if ended < first: continue
      if session == str(top) or session.startswith("%s/" % top):
        for n, more in enumerate((sum(said.get(part) or 0 for part in ("read", "written", "new", "out")), said.get("read") or 0, usd or 0)): spent[max(0, int((today + 86399 - ended) // 86400))][n] += more
      row = rows.setdefault((int(today + (ended - today) // 3600 * 3600), known(session), known(log.parent.name), known(account), known(model or "")), [0, 0, 0, 0])
      row[0] += 1
      row[3 if usd is None else 1 if said.get("plan") else 2] += 1 if usd is None else usd
  told.sort(key=lambda one: one[0])
  got = {"rows": [[*key, row[0], round(row[1], 4), round(row[2], 4), row[3]] for key, row in rows.items()], "limits": limits(told, now), "names": list(names), "here": os.getcwd(), "wishes": wishes(top, first), "spent": spent, "left": left, "late": late}
  print(words(got, today, asked["by"], asked.get("days", 1)) if "by" in asked else json.dumps(got))

if __name__ == "__main__": main()
