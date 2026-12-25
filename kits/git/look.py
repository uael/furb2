#!/usr/bin/env python3
"""look: where git stands in a folder, as JSON for the window. {"cwd": folder} on stdin gives the branch with its changed lines, and with "pull" its pull request with its checks, which needs the network."""
import json, os, re, signal, subprocess, sys

MOST = 1 << 22  # the bytes that are read of all new files
FEW = 500  # the files that are named, those that changed last

runs = []

def begin(*words):
  runs.append(subprocess.Popen(words, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
  return runs[-1]

def late(*_):
  """A session that ended meanwhile stops nobody, so this ends by itself."""
  for run in runs: run.kill()
  sys.exit("git takes too long here")

def git(*words): return begin("git", "--no-optional-locks", "-c", "core.quotePath=off", *words)

def said(run):
  out, wrong = run.communicate()
  if run.returncode: sys.exit(wrong.decode(errors="replace").strip() or f"{run.args[0]} ended with {run.returncode}")
  return out.decode(errors="surrogateescape")

def lines(path, most):
  """How many lines a new file has as git counts them, none for one that is no text, and how many bytes were read."""
  try:
    if os.path.islink(path) or not os.path.isfile(path): return int(os.path.islink(path)), 0
    with open(path, "rb") as file: text = file.read(most)
  except OSError: return 0, 0
  return (0 if b"\0" in text[:8000] else text.count(b"\n") + (text[-1:] not in (b"", b"\n"))), len(text)

def aged(path):
  """When a file changed last, and one that is gone before all others."""
  try: return os.lstat(path).st_mtime
  except OSError: return 0

OURS = [f":(exclude,glob)**/.*{mark}" for mark in ("[0-9a-f]" * 8 + ".part", "[0-9a-f]" * 8 + ".new", ".[0-9]*-[0-9]*.part")]  # what furb writes beside a file for a moment, as in agent.py


def stands():
  head = dict(row[2:].split(" ", 1) for row in said(git("status", "--porcelain=v2", "--branch", "--untracked-files=no", "--ignore-submodules")).split("\n") if row.startswith("# "))
  born = head["branch.oid"] != "(initial)"
  base = "HEAD" if born else said(git("hash-object", "-t", "tree", os.devnull)).strip()
  changed, new = git("diff", "--no-ext-diff", "--numstat", "-z", "--relative", base, "--", ".", *OURS), git("ls-files", "--others", "--exclude-standard", "-z", "--", ".", *OURS)  # both at once
  each, left, rows = {}, MOST, iter(said(changed).split("\0")[:-1])
  for row in rows:
    more, less, path = row.split("\t")
    if not path: path = [next(rows), next(rows)][1]  # a file that moved has its older name first
    each[path] = [int(more.strip("-") or 0), int(less.strip("-") or 0)]  # one that is no text has - in place of a number
  for name in said(new).split("\0")[:-1]:
    count, size = lines(name, left) if left > 0 else (0, 0)
    each[name], left = [count, 0], left - size
  ahead, behind = (abs(int(n)) for n in head.get("branch.ab", "+0 -0").split(" "))
  return {"branch": "" if head["branch.head"] == "(detached)" else head["branch.head"], "at": head["branch.oid"][:9] if born else "", "files": len(each), "more": sum(two[0] for two in each.values()), "less": sum(two[1] for two in each.values()),
          "each": {path: each[path] for path in sorted(each, key=aged, reverse=True)[:FEW]},
          "upstream": head.get("branch.upstream", ""), "ahead": ahead, "behind": behind}

def pull():
  os.environ["GH_PROMPT_DISABLED"] = "1"
  try: return json.loads(said(begin("gh", "pr", "view", "--json", "number,state,isDraft,url,title,statusCheckRollup")))
  except FileNotFoundError: sys.exit("the program gh is not here")

def checks(rows):
  """How many checks there are, how many still run, and the name and page of each that failed. One that was started again in the same run counts by its last try, as on GitHub."""
  last = {}
  for one in rows or []:
    name, page = one.get("name") or one.get("context") or "", one.get("detailsUrl") or one.get("targetUrl") or ""
    ended = one.get("conclusion") if one.get("status") == "COMPLETED" else one.get("state")
    runs = ended in (None, "", "PENDING", "EXPECTED")
    run = re.search(r"/runs/(\d+)/job/", page)
    key, when = (one.get("workflowName"), name, run and run[1]), (runs, one.get("startedAt") or "")
    if key not in last or when >= last[key][0]: last[key] = when, name, page, ended
  return {"all": len(last), "run": sum(when[0] for when, *_ in last.values()), "bad": [[name, page] for when, name, page, ended in last.values() if not when[0] and ended not in ("SUCCESS", "NEUTRAL", "SKIPPED", "STALE")]}

signal.signal(signal.SIGALRM, late)
signal.alarm(9)
asked = json.load(sys.stdin)
try: os.chdir(os.path.expanduser(asked.get("cwd") or "."))
except OSError as why: sys.exit(str(why))
found = pull() if asked.get("pull") else stands()
if "statusCheckRollup" in found: found["checks"] = checks(found.pop("statusCheckRollup"))
print(json.dumps(found))
