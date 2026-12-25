"""cached: how much of what Claude reads comes from its cache, in the sessions that people and agents really had?

  python3 xtask/check/cached.py [--hours=48] [folder...]    more folders of furb, each with sessions. The usual one, ~/.furb, is always read, and nothing is written

It counts the replies of Claude to each agent that came to their end in the last 6 hours, or in so many, and names each session below the bound. It judges the sessions with 20 replies or more, since a short one mostly pays
its start. Of all that they read, 95% must come from the cache, and what was paid again is told by its cause: the new end of a past is no loss. The
first request of a copy must read there what the last one of its source had sent, when both ask one model, the copy kept the whole past and its
source was asked within the time that Claude keeps it, by one account.
The control is planted at each run: replies that pay again what was read, a copy that reads nothing, each cause, and the copy of a log that a furb
makes while it takes a session over, which would count twice."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.cached]
# when = "asked"
# ///
import collections, concurrent.futures, json, pathlib, sqlite3, sys, tempfile, time

LEAST, SHARE = 20, .95
SIDE = 32  # a log waits for the disk and not for the processor
CLAUDE = "claude", "opus", "sonnet", "haiku", "fable"

def before(db, since):
  """The row of a log after which all was written since then. `at` has no index, and to read each row of all logs for it took over 300 s at a load of 250."""
  low, high = 0, int(db.execute("select max(row) from entry").fetchone()[0] or 0) + 1
  while low < high:
    middle = (low + high) // 2
    at = db.execute("select at from entry where row > ? order by row limit 1", (middle,)).fetchone()
    low, high = (middle + 1, high) if at and at[0] < since else (low, middle)
  return low

def replies(db, low=0):
  """Each reply of Claude that ended after a row of a log: its row, when it was asked, its model and what it used."""
  for row, said in db.execute("select row, said from entry where kind = 'done' and key glob 'done reply*' and said like '[\"done\",\"reply%\"written\"%' and row > ? order by row", (low,)).fetchall():
    _, name, value, *_ = json.loads(said)
    used = next((part for part in value or [] if isinstance(part, dict) and "written" in part), None) if isinstance(value, list) else None
    at, asked = db.execute("select at, said from entry where row = ?", (int(name.removeprefix("reply")),)).fetchone()
    if used and size(used) and (model := json.loads(asked)[2]).startswith(CLAUDE): yield row, at, model, used  # with no token it is a past that no account held any more, so nobody was asked

def logs(place, since=0):
  """The log of each agent of a session that changed since then. What stands in a folder with a dot is a copy that furb makes of them."""
  return [log for log in sorted(place.glob("*/log")) if log.parent.name[0] != "." and log.is_file() and log.stat().st_size and max(one.stat().st_mtime for one in log.parent.glob("log*")) >= since]

def size(used): return used["read"] + used["written"] + used["new"]

def account(used): return used.get("who", "").split(" (")[0]  # without its organization, which is told only when the login names it

def again(rows, fresh):
  """The tokens that an agent paid again though a request before had written them, by cause. fresh says that no request came before its first one."""
  lost = collections.Counter({"a first request": size(rows[0][3]) - rows[0][3]["read"]} if fresh and rows else {})
  for (_, then, old, had), (_, at, model, used) in zip(rows, rows[1:]):
    missed, cut = min(size(had), size(used)) - used["read"], size(used) < .93 * size(had)
    why = "another model" if old != model else "a past that was cut" if cut else "a rest past the life of the cache" if at - then > had.get("keeps", 300) else "another account" if account(had) != account(used) else "a past that changed"
    if missed > .02 * size(had): lost[why] += missed
  return lost

def agent(log, since=0):
  """What each own reply of an agent used, what it paid again, and of a whole copy also what its first request read from the cache beside what its
  source had sent. The log of a copy begins with the past of its source."""
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
  try:
    source, first, born = db.execute("select source, first, (select row from log where key = made) from life").fetchone()
    low = since and before(db, since)
    rows = [*replies(db, low)]
  except sqlite3.OperationalError: return [], [], collections.Counter()  # a log from before each agent had its own
  finally: db.close()
  past, own = [row for row in rows if row[0] < born], [row for row in rows if row[0] > born]
  whole = source and "cut" not in first and past and own and past[-1][2] == own[0][2] and account(past[-1][3]) == account(own[0][3]) and own[0][1] - past[-1][1] < past[-1][3].get("keeps", 300) and size(own[0][3]) > .93 * size(past[-1][3])  # one that let most of its past go before its first request read less, and lost nothing
  return [row[3] for row in own], [(log.parent.name, own[0][3]["read"], size(past[-1][3]))] if whole else [], again([*past[-1:] * bool(whole), *own], not whole and low <= born)

def judged(used, made, lost={}):
  """The share that came from the cache and each fault. used holds what each reply used, made what each copy read and its source had sent, and lost what was paid again."""
  paid = ", ".join(f"{n / (sum(map(size, used)) or 1):.2%} by {why}" for why, n in lost.most_common()) if lost else "nothing"
  copies = f"{len(made)} whole copies were judged"
  faults = [f"the copy {name} read {got:,} tokens from the cache of the {sent:,} that its source had sent" for name, got, sent in made if got < .9 * sent]
  if not used: return copies, ["no session with 20 replies of Claude stands here", *faults]
  read, whole = sum(one["read"] for one in used), sum(map(size, used))
  if read < SHARE * whole: faults.append(f"{read / whole:.1%} of the input comes from the cache, and {SHARE:.0%} must")
  return f"{read / whole:.1%} of {whole:,} tokens in {len(used)} replies came from the cache, and {copies}. Paid again: {paid}", faults

def main():
  good, bad = {"read": 97, "written": 2, "new": 1}, {"read": 50, "written": 49, "new": 1}
  if judged([good], [("a", 95, 100)])[1] or len(judged([good, bad], [("a", 0, 100)])[1]) != 2: sys.exit("FAULT the judge does not tell a cache that was missed")
  row = lambda at, read, written, who="a": (0, at, "opus", {"read": read, "written": written, "new": 0, "who": who})
  if sorted(again([row(0, 0, 100), row(9, 100, 10), row(400, 10, 110), row(409, 0, 50), row(418, 10, 60, "a (organization)"), row(427, 0, 80, "b")], True).values()) != [40, 50, 70, 100, 100]: sys.exit("FAULT the causes do not tell what was paid again")
  with tempfile.TemporaryDirectory() as folder:
    for name in "main", ".take/main":
      (one := pathlib.Path(folder, name)).mkdir(parents=True)
      (one / "log").write_text("a log")
    if [log.parent.name for log in logs(pathlib.Path(folder))] != ["main"]: sys.exit("FAULT a copy of a log counts as an agent")
  used, made, paid, seen = [], [], collections.Counter(), 0
  hours = next((float(word[8:]) for word in sys.argv[1:] if word.startswith("--hours=")), 6)
  since, pool = time.time() - 3600 * hours, concurrent.futures.ThreadPoolExecutor(SIDE)
  for home in [pathlib.Path.home() / ".furb", *(pathlib.Path(word) for word in sys.argv[1:] if word[:2] != "--")]:
    for place, read in [(place, [pool.submit(agent, log, since) for log in logs(place, since)]) for place in sorted(home.glob("sessions/*"))]:
      told = [one.result() for one in read]
      got, some, lost = [one for each in told for one in each[0]], [one for each in told for one in each[1]], sum((each[2] for each in told), collections.Counter())
      if some or len(got) >= LEAST:
        seen += 1; made += some
        if len(got) >= LEAST: used += got; paid += lost
        said, faults = judged(got, some, lost)
        if faults and len(got) >= LEAST or any(got < .9 * sent for _, got, sent in some): print(f"  {place}: {len(got)} replies, {said}")
  told, faults = judged(used, made, paid)
  print(told, *(f"FAULT {fault}" for fault in faults), f"{seen} sessions were read, and the control is seen: a cache that was missed and a copy that read nothing", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
