"""used.py: which build nobody has used yet as a person does, for the one agent who begins such a round by a schedule. It asks no model, and prints nothing when there is no round to begin.

  python3 xtask/check/used.py                       what landed since the last list and what the last lists tried, as a brief, when target/ready names a build that nobody used
  python3 xtask/check/used.py BUILD MAKER < LIST    keeps the list of a round: what he tried, then each finding with its commit. MAKER made the model that played, such as claude or codex
  python3 xtask/check/used.py --plant               the controls, in a repository of their own

The lists stand in the git folder of the main folder, `used/<build>.md`, so they belong to no commit and no sweep takes them. One round runs at a time: a brief claims it for
25 minutes, and a round that ended with no list is given again after that."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: a schedule of an agent calls it
# ///
import json, os, pathlib, re, subprocess, sys, tempfile, time

SEEN = "crates", "kits"  # what a person can meet
CLAIM = 25 * 60
MAKERS = "claude", "codex"

def git(at, *words): return subprocess.run(["git", *words], cwd=at, stdout=subprocess.PIPE, universal_newlines=True, check=True).stdout.strip()

def lists(folder):
  """Each whole list, the newest first, as (what its head says, its text). One that was cut off counts for none."""
  found = []
  for path in folder.glob("*.md"):
    head, _, text = path.read_text(errors="replace").partition("\n")
    try: said = json.loads(head)
    except ValueError: continue
    if text.rstrip().endswith("(end)"): found.append((said, text.rstrip()[:-5].strip()))
  return sorted(found, key=lambda one: -one[0]["at"])

def brief(root):
  build, folder = os.path.basename(os.readlink(root / "target/ready")), root / git(root, "rev-parse", "--git-common-dir") / "used"
  had, claim = lists(folder), folder / "claim"
  if any(said["build"] == build for said, _ in had) or claim.exists() and time.time() - claim.stat().st_mtime < CLAIM: return ""
  since = [f"{had[0][0]['build']}..{build}"] if had else ["-30", build]
  landed = git(root, "log", "-z", "--format=%h %s%+(trailers:key=Try,separator=%x0A)", *since, "--", *SEEN, ":(exclude)*AGENTS.md")
  if not landed: return ""
  stories = [row[1:].strip() for row in git(root, "diff", "-U0", *(since if had else [f"{build}~30", build]), "--", "docs/stories.toml").splitlines() if row[:1] == "+" and "says = " in row and "run = " in row]
  folder.mkdir(exist_ok=True); claim.write_text(build)
  last = had[0][0]["maker"] if had else MAKERS[1]
  return "\n".join([
    f"The build {build} stands, and nobody used it yet as a person does. Let a model of {next(one for one in MAKERS if one != last)} do it now, or the other one when that is refused.",
    "Landed since the last round:", *landed.split("\0")[:40],
    *(["What a person can do since then, by docs/stories.toml:", *stories[:20]] if stories else []),
    *(["What the last rounds tried and found, so take something else:", *(f"{said['build']} by {said['maker']}: {text[:1500]}" for said, text in had[:3])] if had else []),
    f"He plays by `FURB_ROOT=$PWD/target/builds/{build} uv run -q --no-project xtask/check/eye.py`, whose head gives its words, for 15 minutes at most, and ends his window by `down NAME`. First what landed, then what always worked. He tells what hinders, surprises or looks wrong, and not only faults.",
    f"Keep his list by `python3 xtask/check/used.py {build} MAKER`: what he tried, then a line `found <commit>: ...` for each finding, with `old` for one that no commit above brought, or `found nothing`."])

def keep(root, build, maker, text, name="used"):
  if maker not in MAKERS: raise SystemExit(f"{maker} is none of {', '.join(MAKERS)}")
  if len(text.split()) < 10: raise SystemExit("the list says next to nothing: give what he tried, then what he found")
  found = re.findall(r"^found\b *([^\s:]*)", text, re.M)
  if not found: raise SystemExit("no line begins with `found`: write `found <commit>: ...` for each finding, or `found nothing`")
  for one in found:
    if one not in ("old", "nothing") and not (re.fullmatch("[0-9a-f]{7,40}", one) and subprocess.run(["git", "cat-file", "-e", one + "^{commit}"], cwd=root, stderr=subprocess.DEVNULL).returncode == 0):
      raise SystemExit(f"`found {one}` names no commit: write `found <commit>: ...`, or `found old: ...` for what no commit of the brief brought")
  folder = root / git(root, "rev-parse", "--git-common-dir") / name
  folder.mkdir(exist_ok=True)
  (folder / "new").write_text(json.dumps({"build": build, "maker": maker, "at": time.time()}) + f"\n{text.strip()}\n(end)\n")
  os.replace(folder / "new", folder / f"{build}.md")
  if (folder / "claim").exists(): (folder / "claim").unlink()

def plant():
  for name in [name for name in os.environ if name.startswith("GIT_")]: del os.environ[name]
  with tempfile.TemporaryDirectory() as at:
    root = pathlib.Path(at)
    git(root, "init", "-q"); (root / "target").mkdir()
    def lands(path, *more):
      (root / path).parent.mkdir(exist_ok=True); (root / path).write_text(str(time.time()))
      git(root, "add", path); git(root, "-c", "user.name=a", "-c", "user.email=a@b", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "\n\n".join([f"change {path}", *more]))
      now = git(root, "rev-parse", "--short", "HEAD")
      if (root / "target/ready").is_symlink(): (root / "target/ready").unlink()
      os.symlink(f"builds/{now}", root / "target/ready")
      return now
    folder, tried = root / ".git/used", "tried: the first screen, a draft, a press on each row\nfound nothing"
    for n in range(31): lands("docs/a")
    one = lands("crates/a"); said = brief(root)
    assert f"{one} change crates/a" in said and "model of claude" in said, f"the first build gives {said!r}"
    assert not brief(root), "a second round begins beside the first"
    os.utime(folder / "claim", (0, 0)); assert brief(root), "a round that ended with no list is never given again"
    keep(root, one, "claude", tried); assert not brief(root), "a build that was used is given again"
    lands("docs/a"); assert not brief(root), "a build with nothing to see begins a round"
    two = lands("kits/a", "Try: press the row twice"); said = brief(root)
    assert f"{two} change kits/a" in said and one + " change" not in said and "model of codex" in said and "a press on each row" in said, f"the next build gives {said!r}"
    assert said.count("Try: ") == 1 and f"{two} change kits/a\nTry: press the row twice" in said, f"what a commit says to try gives {said!r}"
    for text, holds in (f"{tried}\nfound {two}: a", 1), (f"{tried}\nfound old: a", 1), (f"{tried}\nfound a row that jumps", 0), (f"{tried}\nfound abcdef0: a", 0), (tried.replace("found", "and"), 0):
      try: keep(root, two, "codex", text); kept = 1
      except SystemExit: kept = 0
      assert kept == holds, f"kept is {kept} for {text!r}"
    keep(root, two, "codex", tried); cut = folder / f"{two}.md"; cut.write_text(cut.read_text()[:60])
    assert f"{two} change kits/a" in brief(root), "a list that was cut off counts as a round"
  print("used: 9 controls hold")

if __name__ == "__main__":
  root = pathlib.Path(__file__).resolve().parents[2]
  if sys.argv[1:] == ["--plant"]: plant()
  elif len(sys.argv) == 3: keep(root, sys.argv[1], sys.argv[2], sys.stdin.read())
  elif len(sys.argv) == 1: print(brief(root), end="")
  else: raise SystemExit(__doc__)
