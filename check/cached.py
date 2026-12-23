"""cached: how much of what Claude reads comes from its cache, in the sessions that people and agents really had?

  python3 check/cached.py [folder...]    more folders of furb, each with sessions. The usual one, ~/.furb, is always read, and nothing is written

It counts the replies of Claude to each agent, and judges the sessions with 20 replies or more, since a short one mostly pays its start.
Of all that they read, 95% must come from the cache. The first request of a copy must read there what the last one of its source had sent, when
both ask one model, the copy kept the whole past and its source was asked within the time that Claude keeps it.
The control is planted at each run: replies that pay again what was read, and a copy that reads nothing."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.cached]
# when = "asked"
# ///
import json, pathlib, sqlite3, sys

LEAST, SHARE = 20, .95
CLAUDE = "claude", "opus", "sonnet", "haiku", "fable"

def replies(db):
  """Each reply of Claude that a log holds the end of: its row, when it was asked, its model and what it used."""
  for row, said in db.execute("select row, said from entry where kind = 'done' and said like '[\"done\",\"reply%\"written\"%' order by row").fetchall():
    _, name, value, *_ = json.loads(said)
    used = next((part for part in value or [] if isinstance(part, dict) and "written" in part), None) if isinstance(value, list) else None
    at, asked = db.execute("select at, said from entry where row = ?", (int(name.removeprefix("reply")),)).fetchone()
    if used and (model := json.loads(asked)[2]).startswith(CLAUDE): yield row, at, model, used

def agent(log):
  """What each own reply of an agent used, and of a whole copy also what its first request read from the cache beside what its source had sent.
  The log of a copy begins with the past of its source."""
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
  try:
    source, first, born = db.execute("select source, first, (select row from log where key = made) from life").fetchone()
    rows = [*replies(db)]
  except sqlite3.OperationalError: return [], []  # a log from before each agent had its own
  finally: db.close()
  before, own = [row for row in rows if row[0] < born], [row for row in rows if row[0] > born]
  whole = source and "cut" not in first and before and own and before[-1][2] == own[0][2] and own[0][1] - before[-1][1] < before[-1][3].get("keeps", 300)
  return [row[3] for row in own], [(log.parent.name, own[0][3]["read"], sum(before[-1][3][part] for part in ("read", "written", "new")))] if whole else []

def judged(used, made):
  """The share that came from the cache and each fault. used holds what each reply used, and made what each copy read and its source had sent."""
  copies = f"{len(made)} whole copies were judged"
  faults = [f"the copy {name} read {got:,} tokens from the cache of the {sent:,} that its source had sent" for name, got, sent in made if got < .9 * sent]
  if not used: return copies, ["no session with 20 replies of Claude stands here", *faults]
  read, whole = sum(one["read"] for one in used), sum(one["read"] + one["written"] + one["new"] for one in used)
  if read < SHARE * whole: faults.append(f"{read / whole:.1%} of the input comes from the cache, and {SHARE:.0%} must")
  return f"{read / whole:.1%} of {whole:,} tokens in {len(used)} replies came from the cache, and {copies}", faults

def main():
  good, bad = {"read": 97, "written": 2, "new": 1}, {"read": 50, "written": 49, "new": 1}
  if judged([good], [("a", 95, 100)])[1] or len(judged([good, bad], [("a", 0, 100)])[1]) != 2: sys.exit("FAULT the judge does not tell a cache that was missed")
  used, made, seen = [], [], 0
  for home in [pathlib.Path.home() / ".furb", *map(pathlib.Path, sys.argv[1:])]:
    for place in sorted(home.glob("sessions/*")):
      told = [agent(log) for log in sorted(place.rglob("log")) if log.is_file() and log.stat().st_size]
      got, some = [one for used_, _ in told for one in used_], [one for _, made_ in told for one in made_]
      if some or len(got) >= LEAST:
        seen += 1; made += some; used += got if len(got) >= LEAST else []
        print(f"  {place}: {len(got)} replies, {judged(got, some)[0]}")
  told, faults = judged(used, made)
  print(told, *(f"FAULT {fault}" for fault in faults), f"{seen} sessions were read, and the control is seen: a cache that was missed and a copy that read nothing", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
