#!/usr/bin/env python3
"""look: whether the work of all in this folder gets better, and that of one agent from one compaction to the next, as Markdown for a person and for the agent. The first word is the path of its log, and stdin holds each thing that a person took, as [when, rounds, how often he came back to it]. With two words more, as `repaired 48`, it prints that one number of all work over the last 48 hours.

A piece of work is a commit that a command of the agent made: its hash stands in what the command wrote, and its time lies within the run. An agent that commits nothing is measured by its answers.
Repaired is one whose lines a later fix took away or changed within SOON. Each piece gets that long, so one that landed just now makes no agent look better than it is.
Tokens are those that no cache gave. Minutes are those in which a reply or a command of it ran. The log is only read, and nothing is kept."""
import bisect, json, os, re, sqlite3, statistics, subprocess, sys, time

SOON, ROWS, OLDEST, DAY = 6 * 3600, 12, 30 * 86400, 86400  # of 465 repairs in one repository four fifths came within six hours
PATIENCE = 90  # git gives 34 MB in 2 seconds, and in 40 on a machine with much to do
SLOW = "This machine is too busy: git took over %d seconds, so what rests on it is missing here. Ask again later." % PATIENCE
MEND = re.compile(r"(?i)^(fix|revert|hotfix)|^(?!\w+(\([^)]*\))?!?: ).*\b(fix(es|ed)?|repairs?|reverts?)\b")  # a title with a kind in front, as `feat: `, says by that alone what it is
HASH, LEAST = re.compile(r"\b[0-9a-f]{7,40}\b"), 12  # a line with fewer signs, such as a bracket, says nothing of who wrote it
ASKED = re.compile(r"You are ended after this\.|Your context is compacted after this\.|Step back\. ")

def opened(log):
  for how in "mode=ro", "immutable=1":  # with nobody at work there SQLite finds no file beside the log, and some refuse the first then
    try:
      db = sqlite3.connect("file:%s?%s" % (os.path.realpath(log).replace("%", "%25").replace("?", "%3f").replace("#", "%23"), how), uri=True, timeout=5)
      db.execute("select 1 from life").fetchone()
      return db
    except sqlite3.OperationalError as no:
      if "unable to open" not in str(no) or how == "immutable=1": raise

def git(*words):
  try: return subprocess.run(["git", "--no-optional-locks", *words], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=PATIENCE).stdout.decode(errors="replace")
  except OSError: return ""

