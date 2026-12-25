#!/usr/bin/env python3
"""What happened since a moment: a few rows out of the logs, for a person who comes back. It only reads.

stdin: {"since": "09:00" or seconds, "everywhere": false, "work": [[who, [what, ..]], ..], "wish": {"words", "state", "with", "result"}}. A since that is no moment, as "red door", seeks who has that work, in each session. {"gave": true} asks for the time of the last result of each agent, and {"for": [names]} what each of these was begun for, as JSON. It runs on the python3 of the machine, 3.9 on macOS."""
import collections, concurrent.futures, datetime, json, os, pathlib, re, sqlite3, subprocess, sys, time

MOST = 12
KITS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")

def moment(words, now):
  """The time that a person names: 2h, 90m, 3 days, 09:00, yesterday, monday 18:00, 2026-12-24 09:00."""
  if not isinstance(words, str): return words
  words = re.sub(r"\b(since|ago|at|last)\b", " ", words.strip().lower()).split()
  here = datetime.datetime.fromtimestamp(now)
  text = " ".join(words)
  if m := re.fullmatch(r"(\d+(?:\.\d+)?) ?(m|min|minutes?|h|hours?|d|days?|w|weeks?)", text):
    return now - float(m[1]) * {"m": 60, "h": 3600, "d": 86400, "w": 604800}[m[2][0]]
  day, clock = here.replace(hour=0, minute=0, second=0, microsecond=0), None
  named = False
  for word in words:
    if m := re.fullmatch(r"(\d{1,2})(?::|h)(\d\d)?", word):
      if clock is not None or int(m[1]) > 23 or int(m[2] or 0) > 59: return None
      clock = datetime.timedelta(hours=int(m[1]), minutes=int(m[2] or 0))
    elif named: return None
    elif word == "today": named = True
    elif word == "yesterday": day, named = day - datetime.timedelta(days=1), True
    elif word in DAYS: day, named = day - datetime.timedelta(days=(here.weekday() - DAYS.index(word)) % 7), True
    else:
      try: day, named = datetime.datetime.strptime(word, "%Y-%m-%d"), True
      except ValueError: return None
  if not named and clock is None: return None
  at = day + (clock or datetime.timedelta())
  if at > here and named and not any(word in DAYS for word in words): return None
  if at > here: at -= datetime.timedelta(days=7 if named else 1)
  return at.timestamp()

def opened(log):
  for how in ("mode=ro", "immutable=1"):
    try:
      db = sqlite3.connect("file:%s?%s" % (str(log).replace("%", "%25").replace("?", "%3f").replace("#", "%23"), how), uri=True, timeout=1)
      db.execute("select 1 from log limit 1")
      return db
    except sqlite3.OperationalError as no: fault = no
  raise fault

def first(text, most=110):
  """The first line that says something, without the signs of Markdown and no part of a table. One that ends with a colon only leads to the next."""
  rows = [re.sub(r"[*`#>|]+", "", row).strip(" -") for row in str(text).splitlines() if row.strip()[:3] != "```" and row.strip()[:1] != "|"]
  rows = [row for row in rows if re.search(r"\w", row) and not row.startswith("[A PART")]
  row = next((row for row in rows if row[-1] != ":"), rows[0] if rows else "")
  return row if len(row) <= most else row[:most].rsplit(" ", 1)[0] + " …"

def called(db, log):
  """Its name of now, and the row behind which its own life begins: a copy has the past of its source in front."""
  name, born = log.parent.name, (db.execute("select row from log where key = (select made from life)").fetchone() or (0,))[0]
  for (said,) in db.execute("select said from entry where kind = 'named' and row > ? and undone is null order by row", (born,)): name = json.loads(said)[1]
  return name, born

