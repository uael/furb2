"""covers: do two agents at work all day stay well inside a subscription of Claude?

  python3 xtask/check/covers.py [folder...]    more folders of furb, each with sessions. The usual one, ~/.furb, is always read, and nothing is written

Each reply says its price and how much of each limit its account has used. So the price of all replies between two readings, by the share that moved
between them, says what fills a limit. An agent is at work in an hour with 20 replies or more, and the median price of such an hour is what one costs.
Two of them for 5 hours, and for 8 hours on 5 days, must take three quarters of each limit at most. A limit counts once 5 hundredths of it moved, since
a share is told in whole hundredths. What other programs spend on the account stands in no log here, so a limit is larger than this says, never smaller.
The control is planted at each run: a limit that two agents fill, one that a person lifted in between, and one that moved too little."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.covers]
# when = "asked"
# ///
import collections, pathlib, sqlite3, statistics, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from cached import account, logs, replies

BUSY, MOVED, INSIDE = 20, .05, .75
LIMITS = {"five_hour": ("5 hours", 5), "seven_day": ("a week of 5 days", 40)}  # how it is told, and how long an agent works in it

def filled(rows):
  """What fills each limit of an account, in dollars, by its replies: (when it was asked, its price, {limit: (share used, when it opens)})."""
  spent, all_ = 0, collections.defaultdict(list)
  for _, usd, limits in sorted(rows, key=lambda row: row[0]):
    spent += usd
    for kind, (share, ends) in limits.items():
      # A step of more than 5 hundredths is no work of ours: a person lifted the limit, or another program used it. For a minute after a lift some replies still tell the old share.
      one = next((one for one in reversed(all_[kind]) if one[4] == ends and abs(share - one[3]) <= MOVED + .001), None)
      if not one: all_[kind].append(one := [spent, share, spent, share, ends])
      if share > one[3]: one[2:4] = spent, share
  told = {kind: [one for one in some if one[3] - one[1] > MOVED - .001] for kind, some in all_.items()}
  return {kind: sum(one[2] - one[0] for one in some) / sum(one[3] - one[1] for one in some) for kind, some in told.items() if some}

def judged(fills, hours):
  """What two agents take of each limit, and each fault. fills holds what filled() says of each account, hours the price of each hour of an agent at work."""
  if not hours: return [], [f"no agent here had an hour with {BUSY} replies of Claude"]
  price, lines, faults = statistics.median(hours), [f"{len(hours)} hours of agents at work: ${statistics.median(hours):.2f} in the median"], []
  for kind, (name, long) in LIMITS.items():
    known = {who: fill[kind] for who, fill in fills.items() if fill.get(kind)}
    if not known: faults.append(f"no account moved {MOVED:.0%} of its limit of {name} yet, so nothing is known of it")
    for who, fill in known.items():
      share = 2 * long * price / fill
      lines.append(f"{who}: ${fill:.0f} fill the limit of {name}, and two agents take {share:.0%} of it")
      if share > INSIDE: faults.append(f"two agents take {share:.0%} of the limit of {name} of {who}, and {INSIDE:.0%} at most may be")
  return lines, faults

def control():
  """The faults of the judge itself, on accounts made by hand."""
  day = lambda *shares, usd=2: [(n, usd, {"five_hour": (share, 9)}) for n, share in enumerate(shares)]
  if (got := {k: round(v) for k, v in filled(day(.1, .11, .12, .13, .14, .15)).items()}) != {"five_hour": 200}: return f"a limit that $200 fill gives {got}"
  if (got := {k: round(v) for k, v in filled(day(.93, .98, 0, .98, .01, .05, usd=5)).items()}) != {"five_hour": 200}: return f"a limit that a person lifted gives {got}"
  if filled(day(.1, .11, .12)): return "a limit that moved by 2 hundredths counts"
  week = {"seven_day": 2000}
  if judged({"a": {"five_hour": 200, **week}}, [9, 9, 9])[1]: return "an account that covers two agents is refused"
  if len(judged({"a": {"five_hour": 100, **week}}, [9, 9, 9])[1]) != 1: return "two agents that fill a limit pass"
  if len(judged({"a": week}, [9])[1]) != 1: return "a limit that nobody measured passes"

def main():
  if why := control(): sys.exit(f"FAULT the judge does not hold: {why}")
  seen, hours = collections.defaultdict(list), collections.defaultdict(list)
  for home in [pathlib.Path.home() / ".furb", *map(pathlib.Path, sys.argv[1:])]:
    for log in (log for place in sorted(home.glob("sessions/*")) for log in logs(place)):
      db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
      try: rows = [*replies(db)]
      except sqlite3.OperationalError: continue  # a log from before each agent had its own
      finally: db.close()
      for _, at, _, used in rows:
        seen[account(used)].append((at, used.get("usd") or 0, used.get("limits") or {}))
        hours[log, at // 3600].append(used.get("usd") or 0)
  lines, faults = judged({who: filled(rows) for who, rows in seen.items() if who}, [sum(some) for some in hours.values() if len(some) >= BUSY])
  print(*lines, *(f"FAULT {fault}" for fault in faults), f"{sum(map(len, seen.values()))} replies of {len(seen)} accounts were read, and the control is seen: two agents that fill a limit, one that was lifted and one that hardly moved", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