def repaired(since):
  """The commits that a later fix changed soon, each with the seconds until the first one, by the last commit that wrote each line which it takes away."""
  wrote, when, found = {}, {}, {}
  for part in git("log", "--no-merges", "--reverse", "--since=%d" % since, "--format=%x01%H %ct %s", "-p", "-U0", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames").split("\x01")[1:]:
    head, _, rest = part.partition("\n")
    one, at, title = (head + "  ").split(" ", 2)
    when[one], came, gone, path, body = int(at), [], [], "", False
    for line in rest.split("\n"):
      if line.startswith("diff --git "): path, body = line, False
      elif line.startswith("@@"): body = True
      elif body and line[:1] in ("+", "-") and len(line.strip()) > LEAST: (came if line[0] == "+" else gone).append((path, line[1:]))
    for line in gone if MEND.search(title) else ():
      if line in wrote and when[one] - when[wrote[line]] <= SOON: found.setdefault(wrote[line], when[one] - when[wrote[line]])
    for line in came: wrote[line] = one
  return found

def spans(db, commits):
  """What each context of the agent did, the oldest first."""
  db.execute("begin")  # all of it reads the log as it stood at one moment: an agent that asks in the middle of its work writes on meanwhile
  born = db.execute("select coalesce((select row from log where key = (select made from life)), 0)").fetchone()[0]  # a copy begins with the past of its source
  at = dict(db.execute("select row, at from log where row > ?", (born,)))
  cuts = [row for row, in db.execute("select row from log where kind = 'forget' and row > ? order by row", (born,))]
  every = [{"until": None, "ran": [], "tokens": 0, "commits": set(), "answers": 0, "changed": []} for _ in range(len(cuts) + 1)]
  span = lambda row: every[bisect.bisect_left(cuts, row)]
  for cut, one in zip(cuts, every): one["until"] = at[cut]
  own, taken, hashes = {}, set(), {}
  for one, when in commits: hashes.setdefault(one[:7], []).append((one, when))
  for row, kind, said in db.execute("select row, kind, said from entry where row > ? and kind in ('ask', 'answer', 'message') order by row", (born,)):
    words = json.loads(said)
    if kind == "ask" and words[1] is None and ASKED.match(str(words[4])): own["ask%d" % row] = True
    elif kind == "ask" and words[1] is None: own["ask%d" % row] = False
    elif kind == "message" and str(words[1])[:1] == "@" or kind == "answer" and words[2] not in own: span(row)["answers"] += 1
  for row, key, said in db.execute("select row, key, said from entry where row > ? and kind = 'done' and (key glob 'done reply*' or key glob 'done bash*' or key glob 'done ask*') order by row", (born,)):
    began = at.get(int(re.sub(r"\D", "", key) or 0))
    if began is None: continue
    one, id = span(row), key[5:]
    if id[:3] == "ask":
      if own.get(id): one["changed"] += [str(path) for path in json.loads(said)[2] or []]
      continue
    one["ran"].append((began, at[row]))
    if id[:5] == "reply":
      used = next((part for part in json.loads(said)[2] or [] if isinstance(part, dict) and "written" in part), {})
      one["tokens"] += sum(used.get(part) or 0 for part in ("new", "written", "out"))
      continue
    for word in {word for word in HASH.findall(said) if word[:7] in hashes}:
      for whole, when in hashes[word[:7]]:
        if whole.startswith(word) and whole not in taken and began - 1 <= when <= at[row] + 1:
          taken.add(whole); one["commits"].add(whole)
  return [one for one in every if one["ran"]]

def minutes(ran):
  """How long one or more of these ran."""
  whole = end = 0
  for began, ended in sorted(ran): whole, end = whole + max(0, ended - max(began, end)), max(end, ended)
  return whole / 60

def short(n): return "%.1fM" % (n / 1e6) if n >= 1e6 else "%.0fk" % (n / 1e3)

def told(every, bad, when, now, home=""):
  pieces = "commits" if any(one["commits"] for one in every) else "answers"
  fixed, bad = pieces == "commits" and bad is not None, bad or {}
  count = lambda one: len(one["commits"]) if pieces == "commits" else one["answers"]
  def sums(those):
    n, old = sum(map(count, those)), [c for one in those for c in one["commits"] if now - when[c] >= SOON]
    each = lambda whole: whole / n if n else None
    return n, each(sum(one["tokens"] for one in those)), each(sum(minutes(one["ran"]) for one in those)), sum(c in bad for c in old), len(old)
  if len(every) < 2: return "This agent has one context so far, so there is nothing to compare yet. Ask again after its next compaction."
  third = max(1, len(every) // 3)
  first, last = sums(every[:third]), sums(every[-third:])
  old = sorted((c for one in every for c in one["commits"] if now - when[c] >= SOON), key=when.get)
  lines = []
  if first[0] and last[0]:
    lines.append("One %s took %s tokens and %.0f minutes in the first %s, and %s and %.0f in the last." % (pieces[:-1], short(first[1]), first[2], "context" if third == 1 else "%d contexts" % third, short(last[1]), last[2]))
    if fixed and len(old) > 1: lines[0] += " Of the commits that are %d hours old, a fix came that soon to %d of the first %d and to %d of the next %d." % (SOON // 3600, len({*bad} & {*old[:len(old) // 2]}), len(old) // 2, len({*bad} & {*old[len(old) // 2:]}), len(old) - len(old) // 2)
    lines[0] += " The work is not the same, so trust a direction that holds over several rows, and no single one."
  else: lines.append("Too few %s ended to compare the first contexts with the last." % pieces)
  lines += ["", "| Context until | %s | Tokens each | Minutes each |%s Changed for next time |" % (pieces.capitalize(), " Fixed soon |" * fixed), "|---|--:|--:|--:|%s---|" % ("--:|" * fixed)]
  for one in every[-ROWS:]:
    n, tokens, took, mended, old = sums([one])
    until = time.strftime("%d %b %H:%M", time.localtime(one["until"])) if one["until"] else "now"
    paths = [*dict.fromkeys(path.replace(home, "", 1) if home and path.startswith(home) else path for path in one["changed"])]
    names = ", ".join("`%s`" % re.sub(r"[`|\s]+", " ", path)[-60:] for path in paths[:2]) + " and %d more" % (len(paths) - 2) * (len(paths) > 2)
    lines.append("| %s | %d | %s | %s |%s %s |" % (until, n, short(tokens) if n else "", "%.0f" % took if n else "", (" %s |" % ("%d of %d" % (mended, old) if old else "")) * fixed, names))
  if len(every) > ROWS: lines += ["", "%d older contexts are in the first sentence and not in the table." % (len(every) - ROWS)]
  return "\n".join(lines)

def numbers(things, when, bad, now):
  """Four numbers of all work in this folder, for each of the last days, or weeks once there are more than two. With bad as None nobody knows what was repaired."""
  old = {one: at for one, at in when.items() if now - at >= SOON}
  first = min([at for at, *_ in things] + [*old.values()] + [now])
  long, today = 7 if now - first > 14 * DAY else 1, time.mktime(time.strptime(time.strftime("%Y-%m-%d", time.localtime(now)), "%Y-%m-%d"))
  begins = [today + DAY - long * DAY * n for n in range(4, 0, -1) if first < today + DAY - long * DAY * (n - 1)]
  day = lambda at: time.strftime("%d %b", time.localtime(at + DAY / 2))  # the middle of a day is in it also where the clock was changed
  rows = {"Rounds until a thing is taken": [], "Things that he came back to": [], "Commits repaired within %d hours" % (SOON // 3600): [], "Minutes until that repair, the median": []}
  for begin in begins:
    taken, made = ([one for one, at in those if begin <= at < begin + long * DAY] for those in ([(one, one[0]) for one in things], old.items()))
    mended = [bad[one] / 60 for one in made if one in (bad or {})]
    cells = "%.1f" % statistics.mean(n for _, n, _ in taken) if taken else "", "%d of %d" % (sum(n > 0 for *_, n in taken), len(taken)) if taken else "", "%d of %d" % (len(mended), len(made)) if made and bad is not None else "", "%.0f" % statistics.median(mended) if mended else ""
    for row, cell in zip(rows.values(), cells): row.append(cell)
  shown = {name: row for name, row in rows.items() if any(row)}
  if not shown: return ""
  lines = ["**All work here**", "", "| | %s |" % " | ".join(day(at) + (" to " + day(at + 6 * DAY)) * (long > 1) for at in begins), "|---|%s" % ("--:|" * len(begins))] + ["| %s | %s |" % (name, " | ".join(row)) for name, row in shown.items()]
  if not things: lines += ["", "How many rounds a thing takes comes here with the first one that ends on the list of what people want."]
  return "\n".join(lines)

NAMES = {"rounds": "Rounds until a thing is taken", "again": "Things that he came back to, of 100", "repaired": "Commits repaired, of 100", "minutes": "Minutes until a repair"}
def number(name, hours, things, when, bad, now):
  """One of the four over the last hours, for who wants to see whether a change lowered it. None where nothing was counted."""
  since = now - hours * 3600
  taken, made = [one for one in things if one[0] >= since], [one for one, at in when.items() if at >= since and now - at >= SOON]
  mended = [bad[one] / 60 for one in made if one in bad]
  if name == "rounds": return statistics.mean(n for _, n, _ in taken) if taken else None
  if name == "again": return 100 * sum(n > 0 for *_, n in taken) / len(taken) if taken else None
  if name == "repaired": return 100 * len(mended) / len(made) if made else None
  return statistics.median(mended) if mended else None

def changes(path, now):
  """What somebody changed in how all work, each with the number that it shall lower, as try_change() of the skill improve-work wrote it. A later row of the same change stands for the earlier one."""
  rows = {}
  try:
    with open(path, encoding="utf-8") as file:
      for row in map(json.loads, file): rows.pop(row["what"], None); rows[row["what"]] = row
  except FileNotFoundError: return ""
  plain = lambda text: re.sub(r"[`|\s]+", " ", text).strip()
  lines = ["**Changes to how all work**", "", "| Change | It shall lower | Before | After |", "|---|---|--:|---|"]
  for row in [*rows.values()][-8:]:
    due, after = row["at"] + row["hours"] * 3600, row["after"]
    if after is None: told = time.strftime("looks again %d %b %H:%M", time.localtime(due)) if now < due + 3600 else "could not be counted"
    else: told = "%g, %s" % (after, "so it stays" if after < row["before"] else "taken away" if row.get("gone") else "to be taken away")
    lines.append("| %s | %s | %g | %s |" % (plain(row["what"]), NAMES.get(row["number"]) or "`%s`" % plain(row["number"])[:60], row["before"], told))
  return "\n".join(lines)

def main():
  now, things, one = time.time(), json.loads(sys.stdin.read() or "[]"), sys.argv[2:]
  try: when = {one: int(at) for one, at in (line.split(" ") for line in git("log", "--no-merges", "--since=%d" % (now - OLDEST), "--format=%H %ct").splitlines())}
  except subprocess.TimeoutExpired: return sys.exit(SLOW) if one else print(SLOW)
  if not one: db = opened(sys.argv[1]); every = spans(db, when.items()); db.close()  # what comes takes long, and an open read keeps the log of an agent at work from being cut
  try: bad = repaired(now - OLDEST)
  except subprocess.TimeoutExpired: bad = None
  if one:
    got = sys.exit(SLOW) if bad is None else number(one[0], float(one[1]), things, when, bad, now)
    return sys.exit("Nothing of this kind was counted in the last %s hours." % one[1]) if got is None else print("%.1f" % got)
  head = [part for part in (SLOW * (bad is None), numbers(things, when, bad, now), changes(os.path.dirname(os.path.realpath(sys.argv[1])) + "/../changes", now)) if part]
  print("\n\n".join([*head, *["**This agent**"] * bool(head), told(every, bad, when, now, os.getcwd() + "/")]))

if __name__ == "__main__": main()