def sought(log, words):
  """Where these words were said of a piece of work: what others have from this agent and did not end yet, what it was asked and answered, and what a person told it."""
  db, got = opened(log), {"in work": [], "done": [], "said": []}
  name, born = called(db, log)
  hit = lambda text: all(word in text.lower() for word in words)
  line = lambda text: first(next((row for row in text.splitlines() if hit(row)), text))
  for at, said in db.execute("select at, said from call join entry on entry.row = call.row where kind = 'ask'"):
    said = json.loads(said)
    if said[2][:1] != "@" and hit(str(said[4])): got["in work"].append((at, said[2], line(said[4])))
  for key, said in db.execute("select key, said from entry where kind = 'ask' and key is not null and row > ? and undone is null", (born,)):
    if key.split()[0] in ("ask", log.parent.name, name): continue  # it asked itself, as before its past shrinks
    said = json.loads(said)
    ended = hit(str(said[3])) and db.execute("select at, said from entry where kind = 'answer' and json_extract(said, '$[2]') = ? order by row desc limit 1", (said[1],)).fetchone()
    if ended: got["done"].append((ended[0], log.parent.name, "%s → %s" % (line(said[3]), first(json.loads(ended[1])[3]))))
  for at, said in db.execute("select at, said from entry where kind = 'message' and row > ? and undone is null", (born,)):
    said = json.loads(said)
    if said[1][:1] == "@" and hit(str(said[4])): got["said"].append((at, log.parent.name, line(said[4])))
  return name, got

def whose(logs, own, words, since, now):
  """Who has a piece of work and since when, who ended it, and whom a person told of it, the newest first."""
  got, left, named = collections.defaultdict(list), [], {}
  for log in logs:
    try:
      if max(one.stat().st_mtime for one in (log, log.with_name("log-wal")) if one.exists()) < since: continue
      room = log.parent.parent
      named[room, log.parent.name], those = sought(log, words.lower().split())
      for how in those: got[how] += [(at, (room, who), text) for at, who, text in those[how] if at >= since or how == "in work"]
    except (OSError, ValueError, sqlite3.Error) as no: left.append("%s/%s: %s" % (log.parent.parent.name, log.parent.name, no))
  told = lambda who: named.get(who, who[1]) + (" of " + home_of(who[0]).name) * (who[0] != own)  # who was asked by the name that he had then
  found = sum(map(len, got.values()))
  out = ['Of "%s", in all sessions of this machine since %s: %s.' % (words, datetime.datetime.fromtimestamp(since).strftime("%a %d %b"), count(found, "piece of work", "pieces of work"))]
  if not found: out += ["A moment reads as 2h, 90m, 3 days, 09:00, yesterday, monday 18:00 or 2026-12-24 09:00."]
  for how, head, when, most in ("in work", "In work", "%s, for %s: %s", MOST), ("done", "Done", "%s, %s ago: %s", 6), ("said", "You said", "to %s, %s ago: %s", 6):
    if rows := sorted(got[how], reverse=True): out += ["", "**%s**" % head] + ["- " + when % (told(who), lasted(now - at), text) for at, who, text in rows[:most]] + ["- and %d more" % (len(rows) - most)] * (len(rows) > most)
  return "\n".join(out + ["", "Not read: " + "; ".join(left[:3])] * bool(left))

def told(log, since):
  """What one agent finished, said to people and still asks them. What a command of a person gave back is no word of its agent, such as the /recap before this one."""
  db = opened(log)
  name, born = called(db, log)
  got = {"name": name, "done": [], "said": [], "waits": []}
  asked = {}
  for at, kind, said in () if since is None else db.execute("select at, kind, said from entry where at >= ? and row > ? and undone is null and kind in ('answer', 'say') order by row", (since, born)):
    said = json.loads(said)
    if kind == "say" and str(said[2] or "@")[0] == "@" and str(said[1])[:7] != "command": got["said"].append((at, said[4]))
    elif kind == "answer": asked[said[2]] = at, said[3]
  for id, (at, value) in asked.items():
    row = db.execute("select key, said from entry where kind = 'ask' and key like ? order by row desc limit 1", ("%." + id,)).fetchone() or db.execute("select key, said from entry where kind = 'ask' and json_extract(said, '$[1]') = ? and key is not null order by row desc limit 1", (id,)).fetchone()
    if row and row[0] and row[0].split()[0] not in ("ask", log.parent.name, got["name"]): got["done"].append((at, first(json.loads(row[1])[3], 70), value))
  for name, at, said in db.execute("select call.name, at, said from call join entry on entry.row = call.row where kind = 'ask' and json_extract(said, '$[2]') like '@%'"):
    if not re.search(r"state\\?['\"]: \\?['\"]paused", said): got["waits"].append((at, name, first(json.loads(said)[4])))
  return got

