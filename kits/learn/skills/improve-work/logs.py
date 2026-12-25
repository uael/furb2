"""search_logs: what the agents of this session read and said, found on the machine and not in the memory of the one who seeks."""
import shlex as _shlex

def search_logs(pattern, who="", kinds="ask,answer,message,say", most=60):
  """Find a regular expression in the logs of all agents of this session, also of those that ended, the newest rows last. You read them with no print: await search_logs("red door|blue gate"). who takes some of them by their folders, as "main,tests": a folder keeps the first name of its agent. kinds="wrote,done" finds in their programs and in what came of them, which is long."""
  return bash(f'python3 - {_shlex.join([pattern, who, kinds, str(most)])}', _FINDS, show=span(), ok=None)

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
