"""direction.py: whether what lands goes where it is wanted, looked at after each hundred landings by one reader who made none of it. It asks no model, and prints nothing before that.

  python3 xtask/check/direction.py                         after a hundred landings since the last look, a brief for that reader: what landed, what of the decisions changed, and what the last look found
  python3 xtask/check/direction.py COMMIT MAKER < LIST     keeps his list. COMMIT is the last one that he read, and MAKER made the model, such as claude or codex
  python3 xtask/check/direction.py --plant                 the controls, in a repository of their own

It counts landings and takes no clock: on a busy night a hundred land in an hour. No landing waits for it. The lists stand in the git folder, `direction/<commit>.md`."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: a schedule of an agent calls it
# ///
import os, pathlib, sys, tempfile, time
from used import CLAIM, MAKERS, git, keep, lists

MANY = 100

def brief(root, many=MANY):
  now, folder = git(root, "rev-parse", "--short", "HEAD"), root / git(root, "rev-parse", "--git-common-dir") / "direction"
  had, claim = lists(folder), folder / "claim"
  if claim.exists() and time.time() - claim.stat().st_mtime < CLAIM: return ""
  first = had[0][0]["build"] if had else git(root, "log", f"-{many + 1}", "--format=%h").splitlines()[-1]
  since = f"{first}..{now}"
  landed = git(root, "log", "--format=%h %s", since).splitlines()
  if len(landed) < many: return ""
  gone, commit = [], ""  # each line of a decision that a landing took away or changed
  for row in git(root, "log", "--format=commit %h", "-p", "-U0", since, "--", ".agents/skills/design*", "*/AGENTS.md").splitlines():
    if row.startswith("commit "): commit = row[7:]
    elif row[:1] == "-" and row[:3] != "---" and any(sign.isdigit() for sign in row): gone.append(f"{commit} {row[:240]}")
  folder.mkdir(exist_ok=True); claim.write_text(now)
  return "\n".join([
    f"{len(landed)} landings stand since the last look, {since}. Let one read them who made none of them, best a fresh agent on a model of another maker, and say whether they go where docs/stories.toml and the criteria of AGENTS.md want it.",
    "He reads the changes themselves, `git show COMMIT`, and not the titles alone: what takes back a decision without a new fact, what builds one thing twice, what grows that should not, what is wanted most and got nothing, and what no person will ever meet.",
    *(["What the last look found, so say first what became of it:", had[0][1][:3000]] if had else []),
    "Lines of decisions that were changed or taken away, with the commit:", *(gone[:40] or ["none"]), *([f"and {len(gone) - 40} more"] if len(gone) > 40 else []),
    "Landed, the newest first:", *landed[:250], *([f"and {len(landed) - 250} older"] if len(landed) > 250 else []),
    f"Each finding goes to the expert of its path, as his next work, and holds up no landing. Keep the list by `python3 xtask/check/direction.py {now} MAKER`, with the first and the last commit that he read, and a line `found COMMIT: ...` for each finding, or `found nothing`."])

def plant():
  for name in [name for name in os.environ if name.startswith("GIT_")]: del os.environ[name]
  with tempfile.TemporaryDirectory() as at:
    root, skill = pathlib.Path(at), ".agents/skills/design-x/SKILL.md"
    git(root, "init", "-q"); (root / skill).parent.mkdir(parents=True)
    def lands(path, text, title):
      (root / path).write_text(text); git(root, "add", path)
      git(root, "-c", "user.name=a", "-c", "user.email=a@b", "-c", "core.hooksPath=/dev/null", "commit", "-qm", title)
      return git(root, "rev-parse", "--short", "HEAD")
    folder = root / ".git/direction"
    lands(skill, "- One door, 90. Two doors 20.\n", "a decision")
    looks = lambda: brief(root, 5)
    for n in range(3): lands("a", str(n), f"change {n}")
    assert not looks(), "a look begins before its landings"
    back = lands(skill, "- Two doors.\n", "simpler words")
    last = lands("a", "last", "the last one"); said = looks()
    assert f"{back} -- One door, 90. Two doors 20." in said and f"{last} the last one" in said, f"the brief says {said[-900:]!r}"
    assert not looks(), "a second look begins beside the first"
    os.utime(folder / "claim", (0, 0)); assert looks(), "a look that ended with no list is never given again"
    keep(root, last, MAKERS[0], f"read: all from the first to the last commit.\nfound {back}: one decision went with no new fact", "direction")
    for n in range(4): lands("a", f"again {n}", f"again {n}")
    assert not looks(), "landings that were read count again"
    lands("a", "end", "one more"); said = looks()
    assert "one decision went" in said and "the last one" not in said and "\nnone\n" in said, f"the next brief says {said[:900]!r}"
  print("direction: 6 controls hold")

if __name__ == "__main__":
  root = pathlib.Path(__file__).resolve().parents[2]
  if sys.argv[1:] == ["--plant"]: plant()
  elif len(sys.argv) == 3: keep(root, sys.argv[1], sys.argv[2], sys.stdin.read(), "direction")
  elif len(sys.argv) == 1: print(brief(root), end="")
  else: raise SystemExit(__doc__)
