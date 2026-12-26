"""day.py: how the work in this repository goes, once a day and with no model: how long people wait, what is repaired, what a change costs, what they came back to, and how large the whole is.

uv run -q .agents/skills/measure/day.py          counts the last 24 hours, keeps them as a row of $FURB_PROJECT/days.jsonl, and says only what got worse than on the day before
uv run -q .agents/skills/measure/day.py --show   says each row

A number that nobody could count is null, and `missing` says why. It is no zero, and is compared with nothing."""
# /// script
# requires-python = ">=3.11"
# dependencies = ["tiktoken", "python-minifier==3.4.0"]
# ///
import glob, json, os, pathlib, sqlite3, statistics, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "check"))
HOME, PROJECT = os.environ["FURB_HOME"], os.environ["FURB_PROJECT"].rstrip("/")
DAY, MOST = 86400, 1.1  # a number of one day moves by chance, so only a tenth more is worse
SAYS = {"wait": "minutes from a wish until it works", "again": "of 100 wishes, those that a person came back to", "repairs": "of 100 commits of three days, those that repair",
  "tokens": "new tokens for each commit", "past": "tokens of the past read again for each commit", "whole": "tokens of the repository and of the kits beside it"}

def titles(since):
  got = subprocess.run(["git", "log", "--no-merges", f"--since={int(since)}", "--format=%s"], cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True)
  return got.stdout.splitlines()

def opened(path):
  if not os.path.getsize(path): raise ValueError("it is empty")
  return sqlite3.connect(f"file:{path}?mode=ro" + "&immutable=1" * (not os.path.exists(path + "-wal")), uri=True, timeout=5)

def used(since, missing):
  """The tokens of all replies of this project that ended since then, those that were new and those of the past, and when the first of its sessions was born. A copy holds the rows of its first one too, from before it was born."""
  new, past, first = 0, 0, time.time()
  for path in glob.glob(HOME + "/sessions/*/log"):
    try:
      log = opened(path)
      own = json.loads(log.execute("select said from named").fetchone()[0])
      if own["project"] != os.path.basename(PROJECT): continue
      first = min(first, own["born"])
      for (said,) in log.execute("""select said from log where kind = 'done' and at >= ? and said like '["done","reply%'""", (max(since, own["born"]),)):
        one = json.loads(said)[2]
        if isinstance(one, dict): new, past = new + sum(one.get(key) or 0 for key in ("new", "written", "out")), past + (one.get("read") or 0)
    except (sqlite3.Error, ValueError, TypeError, KeyError) as why: missing.append(f"the log of {path.split('/')[-2]}: {why}")
  return new, past, first

def sizes():
  """The whole of what git holds: this repository, whose bounds see nothing beside it, and each kit in a repository of its own."""
  import bounds
  made = {}
  for folder in [str(ROOT), *sorted(os.path.dirname(path) for path in glob.glob(HOME + "/kits/*/.git"))]:
    os.chdir(folder)
    made["furb" if folder == str(ROOT) else os.path.basename(folder)] = sum(bounds.held(bounds.tree("HEAD"))["all, tokens"].values())
  return made

def count(now):
  missing, since = [], now - DAY
  tasks = [json.loads(row) for (row,) in opened(PROJECT + "/tasks").execute("select row from task")] if os.path.exists(PROJECT + "/tasks") else []
  done = [one for one in tasks if one["state"] == "done" and one["ended"] >= since]
  (new, past, first), parts = used(since, missing), sizes()
  last, landed = titles(now - 3 * DAY), len(titles(max(since, first)))  # what was committed before these sessions cost them nothing
  if not done: missing.append("wait and again: no wish of the list ended")
  if not landed or not new: missing.append(f"tokens and past: {landed} commits since the first session here began, and {new} new tokens")
  each = lambda n: round(n / landed) if landed and new else None
  return {"at": round(now), "hour": time.strftime("%Y-%m-%d %H:%M", time.localtime(now)), "wait": round(statistics.median(one["ended"] - one["at"] for one in done) / 60) if done else None,
    "again": round(100 * sum(one.get("again", 0) > 0 for one in done) / len(done)) if done else None, "repairs": round(100 * sum(one[:5] == "fix: " for one in last) / len(last)) if last else None,
    "tokens": each(new), "past": each(past), "whole": sum(parts.values()), "of": {"wishes": len(done), "commits": landed, "repository": parts["furb"], "kits": len(parts) - 1}, "missing": missing}

def worse(rows):
  """What to look at now, in words."""
  *old, now = rows
  old = [one for one in old if one["at"] <= now["at"] - DAY / 2]
  if not old: return []
  said = [f"{now[key]:,} {what}, and {old[-1][key]:,} on {old[-1]['hour']}" for key, what in SAYS.items() if key != "whole" and None not in (now[key], old[-1][key]) and now[key] > old[-1][key] * MOST]
  if len(old) > 1 and now["whole"] > old[-1]["whole"] > old[-2]["whole"]: said.append(f"The whole grew two days in a row: {old[-2]['whole']:,}, {old[-1]['whole']:,}, {now['whole']:,} tokens")
  return said + [f"not counted any more: {SAYS[key]}" for key in SAYS if now[key] is None and old[-1][key] is not None]

if __name__ == "__main__":
  path = pathlib.Path(PROJECT, "days.jsonl")
  rows = [json.loads(row) for row in path.read_text().splitlines()] if path.exists() else []
  if sys.argv[1:] == ["--show"]: sys.exit(print(*(json.dumps(row) for row in rows), sep="\n"))
  rows.append(count(time.time()))
  with path.open("a") as file: file.write(json.dumps(rows[-1]) + "\n")
  print(*worse(rows), sep="\n", end="")