def results(own, now):
  """When each agent of a session that did anything in the last hour last came to a result, 0 for never: a change, an answer, a word to a person, or a command that brings its work to others."""
  got = {}
  for log in own.glob("*/log"):
    if log.parent.name[0] == "." or max(one.stat().st_mtime for one in (log, log.with_name("log-wal")) if one.exists()) < now - 3600: continue
    try:
      db = opened(log)
      name, born = called(db, log)
      last = [db.execute("select at from log where kind = ? and row > ? and undone is null order by row desc limit 1", (kind, born)).fetchone() for kind in ("write", "answer", "say")]
      brought = [(at,) for at, said in db.execute("select at, said from entry where kind = 'bash' and row > ? and undone is null order by row desc limit 200", (born,)) if re.search(r"\bgit (commit|push|merge)\b|\bland '", said)]
      got[name] = max([at for at, in [*filter(None, last), *brought[:1]]], default=0)
    except (OSError, ValueError, sqlite3.Error): pass  # one that cannot be read is not known, and nothing is said of it
  return got

LEADS = re.compile(r"\s*(?:You are (?:now |from here on )?(?:an? |the |my )?(?:copy|fork)\b(?: of (?:the expert )?[\w-]+)?(?:,? named [\w-]+)?|From (?:him|her|me|it)|One (?:thing|work)\b[^:.\n]{0,60}:|(?:for |with )?one (?:thing|work)(?: alone)?:?|(?:part|item) \d+ of ask\d+[^:.]{0,30}:|of (?:your own|ask\d+)(?:[^:.\n]|\d:\d){0,70}:|are the expert of|that takes?|and|you|take|build|now|please|[,.:])(?=[\s,.:])\s*", re.I)

MINE = re.compile(r"your (?:own )?(?:part|share|piece|rows?|work|task)\b[^:.]{0,40}:\s*", re.I)
def parts(said, name=""):
  """The sentences of a task, with neither what it quotes nor who the agent is, and of a path its last name."""
  said = re.sub(r"[*`]+", "", re.sub(r"(?:~|\B)/(?:[\w.@-]+/)+([\w.@-]+)", r"\1", re.sub(r"(?m)\[[^\]\n]* asks: answer with .*|^>.*", "", str(said))))[:12000]
  for one in re.split(r"(?<=[\w)][.?!;])\s+|\n+", re.sub(r"(?m)^\s*(?:[-+#]+|\d+[.)])\s+", "", said)):
    one = re.sub(r"^(?:You )?are (?:now |not )?%s\b[.,:]*\s*" % re.escape(name), "", " ".join(one.split())) if name else " ".join(one.split())
    while m := LEADS.match(one + " "): one = one[m.end():]
    if one := one.rstrip(".;: "): yield one

def purposes(asked):
  """What each agent was begun for, out of {name: its first task}: the first sentence that no other of them was given too. One with none of its own has "", since what several share tells nobody apart."""
  names = re.compile(r"\b(?:%s)\b" % "|".join(map(re.escape, sorted(asked, key=len, reverse=True)))) if asked else None
  same = lambda one: "".join(sorted(re.findall(r"\w+", names.sub("", one))))
  told = {name: [*parts(said, name)] for name, said in asked.items()}
  count = collections.Counter(one for all_ in told.values() for one in {*map(same, all_)})
  got = {}
  for name, all_ in told.items():
    own = [one for n, one in enumerate(all_) if count[same(one)] < 2 and (n < 6 or MINE.match(one))]  # far behind what all were told, only what is given to it alone says what it is for
    own = [MINE.sub("", one) for one in own]
    got[name] = first(". ".join(own[:1 + (len((own or [""])[0]) < 20)]), 160)  # a few words alone, such as the name of a wish, say nothing yet
  return got

def begun(own, names):
  """What each of these agents was begun for: the first task that another gave it, or the first words of a person. "" where nobody asked it for anything yet."""
  got, left = {}, set(names)
  for log in [own / name / "log" for name in names] + sorted(own.glob("[!.]*/log")):  # one that has another name by now is found among all
    if not left: break
    try:
      db = opened(log)
      name, born = called(db, log)
      if name not in left: continue
      left.discard(name)
      mine = ("ask", log.parent.name, name)
      asked = [(row, json.loads(said)[3]) for row, key, said in db.execute("select row, key, said from entry where kind = 'ask' and key is not null and row > ? and undone is null order by row limit 20", (born,)) if key.split()[0] not in mine]
      words = [(row, said[4]) for row, said in ((row, json.loads(said)) for row, said in db.execute("select row, said from entry where kind = 'message' and row > ? and undone is null order by row limit 20", (born,))) if said[1][:1] == "@"]
      got[name] = min(asked[:1] + words[:1], default=(0, ""))[1]
    except (OSError, ValueError, IndexError, sqlite3.Error): pass  # one that cannot be read is not known
  return purposes(got)

