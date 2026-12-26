"""reds.py [FILE]: what the last push that was played whole by prove.yml turned red, by who owns it, as {owner: [rows]}. It prints nothing while that run holds or none is there.

A job of `dx` asks it each hour and gives each owner his rows. FILE is a kept log in place of the one at GitHub, and `check/wall.py > FILE` writes one too."""
import json, re, subprocess, sys

REPO = "uael/furb2"  # by its name, since the tree has no remote

def gh(*words): return subprocess.run(["gh", *map(str, words)], check=True, stdout=subprocess.PIPE).stdout.decode(errors="replace")

def reds(log, where):
  """The rows `9 core comes-back.build: why` of check/wall.py. A run that is red with none of them broke before its plays, and that is for dx."""
  mine = {}
  for hour, who, name, why in re.findall(r"(?m)^(?:.*Z )?(\d) ([\w-]+|kits outside) ([\w-]+\.[^:\n]+): (.+)$", log):
    if (row := f"{name}: {why}") not in mine.setdefault(who, []): mine[who].append(row)
  last = [row.partition("Z ")[2] or row for row in log.splitlines() if re.search(r"##\[error\]|^error|RED|FAULT|refused", row)][-5:]
  return {who: [where, *rows] for who, rows in (mine or {"dx": last or ["it says no cause"]}).items()}

def main():
  if sys.argv[1:]: log, where = open(sys.argv[1]).read(), sys.argv[1]
  else:
    runs = json.loads(gh("run", "list", "-R", REPO, "--workflow", "prove.yml", "--event", "push", "--status", "completed", "--limit", 20, "--json", "databaseId,conclusion,headSha,url"))
    runs = [run for run in runs if run["conclusion"] not in ("cancelled", "skipped")]  # a push that waited gives its place to the next
    if not runs or runs[0]["conclusion"] == "success": return
    log, where = gh("run", "view", "-R", REPO, runs[0]["databaseId"], "--log-failed"), f"{runs[0]['headSha'][:9]} {runs[0]['url']}"
  print(json.dumps(reds(log, where), indent=1))

if __name__ == "__main__": main()
