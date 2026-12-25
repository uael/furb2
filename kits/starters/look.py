#!/usr/bin/env python3
"""look: what somebody could begin with in a folder, as JSON for the window. {"cwd": folder} on stdin gives the words of a few tasks, the most urgent first, each about what stands there now."""
import json, os, re, signal, subprocess, sys

def git(*words):
  """git with these words, begun and not awaited, so that several run side by side. None where it is not here."""
  try: return subprocess.Popen(["git", "--no-optional-locks", "-c", "core.quotePath=off", *words], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
  except OSError: return None
def said(run):
  """What it wrote, and nothing when it refused."""
  out = run.communicate()[0] if run else b""
  return out.decode(errors="replace") if run and run.returncode == 0 else ""

def brief(words, most=48):
  words = " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", words).split())
  return words if len(words) <= most else words[:most - 1].rstrip() + "…"

def named(paths, top):
  """The path that changed last, and how many others there are."""
  def when(path):
    try: return os.lstat(os.path.join(top, path)).st_mtime
    except OSError: return 0
  last = max(paths, key=when)
  shown = last if len(last) <= 40 else os.path.basename(last.rstrip("/")) or last
  return brief(shown) + (f" and {len(paths) - 1} more file{'s' * (len(paths) > 2)}" if paths[1:] else "")

def changed(rows):
  """The files with no commit, and those in which two sides differ, from the top of the repository."""
  rows, paths, both = iter(rows), [], []
  for row in rows:
    kind = row[:1]
    if kind not in ("1", "2", "u", "?"): continue
    path = row[2:] if kind == "?" else row.split(" ", {"1": 8, "2": 9, "u": 10}[kind])[-1]
    if kind == "2": next(rows, "")  # the name of before
    if not path.startswith(".furb/"): (both if kind == "u" else paths).append(path)
  return paths, both

UNDER_WAY = {"MERGE_HEAD": "merge", "rebase-merge": "rebase", "rebase-apply": "rebase", "CHERRY_PICK_HEAD": "cherry-pick", "REVERT_HEAD": "revert"}

def of_git(top, inside, status, refs, me, past):
  (paths, both), rows = changed(status), []
  branch = next((row[14:] for row in status if row.startswith("# branch.head ")), "")
  work = next((what for mark, what in UNDER_WAY.items() if os.path.exists(os.path.join(inside, mark))), "")
  if both: rows.append(f"Finish the {work or 'merge'}: {'both sides changed ' + named(both, top) if len(both) == 1 else f'{len(both)} files have conflicts'}")
  elif work: rows.append(f"Finish the {work} that I began")
  if paths and not both: rows += [f"Review my changes in {named(paths, top)}"] + ["Commit my changes in steps that each stand alone"] * (not work)
  main = refs.get("refs/remotes/origin/HEAD") or next((one for one in ("main", "master") if f"refs/heads/{one}" in refs), "")
  away = main and branch not in ("", "(detached)", main.replace("origin/", "", 1))
  own = away and said(git("rev-list", "--count", f"{main}..HEAD")).strip() not in ("", "0")
  if own: rows.append(f"Say what is left to do on the branch {brief(branch)}")
  mine = next((n for n, one in enumerate(past) if me and one[0] == me), None)
  if mine is None: rows.append("Show me how this project is built and where to begin")
  elif mine: rows.append(f"Tell me what changed in the {mine} commits since my last one" if mine > 1 else "Tell me what the last commit changed")
  elif not own and not rows: rows.append(f"Go on from my last commit, “{brief(past[0][1])}”")
  return rows

def late(*_): sys.exit("git takes too long here")
signal.signal(signal.SIGALRM, late)
signal.alarm(9)

os.chdir(os.path.expanduser(json.load(sys.stdin).get("cwd") or "."))
names = [one for one in os.listdir(".") if one[:1] != "."]
runs = [git("rev-parse", "--show-toplevel", "--absolute-git-dir"), git("status", "--porcelain=v2", "--branch", "-z"), git("for-each-ref", "--format=%(refname) %(symref:short)", "refs/heads/main", "refs/heads/master", "refs/remotes/origin/HEAD"), git("config", "user.email"), git("log", "-500", "--format=%ae%x00%s")]
where, status, refs, me, past = (said(run) for run in runs)
top, inside = where.splitlines() if where.count("\n") == 2 else ("", "")
if os.path.realpath(".") == os.path.realpath(os.path.expanduser("~")): rows = []
elif not names and not past: rows = ["Make something new here: "]
else: rows = of_git(top, inside, status.split("\0"), dict(row.split(" ", 1) for row in refs.splitlines()), me.strip(), [one.split("\0") for one in past.splitlines()]) if top else ["Show me what is in this folder and where to begin"]
if names and rows and not any(os.path.exists(os.path.join(top or ".", one)) for one in ("AGENTS.md", "CLAUDE.md")): rows.append("Write an AGENTS.md that says how this project is built and tested")
print(json.dumps(rows))
