#!/usr/bin/env python3
"""look: each choice that the agents of this session put to people or took for them, for the view /decisions. It only reads.

stdin: {}. stdout: {"rows": [[agent, name of the ask, when it was chosen, question, {answer: weight}, {answer: [what it does, preview]}, [what was taken], who took it, whether its task is over]..], "left": logs that nobody could read}, the oldest first.
Who took it is @ada, "" when nobody was asked, "led" when one answer led so far that he was not asked, or "late" when nobody answered in time. One that still waits has none taken, and the time of the question. It runs on the python3 of the machine, 3.9 on macOS."""
import json, os, pathlib, sqlite3, sys

MOST = 400  # the newest of all agents

def opened(log):
  for how in ("mode=ro", "immutable=1"):
    try:
      db = sqlite3.connect("file:%s?%s" % (str(log).replace("%", "%25").replace("?", "%3f").replace("#", "%23"), how), uri=True, timeout=1)
      db.execute("select 1 from log limit 1")
      return db
    except sqlite3.OperationalError as no: fault = no
  raise fault

def taken(log):
  """The choices of one agent. A copy begins with the past of its source, which counts there alone."""
  db, name = opened(log), log.parent.name
  born = (db.execute("select row from log where key = (select made from life)").fetchone() or [0])[0]
  for (said,) in db.execute("select said from entry where kind = 'named' and undone is null order by row"): name = json.loads(said)[1]
  asks, over, off = {}, set(), {}  # off: the open calls that say which questions he put off
  for row, at, kind, said in db.execute("""select row, at, kind, said from entry where row > ? and undone is null and (kind in ('answered', 'stop', 'answer') or kind = 'ask' and (said like '%"looks":%' or said like '%"leaves":%')) order by row""", (born,)):
    said = json.loads(said)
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
  json.load(sys.stdin)
  rows, left = [], []
  for log in pathlib.Path(os.environ["FURB_SESSION"]).glob("*/log"):
    if log.parent.name[0] == ".": continue
    try: rows += taken(log)
    except (OSError, ValueError, sqlite3.Error) as no: left.append("%s: %s" % (log.parent.name, no))
  print(json.dumps({"rows": sorted(rows, key=lambda one: one[2])[-MOST:], "left": left}))

if __name__ == "__main__": main()
