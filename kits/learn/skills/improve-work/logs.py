"""What the agents of this session read and said, and what they waited for, found on the machine and not in the memory of the one who seeks."""
import shlex as _shlex

def search_logs(pattern, who="", kinds="ask,answer,message,say", most=60):
  """Find a regular expression in the logs of all agents of this session, also of those that ended, the newest rows last. You read them with no print: await search_logs("red door|blue gate"). who takes some of them by their folders, as "main,tests": a folder keeps the first name of its agent. kinds="wrote,done" finds in their programs and in what came of them, which is long."""
  return bash(f'python3 - {_shlex.join([pattern, who, kinds, str(most)])}', _FINDS, show=span(), ok=None)

def where_time_goes(hours=4):
  """What all agents of this session did with their time in the last hours, in half a minute: how long a model worked, how long they waited with nothing else to do, and for which commands, the most first. You read it with no print. Begin with it: a cause that you remember is seldom the largest."""
  return bash(f"python3 - {hours:g}", _SPENDS, show=span(), ok=None, timeout=1200)

_FINDS = r"""
import glob, os, re, sqlite3, sys, time
from concurrent.futures import ThreadPoolExecutor
pattern, who, kinds, most = sys.argv[1:]
find, kinds, found = re.compile(pattern, re.I).search, kinds.split(","), []
logs = [one for one in glob.glob(os.environ["TMPDIR"].rstrip("/") + "/../../*/log") if not who or one.split("/")[-2] in who.split(",")]
def seek(log):
  try:
    db = sqlite3.connect("file:%s?mode=ro" % log, uri=True, timeout=5)
    since = db.execute("select coalesce(max(upto), 0) from inherited").fetchone()[0]
    for row, at, kind, said in db.execute("select row, at, kind, said from entry where row > ? and said is not null and kind in (%s)" % ",".join("?" * len(kinds)), (since, *kinds)):
      hit = find(said)
      if hit: found.append((at, log.split("/")[-2], row, kind, said[max(0, hit.start() - 150):hit.start() + 350]))
  except sqlite3.Error as why: print("not read: %s, %s" % (log.split("/")[-2], why))
with ThreadPoolExecutor(16) as those: list(those.map(seek, logs))  # a cold disk gives many logs side by side as fast as one
found.sort()
print("%d rows of %d logs hold it%s" % (len(found), len(logs), ", and here are the last %s" % most if len(found) > int(most) else ""))
for at, name, row, kind, said in found[-int(most):]: print(time.strftime("%d %b %H:%M", time.localtime(at)), name, row, kind + ":", said.replace("\n", " "))
"""

_SPENDS = r'''
import collections, glob, json, os, re, sqlite3, statistics, sys, time
from concurrent.futures import ThreadPoolExecutor
hours = float(sys.argv[1]); end = time.time(); start = end - hours * 3600; spent, waits, seen = collections.Counter(), [], []
def words(said):
  """What a command does in a few words, the same for each time that it ran."""
  inner = re.search(r'"command\\*": \\*"(.*)', said, re.S)  # a kit that lets a command wait holds it as JSON
  try: said = json.loads(said)[2]
  except (ValueError, LookupError): said = said.partition('", "')[2]
  said = re.sub(r"^(\s*(cd|export|mkdir|rm)\b[^;&]*(;|&&)|\s*\(|\s*\w+=\S*)+", "", (inner[1] if inner else said).replace("\\n", " "))
  said = [word.strip("\\'\"();") for word in re.sub(r"[^\s'\"=(]*/", "", said).split() if word[0] != "-"]
  return (next((word for word in said[:9] if re.search(r"\w\.(py|sh|js|ts|rb)$", word)), "") or " ".join(said[:3]))[:60] or "?"
def look(log):
  name, calls, runs, first = log.split("/")[-2], {}, [], set()
  try:
    db = sqlite3.connect("file:%s?mode=ro" % log, uri=True, timeout=5); low, high = 0, db.execute("select coalesce(max(row), 0) + 1 from log").fetchone()[0]
    while low < high:  # the time has no index, and it grows with the row
      half = (low + high) // 2; at = db.execute("select at from log where row >= ? order by row limit 1", (half,)).fetchone()
      low, high = (half + 1, high) if at and at[0] < start else (low, half)
    rows = db.execute("select row, at, kind, key, substr(said, 1, case kind when 'done' then 60 else 1200 end) from entry where row >= ? and kind in ('reply', 'bash', 'ask', 'done') order by row", (low,)).fetchall()
  except sqlite3.Error as why: return print("not read: %s, %s" % (name, why))
  for row, at, kind, key, said in rows:
    said = said or ""
    if kind == "done":
      if (key or "")[5:] in calls: code = re.match(r'\["done",\s*"\w+",\s*\[(-?\d+)', said); runs.append((*calls.pop(key[5:]), at, int(code[1]) if code else 0))
      continue
    if kind == "reply":  # one that a stop cut has no end of its own
      for one in [one for one in calls if one[:5] == "reply"]: runs.append((*calls.pop(one), at, 0))
    if kind == "reply" or not said.startswith('["%s", null' % kind): calls["%s%d" % (kind, row)] = (kind, at, said)
  if sum(run[0] == "reply" for run in runs) < 8: return
  seen.append(name); runs += [(*one, end, 0) for one in calls.values() if one[0] == "bash" and one[1] > end - 1800]
  live, last, idle = set(), start, collections.Counter()
  for at, way, n in sorted(mark for n, run in enumerate(runs) for mark in ((run[1], 1, n), (run[3], -1, n))):
    kinds = {runs[one][0] for one in live}; part = next((kind for kind in ("reply", "bash", "ask") if kind in kinds), "rest"); spent[part] += at - last
    if part == "bash": idle[max((one for one in live if runs[one][0] == "bash"), key=lambda one: runs[one][1])] += at - last
    last = at; live.add(n) if way > 0 else live.discard(n)
  spent["rest"] += end - last
  waits.extend((idle[n], runs[n][3] - runs[n][1], name, runs[n][4], words(runs[n][2])) for n in idle)
logs = [one for one in glob.glob(os.environ["TMPDIR"].rstrip("/") + "/../../*/log") if max(os.path.getmtime(at) for at in (one, one + "-wal") if os.path.exists(at)) > start]
with ThreadPoolExecutor(8) as those: list(those.map(look, logs))
print("%d agents with 8 replies or more in the last %g h: %.1f h a model worked, %.1f h they waited for a command of their own with nothing else to do, %.1f h for the answer of somebody, and %.1f h nothing ran" % (len(seen), hours, *(spent[part] / 3600 for part in ("reply", "bash", "ask", "rest"))))
kinds = collections.defaultdict(list); [kinds[one[4]].append(one) for one in waits]
print("\nWhat they waited for, by the first words of it: hours, how many, the median of its seconds, how many met their time limit")
for kind, those in sorted(kinds.items(), key=lambda one: -sum(x[0] for x in one[1]))[:20]: print("%6.1f h %5d %6.0f s %4d  %s" % (sum(x[0] for x in those) / 3600, len(those), statistics.median(x[1] for x in those), sum(x[3] == 124 for x in those), kind))
print("\nBy how long the command took:", ", ".join("%.1f h in %d %s" % (sum(x[0] for x in those) / 3600, len(those), said) for said, those in ((said, [x for x in waits if low <= x[1] < high]) for low, high, said in ((0, 60, "below a minute"), (60, 180, "up to three"), (180, 9e9, "above that")))))
print("\nThe longest:", *("%6.0f s %s: %s" % (x[0], x[2], x[4]) for x in sorted(waits, reverse=True)[:8]), sep="\n")
'''
