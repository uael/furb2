#!/usr/bin/env python3
"""hub: the repositories of this person on GitHub, for the window. `hub.py list FOLDER..` tells as one line of JSON those that he pushed to last, as [name, what it is, the folder in which it goes, whether it stands there], by the folders of his projects. `hub.py fetch OWNER/NAME FOLDER` brings one. {"why": ..} says what went wrong and what he can do."""
import collections, json, os, re, shutil, subprocess, sys, tempfile

def tell(**line): print(json.dumps(line), flush=True)

def gh(*words):
  """What gh says, as (text, why it failed)."""
  try: got = subprocess.run(["gh", *words], stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GH_PROMPT_DISABLED": "1"})
  except OSError: return "", "The program gh of GitHub is not on this machine. Install it from cli.github.com, then run gh auth login"
  if got.returncode == 0: return got.stdout, ""
  if got.returncode == 4 or "gh auth login" in got.stderr: return "", "You are not signed in to GitHub here. Run gh auth login in a terminal"
  return "", ([row.strip() for row in got.stderr.splitlines() if row.strip()] or ["gh ended with %d" % got.returncode])[-1]

def origin(folder):
  """The owner/name on GitHub from which a folder came. The file is read, since each git takes seconds on a busy machine."""
  at = os.path.join(folder, ".git")
  try:
    if os.path.isfile(at):  # a worktree
      with open(at) as file: at = os.path.join(folder, file.read().partition(":")[2].strip())
      with open(os.path.join(at, "commondir")) as file: at = os.path.join(at, file.read().strip())
    with open(os.path.join(at, "config")) as file: found = re.search(r"url *= *\S*github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?\s", file.read() + "\n")
  except OSError: return ""
  return found.group(1) if found else ""

def home_of(folders):
  """Where a new one goes, beside most of his others, and in the form in which they stand."""
  votes = collections.Counter()
  for folder in folders:
    name = origin(folder)
    for form in ("github.com/{0}", "{0}", "{1}") if name else ():
      end = "/" + form.format(name, name.split("/")[1])
      if folder.endswith(end): votes[folder[:-len(end)], form] += 1; break
  if votes: return votes.most_common(1)[0][0]
  parents = collections.Counter(os.path.dirname(folder) for folder in folders)
  return (parents.most_common(1)[0][0] if parents else os.path.expanduser("~")), "{1}"

def lists(folders):
  said, why = gh("api", "user/repos?per_page=100&sort=pushed", "--jq", "[.[] | select(.archived | not) | [.full_name, .description]]")
  if why: return tell(why=why)
  stand, (root, form) = {origin(folder).lower(): folder for folder in reversed(folders)}, home_of(folders)
  rows = []
  for name, about in json.loads(said):
    if name.lower() in stand: continue  # it is a project of his in that list already
    folder = os.path.join(root, form.format(name, name.split("/")[1]))
    there = os.path.exists(folder)
    if there and origin(folder).lower() != name.lower(): folder, there = os.path.join(root, name.replace("/", "-")), False  # another thing has that name
    rows.append([name, about or "", folder, there])
  tell(rows=rows, root=root, form=form)

def fetches(name, folder):
  """It comes whole or not at all: it is fetched beside its place and moved there at the end."""
  tell(busy=True)
  part = ""
  try:
    if os.path.exists(folder): return tell(why="%s is there already" % folder)
    os.makedirs(os.path.dirname(folder), exist_ok=True)
    part = tempfile.mkdtemp(prefix=".fetch-", dir=os.path.dirname(folder))
    _, why = gh("repo", "clone", name, os.path.join(part, "it"))
    if why: return tell(why=why)
    os.rename(os.path.join(part, "it"), folder)
    tell(fetched=folder)
  except OSError as x: tell(why="%s could not be written: %s" % (folder, x.strerror))
  finally:
    if part: shutil.rmtree(part, ignore_errors=True)
    tell(busy=False)

if sys.argv[1] == "list": lists(sys.argv[2:])
else: fetches(*sys.argv[2:])
