#!/usr/bin/env python3
"""look: each choice that the agents of this session put to people or took for them, for the view /decisions. It only reads the logs.

stdin: {}. stdout: {"rows": [[agent, name of the ask, when it was chosen, question, {answer: weight}, {answer: [what it does, preview]}, [what was taken], who took it, whether its task is over]..], "left": logs that nobody could read}, the oldest first.
Who took it is @ada, "" when nobody was asked, "led" when one answer led so far that he was not asked, or "late" when nobody answered in time. One that still waits has none taken, and the time of the question. It runs on the python3 of the machine, 3.9 on macOS."""
import concurrent.futures, json, os, pathlib, sqlite3, sys, time

MOST = 400  # the newest of all agents
SPAN = 6  # seconds to read in, since the session ends a look after 10
KEPT = ".choose/asks-1.json"  # in the folder of the session, what a look read of each log, so the next one reads only what came after. A new form of it takes a new name

def opened(log):
  for how in ("mode=ro", "immutable=1"):
    try:
      db = sqlite3.connect("file:%s?%s" % (str(log).replace("%", "%25").replace("?", "%3f").replace("#", "%23"), how), uri=True, timeout=1)
      db.execute("select 1 from log limit 1")
      return db
    except sqlite3.OperationalError as no: fault = no
  raise fault

def known(log, had):
  """What tells of the choices of one agent, as [when the log changed, which log it is, its last row, the name of the agent, [row, at, kind, words]..]: what a look before kept of it, and what came after. A row never changes. A copy begins with the past of its source, which counts there alone. Few agents have any choice, so the other rows are read only from the first one on."""
  changed = max(one.stat().st_mtime for one in (log, log.with_name("log-wal")) if one.exists())
  if had and had[0] == changed: return had
  db = opened(log)
  made, born = db.execute("select made, coalesce((select row from log where key = made), 0) from life").fetchone() or ("", 0)
  mark, last = "%s %d" % (made, log.stat().st_ino), db.execute("select coalesce(max(row), 0) from log").fetchone()[0]
  upto, name, rows = had[2:] if had and had[1] == mark and had[2] <= last else (born, log.parent.name, [])
  those = lambda first, *kinds: db.execute("select row, at, kind, said from entry where row in (select row from log where row > ? and kind in (%s)) and undone is null order by row" % ", ".join("?" * len(kinds)), (first, *kinds))  # by the index of the kinds
  rows = rows + [[*one, json.loads(said)] for *one, said in those(upto, "ask") if '"looks":' in said or '"leaves":' in said]
  if rows:
    rows += [[*one, json.loads(said)[:4]] for *one, said in those(max(upto, rows[0][0]), "answered", "stop", "answer")]
    for *_, said in those(0, "named"): name = json.loads(said)[1]
  return [changed, mark, last, name, sorted(rows)]

def taken(name, rows):
  """The choices of one agent."""
  asks, over, off = {}, set(), {}  # off: the open calls that say which questions he put off
  for row, at, kind, said in rows:
    if kind == "ask":
      how = next((x for x in said[5] if isinstance(x, dict) and ("looks" in x or "leaves" in x)), {}) if len(said) > 5 and str(said[2])[:1] == "@" else {}
      if "leaves" in how: off["ask%d" % row] = how["leaves"]
      elif how: asks["ask%d" % row] = [said[1], how, [name, "ask%d" % row, at, said[4], how.get("weights") or {}, how["looks"], [], "", False]]
    elif kind == "answer": over.add(said[2])
    elif kind == "answered" and said[2] in asks: one = asks[said[2]][2]; one[2] = at; one[6:8] = said[3] if isinstance(said[3], list) else [said[3]], said[1]
    elif kind == "stop":
      name_ = next((x for x in said[:0:-1] if x and x[:1] != "@"), "")  # behind it can stand the person who stopped it
      for held in off.pop(name_, None) or [x for those in off.values() for x in those if x == name_]:
        how = asks[held][1] if held in asks else {}
        if how.get("until") and at >= how["until"]: how["until"] = None  # its time passed while it was put off, so nothing was taken for him
      if name_ not in asks: continue
      _, how, one = asks[name_]
      if how.get("alone") or how.get("until") and at >= how["until"]: one[2] = at; one[6:8] = how["best"], "led" if how.get("led") else "" if how.get("alone") else "late"
      else: del asks[name_]  # its agent took it back
  for ask, _, one in asks.values(): one[8] = None if ask == "room" else ask in over  # what a message asks for has no end
  return [one for _, _, one in asks.values()]

def main():
  until = time.time() + SPAN
  json.load(sys.stdin)
  session, rows, left, late = pathlib.Path(os.environ["FURB_SESSION"]), [], [], 0
  try: kept = json.loads((session / KEPT).read_text())
  except (OSError, ValueError): kept = {}
  def reads(log):
    if time.time() > until: return None
    try: return known(log, kept.get(log.parent.name))
    except (OSError, ValueError, sqlite3.Error) as no: return "%s: %s" % (log.parent.name, no)
  logs = [log for log in session.glob("*/log") if log.parent.name[0] != "."]
  with concurrent.futures.ThreadPoolExecutor(32) as pool: read = dict(zip((log.parent.name for log in logs), pool.map(reads, logs)))  # each waits for the disk
  for name, got in read.items():
    if isinstance(got, str): left.append(got)
    elif got: kept[name] = got
    else: late += 1
    if name in kept: rows += taken(*kept[name][3:])
  if late: left.append("%d agents: the time did not reach them, so look again" % late)
  try:
    (session / KEPT).parent.mkdir(exist_ok=True)
    part = session / ("%s.%d" % (KEPT, os.getpid()))
    part.write_text(json.dumps({name: kept[name] for name in read if name in kept})); os.replace(str(part), str(session / KEPT))
  except OSError: pass  # a full disk costs the next look its time
  print(json.dumps({"rows": sorted(rows, key=lambda one: one[2])[-MOST:], "left": left}))

if __name__ == "__main__": main()
