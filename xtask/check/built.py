"""built: is furb built in furb? Each commit of main must be made by a command of a session of furb.

  python3 xtask/check/built.py [HOURS] [folder...]    more folders of furb, each with sessions. The usual one, ~/.furb, is always read, and nothing is written

A command that names a commit stands in the log of its agent with its start and its end, so a commit of that time is its own. The first such
commit is the day from which furb can: each one after it counts, those of the last six hours at a run, merges apart, and one that no session made is a fault.
The control is planted at each run: a commit outside of each command must be seen, and so must a main that no session ever wrote."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.built]
# when = "asked"
# ///
import pathlib, re, sqlite3, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
HOURS = 6  # of commits that one run judges, since the logs of all days hold gigabytes and took 200 s. A number as the first word judges more
GIT, MAKES, LANDS = re.compile(r"\bgit\b"), re.compile(r"\b(commit|merge|cherry-pick|rebase|am)\b"), re.compile(r"\bland\b")

def makes(said):
  """Whether a command makes a commit. One pattern for all of it goes through a line again for each git in it, and took most of 200 s."""
  return bool(LANDS.search(said)) or any((git := GIT.search(line)) and MAKES.search(line, git.end()) for line in said.splitlines())

def from_row(db, at):
  """The first row since that moment. Rows come in the order of time, and no index holds it."""
  last, told = db.execute("select row, at from log order by row desc limit 1").fetchone() or (0, 0)
  low, high = last + 1 if told < at else 0, last + 1
  while low < high:
    middle = (low + high) // 2
    found = db.execute("select at from log where row >= ? order by row limit 1", [middle]).fetchone()
    if found and found[0] < at: low = middle + 1
    else: high = middle
  return low

def spans(log, since):
  """The start and the end of each command since then in a log that makes a commit."""
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
  try:
    mine = [(row, at) for row, at, said in db.execute("select row, at, substr(said, 1, 20000) from entry where row >= ? and at > ? and kind = 'bash' and (said like '%git%' or said like '%land%')", [from_row(db, since), since]) if makes(said)]
    return [(at, next(iter(db.execute("select at from entry where key = ?", [f"done bash{row}"])), [at + 600])[0]) for row, at in mine]
  except sqlite3.OperationalError: return []  # a log from before each agent had its own
  except sqlite3.DatabaseError as why: print(f"passed over, since it is no log: {log}: {why}"); return []
  finally: db.close()

def tells(log, name, at):
  """Whether a command that ran when this commit was made names it at its end: a script makes one too, and its command holds no word of git."""
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
  try:
    ended = db.execute("select key from entry where row between ? and ? and kind = 'done' and key like 'done bash%' and said like ?", [from_row(db, at), from_row(db, at + 900), f"%{name}%"]).fetchall()
    return any(began and began[0] <= at + 1 for (key,) in ended for began in db.execute("select at from log where row = ?", [int(key.removeprefix("done bash"))]))
  except sqlite3.DatabaseError: return False
  finally: db.close()

def judged(commits, made):
  """What to say of the commits, the oldest first, and which came from no session."""
  own = lambda at: any(start - 1 <= at <= end + 1 for start, end in made)
  first = next((n for n, (_, at, _) in enumerate(commits) if own(at)), None)
  if first is None: return "", [f"none of {len(commits)} commits of main was made in a session of furb"]
  since = commits[first:]
  others = [f"{name} came from no session: {title}" for name, at, title in since if not own(at)]
  return f"{len(since) - len(others)} of {len(since)} commits since {since[0][0]} were made in a session of furb", others

def main():
  planted = [("a", 5, "before"), ("b", 15, "in it"), ("c", 40, "after it")]
  if judged(planted, [(10, 20)])[1] != ["c came from no session: after it"] or judged(planted, [(10, 50)])[1] or not judged(planted, [])[1]: sys.exit("FAULT the judge does not tell who made a commit")
  hours, homes = (int(sys.argv[1]), sys.argv[2:]) if sys.argv[1:2] and sys.argv[1].isdigit() else (HOURS, sys.argv[1:])
  rows = subprocess.run(["git", "log", "--no-merges", "--reverse", "--format=%h%x09%ct%x09%s", f"--since={hours} hours ago", "main"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
  since = time.time() - (hours + 2) * 3600  # a landing waits before its commit
  logs = [log for home in [pathlib.Path.home() / ".furb", *map(pathlib.Path, homes)] for log in home.glob("sessions/*/*/log") if log.parent.name[0] != "." and log.is_file() and log.stat().st_size and max(one.stat().st_mtime for one in log.parent.glob("log*")) > since]
  with ThreadPoolExecutor(6) as pool: made = [one for some in pool.map(lambda log: spans(log, since), logs) for one in some]
  told, others = judged([(name, int(at), title) for name, at, title in (row.split("\t", 2) for row in rows)], made)
  when = {name: int(at) for name, at, _ in (row.split("\t", 2) for row in rows)}
  others = [one for one in others if not any(tells(log, one.split()[0], when.get(one.split()[0], 0)) for log in logs)]
  print(told, *(f"FAULT {one}" for one in others[:20]), f"{len(others)} faults in {len(logs)} logs, and the control is seen", sep="\n")
  return bool(others)

if __name__ == "__main__": sys.exit(main())
