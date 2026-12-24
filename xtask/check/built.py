"""built: is furb built in furb? Each commit of main must be made by a command of a session of furb.

  python3 xtask/check/built.py [folder...]    more folders of furb, each with sessions. The usual one, ~/.furb, is always read, and nothing is written

A command that names a commit stands in the log of its agent with its start and its end, so a commit of that time is its own. The first such
commit is the day from which furb can: each one after it counts, merges apart, and one that no session made is a fault.
The control is planted at each run: a commit outside of each command must be seen, and so must a main that no session ever wrote."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.built]
# when = "asked"
# ///
import pathlib, re, sqlite3, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MAKES = re.compile(r"\bgit\b.*\b(commit|merge|cherry-pick|rebase|am)\b|\bland\b")

def spans(log):
  """The start and the end of each command in a log that makes a commit."""
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
  try:
    mine = [(row, at) for row, at, said in db.execute("select row, at, said from entry where kind = 'bash' and (said like '%git%' or said like '%land%')") if MAKES.search(said)]
    return [(at, next(iter(db.execute("select at from entry where key = ?", [f"done bash{row}"])), [at + 600])[0]) for row, at in mine]
  except sqlite3.OperationalError: return []  # a log from before each agent had its own
  except sqlite3.DatabaseError as why: print(f"passed over, since it is no log: {log}: {why}"); return []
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
  rows = subprocess.run(["git", "log", "--no-merges", "--reverse", "--format=%h%x09%ct%x09%s", "main"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
  logs = [log for home in [pathlib.Path.home() / ".furb", *map(pathlib.Path, sys.argv[1:])] for log in home.glob("sessions/*/*/log") if log.parent.name[0] != "." and log.is_file() and log.stat().st_size]
  told, others = judged([(name, int(at), title) for name, at, title in (row.split("\t", 2) for row in rows)], [one for log in logs for one in spans(log)])
  print(told, *(f"FAULT {one}" for one in others[:20]), f"{len(others)} faults in {len(logs)} logs, and the control is seen", sep="\n")
  return bool(others)

if __name__ == "__main__": sys.exit(main())