def home_of(room):
  """The folder in which a session works."""
  try: return pathlib.Path((room / "folder").read_text().strip())
  except (OSError, ValueError): return room

def lasted(seconds):
  m = int(seconds // 60)
  return "%d days %d h" % (m // 1440, m % 1440 // 60) if m >= 2880 else "%d h %02d min" % divmod(m, 60) if m >= 60 else "%d min" % m

def count(n, one, many=None): return "%d %s" % (n, one if n == 1 else many or one + "s")

def git(place, *words):
  """The lines that git says of a folder, none where it is gone or in no repository, and None when they cannot be read."""
  try: got = subprocess.run(["git", "-C", str(place), *words], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10, env={**os.environ, "LC_ALL": "C"})
  except subprocess.TimeoutExpired: return None
  except OSError: return []
  return got.stdout.splitlines() if not got.returncode else [] if "not a git repository" in got.stderr or not os.path.isdir(place) else None

def closes(own, work, waits, now):
  """Whether a session can be closed, or what is still open, not committed, not pushed, or left on the disk by it."""
  runs, busy, born, place = [], 0, now, home_of(own)
  for log in own.glob("[!.]*/log"):
    try:
      db = opened(log)
      born = min(born, (db.execute("select at from log order by row limit 1").fetchone() or [now])[0])  # the first row, since no index holds the times: to seek the oldest read all logs, and took a minute
      runs += [(at, first(said[2], 60)) for at, said in ((at, json.loads(said)) for at, said in db.execute("select at, said from call join entry on entry.row = call.row where kind = 'bash'")) if said[1] and KITS not in said[2]]  # what runs for a kit is no work of an agent, such as this look
      busy += bool(db.execute("select 1 from call join entry on entry.row = call.row where kind = 'reply' limit 1").fetchone())
    except (OSError, ValueError, sqlite3.Error): pass  # what cannot be read is named below
  asks = ["status", "--porcelain"], ["log", "--branches", "HEAD", "--not", "--remotes", "--since=@%d" % born, "--format=%H"], ["worktree", "list", "--porcelain"], ["remote"], ["rev-parse", "HEAD"]
  with concurrent.futures.ThreadPoolExecutor() as pool: changed, alone, trees, remote, head = pool.map(lambda words: git(place, *words), asks)  # each waits for the disk
  unread = None in (changed, trees, remote) or head and alone is None  # with no commit yet there is no head, and no log
  changed, alone, trees = [row[3:] for row in changed or []], alone or [], [row[9:] for row in trees or [] if row[:9] == "worktree "][1:]
  trees = [tree for tree in trees if os.path.exists(tree + "/.git") and os.stat(tree + "/.git").st_mtime >= born]
  owed = sum(len(those) for _, those in work)
  some = lambda those: ", ".join(those[:3]) + ", …" * (len(those) > 3)
  left = [count(owed, "task") + " not answered yet"] * bool(owed) + [count(busy, "agent") + " in the middle of a reply"] * bool(busy) + [count(len(waits), "question that waits for you", "questions that wait for you")] * bool(waits)
  left += ["%s at work, the oldest for %s: %s" % (count(len(runs), "command"), lasted(now - min(runs)[0]), min(runs)[1])] if runs else []
  left += [count(len(changed), "file") + " not committed: " + some(changed)] * bool(changed) + [count(len(alone), "commit") + " not pushed" + ", and there is no remote" * (not remote)] * bool(alone)
  left += [count(len(trees), "worktree") + " that it made: " + some(trees)] * bool(trees)
  left += ["what git holds of %s could not be read" % place.name] * bool(unread)
  if left: return "**Before you close this session**: " + "; ".join(left) + "."
  return "**This session can be closed**: nothing runs or waits" + (", and all in %s is committed and pushed." % place.name if head else ".")

def main():
  said = json.load(sys.stdin)
  now = said.get("now") or time.time()
  home = pathlib.Path(os.environ.get("FURB_HOME") or pathlib.Path.home() / ".furb")
  own = pathlib.Path(said.get("session") or os.environ.get("FURB_SESSION") or pathlib.Path(os.environ["TMPDIR"]).resolve().parents[1])
  if said.get("gave"): return print(json.dumps(results(own, now)))
  if "for" in said: return print(json.dumps(begun(own, said["for"])))
  since = moment(said["since"], now)
  if since is None: return print(whose((home / "sessions").glob("[!.]*/[!.]*/log"), own, said["since"], now - 30 * 86400, now))
  rooms = collections.defaultdict(list)
  left = []
  for log in (home / "sessions" if said.get("everywhere") else own).glob("*/*/log" if said.get("everywhere") else "*/log"):
    if log.parent.name[0] == ".": continue
    try:
      fresh = max(one.stat().st_mtime for one in (log, log.with_name("log-wal")) if one.exists()) >= since
      one = told(log, since if fresh else None)  # a question waits however long its agent has been still
      if fresh or one["waits"]: rooms[log.parent.parent].append(one)
    except (OSError, ValueError, sqlite3.Error) as no: left.append("%s/%s: %s" % (log.parent.parent.name, log.parent.name, no))
  rows, waits, places = [], [], {}
  for room, agents in rooms.items():
    place = home_of(room)
    places[place] = 1
    for one in agents:
      who = one["name"] if room == own else "%s of %s" % (one["name"], place.name)
      waits += [(at, who, name, text) for at, name, text in one["waits"]]
      if one["done"] or one["said"]:
        last = max(one["done"][-1:] + [(at, "", text) for at, text in one["said"][-1:]], key=lambda x: x[0])
        rows.append((len(one["done"]) + len(one["said"]), who, one, last))
  rows.sort(key=lambda x: (-x[0], x[1]))
  commits = [(place, git(place, "log", "--since=@%d" % since, "--format=%s")) for place in places if place.is_dir()]
  commits = [(place, those) for place, those in commits if those]
  sums = [(sum(len(one["done"]) for _, _, one, _ in rows), "task ended", "tasks ended"), (sum(len(those) for _, those in commits), "commit", "commits"), (len(rows), "agent spoke", "agents spoke")]
  out = ["Since %s, %s: %s." % (datetime.datetime.fromtimestamp(since).strftime("%a %d %b %H:%M"), "in all sessions of this machine" if said.get("everywhere") else "in this session", ", ".join(count(*one) for one in sums if one[0]) or "nobody ended a task")]
  wish, work = said.get("wish"), said.get("work") or []
  if wish: out += ["", "**You asked last**: %s" % first(wish["words"]), "", {"done": "It is done. ", "dropped": "You took it back. "}.get(wish["state"], "It is open%s. " % (", with " + wish["with"] if wish.get("with") else "")) + first(wish.get("result") or "", 300)]
  if waits: out += ["", "**Waits for you**"] + ["- %s, for %s: %s" % (who, lasted(now - at), text) for at, who, name, text in sorted(waits)[:MOST]] + ["- and %d more" % (len(waits) - MOST)] * (len(waits) > MOST)
  if work: out += ["", "| Who | In work |", "| --- | --- |"] + ["| %s | %s |" % (who, "; ".join(first(text, 80) for text in those)) for who, those in work]
  if rows: out += ["", "| Who | Tasks | The last of it |", "| --- | --- | --- |"] + ["| %s | %s | %s |" % (who, len(one["done"]) or "", (last[1] + " → " if last[1] else "") + first(last[2])) for _, who, one, last in rows[:MOST]]
  if len(rows) > MOST: out += ["", "%s did less: %s." % (count(len(rows) - MOST, "agent more", "agents more"), ", ".join(who for _, who, _, _ in rows[MOST:MOST + 8]) + " …" * (len(rows) > MOST + 8))]
  for place, those in sorted(commits, key=lambda x: -len(x[1]))[:3]: out += ["", "%s in %s, the last: %s" % (count(len(those), "commit"), place.name, first(those[0]))]
  if not rows and not waits and not commits and not work and not wish: out = ["Nothing ended and nobody spoke to you since %s." % datetime.datetime.fromtimestamp(since).strftime("%a %d %b %H:%M")]
  if not said.get("everywhere"): out += ["", closes(own, work, waits, now)]
  if left: out += ["", "Not read: " + "; ".join(left[:3])]
  print("\n".join(out))

if __name__ == "__main__": main()
